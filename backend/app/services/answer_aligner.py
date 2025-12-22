"""
Answer Aligner Service

This module aligns extracted student answers with the question paper structure.

Why Answer Alignment is Critical:
1. Students use various answer numbering formats (Ans1, Q1, 1., etc.)
2. Answers may span multiple pages (continuation)
3. Students may skip questions (missing answers)
4. Students may write extra/unlabeled answers
5. Misalignment leads to incorrect evaluation

This service handles all these scenarios and ensures each answer
is correctly matched to its corresponding question.

Key Responsibilities:
- Parse answer numbers from various formats
- Match student answers to question numbers
- Merge multi-page answers
- Flag missing/unattempted questions
- Detect misalignments and ambiguities

Design Decisions:
- Flexible number parsing (supports multiple formats)
- Confidence scoring for alignment quality
- Graceful handling of edge cases
- Detailed logging for debugging
"""

import re
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass
from enum import Enum


# ============================================================================
# Enums and Data Classes
# ============================================================================

class AlignmentConfidence(str, Enum):
    """
    Confidence level in answer alignment
    
    HIGH: Clear match, single format, sequential
    MEDIUM: Match found but with some ambiguity
    LOW: Uncertain match, multiple possibilities
    NONE: No clear answer number found
    """
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    NONE = "none"


class AlignmentFlag(str, Enum):
    """
    Flags for alignment issues
    
    These flags help identify problems that may need
    teacher review or manual correction.
    """
    MISSING = "missing"              # Question not attempted
    DUPLICATE = "duplicate"          # Same question answered twice
    OUT_OF_RANGE = "out_of_range"   # Answer number not in question list
    AMBIGUOUS = "ambiguous"          # Unclear which question this is
    CONTINUATION = "continuation"    # Multi-page answer
    UNLABELED = "unlabeled"         # No question number found


@dataclass
class ExtractedAnswer:
    """
    Raw answer extracted from student submission
    
    This is what we get from the HandwritingExtractor.
    """
    page_number: int
    answer_number: Optional[int]  # Parsed from text like "Ans1", "Q1", etc.
    answer_text: str
    raw_label: str  # Original text like "Ans1:", "Question 1:", etc.
    confidence: str  # Quality of extraction
    

@dataclass
class AlignedAnswer:
    """
    Answer aligned with question paper structure
    
    This is what we produce after alignment.
    """
    question_number: int
    answer_text: str
    page_numbers: List[int]  # Can span multiple pages
    alignment_confidence: AlignmentConfidence
    flags: List[AlignmentFlag]
    raw_labels: List[str]  # All original labels (if merged from multiple pages)
    extraction_confidence: str  # From handwriting extractor
    notes: str = ""  # Any special notes or warnings


# ============================================================================
# Answer Number Parser
# ============================================================================

class AnswerNumberParser:
    """
    Parses question/answer numbers from various formats
    
    Students write answer numbers in many ways:
    - "Ans1", "Ans 1", "Ans.1", "Ans-1"
    - "Q1", "Q 1", "Q.1", "Question 1"
    - "1.", "1)", "(1)", "1-"
    - "Answer 1:", "Question 1:"
    - etc.
    
    This parser handles all common variations.
    """
    
    # Regex patterns for different formats
    # Why regex? Flexible, handles variations, well-tested
    PATTERNS = [
        # "Ans1", "Ans 1", "Ans.1", "Ans-1", "Ans:1"
        r'(?i)ans(?:\s*[.:\-])?\s*(\d+)',
        
        # "Q1", "Q 1", "Q.1", "Question 1"
        r'(?i)q(?:uestion)?(?:\s*[.:\-])?\s*(\d+)',
        
        # "Answer 1", "Answer:1"
        r'(?i)answer(?:\s*[.:\-])?\s*(\d+)',
        
        # Standalone numbers: "1.", "1)", "(1)", "1-"
        r'^(\d+)[.):\-]',
        r'^\((\d+)\)',
        
        # Just a number at the start (less confident)
        r'^(\d+)\s*$',
    ]
    
    @staticmethod
    def parse(label: str) -> Tuple[Optional[int], AlignmentConfidence]:
        """
        Parse answer number from label text
        
        Args:
            label: Text like "Ans1:", "Question 2:", "3.", etc.
            
        Returns:
            (number, confidence): Parsed number and confidence level
            
        Example:
            >>> parse("Ans1:")
            (1, AlignmentConfidence.HIGH)
            
            >>> parse("Question 2")
            (2, AlignmentConfidence.HIGH)
            
            >>> parse("3.")
            (3, AlignmentConfidence.MEDIUM)
        """
        if not label or not label.strip():
            return None, AlignmentConfidence.NONE
        
        label = label.strip()
        
        # Try each pattern in order of confidence
        for i, pattern in enumerate(AnswerNumberParser.PATTERNS):
            match = re.search(pattern, label)
            if match:
                number = int(match.group(1))
                
                # First few patterns are high confidence (explicit answer/question labels)
                if i < 3:
                    confidence = AlignmentConfidence.HIGH
                # Standalone number patterns are medium confidence
                elif i < 5:
                    confidence = AlignmentConfidence.MEDIUM
                # Just a number is low confidence
                else:
                    confidence = AlignmentConfidence.LOW
                
                return number, confidence
        
        # No number found
        return None, AlignmentConfidence.NONE
    
    @staticmethod
    def is_continuation_marker(label: str) -> bool:
        """
        Check if label indicates answer continuation
        
        Students sometimes write "continued...", "cont.", etc.
        when an answer spans multiple pages.
        
        Args:
            label: Text to check
            
        Returns:
            bool: True if this looks like a continuation marker
        """
        if not label:
            return False
        
        label_lower = label.lower().strip()
        continuation_keywords = [
            'cont', 'continued', 'continuation',
            'contd', 'cont.', 'contd.',
            '...'  # Ellipsis often indicates continuation
        ]
        
        return any(keyword in label_lower for keyword in continuation_keywords)


# ============================================================================
# Answer Aligner
# ============================================================================

class AnswerAligner:
    """
    Aligns extracted student answers with question paper structure
    
    This is the main service that orchestrates the alignment process.
    
    Workflow:
    1. Parse all answer numbers
    2. Group by question number (handle multi-page)
    3. Match with question paper
    4. Flag issues (missing, duplicate, out of range)
    5. Assign confidence scores
    
    Why this design?
    - Separates parsing from alignment logic
    - Handles edge cases gracefully
    - Provides detailed feedback for debugging
    - Enables teacher review of uncertain alignments
    """
    
    def __init__(self):
        """
        Initialize Answer Aligner
        
        Why no dependencies?
        - Self-contained logic, no external services needed
        - Pure data transformation
        """
        self.parser = AnswerNumberParser()
    
    async def align_answers(
        self,
        extracted_answers: List[ExtractedAnswer],
        question_numbers: List[int]
    ) -> List[AlignedAnswer]:
        """
        Align extracted answers with question paper structure
        
        This is the main entry point for answer alignment.
        
        Args:
            extracted_answers: Raw answers from handwriting extractor
            question_numbers: Valid question numbers from question paper
                            (e.g., [1, 2, 3, 4, 5] for a 5-question test)
        
        Returns:
            List[AlignedAnswer]: Aligned answers with confidence and flags
            
        Process:
        1. Parse answer numbers from labels
        2. Group answers by question number (merge multi-page)
        3. Create aligned answer for each question
        4. Flag missing questions
        5. Flag issues (duplicates, out of range, etc.)
        
        Why async?
        - Future-proof: may need to call external services
        - Consistent with other services
        - Enables concurrent processing if needed
        """
        separator = "=" * 70
        print(f"\n{separator}")
        print(f"📊 Answer Alignment Started")
        print(f"{separator}")
        print(f"Extracted answers: {len(extracted_answers)}")
        print(f"Expected questions: {len(question_numbers)}")
        
        # Step 1: Parse answer numbers and group by question
        grouped_answers = self._group_answers_by_question(extracted_answers)
        
        print(f"Unique answer numbers found: {len(grouped_answers)}")
        
        # Step 2: Create aligned answers for each question
        aligned_answers = []
        for q_num in question_numbers:
            aligned = self._create_aligned_answer(
                q_num,
                grouped_answers.get(q_num, []),
                question_numbers
            )
            aligned_answers.append(aligned)
        
        # Step 3: Handle answers with no question number match
        self._handle_orphaned_answers(
            grouped_answers,
            question_numbers,
            aligned_answers
        )
        
        # Step 4: Summary statistics
        self._print_alignment_summary(aligned_answers)
        
        return aligned_answers
    
    def _group_answers_by_question(
        self,
        extracted_answers: List[ExtractedAnswer]
    ) -> Dict[int, List[ExtractedAnswer]]:
        """
        Group answers by question number
        
        Handles:
        - Multiple pages for same answer (merge them)
        - Answers without clear question numbers
        - Duplicate question numbers
        
        Returns:
            Dict: {question_number: [list of ExtractedAnswer]}
        """
        grouped = {}
        unlabeled = []
        
        for answer in extracted_answers:
            # Parse the question number
            q_num, confidence = self.parser.parse(answer.raw_label)
            
            if q_num is None:
                # Check if it's a continuation marker
                if self.parser.is_continuation_marker(answer.raw_label):
                    print(f"  📄 Continuation marker found on page {answer.page_number}")
                    # We'll handle this when merging
                    unlabeled.append(answer)
                else:
                    print(f"  ⚠️  No question number found: '{answer.raw_label}' on page {answer.page_number}")
                    unlabeled.append(answer)
            else:
                print(f"  ✓ Q{q_num} found on page {answer.page_number} (confidence: {confidence})")
                
                if q_num not in grouped:
                    grouped[q_num] = []
                grouped[q_num].append(answer)
        
        # Handle unlabeled answers
        # Strategy: If an unlabeled answer follows a labeled one on the next page,
        # assume it's a continuation
        if unlabeled:
            print(f"\n  📝 Processing {len(unlabeled)} unlabeled answers...")
            grouped = self._merge_continuations(grouped, unlabeled)
        
        return grouped
    
    def _merge_continuations(
        self,
        grouped: Dict[int, List[ExtractedAnswer]],
        unlabeled: List[ExtractedAnswer]
    ) -> Dict[int, List[ExtractedAnswer]]:
        """
        Merge continuation answers with their parent answers
        
        Strategy:
        - If unlabeled answer is on page N+1 and previous question was on page N,
          assume it's a continuation
        - Otherwise, keep it as unlabeled (will be flagged later)
        """
        for answer in unlabeled:
            # Find the last question before this page
            last_q_num = None
            last_page = 0
            
            for q_num, answers in grouped.items():
                for ans in answers:
                    if ans.page_number < answer.page_number and ans.page_number > last_page:
                        last_page = ans.page_number
                        last_q_num = q_num
            
            # If found a recent question on previous page, assume continuation
            if last_q_num and (answer.page_number - last_page <= 1):
                print(f"    ↳ Merging as continuation of Q{last_q_num}")
                grouped[last_q_num].append(answer)
            else:
                # Keep as orphaned (question 0 = unlabeled)
                if 0 not in grouped:
                    grouped[0] = []
                grouped[0].append(answer)
        
        return grouped
    
    def _create_aligned_answer(
        self,
        question_number: int,
        answers: List[ExtractedAnswer],
        valid_questions: List[int]
    ) -> AlignedAnswer:
        """
        Create an aligned answer for a specific question
        
        Handles:
        - No answer found (missing)
        - Multiple answers (duplicate)
        - Single answer (normal case)
        - Multi-page answer (merge text)
        """
        flags = []
        
        # Case 1: No answer found
        if not answers:
            return AlignedAnswer(
                question_number=question_number,
                answer_text="",
                page_numbers=[],
                alignment_confidence=AlignmentConfidence.NONE,
                flags=[AlignmentFlag.MISSING],
                raw_labels=[],
                extraction_confidence="low",
                notes="Question not attempted by student"
            )
        
        # Case 2: Single or multiple answers found
        # Sort by page number
        answers.sort(key=lambda a: a.page_number)
        
        # Merge text from all pages
        merged_text = "\n".join(ans.answer_text for ans in answers if ans.answer_text)
        
        # Collect page numbers and labels
        page_numbers = [ans.page_number for ans in answers]
        raw_labels = [ans.raw_label for ans in answers]
        
        # Determine alignment confidence
        # Why? More answers = more likely to be correct
        if len(answers) == 1:
            confidence = AlignmentConfidence.HIGH
        else:
            confidence = AlignmentConfidence.MEDIUM
            flags.append(AlignmentFlag.CONTINUATION)
        
        # Check for duplicates (same question answered twice)
        if len(answers) > 1:
            # Check if answers have different question numbers parsed
            parsed_nums = [self.parser.parse(ans.raw_label)[0] for ans in answers]
            if len(set(parsed_nums)) > 1:
                flags.append(AlignmentFlag.DUPLICATE)
                confidence = AlignmentConfidence.LOW
        
        # Get extraction confidence (use highest confidence from all parts)
        extraction_confidences = [ans.confidence for ans in answers]
        # Assume confidence ordering: high > medium > low
        if "high" in extraction_confidences:
            extraction_confidence = "high"
        elif "medium" in extraction_confidences:
            extraction_confidence = "medium"
        else:
            extraction_confidence = "low"
        
        return AlignedAnswer(
            question_number=question_number,
            answer_text=merged_text,
            page_numbers=page_numbers,
            alignment_confidence=confidence,
            flags=flags,
            raw_labels=raw_labels,
            extraction_confidence=extraction_confidence,
            notes=""
        )
    
    def _handle_orphaned_answers(
        self,
        grouped_answers: Dict[int, List[ExtractedAnswer]],
        valid_questions: List[int],
        aligned_answers: List[AlignedAnswer]
    ):
        """
        Handle answers that don't match any question number
        
        These are answers with:
        - Invalid question numbers (out of range)
        - No question number (unlabeled)
        """
        orphaned_q_nums = set(grouped_answers.keys()) - set(valid_questions)
        
        if 0 in orphaned_q_nums:
            # Truly unlabeled answers
            unlabeled = grouped_answers[0]
            print(f"\n⚠️  Found {len(unlabeled)} unlabeled answers:")
            for ans in unlabeled:
                print(f"  - Page {ans.page_number}: '{ans.raw_label}' - {ans.answer_text[:50]}...")
        
        # Remove 0 from orphaned (it's not really a question number)
        orphaned_q_nums.discard(0)
        
        if orphaned_q_nums:
            print(f"\n⚠️  Found answers for invalid question numbers: {orphaned_q_nums}")
            # Could append these as special aligned answers if needed
    
    def _print_alignment_summary(self, aligned_answers: List[AlignedAnswer]):
        """Print alignment summary statistics"""
        separator2 = "=" * 70
        print(f"\n{separator2}")
        print(f"📊 Alignment Summary")
        print(f"{separator2}")
        
        total = len(aligned_answers)
        answered = sum(1 for a in aligned_answers if a.answer_text)
        missing = sum(1 for a in aligned_answers if AlignmentFlag.MISSING in a.flags)
        multi_page = sum(1 for a in aligned_answers if AlignmentFlag.CONTINUATION in a.flags)
        
        print(f"Total questions: {total}")
        print(f"Answered: {answered}")
        print(f"Missing: {missing}")
        print(f"Multi-page answers: {multi_page}")
        
        # Confidence distribution
        high = sum(1 for a in aligned_answers if a.alignment_confidence == AlignmentConfidence.HIGH)
        medium = sum(1 for a in aligned_answers if a.alignment_confidence == AlignmentConfidence.MEDIUM)
        low = sum(1 for a in aligned_answers if a.alignment_confidence == AlignmentConfidence.LOW)
        
        print(f"\nAlignment Confidence:")
        print(f"  High: {high}")
        print(f"  Medium: {medium}")
        print(f"  Low: {low}")
        print(f"{separator2}\n")


# ============================================================================
# Service Singleton
# ============================================================================

_aligner: Optional[AnswerAligner] = None

def get_answer_aligner() -> AnswerAligner:
    """
    Get Answer Aligner instance (singleton)
    
    Why singleton?
    - No state to manage
    - Save memory
    - Consistent across application
    """
    global _aligner
    if _aligner is None:
        _aligner = AnswerAligner()
    return _aligner

