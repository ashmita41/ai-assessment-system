"""
Submission Models - Pydantic Models for Student Submission Management

This module defines data models for student answer sheet submissions including:
- Submission tracking
- Processing status
- Extracted pages
- Metadata

These models are used for:
1. Tracking submission uploads
2. Managing processing pipeline status
3. Storing extracted page images
4. Linking submissions to tests and students

Why separate Submission model?
- Tracks the processing pipeline (pending → processing → completed)
- One submission = one student's answer for one test
- Links to multiple extracted page images
- Independent of evaluation results (separate concern)

Collection in MongoDB: 'submissions'
"""

from pydantic import BaseModel, Field, validator
from typing import Optional, List
from datetime import datetime
from enum import Enum


# ============================================================================
# Enums for Submission Status
# ============================================================================

class ProcessingStatus(str, Enum):
    """
    Submission processing status enumeration
    
    Tracks the current state of submission processing pipeline.
    
    States:
        PENDING: Submission uploaded, waiting to be processed
        PROCESSING: Currently extracting text and evaluating
        COMPLETED: Processing finished successfully
        FAILED: Processing encountered an error
        MANUAL_REVIEW: Requires manual intervention
    """
    PENDING = "pending"             # Waiting in queue
    PROCESSING = "processing"       # Active processing
    COMPLETED = "completed"         # Successfully processed
    FAILED = "failed"              # Error occurred
    MANUAL_REVIEW = "manual_review" # Needs teacher review before processing


# ============================================================================
# Submission Creation Models (API Request)
# ============================================================================

class SubmissionCreate(BaseModel):
    """
    Model for creating a new submission record
    
    Used when teacher uploads a combined PDF containing student submissions.
    This creates the submission record before processing begins.
    
    Attributes:
        test_id: ID of the test this submission is for
        combined_pdf_s3_url: S3 URL of uploaded combined PDF
        student_count: Expected number of students in the PDF (optional)
        notes: Optional teacher notes about the submission
    """
    test_id: str = Field(
        ...,
        description="Test ID this submission belongs to",
        min_length=1
    )
    combined_pdf_s3_url: str = Field(
        ...,
        description="S3 URL of the uploaded combined PDF",
        min_length=1
    )
    student_count: Optional[int] = Field(
        None,
        description="Expected number of students in PDF",
        ge=1
    )
    notes: Optional[str] = Field(
        None,
        description="Optional notes about this submission batch",
        max_length=1000
    )
    
    @validator('combined_pdf_s3_url')
    def validate_s3_url(cls, v):
        """Ensure URL looks like a valid S3 URL"""
        if not v.startswith('https://') and not v.startswith('http://'):
            raise ValueError('S3 URL must start with https:// or http://')
        if '.s3.' not in v and '.s3-' not in v:
            raise ValueError('Invalid S3 URL format')
        return v
    
    class Config:
        """Pydantic configuration"""
        json_schema_extra = {
            "example": {
                "test_id": "test_64a1b2c3d4e5f6",
                "combined_pdf_s3_url": "https://bucket.s3.region.amazonaws.com/student-submissions/test_123_batch_1.pdf",
                "student_count": 25,
                "notes": "Morning batch submissions"
            }
        }


class IndividualSubmissionCreate(BaseModel):
    """
    Model for creating individual student submission
    
    Used when processing splits the combined PDF into individual students.
    Each student gets their own submission record.
    
    Attributes:
        test_id: ID of the test
        student_id: ID of the student (may be new or existing)
        combined_pdf_s3_url: Original combined PDF URL
        extracted_pages: List of S3 URLs for this student's pages
    """
    test_id: str = Field(
        ...,
        description="Test ID",
        min_length=1
    )
    student_id: str = Field(
        ...,
        description="Student ID",
        min_length=1
    )
    combined_pdf_s3_url: str = Field(
        ...,
        description="Original combined PDF S3 URL",
        min_length=1
    )
    extracted_pages: List[str] = Field(
        default_factory=list,
        description="List of S3 URLs for extracted page images"
    )


class SubmissionUpdate(BaseModel):
    """
    Model for updating submission status
    
    All fields optional - used for partial updates during processing.
    """
    processing_status: Optional[ProcessingStatus] = Field(
        None,
        description="Current processing status"
    )
    extracted_pages: Optional[List[str]] = Field(
        None,
        description="List of extracted page image URLs"
    )
    error_message: Optional[str] = Field(
        None,
        description="Error message if processing failed"
    )
    processed_at: Optional[datetime] = Field(
        None,
        description="When processing completed"
    )
    notes: Optional[str] = Field(
        None,
        description="Additional notes",
        max_length=1000
    )


# ============================================================================
# Submission Response Models (API Response)
# ============================================================================

class SubmissionResponse(BaseModel):
    """
    Complete submission information (API response)
    
    Returned when fetching submission details.
    Includes processing status and all metadata.
    
    Attributes:
        submission_id: Unique submission identifier
        test_id: Test this submission belongs to
        student_id: Student who submitted (if identified)
        combined_pdf_s3_url: Original combined PDF URL
        extracted_pages: List of extracted page image URLs
        processing_status: Current status
        error_message: Error details if failed
        submission_timestamp: When submission was uploaded
        processed_at: When processing completed
        notes: Any additional notes
    """
    submission_id: str = Field(
        ...,
        description="Unique submission identifier"
    )
    test_id: str = Field(
        ...,
        description="Test ID"
    )
    student_id: Optional[str] = Field(
        None,
        description="Student ID (null if not yet identified)"
    )
    combined_pdf_s3_url: str = Field(
        ...,
        description="S3 URL of combined PDF"
    )
    extracted_pages: List[str] = Field(
        default_factory=list,
        description="List of extracted page image S3 URLs"
    )
    processing_status: ProcessingStatus = Field(
        ...,
        description="Current processing status"
    )
    error_message: Optional[str] = Field(
        None,
        description="Error message if processing failed"
    )
    submission_timestamp: datetime = Field(
        ...,
        description="When submission was uploaded"
    )
    processed_at: Optional[datetime] = Field(
        None,
        description="When processing completed"
    )
    notes: Optional[str] = Field(
        None,
        description="Additional notes"
    )
    
    def is_complete(self) -> bool:
        """Check if processing is complete"""
        return self.processing_status == ProcessingStatus.COMPLETED
    
    def is_failed(self) -> bool:
        """Check if processing failed"""
        return self.processing_status == ProcessingStatus.FAILED
    
    def is_processing(self) -> bool:
        """Check if currently processing"""
        return self.processing_status == ProcessingStatus.PROCESSING
    
    class Config:
        """Pydantic configuration"""
        json_schema_extra = {
            "example": {
                "submission_id": "sub_64a1b2c3d4e5f6",
                "test_id": "test_64a1b2c3d4e5f6",
                "student_id": "student_64a1b2c3d4e5f6",
                "combined_pdf_s3_url": "https://bucket.s3.region.amazonaws.com/student-submissions/test_123_batch_1.pdf",
                "extracted_pages": [
                    "https://bucket.s3.region.amazonaws.com/extracted-pages/sub_123_page_1.jpg",
                    "https://bucket.s3.region.amazonaws.com/extracted-pages/sub_123_page_2.jpg"
                ],
                "processing_status": "completed",
                "error_message": None,
                "submission_timestamp": "2025-12-21T10:30:00",
                "processed_at": "2025-12-21T10:32:15",
                "notes": "Morning batch"
            }
        }


class SubmissionSummary(BaseModel):
    """
    Brief submission information (for lists)
    
    Used when returning multiple submissions.
    Contains only essential info for quick overview.
    """
    submission_id: str = Field(..., description="Submission identifier")
    test_id: str = Field(..., description="Test ID")
    student_id: Optional[str] = Field(None, description="Student ID")
    student_name: Optional[str] = Field(None, description="Student name (if available)")
    processing_status: ProcessingStatus = Field(..., description="Processing status")
    page_count: int = Field(0, description="Number of extracted pages")
    submission_timestamp: datetime = Field(..., description="Upload timestamp")
    
    class Config:
        """Pydantic configuration"""
        json_schema_extra = {
            "example": {
                "submission_id": "sub_64a1b2c3d4e5f6",
                "test_id": "test_64a1b2c3d4e5f6",
                "student_id": "student_64a1b2c3d4e5f6",
                "student_name": "Rahul Sharma",
                "processing_status": "completed",
                "page_count": 3,
                "submission_timestamp": "2025-12-21T10:30:00"
            }
        }


# ============================================================================
# Processing Status Response
# ============================================================================

class ProcessingStatusResponse(BaseModel):
    """
    Response for checking submission processing status
    
    Used by frontend to poll processing progress.
    Includes progress indicators and estimated time.
    
    Attributes:
        submission_id: Submission identifier
        status: Current processing status
        progress_percentage: Estimated progress (0-100)
        current_step: Description of current processing step
        error_message: Error if failed
        estimated_completion: Estimated completion time
    """
    submission_id: str = Field(
        ...,
        description="Submission identifier"
    )
    status: ProcessingStatus = Field(
        ...,
        description="Current processing status"
    )
    progress_percentage: int = Field(
        0,
        description="Estimated progress percentage",
        ge=0,
        le=100
    )
    current_step: Optional[str] = Field(
        None,
        description="Description of current processing step"
    )
    error_message: Optional[str] = Field(
        None,
        description="Error message if failed"
    )
    estimated_completion: Optional[datetime] = Field(
        None,
        description="Estimated completion time"
    )
    
    class Config:
        """Pydantic configuration"""
        json_schema_extra = {
            "example": {
                "submission_id": "sub_64a1b2c3d4e5f6",
                "status": "processing",
                "progress_percentage": 45,
                "current_step": "Extracting text from page 3 of 5",
                "error_message": None,
                "estimated_completion": "2025-12-21T10:35:00"
            }
        }


# ============================================================================
# Batch Upload Response
# ============================================================================

class BatchUploadResponse(BaseModel):
    """
    Response after uploading a batch of submissions
    
    Returns submission IDs for all created records.
    Processing happens in background.
    """
    batch_id: str = Field(
        ...,
        description="Unique batch identifier"
    )
    test_id: str = Field(
        ...,
        description="Test ID"
    )
    submission_ids: List[str] = Field(
        default_factory=list,
        description="List of created submission IDs"
    )
    total_submissions: int = Field(
        ...,
        description="Total number of submissions in batch"
    )
    status: str = Field(
        ...,
        description="Batch status"
    )
    message: str = Field(
        ...,
        description="Status message"
    )
    
    class Config:
        """Pydantic configuration"""
        json_schema_extra = {
            "example": {
                "batch_id": "batch_64a1b2c3d4e5f6",
                "test_id": "test_64a1b2c3d4e5f6",
                "submission_ids": [
                    "sub_64a1b2c3d4e5f6",
                    "sub_64a1b2c3d4e5f7"
                ],
                "total_submissions": 2,
                "status": "processing",
                "message": "Batch uploaded successfully. Processing in background."
            }
        }


# ============================================================================
# Submission Statistics
# ============================================================================

class SubmissionStats(BaseModel):
    """
    Statistics for submissions of a test
    
    Provides overview of submission processing status.
    """
    test_id: str = Field(..., description="Test ID")
    total_submissions: int = Field(0, description="Total submissions")
    pending: int = Field(0, description="Pending processing")
    processing: int = Field(0, description="Currently processing")
    completed: int = Field(0, description="Completed successfully")
    failed: int = Field(0, description="Failed processing")
    manual_review: int = Field(0, description="Awaiting manual review")
    
    class Config:
        """Pydantic configuration"""
        json_schema_extra = {
            "example": {
                "test_id": "test_64a1b2c3d4e5f6",
                "total_submissions": 30,
                "pending": 2,
                "processing": 3,
                "completed": 24,
                "failed": 1,
                "manual_review": 0
            }
        }


# ============================================================================
# File Upload Models
# ============================================================================

class FileUploadMetadata(BaseModel):
    """
    Metadata for uploaded file
    
    Validated before processing begins.
    """
    filename: str = Field(..., description="Original filename")
    file_size: int = Field(..., description="File size in bytes", ge=0)
    content_type: str = Field(..., description="MIME type")
    page_count: Optional[int] = Field(None, description="Number of pages in PDF", ge=0)
    
    @validator('content_type')
    def validate_content_type(cls, v):
        """Ensure only PDF files are accepted"""
        allowed_types = ['application/pdf']
        if v not in allowed_types:
            raise ValueError(
                f'Only PDF files are allowed. Got: {v}'
            )
        return v
    
    class Config:
        """Pydantic configuration"""
        json_schema_extra = {
            "example": {
                "filename": "test_submissions_batch_1.pdf",
                "file_size": 5242880,
                "content_type": "application/pdf",
                "page_count": 50
            }
        }


# ============================================================================
# Notes on Submission Model Design
# ============================================================================

"""
Why separate combined and individual submissions?

1. Combined Submission:
   - Uploaded by teacher: One PDF with multiple students
   - Creates batch record for tracking
   - Links to test, not individual students yet

2. Individual Submission:
   - Created after splitting combined PDF
   - One record per student
   - Links to both test and student
   - Contains extracted page URLs for that student only

Processing Pipeline:
1. Teacher uploads combined PDF
2. System creates SubmissionCreate record
3. Background task splits PDF by student
4. System creates IndividualSubmissionCreate for each student
5. Each individual submission gets processed (text extraction, evaluation)
6. Status updates propagate to both individual and batch records

Status Transitions:
PENDING → PROCESSING → COMPLETED (happy path)
PENDING → PROCESSING → FAILED (error occurred)
PENDING → MANUAL_REVIEW → PROCESSING → COMPLETED (teacher intervention)

Why store extracted_pages?
- Pages converted to images for GPT-4 Vision
- Need to reference images during evaluation
- Teacher can review images if evaluation disputed
- Useful for audit trail

Why ProcessingStatusResponse?
- Frontend polls this endpoint for progress updates
- Shows progress bar to user
- Better UX than "processing..." forever
- Includes estimated completion time
"""

