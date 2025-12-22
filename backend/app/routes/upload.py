"""
Upload API Routes

This module defines API endpoints for file uploads:
1. Upload question paper PDF
2. Upload answer key PDF
3. Upload student submission PDF (combined or individual)

These endpoints handle:
- File validation (size, format, pages)
- PDF to image conversion
- S3 upload
- Database record creation
- Background processing triggers

Why separate upload endpoints?
- Different validation rules for each type
- Different processing workflows
- Better organization and maintainability
- Clear API contract

Route Prefix: /api/upload
"""

from fastapi import APIRouter, UploadFile, File, HTTPException, BackgroundTasks, Form
from typing import Optional
import uuid

from app.config import get_settings
from app.database import get_collection, generate_unique_id, COLLECTION_TESTS, COLLECTION_SUBMISSIONS
from app.models import (
    APIResponse,
    ResponseStatus,
    QuestionPaperUploadResponse,
    AnswerKeyUploadResponse,
    BatchUploadResponse,
    FileUploadMetadata,
)
from app.services.pdf_processor import get_pdf_processor
from app.utils.s3_handler import upload_file_to_s3, get_content_type
from datetime import datetime


# ============================================================================
# Router Setup
# ============================================================================

router = APIRouter()
settings = get_settings()
pdf_processor = get_pdf_processor()


# ============================================================================
# Helper Functions
# ============================================================================

async def validate_and_upload_pdf(
    file: UploadFile,
    folder: str,
    max_size_mb: Optional[int] = None,
    max_pages: Optional[int] = None
) -> tuple[str, dict]:
    """
    Validate PDF and upload to S3
    
    Common validation and upload logic used by all upload endpoints.
    
    Args:
        file: Uploaded file
        folder: S3 folder name
        max_size_mb: Maximum file size in MB
        max_pages: Maximum number of pages
        
    Returns:
        tuple[str, dict]: (s3_url, metadata)
        
    Raises:
        HTTPException: If validation fails
    """
    # Read file contents
    contents = await file.read()
    
    # Validate content type
    if file.content_type != "application/pdf":
        raise HTTPException(
            status_code=400,
            detail=f"Only PDF files are allowed. Got: {file.content_type}"
        )
    
    # Validate PDF
    is_valid, error_message = pdf_processor.validate_pdf(
        contents,
        max_size_mb=max_size_mb,
        max_pages=max_pages
    )
    
    if not is_valid:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid PDF: {error_message}"
        )
    
    # Get PDF metadata
    metadata = pdf_processor.get_pdf_metadata(contents)
    
    # Generate unique filename
    # Format: {folder}_{unique_id}_{original_filename}
    unique_id = str(uuid.uuid4())[:8]
    filename = f"{folder}_{unique_id}_{file.filename}"
    
    # Upload to S3
    try:
        s3_url = await upload_file_to_s3(
            contents,
            filename,
            folder,
            content_type="application/pdf"
        )
    except Exception as e:
        print(f"✗ Failed to upload to S3: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to upload file to storage: {str(e)}"
        )
    
    print(f"✓ Uploaded {file.filename} to {s3_url}")
    
    return s3_url, metadata


# ============================================================================
# Question Paper Upload
# ============================================================================

@router.post(
    "/question-paper",
    response_model=APIResponse,
    summary="Upload Question Paper",
    description="""
    Upload question paper PDF for a test.
    
    The question paper will be:
    1. Validated (size, format, pages)
    2. Uploaded to S3
    3. Processed by GPT-4 Vision to extract question structure
    4. Stored in database
    
    Processing happens in background.
    """,
    tags=["Upload"]
)
async def upload_question_paper(
    file: UploadFile = File(..., description="Question paper PDF file"),
    test_id: str = Form(..., description="Test ID to associate with"),
    background_tasks: BackgroundTasks = None
):
    """
    Upload question paper PDF
    
    Args:
        file: PDF file upload
        test_id: ID of test this question paper belongs to
        background_tasks: FastAPI background tasks
        
    Returns:
        APIResponse: Upload confirmation with S3 URL
        
    Raises:
        HTTPException 400: Invalid file or test not found
        HTTPException 500: Upload or processing failed
    """
    print("\n" + "="*70)
    print(f"📄 Question Paper Upload: {file.filename}")
    print(f"   Test ID: {test_id}")
    print("="*70)
    
    # Check if test exists
    tests_coll = get_collection(COLLECTION_TESTS)
    test = tests_coll.find_one({"test_id": test_id})
    
    if not test:
        raise HTTPException(
            status_code=404,
            detail=f"Test not found: {test_id}"
        )
    
    # Validate and upload PDF
    # Question papers typically 1-10 pages
    s3_url, metadata = await validate_and_upload_pdf(
        file,
        folder=settings.S3_QUESTION_PAPERS_FOLDER,
        max_pages=50  # Reasonable max for question paper
    )
    
    # Update test document with question paper URL
    tests_coll.update_one(
        {"test_id": test_id},
        {
            "$set": {
                "question_paper_s3_url": s3_url,
                "question_paper_metadata": metadata,
                "updated_at": datetime.utcnow()
            }
        }
    )
    
    print(f"✓ Updated test {test_id} with question paper URL")
    
    # TODO: Trigger background processing to parse questions
    # background_tasks.add_task(parse_question_paper, test_id, s3_url)
    
    response_data = QuestionPaperUploadResponse(
        test_id=test_id,
        question_paper_s3_url=s3_url,
        status="uploaded",
        message=f"Question paper uploaded successfully. {metadata['page_count']} pages detected."
    )
    
    return APIResponse(
        status=ResponseStatus.SUCCESS,
        message="Question paper uploaded successfully",
        data=response_data.dict()
    )


# ============================================================================
# Answer Key Upload
# ============================================================================

@router.post(
    "/answer-key",
    response_model=APIResponse,
    summary="Upload Answer Key",
    description="""
    Upload answer key PDF for a test.
    
    The answer key will be:
    1. Validated (size, format, pages)
    2. Uploaded to S3
    3. Processed by GPT-4 Vision to extract model answers
    4. Stored in database
    
    Processing happens in background.
    """,
    tags=["Upload"]
)
async def upload_answer_key(
    file: UploadFile = File(..., description="Answer key PDF file"),
    test_id: str = Form(..., description="Test ID to associate with"),
    background_tasks: BackgroundTasks = None
):
    """
    Upload answer key PDF
    
    Args:
        file: PDF file upload
        test_id: ID of test this answer key belongs to
        background_tasks: FastAPI background tasks
        
    Returns:
        APIResponse: Upload confirmation with S3 URL
        
    Raises:
        HTTPException 400: Invalid file or test not found
        HTTPException 500: Upload or processing failed
    """
    print("\n" + "="*70)
    print(f"🔑 Answer Key Upload: {file.filename}")
    print(f"   Test ID: {test_id}")
    print("="*70)
    
    # Check if test exists
    tests_coll = get_collection(COLLECTION_TESTS)
    test = tests_coll.find_one({"test_id": test_id})
    
    if not test:
        raise HTTPException(
            status_code=404,
            detail=f"Test not found: {test_id}"
        )
    
    # Validate and upload PDF
    # Answer keys typically similar size to question paper
    s3_url, metadata = await validate_and_upload_pdf(
        file,
        folder=settings.S3_ANSWER_KEYS_FOLDER,
        max_pages=50
    )
    
    # Update test document with answer key URL
    tests_coll.update_one(
        {"test_id": test_id},
        {
            "$set": {
                "answer_key_s3_url": s3_url,
                "answer_key_metadata": metadata,
                "updated_at": datetime.utcnow()
            }
        }
    )
    
    print(f"✓ Updated test {test_id} with answer key URL")
    
    # TODO: Trigger background processing to parse answer key
    # background_tasks.add_task(parse_answer_key, test_id, s3_url)
    
    response_data = AnswerKeyUploadResponse(
        test_id=test_id,
        answer_key_s3_url=s3_url,
        status="uploaded",
        message=f"Answer key uploaded successfully. {metadata['page_count']} pages detected."
    )
    
    return APIResponse(
        status=ResponseStatus.SUCCESS,
        message="Answer key uploaded successfully",
        data=response_data.dict()
    )


# ============================================================================
# Student Submission Upload
# ============================================================================

@router.post(
    "/student-submission",
    response_model=APIResponse,
    summary="Upload Student Submission",
    description="""
    Upload student answer sheet submission (combined or individual).
    
    The submission will be:
    1. Validated (size, format, pages)
    2. Uploaded to S3
    3. Split into individual pages (converted to images)
    4. Processed to extract answers
    5. Evaluated by AI
    
    Processing happens in background.
    You can check status using the submission_id returned.
    """,
    tags=["Upload"]
)
async def upload_student_submission(
    file: UploadFile = File(..., description="Student submission PDF file"),
    test_id: str = Form(..., description="Test ID this submission is for"),
    student_count: Optional[int] = Form(
        None,
        description="Expected number of students in PDF (for combined submissions)"
    ),
    notes: Optional[str] = Form(
        None,
        description="Optional notes about this submission"
    ),
    background_tasks: BackgroundTasks = None
):
    """
    Upload student submission PDF
    
    Args:
        file: PDF file upload
        test_id: ID of test this submission is for
        student_count: Expected number of students (optional)
        notes: Optional notes
        background_tasks: FastAPI background tasks
        
    Returns:
        APIResponse: Upload confirmation with submission_id
        
    Raises:
        HTTPException 400: Invalid file or test not found
        HTTPException 500: Upload or processing failed
    """
    separator = "=" * 70
    print(f"\n{separator}")
    print(f"📝 Student Submission Upload: {file.filename}")
    print(f"   Test ID: {test_id}")
    student_info = student_count if student_count else "N/A"
    print(f"   Expected Students: {student_info}")
    print(separator)
    
    # Check if test exists
    tests_coll = get_collection(COLLECTION_TESTS)
    test = tests_coll.find_one({"test_id": test_id})
    
    if not test:
        raise HTTPException(
            status_code=404,
            detail=f"Test not found: {test_id}"
        )
    
    # Check if test has question paper and answer key
    if not test.get("question_paper_s3_url"):
        raise HTTPException(
            status_code=400,
            detail="Test must have a question paper before accepting submissions"
        )
    
    if not test.get("answer_key_s3_url"):
        raise HTTPException(
            status_code=400,
            detail="Test must have an answer key before accepting submissions"
        )
    
    # Validate and upload PDF
    # Student submissions can be large (multiple students)
    s3_url, metadata = await validate_and_upload_pdf(
        file,
        folder=settings.S3_SUBMISSIONS_FOLDER,
        max_size_mb=settings.MAX_FILE_SIZE_MB,
        max_pages=settings.MAX_PAGES_PER_STUDENT * (student_count or 10)
    )
    
    # Create submission record
    submissions_coll = get_collection(COLLECTION_SUBMISSIONS)
    
    submission_id = generate_unique_id("sub_")
    
    submission_doc = {
        "submission_id": submission_id,
        "test_id": test_id,
        "student_id": None,  # Will be filled after processing
        "combined_pdf_s3_url": s3_url,
        "extracted_pages": [],  # Will be filled during processing
        "processing_status": "pending",
        "error_message": None,
        "submission_timestamp": datetime.utcnow(),
        "processed_at": None,
        "notes": notes,
        "metadata": metadata,
        "student_count": student_count
    }
    
    submissions_coll.insert_one(submission_doc)
    
    print(f"✓ Created submission record: {submission_id}")
    
    # TODO: Trigger background processing
    # background_tasks.add_task(process_submission, submission_id)
    
    response_data = BatchUploadResponse(
        batch_id=submission_id,
        test_id=test_id,
        submission_ids=[submission_id],
        total_submissions=1,
        status="pending",
        message=f"Submission uploaded successfully. {metadata['page_count']} pages detected. Processing will begin shortly."
    )
    
    return APIResponse(
        status=ResponseStatus.SUCCESS,
        message="Student submission uploaded successfully",
        data=response_data.dict()
    )


# ============================================================================
# File Info Endpoint (for validation before upload)
# ============================================================================

@router.post(
    "/validate",
    response_model=APIResponse,
    summary="Validate PDF Before Upload",
    description="""
    Validate a PDF file without actually uploading it.
    
    Use this to check if a file will be accepted before uploading.
    Returns file metadata if valid.
    """,
    tags=["Upload"]
)
async def validate_pdf(
    file: UploadFile = File(..., description="PDF file to validate"),
    upload_type: str = Form(
        ...,
        description="Type of upload (question_paper, answer_key, submission)"
    )
):
    """
    Validate PDF file without uploading
    
    Args:
        file: PDF file to validate
        upload_type: Type of upload (determines validation rules)
        
    Returns:
        APIResponse: Validation result and metadata
        
    Raises:
        HTTPException 400: Invalid file
    """
    print("\n" + "="*70)
    print(f"🔍 Validating PDF: {file.filename}")
    print(f"   Type: {upload_type}")
    print("="*70)
    
    # Read file contents
    contents = await file.read()
    
    # Validate content type
    if file.content_type != "application/pdf":
        raise HTTPException(
            status_code=400,
            detail=f"Only PDF files are allowed. Got: {file.content_type}"
        )
    
    # Set validation rules based on upload type
    if upload_type == "submission":
        max_pages = settings.MAX_PAGES_PER_STUDENT * 10
        max_size_mb = settings.MAX_FILE_SIZE_MB
    else:
        max_pages = 50
        max_size_mb = 20
    
    # Validate PDF
    is_valid, error_message = pdf_processor.validate_pdf(
        contents,
        max_size_mb=max_size_mb,
        max_pages=max_pages
    )
    
    if not is_valid:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid PDF: {error_message}"
        )
    
    # Get metadata
    metadata = pdf_processor.get_pdf_metadata(contents)
    
    print(f"✓ PDF validation passed")
    
    return APIResponse(
        status=ResponseStatus.SUCCESS,
        message="PDF is valid and ready for upload",
        data={
            "filename": file.filename,
            "page_count": metadata["page_count"],
            "file_size_mb": metadata["file_size_mb"],
            "is_valid": True
        }
    )


# ============================================================================
# Notes on Upload Routes Design
# ============================================================================

"""
Design Decisions:

1. Why separate endpoints for each upload type?
   - Different validation rules
   - Different S3 folders
   - Different processing workflows
   - Clearer API contract

2. Why use Form instead of JSON?
   - File uploads require multipart/form-data
   - Cannot mix JSON with file uploads
   - Form fields for metadata

3. Why return immediately instead of waiting for processing?
   - PDF processing can take time (especially large files)
   - Better UX: user gets immediate feedback
   - Processing happens in background
   - User can poll status endpoint

4. Why validate before upload?
   - Catch issues early
   - Save S3 storage costs
   - Better error messages
   - Avoid partial uploads

5. Why store metadata in database?
   - Quick access to file info
   - No need to download file to check pages
   - Useful for debugging
   - Can show in UI

Error Handling:

1. File too large:
   - Check before upload
   - Clear error message with limit
   - Suggest compression

2. Wrong format:
   - Check content type
   - Only accept PDF
   - Clear error message

3. Corrupted PDF:
   - Validation catches this
   - Ask for re-upload
   - Log error for debugging

4. Test not found:
   - Check before processing
   - Return 404
   - Ensure test exists

5. Missing question paper/answer key:
   - Check before accepting submissions
   - Return 400
   - Clear error message

Background Processing:

Currently TODOs (will implement in later phases):
- parse_question_paper: Extract questions using GPT-4 Vision
- parse_answer_key: Extract model answers
- process_submission: Full evaluation pipeline

These will be triggered using FastAPI's BackgroundTasks.
"""

