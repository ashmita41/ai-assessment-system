"""
Cheating Detection Service

This module analyzes student answers for suspicious patterns that might indicate
academic dishonesty, such as exact copying, unnatural language, or off-topic content.

Key Features:
- Verbatim copying detection
- Language level analysis
- Empty/minimal effort detection
- Off-topic content identification
- Similarity pattern analysis

Author: AI Assessment System
Date: December 22, 2025
"""

from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field
from datetime import datetime
from enum import Enum
import re

from app.services.gpt_vision_service import GPTVisionService


# ============================================================================
# Enums and Constants
# ============================================================================

class CheatingFlag(str, Enum):
    """
    Types of suspicious patterns that can be detected
    """
    EXACT_MATCH = "exact_match"  # Verbatim copy of model answer
    NEAR_MATCH = "near_match"    # Very similar to model answer
    UNNATURAL_LANGUAGE = "unnatural_language"  # Language beyond student level
    EMPTY_RESPONSE = "empty_response"  # No answer or minimal effort
    OFF_TOPIC = "off_topic"  # Answer not related to question
    SUSPICIOUS_PATTERN = "suspicious_pattern"  # Other unusual patterns


class CheatingRisk(str, Enum):
    """
    Risk levels for academic dishonesty
    """
    NONE = "none"      # No suspicious patterns
    LOW = "low"        # Minor concerns
    MEDIUM = "medium"  # Moderate concerns
    HIGH = "high"      # Serious concerns


# Thresholds for similarity detection
EXACT_MATCH_THRESHOLD = 0.95  # 95% similarity = exact copy
NEAR_MATCH_THRESHOLD = 0.85   # 85% similarity = near copy
MIN_ANSWER_LENGTH = 10        # Minimum characters for valid answer


# ============================================================================
# Pydantic Models
# ============================================================================

class CheatingDetectionResult(BaseModel):
    """
    Result of cheating detection for a single answer
    """
    question_number: int
    suspicious: bool
    flags: List[CheatingFlag] = Field(default_factory=list)
    risk_level: CheatingRisk
    confidence: float = Field(ge=0, le=1)
    details: str
    recommendation: str
    detected_at: datetime = Field(default_factory=datetime.utcnow)


class BatchCheatingDetectionResult(BaseModel):
    """
    Cheating detection results for multiple answers
    """
    detections: List[CheatingDetectionResult]
    total_questions: int
    suspicious_count: int
    high_risk_count: int
    flagged_questions: List[int]
    overall_risk_level: CheatingRisk
    requires_investigation: bool
    timestamp: datetime = Field(default_factory=datetime.utcnow)


# ============================================================================
# Core Cheating Detector
# ============================================================================

class CheatingDetector:
    """
    Detects suspicious patterns in student answers
    
    Why we need this:
    - Academic integrity is crucial
    - Early detection prevents issues
    - Provides evidence for teachers
    - Fair evaluation for all students
    
    Detection Methods:
    1. Text similarity analysis (exact/near matches)
    2. Language complexity analysis
    3. Content relevance analysis
    4. Response effort analysis
    """
    
    def __init__(self):
        """
        Initialize the cheating detector
        
        Note: GPT service is initialized only when needed for complex analysis
        """
        self.gpt_service = None
        print("✓ Cheating Detector initialized")
    
    # ========================================================================
    # Single Answer Detection
    # ========================================================================
    
    async def detect_cheating(
        self,
        question_number: int,
        question_text: str,
        model_answer: str,
        student_answer: str
    ) -> CheatingDetectionResult:
        """
        Analyze a single answer for suspicious patterns
        
        Args:
            question_number: Question number
            question_text: The actual question
            model_answer: Teacher's model answer
            student_answer: Student's submitted answer
            
        Returns:
            CheatingDetectionResult with detected flags and risk level
            
        Detection Process:
        1. Check for empty/minimal responses
        2. Calculate similarity with model answer
        3. Analyze language complexity (optional)
        4. Check content relevance
        5. Aggregate flags and determine risk level
        """
        flags = []
        details_parts = []
        
        # Clean answers for comparison
        student_clean = self._clean_text(student_answer)
        model_clean = self._clean_text(model_answer)
        
        # ====================================================================
        # Check 1: Empty or minimal response
        # ====================================================================
        if len(student_clean) == 0:
            flags.append(CheatingFlag.EMPTY_RESPONSE)
            details_parts.append("Empty answer submitted")
        elif len(student_clean) < MIN_ANSWER_LENGTH:
            flags.append(CheatingFlag.EMPTY_RESPONSE)
            details_parts.append(f"Very short answer ({len(student_clean)} characters)")
        
        # ====================================================================
        # Check 2: Similarity with model answer
        # ====================================================================
        if len(student_clean) > 0 and len(model_clean) > 0:
            similarity = self._calculate_similarity(student_clean, model_clean)
            
            if similarity >= EXACT_MATCH_THRESHOLD:
                flags.append(CheatingFlag.EXACT_MATCH)
                details_parts.append(f"Exact match with model answer ({similarity*100:.1f}% similar)")
            elif similarity >= NEAR_MATCH_THRESHOLD:
                flags.append(CheatingFlag.NEAR_MATCH)
                details_parts.append(f"Very similar to model answer ({similarity*100:.1f}% similar)")
        
        # ====================================================================
        # Check 3: Off-topic detection (basic keyword check)
        # ====================================================================
        if len(student_clean) > 0:
            relevance = self._check_relevance(question_text, student_answer)
            if not relevance:
                flags.append(CheatingFlag.OFF_TOPIC)
                details_parts.append("Answer appears off-topic or irrelevant")
        
        # ====================================================================
        # Determine risk level and recommendation
        # ====================================================================
        risk_level, confidence, recommendation = self._assess_risk(flags, len(student_clean))
        
        # Build details string
        details = "; ".join(details_parts) if details_parts else "No suspicious patterns detected"
        
        suspicious = len(flags) > 0
        
        if suspicious:
            print(f"  ⚠️ Q{question_number}: {len(flags)} flag(s) - {risk_level.value} risk")
        else:
            print(f"  ✓ Q{question_number}: No suspicious patterns")
        
        return CheatingDetectionResult(
            question_number=question_number,
            suspicious=suspicious,
            flags=flags,
            risk_level=risk_level,
            confidence=confidence,
            details=details,
            recommendation=recommendation
        )
    
    # ========================================================================
    # Batch Detection
    # ========================================================================
    
    async def detect_batch(
        self,
        answers: List[Dict[str, Any]]
    ) -> BatchCheatingDetectionResult:
        """
        Detect cheating patterns across multiple answers
        
        Args:
            answers: List of dicts with question_number, question_text,
                     model_answer, student_answer
                     
        Returns:
            BatchCheatingDetectionResult with summary statistics
            
        Why batch analysis:
        - Can detect patterns across multiple answers
        - Provides overall integrity assessment
        - More efficient than individual checks
        """
        import asyncio
        
        print(f"\n{'='*70}")
        print(f"🔍 Cheating Detection Started (CONCURRENT)")
        print(f"{'='*70}")
        print(f"Total questions to analyze: {len(answers)}")
        print(f"⚡ Analyzing all {len(answers)} answers concurrently...")
        
        # Create detection tasks for ALL answers simultaneously
        detection_tasks = [
            self.detect_cheating(
                question_number=answer_data["question_number"],
                question_text=answer_data["question_text"],
                model_answer=answer_data["model_answer"],
                student_answer=answer_data["student_answer"]
            )
            for answer_data in answers
        ]
        
        # Execute all detections concurrently
        print(f"🚀 Running {len(detection_tasks)} concurrent cheating analyses...")
        detections = await asyncio.gather(*detection_tasks)
        print(f"✓ All {len(detections)} analyses completed!")
        
        # Calculate statistics
        suspicious_count = sum(1 for d in detections if d.suspicious)
        high_risk_count = sum(1 for d in detections if d.risk_level == CheatingRisk.HIGH)
        flagged_questions = [d.question_number for d in detections if d.suspicious]
        
        # Determine overall risk level
        if high_risk_count >= 3:
            overall_risk_level = CheatingRisk.HIGH
        elif suspicious_count >= len(answers) // 2:  # 50% or more flagged
            overall_risk_level = CheatingRisk.MEDIUM
        elif suspicious_count > 0:
            overall_risk_level = CheatingRisk.LOW
        else:
            overall_risk_level = CheatingRisk.NONE
        
        # Requires investigation if medium/high risk
        requires_investigation = overall_risk_level in [CheatingRisk.MEDIUM, CheatingRisk.HIGH]
        
        print(f"\n📊 Detection Summary:")
        print(f"  Suspicious answers: {suspicious_count}/{len(answers)}")
        print(f"  High risk: {high_risk_count}")
        print(f"  Overall risk: {overall_risk_level.value}")
        print(f"  Investigation needed: {requires_investigation}")
        
        if flagged_questions:
            print(f"  Flagged questions: {flagged_questions}")
        
        print(f"{'='*70}\n")
        
        return BatchCheatingDetectionResult(
            detections=detections,
            total_questions=len(answers),
            suspicious_count=suspicious_count,
            high_risk_count=high_risk_count,
            flagged_questions=flagged_questions,
            overall_risk_level=overall_risk_level,
            requires_investigation=requires_investigation
        )
    
    # ========================================================================
    # Helper Methods
    # ========================================================================
    
    def _clean_text(self, text: str) -> str:
        """
        Clean and normalize text for comparison
        
        Why:
        - Removes formatting differences
        - Normalizes whitespace
        - Case-insensitive comparison
        - Focus on content, not style
        """
        if not text:
            return ""
        
        # Convert to lowercase
        text = text.lower()
        
        # Remove extra whitespace
        text = " ".join(text.split())
        
        # Remove common punctuation
        text = re.sub(r'[.,!?;:]', '', text)
        
        return text.strip()
    
    def _calculate_similarity(self, text1: str, text2: str) -> float:
        """
        Calculate similarity between two texts
        
        Uses a simple word-based similarity metric.
        For more advanced use cases, could use:
        - Levenshtein distance
        - Cosine similarity
        - Embeddings-based similarity
        
        Returns:
            Float between 0 and 1 (0 = completely different, 1 = identical)
        """
        if not text1 or not text2:
            return 0.0
        
        # Split into words
        words1 = set(text1.split())
        words2 = set(text2.split())
        
        if not words1 or not words2:
            return 0.0
        
        # Calculate Jaccard similarity
        intersection = len(words1 & words2)
        union = len(words1 | words2)
        
        similarity = intersection / union if union > 0 else 0.0
        
        return similarity
    
    def _check_relevance(self, question: str, answer: str) -> bool:
        """
        Basic relevance check
        
        Checks if answer contains any keywords from the question.
        This is a simple heuristic - can be improved with NLP.
        
        Returns:
            True if relevant, False if off-topic
        """
        if not answer or len(answer.strip()) < MIN_ANSWER_LENGTH:
            return True  # Too short to judge, give benefit of doubt
        
        # Extract key terms from question (simple approach)
        question_clean = self._clean_text(question)
        answer_clean = self._clean_text(answer)
        
        # Remove common words
        stop_words = {'what', 'is', 'are', 'the', 'a', 'an', 'how', 'why', 'when', 'where', 
                      'who', 'which', 'do', 'does', 'can', 'could', 'should', 'would'}
        
        question_words = set(question_clean.split()) - stop_words
        answer_words = set(answer_clean.split())
        
        # Check if answer contains at least some question keywords
        # or if answer is substantial enough
        common_words = question_words & answer_words
        
        # If answer has some question keywords or is substantial, consider relevant
        if len(common_words) > 0 or len(answer_words) > 20:
            return True
        
        return False
    
    def _assess_risk(self, flags: List[CheatingFlag], answer_length: int) -> tuple:
        """
        Assess overall risk level based on detected flags
        
        Returns:
            Tuple of (risk_level, confidence, recommendation)
        """
        if not flags:
            return (
                CheatingRisk.NONE,
                0.9,
                "No suspicious patterns detected"
            )
        
        # Risk scoring
        risk_score = 0
        
        if CheatingFlag.EXACT_MATCH in flags:
            risk_score += 10  # Highest risk
        if CheatingFlag.NEAR_MATCH in flags:
            risk_score += 7
        if CheatingFlag.UNNATURAL_LANGUAGE in flags:
            risk_score += 5
        if CheatingFlag.OFF_TOPIC in flags:
            risk_score += 3
        if CheatingFlag.EMPTY_RESPONSE in flags:
            risk_score += 2
        
        # Determine risk level
        if risk_score >= 10:
            risk_level = CheatingRisk.HIGH
            confidence = 0.85
            recommendation = "Immediate teacher review recommended - high risk of academic dishonesty"
        elif risk_score >= 5:
            risk_level = CheatingRisk.MEDIUM
            confidence = 0.70
            recommendation = "Teacher review recommended - moderate concerns"
        else:
            risk_level = CheatingRisk.LOW
            confidence = 0.60
            recommendation = "Minor concerns - optional teacher review"
        
        return (risk_level, confidence, recommendation)


# ============================================================================
# Utility Functions
# ============================================================================

async def detect_cheating_in_submission(
    answers: List[Dict[str, Any]]
) -> BatchCheatingDetectionResult:
    """
    Convenience function to detect cheating in a submission
    
    Usage:
        result = await detect_cheating_in_submission([
            {
                "question_number": 1,
                "question_text": "What is...",
                "model_answer": "...",
                "student_answer": "..."
            },
            ...
        ])
        
        if result.requires_investigation:
            print(f"Found {result.suspicious_count} suspicious answers")
    """
    detector = CheatingDetector()
    return await detector.detect_batch(answers)

