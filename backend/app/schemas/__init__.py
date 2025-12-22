"""
Database Schemas Package

This package defines MongoDB document structures and validation rules.

Note: These are different from Pydantic models in app/models:
- Schemas (here): Define database document structure
- Models (app/models): Define API request/response structure

Why separate?
- Database representation may differ from API representation
- Internal fields (like _id) may not be exposed in API
- API models may combine data from multiple database documents

Schemas Defined:
- TestDocumentSchema: Test/assessment documents
- StudentDocumentSchema: Student information documents
- SubmissionDocumentSchema: Submission tracking documents
- EvaluationDocumentSchema: Evaluation results documents
- LogDocumentSchema: System log documents
"""

from app.schemas.db_schemas import (
    # Document Schemas
    TestDocumentSchema,
    StudentDocumentSchema,
    SubmissionDocumentSchema,
    EvaluationDocumentSchema,
    LogDocumentSchema,
    
    # Sub-schemas
    QuestionStructureSchema,
    AnswerKeyDataSchema,
    AnswerEvaluationSchema,
    TeacherModificationSchema,
    
    # Validation Rules
    TEST_VALIDATOR,
    STUDENT_VALIDATOR,
    SUBMISSION_VALIDATOR,
    EVALUATION_VALIDATOR,
    
    # Helper Functions
    enable_collection_validation,
    disable_collection_validation,
)

__all__ = [
    # Document Schemas
    "TestDocumentSchema",
    "StudentDocumentSchema",
    "SubmissionDocumentSchema",
    "EvaluationDocumentSchema",
    "LogDocumentSchema",
    
    # Sub-schemas
    "QuestionStructureSchema",
    "AnswerKeyDataSchema",
    "AnswerEvaluationSchema",
    "TeacherModificationSchema",
    
    # Validation Rules
    "TEST_VALIDATOR",
    "STUDENT_VALIDATOR",
    "SUBMISSION_VALIDATOR",
    "EVALUATION_VALIDATOR",
    
    # Helper Functions
    "enable_collection_validation",
    "disable_collection_validation",
]

