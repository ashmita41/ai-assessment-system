"""
Question Paper Parser Service

This module handles parsing of question papers using GPT-4 Vision:
1. Extract question structure from question paper images
2. Identify question numbers
3. Extract question text
4. Determine maximum marks for each question
5. Handle multi-page question papers

The parsed structure is used for:
- Answer alignment (matching student answers to questions)
- Evaluation (knowing what to evaluate)
- Score calculation (max marks per question)

Usage:
    from app.services.question_parser import QuestionParser
    
    parser = QuestionParser()
    questions = await parser.parse_question_paper(image_urls)
"""

from typing import List, Dict, Any
from app.services.gpt_vision_service import get_gpt_vision_service
from app.models import QuestionStructure


# ============================================================================
# GPT-4 Vision Prompts
# ============================================================================

QUESTION_PAPER_PROMPT = """
Analyze this question paper page carefully.

Extract ALL questions visible on this page with their details.

For each question, identify:
1. Question number (e.g., 1, 2, 3, or Q1, Q2, Q3)
2. Complete question text
3. Maximum marks (look for marks in brackets like [5 marks] or (5) or 5M)

Return ONLY a JSON array in this exact format:
[
  {
    "q_num": 1,
    "q_text": "complete question text here",
    "max_marks": 5
  },
  {
    "q_num": 2,
    "q_text": "complete question text here",
    "max_marks": 10
  }
]

Important guidelines:
- If a question spans multiple lines, include the complete text
- If marks are not explicitly mentioned, estimate based on question complexity
- If question number is unclear, use sequential numbering
- If no questions are found on this page, return an empty array []
- Do NOT include instructions or headers, only actual questions
- Include sub-questions as separate entries if they have separate marks

Example question formats to recognize:
- "1. Explain the water cycle. [5 marks]"
- "Q2) What is evaporation? (3)"
- "2. (a) Define condensation. 2M"

Return ONLY the JSON array, no other text.
"""


# ============================================================================
# Question Parser Class
# ============================================================================

class QuestionParser:
    """
    Question Paper Parser
    
    Parses question papers using GPT-4 Vision to extract:
    - Question numbers
    - Question text
    - Maximum marks
    
    Handles multi-page question papers by processing each page
    and combining results.
    """
    
    def __init__(self):
        """Initialize question parser"""
        self.gpt_service = get_gpt_vision_service()
        print("✓ Question Parser initialized")
    
    # ========================================================================
    # Main Parsing Method
    # ========================================================================
    
    async def parse_question_paper(
        self,
        image_urls: List[str]
    ) -> List[QuestionStructure]:
        """
        Parse question paper from images
        
        Processes all pages of question paper and extracts question structure.
        
        Args:
            image_urls: List of S3 URLs for question paper pages
            
        Returns:
            List[QuestionStructure]: Parsed questions
            
        Example:
            image_urls = [
                "https://bucket.s3.../question_page_1.png",
                "https://bucket.s3.../question_page_2.png"
            ]
            questions = await parser.parse_question_paper(image_urls)
        """
        print(f"\n{'='*70}")
        print(f"📄 Parsing Question Paper ({len(image_urls)} pages)")
        print(f"{'='*70}")
        
        all_questions = []
        
        # Process each page
        for page_num, image_url in enumerate(image_urls, 1):
            print(f"\n📄 Processing page {page_num}/{len(image_urls)}")
            
            try:
                # Analyze page with GPT-4 Vision
                result = await self.gpt_service.analyze_image(
                    image_url=image_url,
                    prompt=QUESTION_PAPER_PROMPT,
                    response_format="json"
                )
                
                if not result.get("success"):
                    print(f"⚠️  Failed to parse page {page_num}: {result.get('error')}")
                    continue
                
                # Extract questions from response
                page_questions = result.get("data", [])
                
                if not isinstance(page_questions, list):
                    print(f"⚠️  Invalid response format for page {page_num}")
                    continue
                
                print(f"✓ Found {len(page_questions)} questions on page {page_num}")
                
                # Add to all questions
                all_questions.extend(page_questions)
                
                # Log extracted questions
                for q in page_questions:
                    print(f"  Q{q.get('q_num')}: {q.get('q_text', '')[:50]}... ({q.get('max_marks')} marks)")
                
            except Exception as e:
                print(f"✗ Error processing page {page_num}: {e}")
                continue
        
        # Remove duplicates and sort by question number
        unique_questions = self._deduplicate_questions(all_questions)
        unique_questions.sort(key=lambda x: x.get('q_num', 0))
        
        print(f"\n{'='*70}")
        print(f"✓ Total Questions Extracted: {len(unique_questions)}")
        print(f"{'='*70}")
        
        # Convert to Pydantic models
        question_structures = []
        for q_data in unique_questions:
            try:
                question = QuestionStructure(
                    q_num=q_data.get('q_num', 0),
                    q_text=q_data.get('q_text', ''),
                    max_marks=float(q_data.get('max_marks', 0))
                )
                question_structures.append(question)
            except Exception as e:
                print(f"⚠️  Failed to create QuestionStructure for Q{q_data.get('q_num')}: {e}")
        
        return question_structures
    
    # ========================================================================
    # Deduplication
    # ========================================================================
    
    def _deduplicate_questions(
        self,
        questions: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        Remove duplicate questions
        
        Sometimes GPT-4 Vision may extract the same question from
        overlapping pages or repeated information.
        
        Args:
            questions: List of question dictionaries
            
        Returns:
            List[Dict[str, Any]]: Unique questions
        """
        # Use question number as key for deduplication
        unique_q = {}
        
        for q in questions:
            q_num = q.get('q_num')
            
            # Skip if invalid
            if not q_num or not q.get('q_text'):
                continue
            
            # If question number exists, keep the one with more text
            if q_num in unique_q:
                existing = unique_q[q_num]
                if len(q.get('q_text', '')) > len(existing.get('q_text', '')):
                    unique_q[q_num] = q
            else:
                unique_q[q_num] = q
        
        return list(unique_q.values())
    
    # ========================================================================
    # Validation
    # ========================================================================
    
    def validate_questions(
        self,
        questions: List[QuestionStructure]
    ) -> tuple[bool, List[str]]:
        """
        Validate parsed questions
        
        Checks for:
        - Sequential question numbers
        - Valid marks
        - Non-empty question text
        
        Args:
            questions: List of parsed questions
            
        Returns:
            tuple[bool, List[str]]: (is_valid, list of warnings)
        """
        warnings = []
        
        if not questions:
            warnings.append("No questions found in question paper")
            return False, warnings
        
        # Check for sequential numbering
        question_nums = [q.q_num for q in questions]
        expected_nums = list(range(1, len(questions) + 1))
        
        if question_nums != expected_nums:
            warnings.append(
                f"Question numbering may be non-sequential. "
                f"Found: {question_nums}, Expected: {expected_nums}"
            )
        
        # Check each question
        for q in questions:
            # Check marks
            if q.max_marks <= 0:
                warnings.append(f"Q{q.q_num}: Invalid or missing marks (0)")
            
            # Check text
            if not q.q_text or len(q.q_text) < 10:
                warnings.append(f"Q{q.q_num}: Question text is too short or empty")
        
        # Consider valid if we have questions even with warnings
        is_valid = len(questions) > 0
        
        return is_valid, warnings
    
    # ========================================================================
    # Summary Generation
    # ========================================================================
    
    def generate_summary(
        self,
        questions: List[QuestionStructure]
    ) -> Dict[str, Any]:
        """
        Generate summary of parsed questions
        
        Useful for displaying to teacher for verification.
        
        Args:
            questions: List of parsed questions
            
        Returns:
            Dict[str, Any]: Summary information
        """
        if not questions:
            return {
                "total_questions": 0,
                "total_marks": 0,
                "questions": []
            }
        
        total_marks = sum(q.max_marks for q in questions)
        
        question_summaries = [
            {
                "q_num": q.q_num,
                "q_text_preview": q.q_text[:100] + "..." if len(q.q_text) > 100 else q.q_text,
                "max_marks": q.max_marks
            }
            for q in questions
        ]
        
        return {
            "total_questions": len(questions),
            "total_marks": total_marks,
            "questions": question_summaries
        }


# ============================================================================
# Convenience Functions
# ============================================================================

async def parse_question_paper(image_urls: List[str]) -> List[QuestionStructure]:
    """
    Quick helper to parse question paper
    
    Args:
        image_urls: List of image URLs
        
    Returns:
        List[QuestionStructure]: Parsed questions
    """
    parser = QuestionParser()
    return await parser.parse_question_paper(image_urls)


# ============================================================================
# Notes on Question Paper Parsing
# ============================================================================

"""
Question Paper Parsing Strategy:

1. Page-by-Page Processing:
   - Process each page independently
   - Combine results at the end
   - Handle multi-page papers gracefully

2. Prompt Design:
   - Clear instructions for extraction
   - JSON format for structured data
   - Examples of different question formats
   - Handling of edge cases

3. Deduplication:
   - Remove duplicate questions
   - Use question number as key
   - Keep version with more text

4. Validation:
   - Check sequential numbering
   - Validate marks > 0
   - Ensure non-empty text
   - Generate warnings (not errors)

5. Error Handling:
   - Continue on page failure
   - Log errors clearly
   - Return partial results
   - Don't fail entire parse

Common Question Formats:

1. Simple numbered:
   "1. What is photosynthesis? [5 marks]"
   
2. With prefix:
   "Q1) Explain the water cycle. (10)"
   
3. With sub-questions:
   "2. (a) Define evaporation. 2M"
   "   (b) Draw the water cycle. 3M"
   
4. Without explicit marks:
   "3. Describe the process of condensation."
   (GPT estimates based on complexity)

Challenges:

1. Unclear Marks:
   - Different notation styles
   - Sometimes missing
   - GPT estimates when unclear
   
2. Multi-line Questions:
   - Question spans multiple lines
   - GPT concatenates text
   - Preserves full question

3. Sub-questions:
   - (a), (b), (c) parts
   - Each may have separate marks
   - Treated as separate questions if marks differ

4. Handwritten Numbers:
   - Sometimes unclear
   - GPT interprets context
   - May need manual verification

Best Practices:

1. Always verify extracted questions
2. Check total marks match expected
3. Review sequential numbering
4. Manually fix obvious errors
5. Use teacher review interface

Testing:
- Test with different question paper formats
- Test with multi-page papers
- Test with unclear handwriting
- Test with missing marks
- Verify total marks calculation
"""

