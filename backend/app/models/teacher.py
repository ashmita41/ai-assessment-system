"""
Teacher API Models

This module defines all Pydantic models for teacher-facing APIs including:
- Review queue items
- Score override requests
- Class analytics responses
- Student performance reports

These models ensure type-safe data exchange between the teacher dashboard
and the backend API.

Author: AI Assessment System
Date: December 22, 2025
"""

from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field, ConfigDict
from datetime import datetime
from enum import Enum


# ============================================================================
# Enums
# ============================================================================

class ReviewPriority(str, Enum):
    """
    Priority levels for review queue items
    """
    HIGH = "high"      # Low confidence or cheating flags
    MEDIUM = "medium"  # Empty answers or moderate concerns
    LOW = "low"        # Optional reviews


class ReviewStatus(str, Enum):
    """
    Review status for evaluations
    """
    PENDING = "pending"          # Awaiting teacher review
    IN_PROGRESS = "in_progress"  # Teacher is reviewing
    COMPLETED = "completed"      # All reviews done


class DifficultyLevel(str, Enum):
    """
    Question difficulty based on class performance
    """
    VERY_EASY = "very_easy"  # >90% average
    EASY = "easy"            # 75-90% average
    MEDIUM = "medium"        # 50-75% average
    HARD = "hard"            # 25-50% average
    VERY_HARD = "very_hard"  # <25% average


# ============================================================================
# Review Queue Models
# ============================================================================

class ReviewQueueItem(BaseModel):
    """
    Single item in the teacher's review queue
    
    Represents one answer that needs teacher review with all context
    needed for the teacher to make an informed decision.
    """
    model_config = ConfigDict(protected_namespaces=())
    
    # Identifiers
    submission_id: str
    evaluation_id: str
    question_number: int
    
    # Student info
    student_id: str
    student_name: str
    roll_number: str
    class_section: str
    
    # Question details
    question_text: str
    model_answer: str
    max_marks: float
    
    # Student response
    student_answer: str
    
    # AI evaluation
    ai_score: float
    ai_justification: str
    key_points_matched: List[str]
    key_points_missed: List[str]
    ai_confidence: float
    confidence_level: str  # high, medium, low
    
    # Review metadata
    priority: ReviewPriority
    review_reason: str  # Why this needs review
    cheating_flags: List[str] = Field(default_factory=list)
    
    # Timestamps
    evaluated_at: datetime
    flagged_at: datetime = Field(default_factory=datetime.utcnow)


class ReviewQueueResponse(BaseModel):
    """
    Response for evaluations endpoint (formerly review queue)
    
    Note: Keeping internal name as ReviewQueueResponse for backward compatibility,
    but API endpoint is now /evaluations
    """
    total_items: int
    high_priority: int
    medium_priority: int
    low_priority: int
    items: List[ReviewQueueItem]
    pagination: Dict[str, Any] = Field(default_factory=dict)


# ============================================================================
# Score Override Models
# ============================================================================

class ScoreOverride(BaseModel):
    """
    Request to override a single answer score
    
    Used when teacher wants to change AI-generated score based on
    their expert judgment.
    """
    evaluation_id: str = Field(description="Evaluation to modify")
    question_number: int = Field(ge=1, description="Question to override")
    new_score: float = Field(ge=0, description="Teacher's score")
    teacher_comment: str = Field(min_length=1, max_length=500, description="Justification")
    teacher_id: str = Field(description="Teacher making the change")
    override_reason: Optional[str] = Field(default=None, description="Category of override")


class ScoreOverrideResponse(BaseModel):
    """
    Response after score override
    """
    evaluation_id: str
    question_number: int
    old_score: float
    new_score: float
    score_change: float
    
    # Impact on total
    total_score_before: float
    total_score_after: float
    percentage_before: float
    percentage_after: float
    
    # Audit
    updated_by: str
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class BulkScoreOverride(BaseModel):
    """
    Request to override multiple scores at once
    
    Efficient for reviewing entire submissions.
    """
    evaluation_id: str
    teacher_id: str
    overrides: List[Dict[str, Any]] = Field(
        description="List of {question_number, new_score, comment}"
    )
    
    class Config:
        schema_extra = {
            "example": {
                "evaluation_id": "eval_123",
                "teacher_id": "teacher_abc",
                "overrides": [
                    {
                        "question_number": 2,
                        "new_score": 3.0,
                        "comment": "Partial credit given"
                    },
                    {
                        "question_number": 5,
                        "new_score": 4.5,
                        "comment": "Good explanation"
                    }
                ]
            }
        }


class BulkOverrideResponse(BaseModel):
    """
    Response for bulk override operation
    """
    evaluation_id: str
    successful: int
    failed: int
    total_score_before: float
    total_score_after: float
    percentage_before: float
    percentage_after: float
    details: List[Dict[str, Any]] = Field(default_factory=list)


# ============================================================================
# Evaluation Details Models
# ============================================================================

class EvaluationDetailsResponse(BaseModel):
    """
    Complete evaluation details for teacher review
    
    Includes all information about a student's submission evaluation.
    """
    # Identifiers
    evaluation_id: str
    submission_id: str
    test_id: str
    
    # Student
    student_id: str
    student_name: str
    roll_number: str
    class_section: str
    
    # Scores
    total_ai_score: float
    total_final_score: float
    total_max_marks: float
    percentage: float
    
    # Answer evaluations
    answer_evaluations: List[Dict[str, Any]]
    
    # Review status
    needs_teacher_review: bool
    low_confidence_count: int
    flagged_answers: List[int]
    cheating_risk: str
    
    # Review info
    review_status: str
    reviewed_by: Optional[str] = None
    reviewed_at: Optional[datetime] = None
    
    # Timestamps
    evaluated_at: datetime


# ============================================================================
# Class Analytics Models
# ============================================================================

class QuestionStatistics(BaseModel):
    """
    Statistics for a single question across all students
    """
    question_number: int
    question_text: str
    max_marks: float
    
    # Performance
    average_score: float
    median_score: float
    highest_score: float
    lowest_score: float
    
    # Distribution
    fully_correct: int  # 100% score
    partially_correct: int  # >0% but <100%
    incorrect: int  # 0% score
    
    # Difficulty
    difficulty: DifficultyLevel
    average_percentage: float


class ScoreDistribution(BaseModel):
    """
    Distribution of scores across ranges
    """
    range_90_100: int = Field(0, alias="90-100")
    range_80_89: int = Field(0, alias="80-89")
    range_70_79: int = Field(0, alias="70-79")
    range_60_69: int = Field(0, alias="60-69")
    range_50_59: int = Field(0, alias="50-59")
    range_below_50: int = Field(0, alias="below_50")
    
    class Config:
        populate_by_name = True


class ClassPerformanceResponse(BaseModel):
    """
    Overall class performance statistics for a test
    """
    # Test info
    test_id: str
    test_name: Optional[str] = None
    total_max_marks: float
    
    # Participation
    total_students: int
    submitted: int
    pending: int
    
    # Overall scores
    average_score: float
    average_percentage: float
    median_score: float
    highest_score: float
    lowest_score: float
    
    # Pass/fail
    pass_rate: float  # Percentage of students who passed
    pass_threshold: float = Field(default=50.0, description="Minimum % to pass")
    
    # Distribution
    score_distribution: Dict[str, int]
    
    # Per-question stats
    question_statistics: List[QuestionStatistics]
    
    # Flags
    needs_review_count: int
    cheating_flags_count: int


# ============================================================================
# Student Performance Models
# ============================================================================

class TestResult(BaseModel):
    """
    Single test result for student history
    """
    test_id: str
    test_name: Optional[str] = None
    score: float
    max_marks: float
    percentage: float
    date: datetime
    needs_review: bool
    reviewed: bool


class StudentPerformanceResponse(BaseModel):
    """
    Individual student's performance history
    """
    # Student info
    student_id: str
    student_name: str
    roll_number: str
    class_section: str
    
    # Overall stats
    tests_taken: int
    average_percentage: float
    highest_percentage: float
    lowest_percentage: float
    
    # Trend
    trend: str  # "improving", "declining", "stable"
    
    # Recent tests
    recent_tests: List[TestResult]
    
    # Strengths/weaknesses (if analyzed)
    strong_topics: List[str] = Field(default_factory=list)
    weak_topics: List[str] = Field(default_factory=list)


# ============================================================================
# Approval Models
# ============================================================================

class ApproveEvaluationRequest(BaseModel):
    """
    Request to approve all AI scores without changes
    """
    evaluation_id: str
    teacher_id: str
    approval_comment: Optional[str] = None


class RejectEvaluationRequest(BaseModel):
    """
    Request to reject AI evaluation and require manual review
    """
    evaluation_id: str
    teacher_id: str
    rejection_reason: str

