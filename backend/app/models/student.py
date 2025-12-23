"""
Student Models - Pydantic models for student-facing operations

This module defines all data models for student API endpoints:
- Result viewing with scores and feedback
- Answer detail responses
- Performance history tracking
- Peer comparison data
- Improvement suggestions

Why separate student models?
- Students see different data than teachers
- Need to hide teacher-review-in-progress data
- Focus on feedback and learning, not evaluation process
- Simpler, student-friendly structure

Author: AI Assessment System
Date: December 22, 2025
"""

from typing import List, Dict, Any, Optional
from datetime import datetime
from enum import Enum
from pydantic import BaseModel, Field, ConfigDict


# ============================================================================
# Metadata Extraction Models (used by services)
# ============================================================================

class ExtractedStudentMetadata(BaseModel):
    """
    Metadata extracted from student answer sheet using GPT-4 Vision
    
    Used during submission processing to identify student
    """
    name: Optional[str] = None
    roll_number: Optional[str] = None
    class_section: Optional[str] = None
    date: Optional[str] = None
    confidence: str = "unknown"  # high, medium, low, unknown
    
    model_config = ConfigDict(json_schema_extra={
            "example": {
                "name": "Rahul Sharma",
                "roll_number": "001",
                "class_section": "5A",
                "date": "2025-12-22",
                "confidence": "high"
            }
        })
    
    def is_complete(self) -> bool:
        """
        Check if metadata has all required fields for student identification
        
        Returns:
            bool: True if name, roll_number, and class_section are present
        """
        return bool(self.name and self.roll_number and self.class_section)


# ============================================================================
# Enums
# ============================================================================

class TestStatus(str, Enum):
    """Status of test for student"""
    PASS = "pass"
    FAIL = "fail"
    PENDING = "pending"


class PerformanceLevel(str, Enum):
    """Student performance level"""
    EXCELLENT = "excellent"          # >90%
    ABOVE_AVERAGE = "above_average"  # 75-90%
    AVERAGE = "average"              # 50-75%
    BELOW_AVERAGE = "below_average"  # 35-50%
    NEEDS_IMPROVEMENT = "needs_improvement"  # <35%


class TrendDirection(str, Enum):
    """Performance trend"""
    IMPROVING = "improving"
    STABLE = "stable"
    DECLINING = "declining"
    INSUFFICIENT_DATA = "insufficient_data"


# ============================================================================
# Answer Detail Models
# ============================================================================

class AnswerFeedback(BaseModel):
    """
    Feedback for a single answer
    
    Student-friendly view of their answer with constructive feedback
    """
    model_config = ConfigDict(
        protected_namespaces=(),
        json_schema_extra={
            "example": {
                "question_number": 1,
                "question_text": "What is photosynthesis?",
                "max_marks": 10.0,
                "student_answer": "Process by which plants make food from sunlight",
                "score": 8.5,
                "feedback": "Good explanation! You covered the main concept.",
                "key_points_matched": ["sunlight", "food production"],
                "key_points_missed": ["chlorophyll", "carbon dioxide"],
                "model_answer": "Photosynthesis is the process...",
                "confidence": "high"
            }
        }
    )
    
    question_number: int
    question_text: str
    max_marks: float
    
    # Student's response
    student_answer: str
    
    # Evaluation
    score: float  # Final score (teacher override if exists, else AI)
    feedback: str  # Justification/comment
    
    # Learning aids
    key_points_matched: List[str] = Field(default_factory=list)
    key_points_missed: List[str] = Field(default_factory=list)
    model_answer: Optional[str] = None  # Show model answer for learning
    
    # Quality indicators
    confidence: str = "medium"  # high, medium, low


# ============================================================================
# Test Result Models
# ============================================================================

class StudentTestResult(BaseModel):
    """
    Complete test result for a student
    
    Shows all answers with feedback, total score, and status
    """
    # Test identification
    test_id: str
    test_name: str
    subject: Optional[str] = None
    class_section: Optional[str] = None
    
    # Student identification
    student_id: str
    student_name: str
    roll_number: str
    
    # Submission metadata
    submission_id: str
    submission_date: Optional[str] = None
    evaluation_date: Optional[str] = None
    
    # Scores
    total_score: float
    max_marks: float
    percentage: float
    status: TestStatus
    
    # Detailed feedback
    answers: List[AnswerFeedback]
    
    # Overall feedback (if teacher provided)
    teacher_comment: Optional[str] = None
    
    model_config = ConfigDict(json_schema_extra={
            "example": {
                "test_id": "test_class5_science_2024",
                "test_name": "Science Mid-Term",
                "subject": "Science",
                "class_section": "5A",
                "student_id": "student_001",
                "student_name": "Rahul Sharma",
                "roll_number": "001",
                "submission_id": "sub_12345",
                "submission_date": "2025-12-22T10:30:00Z",
                "evaluation_date": "2025-12-22T11:00:00Z",
                "total_score": 85.0,
                "max_marks": 100.0,
                "percentage": 85.0,
                "status": "pass",
                "answers": [],
                "teacher_comment": "Excellent work overall!"
            }
        })


# ============================================================================
# Performance History Models
# ============================================================================

class TestSummary(BaseModel):
    """
    Summary of a single test in history
    """
    test_id: str
    test_name: str
    subject: Optional[str] = None
    date: str
    score: float
    max_marks: float
    percentage: float
    status: TestStatus
    rank: Optional[int] = None  # Class rank if available


class PerformanceHistory(BaseModel):
    """
    Student's performance history across multiple tests
    """
    student_id: str
    student_name: str
    roll_number: str
    class_section: str
    
    # Overall statistics
    tests_taken: int
    average_percentage: float
    highest_percentage: float
    lowest_percentage: float
    trend: TrendDirection
    
    # Recent tests
    recent_tests: List[TestSummary]
    
    # Performance breakdown
    performance_level: PerformanceLevel
    
    model_config = ConfigDict(json_schema_extra={
            "example": {
                "student_id": "student_001",
                "student_name": "Rahul Sharma",
                "roll_number": "001",
                "class_section": "5A",
                "tests_taken": 5,
                "average_percentage": 78.5,
                "highest_percentage": 92.0,
                "lowest_percentage": 65.0,
                "trend": "improving",
                "recent_tests": [],
                "performance_level": "above_average"
            }
        })


# ============================================================================
# Peer Comparison Models
# ============================================================================

class PeerComparison(BaseModel):
    """
    Anonymous comparison with class performance
    
    Shows how student performed relative to peers without revealing names
    """
    # Student's performance
    student_score: float
    student_percentage: float
    
    # Class statistics (anonymous)
    class_average: float
    class_median: float
    class_highest: float  # No name, just score
    class_lowest: float
    
    # Relative performance
    percentile: int  # Student's percentile rank (0-100)
    performance_vs_class: PerformanceLevel  # above_average, average, etc.
    
    # Distribution (for visualization)
    score_distribution: Dict[str, int] = Field(
        default_factory=dict,
        description="Score ranges and count in each"
    )
    
    # Context
    total_students: int
    
    model_config = ConfigDict(json_schema_extra={
            "example": {
                "student_score": 85.0,
                "student_percentage": 85.0,
                "class_average": 72.5,
                "class_median": 75.0,
                "class_highest": 95.0,
                "class_lowest": 45.0,
                "percentile": 85,
                "performance_vs_class": "above_average",
                "score_distribution": {
                    "90-100": 3,
                    "80-89": 5,
                    "70-79": 8,
                    "60-69": 6,
                    "below_60": 3
                },
                "total_students": 25
            }
        })


# ============================================================================
# Improvement Suggestion Models
# ============================================================================

class ImprovementTip(BaseModel):
    """
    Single improvement suggestion
    """
    category: str  # "concept_review", "practice_needed", "time_management", etc.
    title: str
    description: str
    priority: str  # "high", "medium", "low"
    
    # Specific to this student
    questions_affected: List[int] = Field(default_factory=list)
    topics: List[str] = Field(default_factory=list)
    
    model_config = ConfigDict(json_schema_extra={
            "example": {
                "category": "concept_review",
                "title": "Review Photosynthesis Process",
                "description": "Focus on the role of chlorophyll and carbon dioxide in photosynthesis",
                "priority": "high",
                "questions_affected": [1, 3],
                "topics": ["photosynthesis", "plant biology"]
            }
        })


class ImprovementSuggestions(BaseModel):
    """
    Personalized improvement suggestions for student
    """
    student_id: str
    test_id: str
    
    # Overall assessment
    overall_performance: PerformanceLevel
    summary: str  # Brief overview
    
    # Specific suggestions
    suggestions: List[ImprovementTip]
    
    # Strengths (positive reinforcement)
    strengths: List[str] = Field(default_factory=list)
    
    # Areas needing work
    weak_areas: List[str] = Field(default_factory=list)
    
    model_config = ConfigDict(json_schema_extra={
            "example": {
                "student_id": "student_001",
                "test_id": "test_science_2024",
                "overall_performance": "above_average",
                "summary": "Good performance overall. Focus on detailed explanations.",
                "suggestions": [],
                "strengths": ["Clear writing", "Good understanding of basic concepts"],
                "weak_areas": ["Detailed explanations", "Scientific terminology"]
            }
        })


# ============================================================================
# Available Tests Models
# ============================================================================

class AvailableTest(BaseModel):
    """
    Test available to student (completed or pending)
    """
    test_id: str
    test_name: str
    subject: Optional[str] = None
    class_section: Optional[str] = None
    
    # Status for this student
    is_completed: bool
    submission_date: Optional[str] = None
    score: Optional[float] = None
    percentage: Optional[float] = None
    
    # Test metadata
    total_marks: float
    number_of_questions: int
    
    model_config = ConfigDict(json_schema_extra={
            "example": {
                "test_id": "test_science_2024",
                "test_name": "Science Mid-Term",
                "subject": "Science",
                "class_section": "5A",
                "is_completed": True,
                "submission_date": "2025-12-22",
                "score": 85.0,
                "percentage": 85.0,
                "total_marks": 100.0,
                "number_of_questions": 10
            }
        })


class AvailableTestsList(BaseModel):
    """
    List of all tests available to student
    """
    student_id: str
    completed_tests: List[AvailableTest]
    pending_tests: List[AvailableTest]
    total_tests: int
    
    model_config = ConfigDict(json_schema_extra={
            "example": {
                "student_id": "student_001",
                "completed_tests": [],
                "pending_tests": [],
                "total_tests": 5
            }
        })


# ============================================================================
# Request Models (for endpoints that need body)
# ============================================================================

class StudentResultRequest(BaseModel):
    """
    Request to get student result
    """
    student_id: str
    test_id: str
    
    model_config = ConfigDict(json_schema_extra={
            "example": {
                "student_id": "student_001",
                "test_id": "test_science_2024"
            }
        })


# ============================================================================
# Response Wrappers (using common APIResponse pattern)
# ============================================================================

# Note: We'll use SuccessResponse from app.models.common for consistent API responses
# These models will be the 'data' field in SuccessResponse

# Example usage in routes:
# return SuccessResponse(
#     status=ResponseStatus.SUCCESS,
#     message="Result retrieved successfully",
#     data=StudentTestResult(...)
# )
