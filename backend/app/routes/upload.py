"""
Upload API Routes

This module defines API endpoints for file uploads **and** upload-related
retrieval endpoints.

Upload endpoints:
1. Upload question paper PDF
2. Upload answer key PDF
3. Upload student submission PDF (combined or individual)
4. Validate PDF before upload

These upload endpoints handle:
- File validation (size, format, pages)
- PDF to image conversion
- S3 upload
- Database record creation
- Background processing triggers

Retrieval endpoints (new):
1. Get upload status for a specific test
2. List tests with their upload status
3. List submissions with optional filters

Why retrieval endpoints?
- Frontend needs to show:
  * Which tests have question papers / answer keys uploaded
  * How many submissions exist per test
  * Basic submission information (status, timestamps)
- Teacher dashboards can show pipeline progress without hitting
  lower-level collections directly.

Route Prefix: /api/upload
"""

from fastapi import APIRouter, UploadFile, File, HTTPException, BackgroundTasks, Form, Query
from typing import Optional, List, Dict, Any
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
from app.services.test_material_parser import get_test_material_parser
from app.services.evaluation_pipeline import get_evaluation_pipeline
from app.utils.s3_handler import upload_file_to_s3, get_content_type
from datetime import datetime


# ============================================================================
# Router Setup
# ============================================================================

router = APIRouter()
settings = get_settings()
pdf_processor = get_pdf_processor()
test_material_parser = get_test_material_parser()
evaluation_pipeline = get_evaluation_pipeline()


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
    
    # Trigger background processing to parse questions
    # This will extract question structure and calculate total marks
    if background_tasks:
        background_tasks.add_task(
            test_material_parser.parse_question_paper,
            test_id,
            s3_url
        )
        print(f"✓ Background parsing task queued for test {test_id}")
    
    response_data = QuestionPaperUploadResponse(
        test_id=test_id,
        question_paper_s3_url=s3_url,
        status="uploaded",
        message=f"Question paper uploaded successfully. {metadata['page_count']} pages detected. Parsing in progress..."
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
    
    # Trigger background processing to parse answer key
    # This will extract model answers for evaluation
    if background_tasks:
        background_tasks.add_task(
            test_material_parser.parse_answer_key,
            test_id,
            s3_url
        )
        print(f"✓ Background parsing task queued for test {test_id}")
    
    response_data = AnswerKeyUploadResponse(
        test_id=test_id,
        answer_key_s3_url=s3_url,
        status="uploaded",
        message=f"Answer key uploaded successfully. {metadata['page_count']} pages detected. Parsing in progress..."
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
    has_qp = test.get("question_paper_s3_url")
    has_ak = test.get("answer_key_s3_url")
    
    if not has_qp:
        raise HTTPException(
            status_code=400,
            detail="Test must have a question paper before accepting submissions"
        )
    
    if not has_ak:
        raise HTTPException(
            status_code=400,
            detail="Test must have an answer key before accepting submissions"
        )
    
    # Check if question structure and answer key data are parsed
    # If not, trigger parsing first
    needs_qp_parsing = not test.get("question_structure")
    needs_ak_parsing = not test.get("answer_key_data")
    
    if needs_qp_parsing and background_tasks:
        print("  ⚠️  Question structure not parsed yet. Triggering parsing...")
        background_tasks.add_task(
            test_material_parser.parse_question_paper,
            test_id,
            has_qp
        )
    
    if needs_ak_parsing and background_tasks:
        print("  ⚠️  Answer key data not parsed yet. Triggering parsing...")
        background_tasks.add_task(
            test_material_parser.parse_answer_key,
            test_id,
            has_ak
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
    
    # Trigger background processing and evaluation
    # This will:
    # 1. Extract student answers from PDF
    # 2. Evaluate with AI
    # 3. Generate scores and analytics
    if background_tasks:
        background_tasks.add_task(
            evaluation_pipeline.process_submission,
            submission_id
        )
        print(f"✓ Background evaluation task queued for submission {submission_id}")
    
    response_data = BatchUploadResponse(
        batch_id=submission_id,
        test_id=test_id,
        submission_ids=[submission_id],
        total_submissions=1,
        status="pending",
        message=f"Submission uploaded successfully. {metadata['page_count']} pages detected. Evaluation in progress..."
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
# Upload Retrieval Endpoints (NEW)
# ============================================================================

@router.get(
    "/status/{test_id}",
    response_model=APIResponse,
    summary="Get Upload Status For Test",
    description="""
    Retrieve upload status for a given test:
    - Whether question paper is uploaded
    - Whether answer key is uploaded
    - Submission statistics (counts per status)
    """,
    tags=["Upload"]
)
async def get_upload_status_for_test(test_id: str):
    """
    Get upload status for a specific test.
    
    This endpoint aggregates information from:
    - `tests` collection (question paper / answer key URLs)
    - `submissions` collection (submission counts per status)
    """
    tests_coll = get_collection(COLLECTION_TESTS)
    submissions_coll = get_collection(COLLECTION_SUBMISSIONS)

    test = tests_coll.find_one({"test_id": test_id})
    if not test:
        raise HTTPException(
            status_code=404,
            detail=f"Test not found: {test_id}"
        )

    # Question paper / answer key status
    qp_url = test.get("question_paper_s3_url")
    ak_url = test.get("answer_key_s3_url")

    question_paper_uploaded = bool(qp_url)
    answer_key_uploaded = bool(ak_url)

    # Basic metadata if available
    qp_meta = test.get("question_paper_metadata", {}) or {}
    ak_meta = test.get("answer_key_metadata", {}) or {}

    # Submission statistics for this test
    status_values = [
        "pending",
        "processing",
        "completed",
        "failed",
        "manual_review",
    ]
    status_counts: Dict[str, int] = {}
    total_submissions = 0
    for status in status_values:
        count = submissions_coll.count_documents(
            {"test_id": test_id, "processing_status": status}
        )
        status_counts[status] = count
        total_submissions += count

    # Last submission timestamp (if any)
    last_submission_doc = (
        submissions_coll.find({"test_id": test_id})
        .sort("submission_timestamp", -1)
        .limit(1)
    )
    last_submission_at = None
    for doc in last_submission_doc:
        last_submission_at = doc.get("submission_timestamp")

    data: Dict[str, Any] = {
        "test_id": test_id,
        "subject": test.get("subject"),
        "test_name": test.get("test_name"),
        "status": str(test.get("status", "")),
        "question_paper": {
            "uploaded": question_paper_uploaded,
            "s3_url": qp_url,
            "page_count": qp_meta.get("page_count"),
            "metadata": qp_meta,
        },
        "answer_key": {
            "uploaded": answer_key_uploaded,
            "s3_url": ak_url,
            "page_count": ak_meta.get("page_count"),
            "metadata": ak_meta,
        },
        "submissions": {
            "total": total_submissions,
            "status_breakdown": status_counts,
            "last_submission_at": last_submission_at,
        },
    }

    return APIResponse(
        status=ResponseStatus.SUCCESS,
        message="Upload status retrieved",
        data=data,
    )


@router.get(
    "/tests",
    response_model=APIResponse,
    summary="List Tests With Upload Status",
    description="""
    List all tests with their upload status:
    - Question paper uploaded?
    - Answer key uploaded?
    - Basic metadata (subject, name, timestamps)
    
    This is designed for teacher dashboards to quickly
    see which tests are fully configured.
    """,
    tags=["Upload"]
)
async def list_tests_with_upload_status(
    teacher_id: Optional[str] = Query(
        None,
        description="Filter by teacher_id (optional)",
    )
):
    """
    List tests with their upload status.
    
    Optional filter by `teacher_id`.
    """
    tests_coll = get_collection(COLLECTION_TESTS)

    query: Dict[str, Any] = {}
    if teacher_id:
        query["teacher_id"] = teacher_id

    cursor = tests_coll.find(query).sort("upload_timestamp", -1)

    items: List[Dict[str, Any]] = []
    for doc in cursor:
        qp_url = doc.get("question_paper_s3_url")
        ak_url = doc.get("answer_key_s3_url")

        item = {
            "test_id": doc.get("test_id"),
            "teacher_id": doc.get("teacher_id"),
            "subject": doc.get("subject"),
            "test_name": doc.get("test_name"),
            "status": str(doc.get("status", "")),
            "question_paper_uploaded": bool(qp_url),
            "answer_key_uploaded": bool(ak_url),
            "question_paper_s3_url": qp_url,
            "answer_key_s3_url": ak_url,
            "upload_timestamp": doc.get("upload_timestamp"),
            "updated_at": doc.get("updated_at"),
        }
        items.append(item)

    return APIResponse(
        status=ResponseStatus.SUCCESS,
        message=f"Retrieved {len(items)} tests",
        data={"items": items},
    )


@router.get(
    "/submissions",
    response_model=APIResponse,
    summary="List Submissions",
    description="""
    List submission records with optional filters:
    - By test_id
    - By processing_status
    
    Designed for teacher dashboards to show uploaded
    submissions and their processing status.
    """,
    tags=["Upload"]
)
async def list_submissions(
    test_id: Optional[str] = Query(
        None,
        description="Filter by test_id (optional)",
    ),
    status: Optional[str] = Query(
        None,
        description="Filter by processing_status (pending, processing, completed, failed, manual_review)",
    ),
    limit: int = Query(
        50,
        ge=1,
        le=200,
        description="Maximum number of submissions to return",
    ),
    offset: int = Query(
        0,
        ge=0,
        description="Pagination offset",
    ),
):
    """
    List submissions with optional filters.
    """
    submissions_coll = get_collection(COLLECTION_SUBMISSIONS)

    query: Dict[str, Any] = {}
    if test_id:
        query["test_id"] = test_id
    if status:
        query["processing_status"] = status

    cursor = (
        submissions_coll.find(query)
        .sort("submission_timestamp", -1)
        .skip(offset)
        .limit(limit)
    )

    items: List[Dict[str, Any]] = []
    for doc in cursor:
        metadata = doc.get("metadata", {}) or {}
        item = {
            "submission_id": doc.get("submission_id"),
            "test_id": doc.get("test_id"),
            "student_id": doc.get("student_id"),
            "processing_status": doc.get("processing_status"),
            "submission_timestamp": doc.get("submission_timestamp"),
            "processed_at": doc.get("processed_at"),
            "combined_pdf_s3_url": doc.get("combined_pdf_s3_url"),
            "page_count": metadata.get("page_count"),
            "file_size_mb": metadata.get("file_size_mb"),
            "notes": doc.get("notes"),
        }
        items.append(item)

    total = submissions_coll.count_documents(query)

    return APIResponse(
        status=ResponseStatus.SUCCESS,
        message=f"Retrieved {len(items)} submissions",
        data={"items": items, "total": total, "limit": limit, "offset": offset},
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

6. Why add retrieval endpoints here?
   - Frontend often needs upload-centric views:
     * Has this test been fully configured?
     * How many submissions are uploaded for this test?
   - Keeping upload-related reads close to upload writes
     makes the module cohesive and easier to reason about.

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

