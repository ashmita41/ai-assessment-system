"""
Test Management API Routes

Endpoints for creating and listing tests so the frontend can:
- Create a new test (metadata only)
- List tests for dropdowns and selection

Collection: 'tests'
"""

from typing import List, Optional
from datetime import datetime

from fastapi import APIRouter, HTTPException, Body, Query

from app.database import get_collection, generate_unique_id, COLLECTION_TESTS
from app.models import APIResponse, ResponseStatus
from app.models.test import TestCreate, TestUpdate, TestResponse, TestSummary, TestStatus


router = APIRouter(
    prefix="/api/tests",
    tags=["Tests"],
)


def _map_test_doc_to_response(doc: dict) -> TestResponse:
    """
    Map MongoDB test document to TestResponse model.
    """
    return TestResponse(
        test_id=doc.get("test_id"),
        teacher_id=doc.get("teacher_id"),
        subject=doc.get("subject"),
        total_marks=doc.get("total_marks", 0),
        test_name=doc.get("test_name"),
        description=doc.get("description"),
        question_paper_s3_url=doc.get("question_paper_s3_url"),
        answer_key_s3_url=doc.get("answer_key_s3_url"),
        question_structure=doc.get("question_structure", []),
        answer_key_data=doc.get("answer_key_data", []),
        upload_timestamp=doc.get("upload_timestamp", datetime.utcnow()),
        status=doc.get("status", TestStatus.DRAFT),
    )


def _map_test_doc_to_summary(doc: dict) -> TestSummary:
    """
    Map MongoDB test document to TestSummary model.
    """
    question_structure = doc.get("question_structure", []) or []
    submission_count = doc.get("submission_count", 0)

    return TestSummary(
        test_id=doc.get("test_id"),
        subject=doc.get("subject", ""),
        test_name=doc.get("test_name"),
        total_marks=doc.get("total_marks", 0),
        question_count=len(question_structure),
        submission_count=submission_count,
        status=doc.get("status", TestStatus.DRAFT),
        upload_timestamp=doc.get("upload_timestamp", datetime.utcnow()),
    )


@router.post(
    "",
    response_model=APIResponse,
    summary="Create Test",
    description="""
    Create a new test/assessment (metadata only).

    This endpoint creates a test record in the 'tests' collection.
    Question paper and answer key PDFs are uploaded separately via
    the /api/upload/question-paper and /api/upload/answer-key endpoints.
    """,
)
async def create_test(payload: TestCreate = Body(...)):
    tests_coll = get_collection(COLLECTION_TESTS)

    # Generate unique test_id
    test_id = generate_unique_id("test_")

    now = datetime.utcnow()
    doc = {
        "test_id": test_id,
        "teacher_id": payload.teacher_id,
        "subject": payload.subject,
        "total_marks": payload.total_marks,
        "test_name": payload.test_name,
        "description": payload.description,
        "status": TestStatus.DRAFT,
        "question_paper_s3_url": None,
        "answer_key_s3_url": None,
        "question_structure": [],
        "answer_key_data": [],
        "upload_timestamp": now,
        "created_at": now,
        "updated_at": now,
    }

    tests_coll.insert_one(doc)

    response = _map_test_doc_to_response(doc)

    return APIResponse(
        status=ResponseStatus.SUCCESS,
        message="Test created successfully",
        data=response.dict(),
    )


@router.get(
    "",
    response_model=APIResponse,
    summary="List Tests",
    description="""
    List tests for dropdowns and selection.

    Optional filters:
    - teacher_id: only tests created by a specific teacher
    - status: filter by test status (draft/active/completed/archived)
    """,
)
async def list_tests(
    teacher_id: Optional[str] = Query(
        None,
        description="Filter by teacher ID",
    ),
    status: Optional[TestStatus] = Query(
        None,
        description="Filter by test status",
    ),
):
    tests_coll = get_collection(COLLECTION_TESTS)

    query: dict = {}
    if teacher_id:
        query["teacher_id"] = teacher_id
    if status:
        query["status"] = status

    cursor = tests_coll.find(query).sort("upload_timestamp", -1)

    items: List[dict] = []
    for doc in cursor:
        summary = _map_test_doc_to_summary(doc)
        items.append(summary.dict())

    return APIResponse(
        status=ResponseStatus.SUCCESS,
        message=f"Retrieved {len(items)} tests",
        data={"items": items},
    )


