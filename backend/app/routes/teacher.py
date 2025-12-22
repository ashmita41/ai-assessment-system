"""
Teacher API Routes - FastAPI endpoints for teacher operations

This module provides REST API endpoints for:
- Review queue management
- Score overrides (single and bulk)
- Class performance analytics
- Student performance reports
- Test statistics

All endpoints return consistent APIResponse format with proper error handling.

Author: AI Assessment System
Date: December 22, 2025
"""

from typing import Optional, List
from fastapi import APIRouter, HTTPException, Query, Body, Path
from datetime import datetime

from app.models.common import APIResponse, ResponseStatus, SuccessResponse
from app.models.teacher import (
    ReviewQueueResponse,
    ScoreOverride,
    ScoreOverrideResponse,
    BulkScoreOverride,
    ClassPerformanceResponse,
    StudentPerformanceResponse
)
from app.services.teacher_service import TeacherService

# Create router
router = APIRouter(prefix="/api/teacher", tags=["teacher"])

# Initialize service
teacher_service = TeacherService()

print("✓ Teacher API routes registered")


# ============================================================================
# Review Queue Endpoints
# ============================================================================

@router.get("/review-queue", response_model=SuccessResponse)
async def get_review_queue(
    test_id: Optional[str] = Query(None, description="Filter by test ID"),
    priority: Optional[str] = Query(
        None,
        description="Filter by priority (high/medium/low)",
        regex="^(high|medium|low)$"
    ),
    limit: int = Query(50, ge=1, le=100, description="Items per page"),
    offset: int = Query(0, ge=0, description="Pagination offset")
):
    """
    Get prioritized review queue for teacher
    
    Returns answers that need teacher review, sorted by priority.
    
    **Priority Levels:**
    - HIGH: Low AI confidence or cheating flags
    - MEDIUM: Empty answers or borderline confidence
    - LOW: Optional quality check
    
    **Use Case:**
    Teacher logs in and sees all answers needing attention, sorted by urgency.
    
    **Example:**
    ```bash
    curl "http://localhost:8000/api/teacher/review-queue?priority=high&limit=10"
    ```
    """
    try:
        print(f"\n{'='*70}")
        print("📋 GET /api/teacher/review-queue")
        print(f"{'='*70}")
        
        result = await teacher_service.get_review_queue(
            test_id=test_id,
            priority=priority,
            limit=limit,
            offset=offset
        )
        
        return SuccessResponse(
            status=ResponseStatus.SUCCESS,
            message=f"Retrieved {len(result['items'])} review items",
            data=result
        )
        
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# Score Override Endpoints
# ============================================================================

@router.post("/override-score", response_model=SuccessResponse)
async def override_answer_score(
    request: ScoreOverride = Body(
        ...,
        example={
            "evaluation_id": "eval_123",
            "question_number": 1,
            "new_score": 8.5,
            "teacher_comment": "Good explanation but missing key point",
            "teacher_id": "teacher_123",
            "override_reason": "partial_credit"
        }
    )
):
    """
    Override AI score for a single answer
    
    Allows teacher to change AI's evaluation with justification.
    
    **Process:**
    1. Validate evaluation exists
    2. Update score and add teacher comment
    3. Recalculate total score
    4. Update timestamps
    5. Remove from review queue
    
    **Example:**
    ```bash
    curl -X POST http://localhost:8000/api/teacher/override-score \
      -H "Content-Type: application/json" \
      -d '{
        "evaluation_id": "eval_123",
        "question_number": 1,
        "new_score": 8.5,
        "teacher_comment": "Excellent answer!",
        "teacher_id": "teacher_123"
      }'
    ```
    """
    try:
        print(f"\n{'='*70}")
        print("⚡ POST /api/teacher/override-score")
        print(f"{'='*70}")
        print(f"Evaluation: {request.evaluation_id}")
        print(f"Question: {request.question_number}")
        print(f"New Score: {request.new_score}")
        
        result = await teacher_service.override_answer_score(
            evaluation_id=request.evaluation_id,
            question_number=request.question_number,
            new_score=request.new_score,
            teacher_comment=request.teacher_comment,
            teacher_id=request.teacher_id,
            override_reason=request.override_reason
        )
        
        return SuccessResponse(
            status=ResponseStatus.SUCCESS,
            message="Score successfully overridden",
            data=result
        )
        
    except ValueError as e:
        print(f"❌ Validation Error: {str(e)}")
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/bulk-override", response_model=SuccessResponse)
async def bulk_override_scores(
    request: BulkScoreOverride = Body(
        ...,
        example={
            "evaluation_id": "eval_123",
            "teacher_id": "teacher_123",
            "overrides": [
                {
                    "question_number": 1,
                    "new_score": 8.5,
                    "comment": "Good work",
                    "reason": "partial_credit"
                },
                {
                    "question_number": 2,
                    "new_score": 10.0,
                    "comment": "Perfect!",
                    "reason": "full_credit"
                }
            ]
        }
    )
):
    """
    Override multiple scores in one request
    
    More efficient than individual overrides when reviewing entire submission.
    
    **Use Case:**
    Teacher reviews entire submission and corrects multiple AI evaluations at once.
    
    **Example:**
    ```bash
    curl -X POST http://localhost:8000/api/teacher/bulk-override \
      -H "Content-Type: application/json" \
      -d '{
        "evaluation_id": "eval_123",
        "teacher_id": "teacher_123",
        "overrides": [
          {"question_number": 1, "new_score": 8, "comment": "Good"},
          {"question_number": 2, "new_score": 9, "comment": "Excellent"}
        ]
      }'
    ```
    """
    try:
        print(f"\n{'='*70}")
        print("⚡ POST /api/teacher/bulk-override")
        print(f"{'='*70}")
        
        result = await teacher_service.bulk_override_scores(
            evaluation_id=request.evaluation_id,
            teacher_id=request.teacher_id,
            overrides=[o.dict() for o in request.overrides]
        )
        
        return SuccessResponse(
            status=ResponseStatus.SUCCESS,
            message=f"Bulk override completed: {result['successful']} successful, {result['failed']} failed",
            data=result
        )
        
    except ValueError as e:
        print(f"❌ Validation Error: {str(e)}")
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# Analytics Endpoints
# ============================================================================

@router.get("/class-performance/{test_id}", response_model=SuccessResponse)
async def get_class_performance(
    test_id: str = Path(..., description="Test ID to analyze")
):
    """
    Get class-wide performance analytics for a test
    
    Provides comprehensive statistics:
    - Overall class performance
    - Score distribution
    - Pass/fail rates
    - Per-question difficulty analysis
    - Common mistakes identification
    
    **Use Case:**
    Teacher wants to see how the entire class performed on a test.
    
    **Example:**
    ```bash
    curl http://localhost:8000/api/teacher/class-performance/test_class5_science_2024
    ```
    """
    try:
        print(f"\n{'='*70}")
        print(f"📊 GET /api/teacher/class-performance/{test_id}")
        print(f"{'='*70}")
        
        result = await teacher_service.calculate_class_performance(test_id=test_id)
        
        return SuccessResponse(
            status=ResponseStatus.SUCCESS,
            message=f"Class performance calculated for {result['total_students']} students",
            data=result
        )
        
    except ValueError as e:
        print(f"❌ Validation Error: {str(e)}")
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/student-performance/{student_id}", response_model=SuccessResponse)
async def get_student_performance(
    student_id: str = Path(..., description="Student ID to analyze"),
    test_id: Optional[str] = Query(None, description="Filter by specific test"),
    limit: int = Query(10, ge=1, le=50, description="Number of recent tests")
):
    """
    Get individual student's performance history
    
    Provides:
    - Overall performance metrics
    - Trend analysis (improving/declining/stable)
    - Recent test results
    - Strong/weak topic identification
    
    **Use Case:**
    Teacher wants to track a specific student's progress over time.
    
    **Example:**
    ```bash
    curl "http://localhost:8000/api/teacher/student-performance/student_001?limit=10"
    ```
    """
    try:
        print(f"\n{'='*70}")
        print(f"📈 GET /api/teacher/student-performance/{student_id}")
        print(f"{'='*70}")
        
        result = await teacher_service.get_student_performance(
            student_id=student_id,
            test_id=test_id,
            limit=limit
        )
        
        return SuccessResponse(
            status=ResponseStatus.SUCCESS,
            message=f"Student performance retrieved: {result['tests_taken']} tests analyzed",
            data=result
        )
        
    except ValueError as e:
        print(f"❌ Validation Error: {str(e)}")
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# Statistics Endpoints
# ============================================================================

@router.get("/stats/summary", response_model=SuccessResponse)
async def get_teacher_dashboard_stats(
    test_id: Optional[str] = Query(None, description="Filter by test")
):
    """
    Get summary statistics for teacher dashboard
    
    Returns high-level metrics:
    - Total items in review queue
    - Items by priority
    - Recent activity
    - Pending approvals
    
    **Use Case:**
    Display overview on teacher's dashboard homepage.
    
    **Example:**
    ```bash
    curl http://localhost:8000/api/teacher/stats/summary
    ```
    """
    try:
        print(f"\n{'='*70}")
        print("📊 GET /api/teacher/stats/summary")
        print(f"{'='*70}")
        
        # Get review queue counts
        review_data = await teacher_service.get_review_queue(
            test_id=test_id,
            limit=1  # We only need counts
        )
        
        summary = {
            "total_review_items": review_data["total_items"],
            "high_priority": review_data["high_priority"],
            "medium_priority": review_data["medium_priority"],
            "low_priority": review_data["low_priority"],
            "last_updated": datetime.utcnow().isoformat(),
            "test_filter": test_id
        }
        
        return SuccessResponse(
            status=ResponseStatus.SUCCESS,
            message="Dashboard statistics retrieved",
            data=summary
        )
        
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# Health Check
# ============================================================================

@router.get("/health")
async def teacher_health_check():
    """
    Health check for teacher service
    
    Quick endpoint to verify teacher service is operational.
    """
    return {
        "status": "healthy",
        "service": "teacher",
        "timestamp": datetime.utcnow().isoformat()
    }

