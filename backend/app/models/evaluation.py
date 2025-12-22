"""
Evaluation Models - Pydantic Models for Answer Evaluation and Scoring

This module defines data models for AI-powered answer evaluation including:
- Individual answer evaluations
- Overall test evaluations
- Teacher review and overrides
- Confidence scoring
- Performance analytics

These models are the core of the AI assessment system:
1. Store AI-generated scores and feedback
2. Track confidence levels for teacher review
3. Log teacher modifications
4. Generate student performance insights

Why separate Evaluation model?
- Evaluation is distinct from submission (one submission → one evaluation)
- Complex nested structure (evaluation per question)
- Tracks AI confidence and teacher overrides
- Historical record of scoring decisions

Collection in MongoDB: 'evaluations'
"""

from pydantic import BaseModel, Field, validator
from typing import Optional, List
from datetime import datetime
from enum import Enum


# ============================================================================
# Enums for Evaluation
# ============================================================================

class ConfidenceLevel(str, Enum):
    """
    AI confidence level in its evaluation
    
    Determines whether teacher review is needed.
    
    Levels:
        HIGH: AI is confident, auto-assign score
        MEDIUM: AI moderately confident, flag for optional review
        LOW: AI uncertain, requires teacher review
    """
    HIGH = "high"       # Auto-assign score
    MEDIUM = "medium"   # Optional review
    LOW = "low"        # Requires review


class AlignmentFlag(str, Enum):
    """
    Answer alignment status
    
    Indicates how well extracted answer mapped to questions.
    
    Flags:
        MATCHED: Answer number matches question number perfectly
        MISMATCH: Answer number doesn't match expected question
        MISSING: Expected answer not found
        EXTRA: Unexpected answer found (not in question paper)
    """
    MATCHED = "matched"       # Perfect match
    MISMATCH = "mismatch"     # Number mismatch
    MISSING = "missing"       # Answer not found
    EXTRA = "extra"          # Unexpected answer


# ============================================================================
# Individual Answer Evaluation
# ============================================================================

class AnswerEvaluation(BaseModel):
    """
    Evaluation of a single answer
    
    This is the core evaluation unit - one instance per question answered.
    
    Attributes:
        question_number: Question number (matches question paper)
        extracted_text: Student's handwritten answer (extracted by GPT-4 Vision)
        ai_score: Score assigned by AI (0 to max_marks)
        max_marks: Maximum possible marks for this question
        confidence_level: AI's confidence in its evaluation
        needs_review: Flag indicating manual review required
        teacher_override: Teacher's score if overridden (null if not)
        feedback: Feedback message for student
        reasoning: AI's reasoning for the score (internal, not shown to student)
        is_suspicious: Flag for potential cheating/empty answer
        alignment_flag: How well answer mapped to question
        keywords_found: Important keywords found in answer
        keywords_missing: Important keywords missing from answer
    """
    question_number: int = Field(
        ...,
        description="Question number from question paper",
        ge=1
    )
    extracted_text: str = Field(
        ...,
        description="Student's extracted answer text"
    )
    ai_score: Optional[float] = Field(
        None,
        description="AI-assigned score (null if needs review)",
        ge=0
    )
    max_marks: float = Field(
        ...,
        description="Maximum marks for this question",
        ge=0
    )
    confidence_level: ConfidenceLevel = Field(
        ...,
        description="AI confidence in evaluation"
    )
    needs_review: bool = Field(
        False,
        description="Whether teacher review is required"
    )
    teacher_override: Optional[float] = Field(
        None,
        description="Teacher's score if overridden",
        ge=0
    )
    feedback: str = Field(
        ...,
        description="Feedback for student"
    )
    reasoning: str = Field(
        "",
        description="AI's reasoning (internal)"
    )
    is_suspicious: bool = Field(
        False,
        description="Flagged as suspicious/empty"
    )
    alignment_flag: AlignmentFlag = Field(
        AlignmentFlag.MATCHED,
        description="Answer alignment status"
    )
    keywords_found: List[str] = Field(
        default_factory=list,
        description="Important keywords found in answer"
    )
    keywords_missing: List[str] = Field(
        default_factory=list,
        description="Important keywords missing from answer"
    )
    
    @validator('ai_score', 'teacher_override')
    def score_not_exceed_max(cls, v, values):
        """Ensure score doesn't exceed max_marks"""
        if v is not None and 'max_marks' in values:
            if v > values['max_marks']:
                raise ValueError(
                    f"Score ({v}) cannot exceed maximum marks ({values['max_marks']})"
                )
        return v
    
    def get_final_score(self) -> Optional[float]:
        """
        Get the final score (teacher override if exists, else AI score)
        
        Returns:
            float: Final score, or None if not scored
        """
        return self.teacher_override if self.teacher_override is not None else self.ai_score
    
    def is_scored(self) -> bool:
        """Check if answer has been scored"""
        return self.ai_score is not None or self.teacher_override is not None
    
    class Config:
        """Pydantic configuration"""
        json_schema_extra = {
            "example": {
                "question_number": 1,
                "extracted_text": "The water cycle consists of evaporation, condensation, precipitation...",
                "ai_score": 4.5,
                "max_marks": 5.0,
                "confidence_level": "high",
                "needs_review": False,
                "teacher_override": None,
                "feedback": "Good explanation. Include diagram for full marks.",
                "reasoning": "Answer covers all main points but lacks visual representation.",
                "is_suspicious": False,
                "alignment_flag": "matched",
                "keywords_found": ["evaporation", "condensation", "precipitation"],
                "keywords_missing": ["collection"]
            }
        }


# ============================================================================
# Teacher Modification Log
# ============================================================================

class TeacherModification(BaseModel):
    """
    Log entry for teacher score modifications
    
    Tracks every change teacher makes to AI scores.
    Important for audit trail and analytics.
    
    Attributes:
        question_number: Which question was modified
        old_score: Original AI score
        new_score: Teacher's modified score
        reason: Teacher's reason for change
        timestamp: When modification was made
        teacher_id: Who made the modification
    """
    question_number: int = Field(
        ...,
        description="Question number",
        ge=1
    )
    old_score: Optional[float] = Field(
        None,
        description="Original AI score",
        ge=0
    )
    new_score: float = Field(
        ...,
        description="New score after modification",
        ge=0
    )
    reason: str = Field(
        ...,
        description="Reason for modification",
        min_length=1,
        max_length=500
    )
    timestamp: datetime = Field(
        default_factory=datetime.utcnow,
        description="When modification was made"
    )
    teacher_id: str = Field(
        ...,
        description="Teacher who made the modification"
    )
    
    class Config:
        """Pydantic configuration"""
        json_schema_extra = {
            "example": {
                "question_number": 1,
                "old_score": 3.0,
                "new_score": 4.0,
                "reason": "Student's diagram was partially correct, deserves partial credit",
                "timestamp": "2025-12-21T15:30:00",
                "teacher_id": "teacher_123"
            }
        }


# ============================================================================
# Evaluation Creation/Update Models (API Request)
# ============================================================================

class ScoreOverride(BaseModel):
    """
    Model for teacher score override (API request)
    
    Used when teacher wants to change a score.
    """
    evaluation_id: str = Field(
        ...,
        description="Evaluation ID to update",
        min_length=1
    )
    question_number: int = Field(
        ...,
        description="Question number to override",
        ge=1
    )
    new_score: float = Field(
        ...,
        description="New score",
        ge=0
    )
    reason: str = Field(
        ...,
        description="Reason for override",
        min_length=1,
        max_length=500
    )
    teacher_id: str = Field(
        ...,
        description="Teacher making the override",
        min_length=1
    )


class BulkScoreOverride(BaseModel):
    """
    Model for overriding multiple scores at once
    
    Used when teacher reviews and modifies multiple answers.
    """
    evaluation_id: str = Field(
        ...,
        description="Evaluation ID",
        min_length=1
    )
    overrides: List[ScoreOverride] = Field(
        ...,
        description="List of score overrides",
        min_items=1
    )


# ============================================================================
# Evaluation Response Models (API Response)
# ============================================================================

class EvaluationResponse(BaseModel):
    """
    Complete evaluation information (API response)
    
    Returned when fetching evaluation details.
    Contains all question evaluations and metadata.
    
    Attributes:
        evaluation_id: Unique evaluation identifier
        submission_id: Related submission
        student_id: Student who was evaluated
        test_id: Test that was evaluated
        answers: List of answer evaluations (one per question)
        total_score: Total score obtained
        max_total_score: Maximum possible score
        score_percentage: Percentage score
        teacher_reviewed: Whether teacher has reviewed
        teacher_modifications: Log of teacher changes
        created_at: When evaluation was created
        updated_at: When last updated
    """
    evaluation_id: str = Field(
        ...,
        description="Unique evaluation identifier"
    )
    submission_id: str = Field(
        ...,
        description="Related submission ID"
    )
    student_id: str = Field(
        ...,
        description="Student ID"
    )
    test_id: str = Field(
        ...,
        description="Test ID"
    )
    answers: List[AnswerEvaluation] = Field(
        default_factory=list,
        description="Evaluation for each answer"
    )
    total_score: float = Field(
        0.0,
        description="Total score obtained",
        ge=0
    )
    max_total_score: float = Field(
        ...,
        description="Maximum possible score",
        ge=0
    )
    score_percentage: float = Field(
        0.0,
        description="Percentage score (0-100)",
        ge=0,
        le=100
    )
    teacher_reviewed: bool = Field(
        False,
        description="Whether teacher has reviewed"
    )
    teacher_modifications: List[TeacherModification] = Field(
        default_factory=list,
        description="Log of teacher modifications"
    )
    created_at: datetime = Field(
        ...,
        description="When evaluation was created"
    )
    updated_at: datetime = Field(
        ...,
        description="When last updated"
    )
    
    def count_needs_review(self) -> int:
        """Count how many answers need teacher review"""
        return sum(1 for answer in self.answers if answer.needs_review)
    
    def count_overridden(self) -> int:
        """Count how many scores were overridden by teacher"""
        return sum(1 for answer in self.answers if answer.teacher_override is not None)
    
    def is_fully_reviewed(self) -> bool:
        """Check if all flagged answers have been reviewed"""
        return all(
            not answer.needs_review or answer.teacher_override is not None
            for answer in self.answers
        )
    
    class Config:
        """Pydantic configuration"""
        json_schema_extra = {
            "example": {
                "evaluation_id": "eval_64a1b2c3d4e5f6",
                "submission_id": "sub_64a1b2c3d4e5f6",
                "student_id": "student_64a1b2c3d4e5f6",
                "test_id": "test_64a1b2c3d4e5f6",
                "answers": [],
                "total_score": 42.5,
                "max_total_score": 50.0,
                "score_percentage": 85.0,
                "teacher_reviewed": True,
                "teacher_modifications": [],
                "created_at": "2025-12-21T10:35:00",
                "updated_at": "2025-12-21T15:30:00"
            }
        }


class EvaluationSummary(BaseModel):
    """
    Brief evaluation information (for lists)
    
    Used when returning multiple evaluations.
    Contains only essential info for quick overview.
    """
    evaluation_id: str = Field(..., description="Evaluation identifier")
    student_id: str = Field(..., description="Student ID")
    student_name: Optional[str] = Field(None, description="Student name")
    test_id: str = Field(..., description="Test ID")
    total_score: float = Field(..., description="Total score", ge=0)
    max_total_score: float = Field(..., description="Maximum score", ge=0)
    score_percentage: float = Field(..., description="Percentage score", ge=0, le=100)
    needs_review_count: int = Field(0, description="Answers needing review", ge=0)
    teacher_reviewed: bool = Field(False, description="Reviewed by teacher")
    created_at: datetime = Field(..., description="Evaluation timestamp")
    
    class Config:
        """Pydantic configuration"""
        json_schema_extra = {
            "example": {
                "evaluation_id": "eval_64a1b2c3d4e5f6",
                "student_id": "student_64a1b2c3d4e5f6",
                "student_name": "Rahul Sharma",
                "test_id": "test_64a1b2c3d4e5f6",
                "total_score": 42.5,
                "max_total_score": 50.0,
                "score_percentage": 85.0,
                "needs_review_count": 0,
                "teacher_reviewed": True,
                "created_at": "2025-12-21T10:35:00"
            }
        }


# ============================================================================
# Student Performance Analytics
# ============================================================================

class WeakConceptAnalysis(BaseModel):
    """
    Analysis of student's weak concepts
    
    Generated by GPT-4 analyzing all answers.
    """
    concept: str = Field(..., description="Concept/topic name")
    questions_affected: List[int] = Field(
        default_factory=list,
        description="Question numbers where concept was weak"
    )
    severity: str = Field(
        ...,
        description="How critical this weakness is (high/medium/low)"
    )
    recommendation: str = Field(
        ...,
        description="Specific recommendation for improvement"
    )


class StudentPerformanceReport(BaseModel):
    """
    Comprehensive performance report for student
    
    Includes scores, analytics, and recommendations.
    This is what student sees in their results.
    """
    evaluation_id: str = Field(..., description="Evaluation identifier")
    student_id: str = Field(..., description="Student ID")
    test_id: str = Field(..., description="Test ID")
    
    # Score Information
    total_score: float = Field(..., description="Total score", ge=0)
    max_total_score: float = Field(..., description="Maximum score", ge=0)
    score_percentage: float = Field(..., description="Percentage", ge=0, le=100)
    
    # Question-wise Breakdown
    question_wise_scores: List[dict] = Field(
        default_factory=list,
        description="Score for each question"
    )
    
    # Class Comparison
    class_average: Optional[float] = Field(
        None,
        description="Class average percentage"
    )
    percentile_rank: Optional[int] = Field(
        None,
        description="Student's percentile in class (0-100)",
        ge=0,
        le=100
    )
    
    # Performance Analysis
    strong_areas: List[str] = Field(
        default_factory=list,
        description="Topics where student performed well"
    )
    weak_concepts: List[WeakConceptAnalysis] = Field(
        default_factory=list,
        description="Concepts needing improvement"
    )
    common_mistakes: List[str] = Field(
        default_factory=list,
        description="Common mistake patterns"
    )
    recommendations: List[str] = Field(
        default_factory=list,
        description="Personalized recommendations"
    )
    
    class Config:
        """Pydantic configuration"""
        json_schema_extra = {
            "example": {
                "evaluation_id": "eval_64a1b2c3d4e5f6",
                "student_id": "student_64a1b2c3d4e5f6",
                "test_id": "test_64a1b2c3d4e5f6",
                "total_score": 42.5,
                "max_total_score": 50.0,
                "score_percentage": 85.0,
                "question_wise_scores": [],
                "class_average": 72.3,
                "percentile_rank": 78,
                "strong_areas": ["Water cycle processes", "Evaporation concepts"],
                "weak_concepts": [],
                "common_mistakes": ["Missing diagrams in explanations"],
                "recommendations": ["Practice drawing labeled diagrams"]
            }
        }


# ============================================================================
# Class Analytics
# ============================================================================

class QuestionAnalytics(BaseModel):
    """
    Analytics for a specific question across all students
    
    Helps teacher identify difficult questions.
    """
    question_number: int = Field(..., description="Question number", ge=1)
    max_marks: float = Field(..., description="Maximum marks", ge=0)
    average_score: float = Field(..., description="Average score", ge=0)
    highest_score: float = Field(..., description="Highest score", ge=0)
    lowest_score: float = Field(..., description="Lowest score", ge=0)
    students_failed: int = Field(0, description="Students who scored <40%", ge=0)
    common_mistakes: List[str] = Field(
        default_factory=list,
        description="Common mistakes across students"
    )


class ClassPerformanceAnalytics(BaseModel):
    """
    Overall class performance analytics
    
    Gives teacher bird's eye view of class performance.
    """
    test_id: str = Field(..., description="Test ID")
    total_students: int = Field(..., description="Total students", ge=0)
    submissions_received: int = Field(..., description="Submissions received", ge=0)
    evaluations_completed: int = Field(..., description="Evaluations completed", ge=0)
    
    # Score Statistics
    average_score: float = Field(..., description="Class average score", ge=0)
    median_score: float = Field(..., description="Median score", ge=0)
    highest_score: float = Field(..., description="Highest score", ge=0)
    lowest_score: float = Field(..., description="Lowest score", ge=0)
    
    # Distribution
    score_distribution: dict = Field(
        default_factory=dict,
        description="Score ranges and student counts"
    )
    
    # Question-wise Analysis
    question_analytics: List[QuestionAnalytics] = Field(
        default_factory=list,
        description="Analytics per question"
    )
    
    # Problem Areas
    difficult_questions: List[int] = Field(
        default_factory=list,
        description="Questions with lowest average scores"
    )
    students_needing_help: List[str] = Field(
        default_factory=list,
        description="Student IDs who need additional support"
    )
    
    class Config:
        """Pydantic configuration"""
        json_schema_extra = {
            "example": {
                "test_id": "test_64a1b2c3d4e5f6",
                "total_students": 30,
                "submissions_received": 28,
                "evaluations_completed": 28,
                "average_score": 72.3,
                "median_score": 75.0,
                "highest_score": 95.0,
                "lowest_score": 45.0,
                "score_distribution": {
                    "90-100": 5,
                    "80-89": 8,
                    "70-79": 10,
                    "60-69": 3,
                    "50-59": 2,
                    "0-49": 0
                },
                "question_analytics": [],
                "difficult_questions": [3, 7],
                "students_needing_help": ["student_123", "student_456"]
            }
        }


# ============================================================================
# Notes on Evaluation Model Design
# ============================================================================

"""
Why such complex evaluation structure?

1. AnswerEvaluation (per question):
   - Granular tracking of each answer
   - Individual confidence levels
   - Separate teacher override tracking
   - Keywords for explainability

2. Teacher Modifications Log:
   - Audit trail of all changes
   - Learn from teacher corrections (future ML improvement)
   - Accountability and transparency
   - Historical record

3. Confidence-based Review:
   - HIGH: Auto-score, saves teacher time
   - MEDIUM: Optional review, highlighted for spot-checking
   - LOW: Requires review, prevents incorrect auto-scoring

4. Multiple Score Views:
   - get_final_score(): What actually counts (override > AI)
   - ai_score: Original AI evaluation
   - teacher_override: Teacher's correction
   - This separation enables analytics on AI accuracy

5. Analytics Models:
   - StudentPerformanceReport: Personalized for each student
   - ClassPerformanceAnalytics: Overview for teacher
   - Both generated from same evaluation data
   - Different views serve different audiences

Design Principles:
- Transparency: Student knows why they got each score
- Accountability: Every change is logged
- Flexibility: Teacher can override any score
- Analytics: Rich data for insights
- Explainability: Keywords and reasoning provided
"""

