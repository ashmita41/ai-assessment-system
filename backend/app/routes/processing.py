"""
Processing API Routes

API endpoints for triggering and monitoring submission processing.
"""

from fastapi import APIRouter, HTTPException, BackgroundTasks, Query
from typing import Optional
from datetime import datetime

from app.database import get_collection
from app.schemas.db_schemas import COLLECTION_SUBMISSIONS
from app.services.evaluation_pipeline import get_evaluation_pipeline, ProcessingStatus
from app.models.common import APIResponse, ResponseStatus
from app.models.submission import ProcessingStatusResponse


router = APIRouter(
    prefix="/api/processing",
    tags=["Processing"]
)


async def process_submission_task(submission_id: str):
    """Background task to process submission"""
    pipeline = get_evaluation_pipeline()
    
    try:
        result = await pipeline.process_submission(submission_id)
        print(f"Processing completed for {submission_id}: {result['success']}")
    except Exception as e:
        print(f"Processing failed for {submission_id}: {e}")


@router.post("/submit/{submission_id}", response_model=APIResponse)
async def trigger_processing(
    submission_id: str,
    background_tasks: BackgroundTasks,
    force: bool = Query(False)
):
    """Trigger submission processing"""
    print(f"\nTrigger processing: {submission_id}, Force: {force}")
    
    submissions_coll = get_collection(COLLECTION_SUBMISSIONS)
    query = {"submission_id": submission_id}
    submission = submissions_coll.find_one(query)
    
    if not submission:
        raise HTTPException(status_code=404, detail="Submission not found")
    
    current_status = submission.get("processing_status", ProcessingStatus.PENDING)
    
    if current_status == ProcessingStatus.COMPLETED and not force:
        return APIResponse(
            status=ResponseStatus.SUCCESS,
            message="Already processed. Use force=true to reprocess.",
            data={"submission_id": submission_id, "status": current_status}
        )
    
    if current_status == ProcessingStatus.PROCESSING and not force:
        return APIResponse(
            status=ResponseStatus.SUCCESS,
            message="Already processing",
            data={"submission_id": submission_id, "status": current_status}
        )
    
    if force:
        submissions_coll.update_one(
            {"submission_id": submission_id},
            {"$set": {
                "processing_status": ProcessingStatus.PENDING,
                "updated_at": datetime.utcnow()
            }}
        )
    
    background_tasks.add_task(process_submission_task, submission_id)
    
    return APIResponse(
        status=ResponseStatus.SUCCESS,
        message="Processing started",
        data={"submission_id": submission_id, "status": "processing"}
    )


@router.get("/status/{submission_id}", response_model=ProcessingStatusResponse)
async def get_processing_status(submission_id: str):
    """Check processing status"""
    submissions_coll = get_collection(COLLECTION_SUBMISSIONS)
    submission = submissions_coll.find_one({"submission_id": submission_id})
    
    if not submission:
        raise HTTPException(status_code=404, detail="Submission not found")
    
    internal_status = submission.get("processing_status", ProcessingStatus.PENDING)
    message = submission.get("status_message", "")
    
    # Map detailed internal statuses to API-friendly statuses
    # Internal statuses: pending, processing, metadata_extracted, answers_extracted, aligned, evaluated, completed, failed
    # API statuses: pending, processing, completed, failed, manual_review
    status_mapping = {
        ProcessingStatus.PENDING: "pending",
        ProcessingStatus.PROCESSING: "processing",
        ProcessingStatus.METADATA_EXTRACTED: "processing",  # Still processing
        ProcessingStatus.ANSWERS_EXTRACTED: "processing",   # Still processing
        ProcessingStatus.ALIGNED: "processing",              # Still processing
        "evaluated": "processing",                           # Still processing
        ProcessingStatus.COMPLETED: "completed",
        ProcessingStatus.FAILED: "failed",
    }
    
    # Get API-friendly status
    api_status = status_mapping.get(internal_status, "processing")
    
    # Calculate progress based on internal status
    status_progress = {
        ProcessingStatus.PENDING: 0,
        ProcessingStatus.PROCESSING: 10,
        ProcessingStatus.METADATA_EXTRACTED: 40,
        ProcessingStatus.ANSWERS_EXTRACTED: 70,
        ProcessingStatus.ALIGNED: 90,
        "evaluated": 95,
        ProcessingStatus.COMPLETED: 100,
        ProcessingStatus.FAILED: 0
    }
    
    return ProcessingStatusResponse(
        submission_id=submission_id,
        status=api_status,  # Use mapped API status
        progress=status_progress.get(internal_status, 50),  # Use internal status for progress
        message=message,
        error_message=submission.get("error_message"),
        student_id=submission.get("student_id"),
        updated_at=submission.get("updated_at"),
        processed_at=submission.get("processed_at")
    )


@router.post("/reprocess/{submission_id}", response_model=APIResponse)
async def reprocess_submission(
    submission_id: str,
    background_tasks: BackgroundTasks
):
    """Reprocess a submission"""
    return await trigger_processing(submission_id, background_tasks, force=True)


@router.get("/results/{submission_id}", response_model=APIResponse)
async def get_processing_results(submission_id: str):
    """Get processing results"""
    submissions_coll = get_collection(COLLECTION_SUBMISSIONS)
    submission = submissions_coll.find_one({"submission_id": submission_id})
    
    if not submission:
        raise HTTPException(status_code=404, detail="Submission not found")
    
    status = submission.get("processing_status", ProcessingStatus.PENDING)
    
    if status != ProcessingStatus.COMPLETED:
        raise HTTPException(
            status_code=400,
            detail=f"Processing not completed. Status: {status}"
        )
    
    results = {
        "submission_id": submission_id,
        "test_id": submission.get("test_id"),
        "student_id": submission.get("student_id"),
        "status": status,
        "extracted_answers": submission.get("extracted_answers", []),
        "quality_issues": submission.get("quality_issues", []),
        "processing_metadata": submission.get("processing_metadata", {}),
        "processed_at": submission.get("processed_at")
    }
    
    return APIResponse(
        status=ResponseStatus.SUCCESS,
        message="Results retrieved",
        data=results
    )


@router.get("/stats", response_model=APIResponse)
async def get_processing_stats():
    """Get processing statistics"""
    submissions_coll = get_collection(COLLECTION_SUBMISSIONS)
    
    statuses = [
        ProcessingStatus.PENDING,
        ProcessingStatus.PROCESSING,
        ProcessingStatus.COMPLETED,
        ProcessingStatus.FAILED
    ]
    
    status_counts = {}
    for status in statuses:
        status_counts[status] = submissions_coll.count_documents({"processing_status": status})
    
    total = sum(status_counts.values())
    completed = status_counts.get(ProcessingStatus.COMPLETED, 0)
    failed = status_counts.get(ProcessingStatus.FAILED, 0)
    processed_total = completed + failed
    success_rate = (completed / processed_total * 100) if processed_total > 0 else 0
    
    stats = {
        "total_submissions": total,
        "status_breakdown": status_counts,
        "success_rate": round(success_rate, 2),
        "completed": completed,
        "failed": failed
    }
    
    return APIResponse(status=ResponseStatus.SUCCESS, message="Stats retrieved", data=stats)

