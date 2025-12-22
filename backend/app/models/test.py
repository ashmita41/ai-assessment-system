"""
Test Models - Pydantic Models for Test/Assessment Management

This module defines data models for tests/assessments including:
- Question papers
- Answer keys
- Question structure
- Test metadata

These models are used for:
1. API request validation (input from teacher)
2. API response serialization (output to frontend)
3. Data transformation between API and database

Why Pydantic Models?
- Automatic validation: Invalid data rejected before processing
- Type safety: IDE autocomplete and type checking
- Clear error messages: Users know exactly what went wrong
- Documentation: Models serve as API documentation

Collection in MongoDB: 'tests'
"""

from pydantic import BaseModel, Field, validator
from typing import Optional, List
from datetime import datetime
from enum import Enum


# ============================================================================
# Enums for Test Status
# ============================================================================

class TestStatus(str, Enum):
    """
    Test status enumeration
    
    Why enum?
    - Prevents typos (only valid values allowed)
    - Clear documentation of possible states
    - Type-safe (IDE suggests options)
    """
    DRAFT = "draft"           # Test created but not active yet
    ACTIVE = "active"         # Test is live, accepting submissions
    COMPLETED = "completed"   # Test finished, no more submissions
    ARCHIVED = "archived"     # Old test, kept for records


# ============================================================================
# Question Structure Models
# ============================================================================

class QuestionStructure(BaseModel):
    """
    Structure of a single question in the test
    
    Extracted from the question paper by GPT-4 Vision.
    
    Attributes:
        q_num: Question number (1, 2, 3, etc.)
        q_text: Full question text
        max_marks: Maximum marks for this question
    """
    q_num: int = Field(
        ...,  # Required field
        description="Question number",
        ge=1  # Greater than or equal to 1
    )
    q_text: str = Field(
        ...,
        description="Complete question text",
        min_length=1
    )
    max_marks: float = Field(
        ...,
        description="Maximum marks for this question",
        ge=0  # Cannot be negative
    )
    
    class Config:
        """Pydantic configuration"""
        json_schema_extra = {
            "example": {
                "q_num": 1,
                "q_text": "Explain the water cycle with a diagram.",
                "max_marks": 5
            }
        }


class AnswerKeyData(BaseModel):
    """
    Model answer for a question (from teacher's answer key)
    
    Extracted from answer key PDF by GPT-4 Vision.
    Used by AI to evaluate student answers.
    
    Attributes:
        q_num: Question number (matches QuestionStructure.q_num)
        model_answer: Teacher's model answer text
    """
    q_num: int = Field(
        ...,
        description="Question number",
        ge=1
    )
    model_answer: str = Field(
        ...,
        description="Teacher's model answer",
        min_length=1
    )
    
    class Config:
        """Pydantic configuration"""
        protected_namespaces = ()  # Allow 'model_' prefix in field names
        json_schema_extra = {
            "example": {
                "q_num": 1,
                "model_answer": "The water cycle consists of evaporation, condensation, precipitation, and collection..."
            }
        }


# ============================================================================
# Test Creation/Update Models (API Request)
# ============================================================================

class TestCreate(BaseModel):
    """
    Model for creating a new test (API request)
    
    Used when teacher creates a new test/assessment.
    This is what the API endpoint receives.
    
    Attributes:
        teacher_id: ID of the teacher creating the test
        subject: Subject name (e.g., "Mathematics", "Science")
        total_marks: Total marks for the entire test
        test_name: Optional name for the test
        description: Optional test description
    """
    teacher_id: str = Field(
        ...,
        description="Teacher ID who created this test",
        min_length=1
    )
    subject: str = Field(
        ...,
        description="Subject name",
        min_length=1,
        max_length=100
    )
    total_marks: float = Field(
        ...,
        description="Total marks for the test",
        ge=0
    )
    test_name: Optional[str] = Field(
        None,
        description="Optional test name",
        max_length=200
    )
    description: Optional[str] = Field(
        None,
        description="Optional test description",
        max_length=1000
    )
    
    @validator('subject')
    def subject_must_not_be_empty(cls, v):
        """Ensure subject is not just whitespace"""
        if not v or not v.strip():
            raise ValueError('Subject cannot be empty or whitespace')
        return v.strip()
    
    class Config:
        """Pydantic configuration"""
        json_schema_extra = {
            "example": {
                "teacher_id": "teacher_123",
                "subject": "Science",
                "total_marks": 50,
                "test_name": "Chapter 5 - Water Cycle Assessment",
                "description": "Test covering water cycle, precipitation, and evaporation"
            }
        }


class TestUpdate(BaseModel):
    """
    Model for updating test details (API request)
    
    All fields are optional - only provided fields will be updated.
    """
    subject: Optional[str] = Field(
        None,
        description="Subject name",
        min_length=1,
        max_length=100
    )
    total_marks: Optional[float] = Field(
        None,
        description="Total marks for the test",
        ge=0
    )
    test_name: Optional[str] = Field(
        None,
        description="Test name",
        max_length=200
    )
    description: Optional[str] = Field(
        None,
        description="Test description",
        max_length=1000
    )
    status: Optional[TestStatus] = Field(
        None,
        description="Test status"
    )


# ============================================================================
# Test Response Models (API Response)
# ============================================================================

class TestResponse(BaseModel):
    """
    Complete test information (API response)
    
    Returned when fetching test details.
    Contains all information including parsed question structure.
    
    Attributes:
        test_id: Unique test identifier
        teacher_id: Teacher who created the test
        subject: Subject name
        total_marks: Total marks
        test_name: Test name (if provided)
        description: Test description (if provided)
        question_paper_s3_url: S3 URL of uploaded question paper PDF
        answer_key_s3_url: S3 URL of uploaded answer key PDF
        question_structure: List of parsed questions
        answer_key_data: List of model answers
        upload_timestamp: When test was created
        status: Current test status
    """
    test_id: str = Field(
        ...,
        description="Unique test identifier"
    )
    teacher_id: str = Field(
        ...,
        description="Teacher ID"
    )
    subject: str = Field(
        ...,
        description="Subject name"
    )
    total_marks: float = Field(
        ...,
        description="Total marks for the test"
    )
    test_name: Optional[str] = Field(
        None,
        description="Test name"
    )
    description: Optional[str] = Field(
        None,
        description="Test description"
    )
    question_paper_s3_url: Optional[str] = Field(
        None,
        description="S3 URL of question paper PDF"
    )
    answer_key_s3_url: Optional[str] = Field(
        None,
        description="S3 URL of answer key PDF"
    )
    question_structure: List[QuestionStructure] = Field(
        default_factory=list,
        description="Parsed question structure"
    )
    answer_key_data: List[AnswerKeyData] = Field(
        default_factory=list,
        description="Model answers from answer key"
    )
    upload_timestamp: datetime = Field(
        ...,
        description="When the test was created"
    )
    status: TestStatus = Field(
        ...,
        description="Current test status"
    )
    
    class Config:
        """Pydantic configuration"""
        json_schema_extra = {
            "example": {
                "test_id": "test_64a1b2c3d4e5f6",
                "teacher_id": "teacher_123",
                "subject": "Science",
                "total_marks": 50,
                "test_name": "Chapter 5 Assessment",
                "description": "Water cycle test",
                "question_paper_s3_url": "https://bucket.s3.region.amazonaws.com/question-papers/test_123.pdf",
                "answer_key_s3_url": "https://bucket.s3.region.amazonaws.com/answer-keys/key_123.pdf",
                "question_structure": [
                    {
                        "q_num": 1,
                        "q_text": "Explain the water cycle.",
                        "max_marks": 5
                    }
                ],
                "answer_key_data": [
                    {
                        "q_num": 1,
                        "model_answer": "The water cycle consists of..."
                    }
                ],
                "upload_timestamp": "2025-12-21T10:30:00",
                "status": "active"
            }
        }


class TestSummary(BaseModel):
    """
    Brief test information (for lists)
    
    Used when returning multiple tests (e.g., list all tests by teacher).
    Contains only essential info to reduce response size.
    """
    test_id: str = Field(..., description="Unique test identifier")
    subject: str = Field(..., description="Subject name")
    test_name: Optional[str] = Field(None, description="Test name")
    total_marks: float = Field(..., description="Total marks")
    question_count: int = Field(..., description="Number of questions")
    submission_count: int = Field(0, description="Number of submissions received")
    status: TestStatus = Field(..., description="Current test status")
    upload_timestamp: datetime = Field(..., description="When test was created")
    
    class Config:
        """Pydantic configuration"""
        json_schema_extra = {
            "example": {
                "test_id": "test_64a1b2c3d4e5f6",
                "subject": "Science",
                "test_name": "Chapter 5 Assessment",
                "total_marks": 50,
                "question_count": 10,
                "submission_count": 25,
                "status": "active",
                "upload_timestamp": "2025-12-21T10:30:00"
            }
        }


# ============================================================================
# File Upload Response Models
# ============================================================================

class QuestionPaperUploadResponse(BaseModel):
    """
    Response after uploading question paper
    
    Returned immediately after question paper is uploaded to S3.
    Processing happens in background.
    """
    test_id: str = Field(..., description="Test identifier")
    question_paper_s3_url: str = Field(..., description="S3 URL of uploaded file")
    status: str = Field(..., description="Upload status")
    message: str = Field(..., description="Status message")
    
    class Config:
        """Pydantic configuration"""
        json_schema_extra = {
            "example": {
                "test_id": "test_64a1b2c3d4e5f6",
                "question_paper_s3_url": "https://bucket.s3.region.amazonaws.com/question-papers/test_123.pdf",
                "status": "uploaded",
                "message": "Question paper uploaded successfully. Processing in background."
            }
        }


class AnswerKeyUploadResponse(BaseModel):
    """
    Response after uploading answer key
    
    Returned immediately after answer key is uploaded to S3.
    Processing happens in background.
    """
    test_id: str = Field(..., description="Test identifier")
    answer_key_s3_url: str = Field(..., description="S3 URL of uploaded file")
    status: str = Field(..., description="Upload status")
    message: str = Field(..., description="Status message")
    
    class Config:
        """Pydantic configuration"""
        json_schema_extra = {
            "example": {
                "test_id": "test_64a1b2c3d4e5f6",
                "answer_key_s3_url": "https://bucket.s3.region.amazonaws.com/answer-keys/key_123.pdf",
                "status": "uploaded",
                "message": "Answer key uploaded successfully. Processing in background."
            }
        }


# ============================================================================
# Notes on Model Design
# ============================================================================

"""
Why separate Create/Update/Response models?

1. TestCreate: For API input
   - Only fields user provides
   - Validates input data
   - No generated fields (test_id, timestamps)

2. TestUpdate: For API updates
   - All fields optional
   - Only provided fields updated
   - Validates each field

3. TestResponse: For API output
   - Complete data including generated fields
   - Includes computed data (question_count)
   - What client receives

4. TestSummary: For list endpoints
   - Smaller payload
   - Essential info only
   - Better performance

This separation follows API design best practices:
- Clear contracts (input vs output)
- Security (don't expose internal fields)
- Flexibility (different views of same data)
"""

