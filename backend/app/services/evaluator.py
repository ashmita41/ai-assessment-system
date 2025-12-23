"""
AI Answer Evaluation Service

This module provides the core evaluation logic that compares student answers
with model answers using GPT-4 and generates scores with detailed feedback.

Key Features:
- Semantic answer comparison using GPT-4
- Score generation with justification
- Key point identification (matched/missed)
- Confidence assessment for each evaluation
- Batch processing support

Author: AI Assessment System
Date: December 22, 2025
"""

import json
from typing import List, Dict, Any, Optional
from datetime import datetime
from pydantic import BaseModel, Field
from enum import Enum

from app.services.gpt_vision_service import GPTVisionService


# ============================================================================
# Enums and Constants
# ============================================================================

class EvaluationConfidence(str, Enum):
    """
    Confidence levels for AI evaluations
    
    Why we need this:
    - HIGH: AI is very confident, can auto-approve
    - MEDIUM: Moderate confidence, optional teacher review
    - LOW: Low confidence, mandatory teacher review
    """
    HIGH = "high"       # Confidence >= 0.85
    MEDIUM = "medium"   # Confidence 0.60-0.84
    LOW = "low"         # Confidence < 0.60


# Confidence thresholds
CONFIDENCE_HIGH_THRESHOLD = 0.85
CONFIDENCE_MEDIUM_THRESHOLD = 0.60


# ============================================================================
# Pydantic Models
# ============================================================================

class EvaluationResult(BaseModel):
    """
    Result of evaluating a single answer
    
    Contains all information about how the answer was graded,
    including the score, justification, and confidence level.
    """
    question_number: int
    question_text: str
    model_answer: str
    student_answer: str
    max_marks: float
    
    # AI Evaluation Results
    ai_score: float = Field(ge=0, description="Score given by AI")
    ai_justification: str = Field(description="Why this score was given")
    key_points_matched: List[str] = Field(default_factory=list)
    key_points_missed: List[str] = Field(default_factory=list)
    
    # Confidence Assessment
    ai_confidence: float = Field(ge=0, le=1, description="0-1 confidence score")
    confidence_level: EvaluationConfidence
    needs_review: bool = Field(description="Whether teacher review is needed")
    
    # Metadata
    evaluated_at: datetime = Field(default_factory=datetime.utcnow)
    evaluation_model: str = Field(default="gpt-4o")
    
    # Teacher Override (to be filled later in Phase 7)
    teacher_score: Optional[float] = None
    teacher_comment: Optional[str] = None
    teacher_reviewed_at: Optional[datetime] = None
    
    # Final Score (AI score unless overridden)
    @property
    def final_score(self) -> float:
        """
        Returns the final score: teacher score if available, else AI score
        """
        return self.teacher_score if self.teacher_score is not None else self.ai_score


class BatchEvaluationResult(BaseModel):
    """
    Result of evaluating multiple answers
    """
    evaluations: List[EvaluationResult]
    total_questions: int
    total_ai_score: float
    total_max_marks: float
    percentage: float
    needs_review_count: int
    average_confidence: float
    evaluated_at: datetime = Field(default_factory=datetime.utcnow)


# ============================================================================
# Core Evaluator Service
# ============================================================================

class AnswerEvaluator:
    """
    Core service for AI-based answer evaluation
    
    Uses GPT-4 to compare student answers with model answers and generate
    scores with detailed feedback and confidence assessment.
    
    Why GPT-4 for evaluation:
    - Semantic understanding (not just keyword matching)
    - Context-aware grading
    - Can credit alternative correct answers
    - Provides explainable decisions
    - Consistent scoring
    """
    
    def __init__(self):
        """
        Initialize the evaluator with GPT-4 service
        """
        from openai import AsyncOpenAI
        from app.config import get_settings
        
        settings = get_settings()
        self.client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
        self.model = settings.GPT_MODEL
        self.max_tokens = settings.GPT_MAX_TOKENS
        self.temperature = settings.GPT_TEMPERATURE
        
        print("✓ Answer Evaluator initialized")
        print(f"  Model: {self.model}")
    
    # ========================================================================
    # Single Answer Evaluation
    # ========================================================================
    
    async def evaluate_answer(
        self,
        question_number: int,
        question_text: str,
        model_answer: str,
        student_answer: str,
        max_marks: float
    ) -> EvaluationResult:
        """
        Evaluate a single student answer against the model answer
        
        Args:
            question_number: Question number (e.g., 1, 2, 3)
            question_text: The actual question being asked
            model_answer: Teacher's model/correct answer
            student_answer: Student's submitted answer
            max_marks: Maximum marks for this question
            
        Returns:
            EvaluationResult with score, feedback, and confidence
            
        How it works:
        1. Constructs a detailed prompt for GPT-4
        2. Asks AI to act as an expert teacher
        3. Requests structured evaluation with justification
        4. Parses response and calculates confidence
        5. Determines if teacher review is needed
        """
        print(f"\n📝 Evaluating Q{question_number}...")
        print(f"  Max Marks: {max_marks}")
        
        # Build the evaluation prompt
        prompt = self._build_evaluation_prompt(
            question_text,
            model_answer,
            student_answer,
            max_marks
        )
        
        # Get evaluation from GPT-4
        try:
            # Call OpenAI API for text-only completion
            completion = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are an expert teacher evaluating student answers."},
                    {"role": "user", "content": prompt}
                ],
                temperature=self.temperature,
                max_tokens=self.max_tokens
            )
            
            response = completion.choices[0].message.content
            
            # Parse the evaluation
            evaluation_data = self._parse_evaluation_response(
                response,
                question_number,
                question_text,
                model_answer,
                student_answer,
                max_marks
            )
            
            print(f"  ✓ Score: {evaluation_data.ai_score}/{max_marks}")
            print(f"  ✓ Confidence: {evaluation_data.confidence_level.value}")
            print(f"  ✓ Needs Review: {evaluation_data.needs_review}")
            
            return evaluation_data
            
        except Exception as e:
            print(f"  ⚠️ Evaluation failed: {str(e)}")
            # Return a default low-confidence evaluation
            return self._create_fallback_evaluation(
                question_number,
                question_text,
                model_answer,
                student_answer,
                max_marks,
                error=str(e)
            )
    
    # ========================================================================
    # Batch Evaluation
    # ========================================================================
    
    async def evaluate_batch(
        self,
        answers: List[Dict[str, Any]]
    ) -> BatchEvaluationResult:
        """
        Evaluate multiple answers in batch - CONCURRENT for speed!
        
        Args:
            answers: List of dicts containing question details and student answers
                     Each dict should have:
                     - question_number, question_text, model_answer,
                       student_answer, max_marks
        
        Returns:
            BatchEvaluationResult with all evaluations and summary statistics
            
        Why concurrent evaluation:
        - Evaluates ALL questions simultaneously
        - 5-10x faster than sequential
        - Uses asyncio.gather for parallelism
        - OpenAI API handles multiple concurrent requests
        """
        import asyncio
        
        print(f"\n{'='*70}")
        print(f"🎯 Batch Evaluation Started (CONCURRENT)")
        print(f"{'='*70}")
        print(f"Total questions to evaluate: {len(answers)}")
        print(f"⚡ Evaluating all {len(answers)} questions simultaneously...")
        
        # Create evaluation tasks for ALL questions at once
        evaluation_tasks = [
            self.evaluate_answer(
                question_number=answer_data["question_number"],
                question_text=answer_data["question_text"],
                model_answer=answer_data["model_answer"],
                student_answer=answer_data["student_answer"],
                max_marks=answer_data["max_marks"]
            )
            for answer_data in answers
        ]
        
        # Execute ALL evaluations concurrently
        print(f"🚀 Firing {len(evaluation_tasks)} concurrent API calls to GPT-4...")
        evaluations = await asyncio.gather(*evaluation_tasks)
        print(f"✓ All {len(evaluations)} evaluations completed!")
        
        # Calculate statistics
        total_ai_score = sum(e.ai_score for e in evaluations)
        total_max_marks = sum(e.max_marks for e in evaluations)
        total_confidence = sum(e.ai_confidence for e in evaluations)
        needs_review_count = sum(1 for e in evaluations if e.needs_review)
        
        percentage = (total_ai_score / total_max_marks * 100) if total_max_marks > 0 else 0
        average_confidence = total_confidence / len(answers) if answers else 0
        
        print(f"\n{'='*70}")
        print(f"✅ Batch Evaluation Complete (CONCURRENT)")
        print(f"{'='*70}")
        print(f"Total Score: {total_ai_score:.1f}/{total_max_marks}")
        print(f"Percentage: {percentage:.1f}%")
        print(f"Average Confidence: {average_confidence:.2f}")
        print(f"Needs Review: {needs_review_count} questions")
        print(f"{'='*70}\n")
        
        return BatchEvaluationResult(
            evaluations=evaluations,
            total_questions=len(answers),
            total_ai_score=total_ai_score,
            total_max_marks=total_max_marks,
            percentage=percentage,
            needs_review_count=needs_review_count,
            average_confidence=average_confidence
        )
    
    # ========================================================================
    # Prompt Construction
    # ========================================================================
    
    def _build_evaluation_prompt(
        self,
        question_text: str,
        model_answer: str,
        student_answer: str,
        max_marks: float
    ) -> str:
        """
        Build a structured prompt for GPT-4 evaluation
        
        Why this prompt structure:
        - Clearly defines the AI's role as a teacher
        - Provides all necessary context
        - Requests structured output
        - Asks for confidence assessment
        - Encourages fair, explainable grading
        """
        prompt = f"""You are an expert teacher evaluating a student's answer.

**Question**: {question_text}

**Maximum Marks**: {max_marks}

**Model Answer (Teacher's Reference)**:
{model_answer}

**Student's Answer**:
{student_answer}

**Your Task**:
Evaluate the student's answer fairly and provide a structured assessment.

**Grading Guidelines**:
1. Compare the student's answer with the model answer
2. Identify key concepts that match
3. Identify key concepts that are missing
4. Award partial credit for partially correct answers
5. Credit alternative valid explanations
6. Be fair and consistent

**Required Output (JSON format)**:
{{
  "score": <number between 0 and {max_marks}>,
  "justification": "<explain why you gave this score>",
  "key_points_matched": ["<concept 1>", "<concept 2>", ...],
  "key_points_missed": ["<missing concept 1>", ...],
  "confidence": <number between 0 and 1, how confident are you in this evaluation?>
}}

**Confidence Guidelines**:
- 0.9-1.0: Very confident, clear answer
- 0.7-0.89: Confident, minor ambiguity
- 0.5-0.69: Moderate confidence, some uncertainty
- Below 0.5: Low confidence, needs human review

Be objective, fair, and provide helpful feedback.
"""
        return prompt
    
    # ========================================================================
    # Response Parsing
    # ========================================================================
    
    def _parse_evaluation_response(
        self,
        response: str,
        question_number: int,
        question_text: str,
        model_answer: str,
        student_answer: str,
        max_marks: float
    ) -> EvaluationResult:
        """
        Parse GPT-4's evaluation response into structured format
        
        Handles:
        - JSON parsing
        - Validation
        - Confidence level determination
        - Review flag assignment
        """
        try:
            # Clean response - remove markdown code blocks if present
            response_clean = response.strip()
            if response_clean.startswith("```json"):
                response_clean = response_clean[7:]  # Remove ```json
            if response_clean.startswith("```"):
                response_clean = response_clean[3:]  # Remove ```
            if response_clean.endswith("```"):
                response_clean = response_clean[:-3]  # Remove trailing ```
            response_clean = response_clean.strip()
            
            # Parse JSON response
            data = json.loads(response_clean)
            
            # Extract fields with validation
            ai_score = float(data.get("score", 0))
            ai_justification = data.get("justification", "No justification provided")
            key_points_matched = data.get("key_points_matched", [])
            key_points_missed = data.get("key_points_missed", [])
            ai_confidence = float(data.get("confidence", 0.5))
            
            # Validate score is within bounds
            ai_score = max(0, min(ai_score, max_marks))
            
            # Validate confidence is between 0 and 1
            ai_confidence = max(0, min(ai_confidence, 1))
            
            # Determine confidence level
            if ai_confidence >= CONFIDENCE_HIGH_THRESHOLD:
                confidence_level = EvaluationConfidence.HIGH
                needs_review = False
            elif ai_confidence >= CONFIDENCE_MEDIUM_THRESHOLD:
                confidence_level = EvaluationConfidence.MEDIUM
                needs_review = False  # Optional review
            else:
                confidence_level = EvaluationConfidence.LOW
                needs_review = True  # Mandatory review
            
            return EvaluationResult(
                question_number=question_number,
                question_text=question_text,
                model_answer=model_answer,
                student_answer=student_answer,
                max_marks=max_marks,
                ai_score=ai_score,
                ai_justification=ai_justification,
                key_points_matched=key_points_matched,
                key_points_missed=key_points_missed,
                ai_confidence=ai_confidence,
                confidence_level=confidence_level,
                needs_review=needs_review
            )
            
        except (json.JSONDecodeError, KeyError, ValueError) as e:
            print(f"  ⚠️ Failed to parse evaluation response: {e}")
            return self._create_fallback_evaluation(
                question_number,
                question_text,
                model_answer,
                student_answer,
                max_marks,
                error=str(e)
            )
    
    # ========================================================================
    # Fallback Handling
    # ========================================================================
    
    def _create_fallback_evaluation(
        self,
        question_number: int,
        question_text: str,
        model_answer: str,
        student_answer: str,
        max_marks: float,
        error: str
    ) -> EvaluationResult:
        """
        Create a fallback evaluation when AI evaluation fails
        
        Why we need this:
        - Graceful degradation
        - System doesn't crash on errors
        - Teacher can manually review
        - Transparent about failure
        """
        return EvaluationResult(
            question_number=question_number,
            question_text=question_text,
            model_answer=model_answer,
            student_answer=student_answer,
            max_marks=max_marks,
            ai_score=0,  # Conservative: give 0 and require review
            ai_justification=f"Evaluation failed: {error}. Requires manual review.",
            key_points_matched=[],
            key_points_missed=[],
            ai_confidence=0,
            confidence_level=EvaluationConfidence.LOW,
            needs_review=True  # Always require review on failure
        )


# ============================================================================
# Utility Functions
# ============================================================================

async def evaluate_single_answer(
    question_number: int,
    question_text: str,
    model_answer: str,
    student_answer: str,
    max_marks: float
) -> EvaluationResult:
    """
    Convenience function to evaluate a single answer
    
    Usage:
        result = await evaluate_single_answer(
            question_number=1,
            question_text="What is photosynthesis?",
            model_answer="Process by which plants make food...",
            student_answer="Photosynthesis is...",
            max_marks=5
        )
    """
    evaluator = AnswerEvaluator()
    return await evaluator.evaluate_answer(
        question_number,
        question_text,
        model_answer,
        student_answer,
        max_marks
    )


async def evaluate_answer_batch(
    answers: List[Dict[str, Any]]
) -> BatchEvaluationResult:
    """
    Convenience function to evaluate multiple answers
    
    Usage:
        results = await evaluate_answer_batch([
            {
                "question_number": 1,
                "question_text": "What is...",
                "model_answer": "...",
                "student_answer": "...",
                "max_marks": 5
            },
            ...
        ])
    """
    evaluator = AnswerEvaluator()
    return await evaluator.evaluate_batch(answers)

