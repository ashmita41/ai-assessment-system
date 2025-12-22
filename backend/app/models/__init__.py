"""
Pydantic Models Package

This package contains Pydantic models used for:
1. Request validation (incoming API data)
2. Response serialization (outgoing API data)
3. Data transformation between API and database layers

Why Pydantic?
- Automatic data validation
- Type checking at runtime
- Clear error messages for invalid data
- Seamless integration with FastAPI

Models Organization:
- test.py: Test/assessment models
- student.py: Student management models
- submission.py: Submission tracking models
- evaluation.py: Evaluation and scoring models
- common.py: Shared response models
"""

# ============================================================================
# Import all models for easy access
# ============================================================================

# Test Models
from app.models.test import (
    TestStatus,
    QuestionStructure,
    AnswerKeyData,
    TestCreate,
    TestUpdate,
    TestResponse,
    TestSummary,
    QuestionPaperUploadResponse,
    AnswerKeyUploadResponse,
)

# Student Models (Phase 8 - student-facing API models)
# Note: Most Phase 8 student models are imported directly in routes
# Only ExtractedStudentMetadata is exported here for use by services
from app.models.student import (
    ExtractedStudentMetadata,
)

# Submission Models
from app.models.submission import (
    ProcessingStatus,
    SubmissionCreate,
    IndividualSubmissionCreate,
    SubmissionUpdate,
    SubmissionResponse,
    SubmissionSummary,
    ProcessingStatusResponse,
    BatchUploadResponse,
    SubmissionStats,
    FileUploadMetadata,
)

# Evaluation Models
from app.models.evaluation import (
    ConfidenceLevel,
    AlignmentFlag,
    AnswerEvaluation,
    TeacherModification,
    ScoreOverride,
    BulkScoreOverride,
    EvaluationResponse,
    EvaluationSummary,
    WeakConceptAnalysis,
    StudentPerformanceReport,
    QuestionAnalytics,
    ClassPerformanceAnalytics,
)

# Common Models
from app.models.common import (
    ResponseStatus,
    APIResponse,
    SuccessResponse,
    ErrorResponse,
    PaginationParams,
    PaginatedResponse,
    OperationStatus,
    HealthCheckResponse,
    FileUploadResponse,
    ValidationError,
    IDResponse,
    DeleteResponse,
)

# ============================================================================
# Export all models
# ============================================================================

__all__ = [
    # Test Models
    "TestStatus",
    "QuestionStructure",
    "AnswerKeyData",
    "TestCreate",
    "TestUpdate",
    "TestResponse",
    "TestSummary",
    "QuestionPaperUploadResponse",
    "AnswerKeyUploadResponse",
    
    # Student Models (Phase 8)
    "ExtractedStudentMetadata",  # Used by metadata extraction service
    
    # Submission Models
    "ProcessingStatus",
    "SubmissionCreate",
    "IndividualSubmissionCreate",
    "SubmissionUpdate",
    "SubmissionResponse",
    "SubmissionSummary",
    "ProcessingStatusResponse",
    "BatchUploadResponse",
    "SubmissionStats",
    "FileUploadMetadata",
    
    # Evaluation Models
    "ConfidenceLevel",
    "AlignmentFlag",
    "AnswerEvaluation",
    "TeacherModification",
    "ScoreOverride",
    "BulkScoreOverride",
    "EvaluationResponse",
    "EvaluationSummary",
    "WeakConceptAnalysis",
    "StudentPerformanceReport",
    "QuestionAnalytics",
    "ClassPerformanceAnalytics",
    
    # Common Models
    "ResponseStatus",
    "APIResponse",
    "SuccessResponse",
    "ErrorResponse",
    "PaginationParams",
    "PaginatedResponse",
    "OperationStatus",
    "HealthCheckResponse",
    "FileUploadResponse",
    "ValidationError",
    "IDResponse",
    "DeleteResponse",
]

