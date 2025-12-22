"""
Student API Routes - FastAPI endpoints for student operations

This module provides REST API endpoints for:
- Test result viewing with detailed feedback
- Answer-level detail access
- Performance history tracking
- Anonymous peer comparison
- Personalized improvement suggestions
- Available tests listing

All endpoints return consistent APIResponse format with proper error handling.

Author: AI Assessment System
Date: December 22, 2025
"""

from typing import Optional
from fastapi import APIRouter, HTTPException, Query, Path
from datetime import datetime

from app.models.common import SuccessResponse, ResponseStatus
from app.services.student_service import StudentService

# Create router
router = APIRouter(prefix="/api/student", tags=["student"])

# Initialize service
student_service = StudentService()

print("✓ Student API routes registered")


# ============================================================================
# Test Result Endpoints
# ============================================================================

@router.get("/result/{test_id}", response_model=SuccessResponse)
async def get_test_result(
    test_id: str = Path(..., description="Test ID to retrieve result for"),
    student_id: str = Query(..., description="Student ID requesting result")
):
    """
    Get complete test result for a student
    
    Returns detailed result with all answers and feedback.
    
    **What's Included:**
    - Total score and percentage
    - Pass/fail status
    - Answer-by-answer feedback
    - Key points matched and missed
    - Model answers for learning
    
    **Use Case:**
    Student views their test result after evaluation is complete.
    
    **Example:**
    ```bash
    curl "http://localhost:8000/api/student/result/test_science_2024?student_id=student_001"
    ```
    """
    try:
        print(f"\n{'='*70}")
        print(f"📊 GET /api/student/result/{test_id}")
        print(f"Student: {student_id}")
        print(f"{'='*70}")
        
        result = await student_service.get_student_result(
            student_id=student_id,
            test_id=test_id
        )
        
        return SuccessResponse(
            status=ResponseStatus.SUCCESS,
            message=f"Result retrieved: {result['percentage']:.1f}%",
            data=result
        )
        
    except ValueError as e:
        print(f"❌ Error: {str(e)}")
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# Answer Detail Endpoint
# ============================================================================

@router.get("/answer/{evaluation_id}/{question_number}", response_model=SuccessResponse)
async def get_answer_detail(
    evaluation_id: str = Path(..., description="Evaluation ID"),
    question_number: int = Path(..., description="Question number", ge=1),
    student_id: str = Query(..., description="Student ID for verification")
):
    """
    Get detailed feedback for a specific answer
    
    Provides in-depth view of one answer for learning purposes.
    
    **What's Included:**
    - Student's answer
    - Score and feedback
    - Key points matched/missed
    - Model answer
    - Confidence level
    
    **Use Case:**
    Student wants to understand why they got a particular score on a question.
    
    **Example:**
    ```bash
    curl "http://localhost:8000/api/student/answer/eval_123/1?student_id=student_001"
    ```
    """
    try:
        print(f"\n📝 GET /api/student/answer/{evaluation_id}/{question_number}")
        
        result = await student_service.get_answer_detail(
            student_id=student_id,
            evaluation_id=evaluation_id,
            question_number=question_number
        )
        
        return SuccessResponse(
            status=ResponseStatus.SUCCESS,
            message=f"Answer detail retrieved for Q{question_number}",
            data=result
        )
        
    except ValueError as e:
        print(f"❌ Error: {str(e)}")
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# Performance History Endpoint
# ============================================================================

@router.get("/history", response_model=SuccessResponse)
async def get_performance_history(
    student_id: str = Query(..., description="Student ID"),
    limit: int = Query(10, ge=1, le=50, description="Number of recent tests to return")
):
    """
    Get student's performance history across all tests
    
    Shows progress over time with trends and statistics.
    
    **What's Included:**
    - All tests taken
    - Overall average, highest, lowest scores
    - Performance trend (improving/stable/declining)
    - Performance level classification
    - Recent test summaries
    
    **Use Case:**
    Student reviews their progress over time.
    
    **Example:**
    ```bash
    curl "http://localhost:8000/api/student/history?student_id=student_001&limit=10"
    ```
    """
    try:
        print(f"\n📈 GET /api/student/history")
        print(f"Student: {student_id}")
        
        result = await student_service.get_performance_history(
            student_id=student_id,
            limit=limit
        )
        
        return SuccessResponse(
            status=ResponseStatus.SUCCESS,
            message=f"Performance history retrieved: {result['tests_taken']} tests",
            data=result
        )
        
    except ValueError as e:
        print(f"❌ Error: {str(e)}")
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# Peer Comparison Endpoint
# ============================================================================

@router.get("/comparison/{test_id}", response_model=SuccessResponse)
async def get_peer_comparison(
    test_id: str = Path(..., description="Test ID to compare"),
    student_id: str = Query(..., description="Student ID")
):
    """
    Get anonymous peer comparison for a test
    
    Shows how student performed relative to class without revealing names.
    
    **What's Included:**
    - Student's score and percentage
    - Class average, median, highest, lowest (anonymous)
    - Percentile ranking
    - Performance level vs class
    - Score distribution
    
    **Privacy:**
    All class data is anonymous - no student names or identifiable information.
    
    **Use Case:**
    Student wants to see how they did compared to their peers.
    
    **Example:**
    ```bash
    curl "http://localhost:8000/api/student/comparison/test_science_2024?student_id=student_001"
    ```
    """
    try:
        print(f"\n📊 GET /api/student/comparison/{test_id}")
        print(f"Student: {student_id}")
        
        result = await student_service.get_peer_comparison(
            student_id=student_id,
            test_id=test_id
        )
        
        return SuccessResponse(
            status=ResponseStatus.SUCCESS,
            message=f"Peer comparison: {result['percentile']}th percentile",
            data=result
        )
        
    except ValueError as e:
        print(f"❌ Error: {str(e)}")
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# Improvement Suggestions Endpoint
# ============================================================================

@router.get("/suggestions/{test_id}", response_model=SuccessResponse)
async def get_improvement_suggestions(
    test_id: str = Path(..., description="Test ID to analyze"),
    student_id: str = Query(..., description="Student ID")
):
    """
    Get personalized improvement suggestions
    
    Analyzes student's test performance and generates actionable recommendations.
    
    **What's Included:**
    - Overall performance assessment
    - Specific improvement suggestions
    - Identified strengths
    - Weak areas needing attention
    - Topics to focus on
    
    **How It Works:**
    - Analyzes questions with low scores
    - Identifies missed key concepts
    - Generates targeted study recommendations
    
    **Use Case:**
    Student wants guidance on what to study to improve.
    
    **Example:**
    ```bash
    curl "http://localhost:8000/api/student/suggestions/test_science_2024?student_id=student_001"
    ```
    """
    try:
        print(f"\n💡 GET /api/student/suggestions/{test_id}")
        print(f"Student: {student_id}")
        
        result = await student_service.generate_improvement_suggestions(
            student_id=student_id,
            test_id=test_id
        )
        
        return SuccessResponse(
            status=ResponseStatus.SUCCESS,
            message=f"Generated {len(result['suggestions'])} suggestions",
            data=result
        )
        
    except ValueError as e:
        print(f"❌ Error: {str(e)}")
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# Available Tests Endpoint
# ============================================================================

@router.get("/tests", response_model=SuccessResponse)
async def get_available_tests(
    student_id: str = Query(..., description="Student ID")
):
    """
    Get list of all tests available to student
    
    Shows completed tests with scores and pending tests.
    
    **What's Included:**
    - Completed tests with scores and dates
    - Pending tests to be taken
    - Test metadata (marks, questions)
    
    **Use Case:**
    Student dashboard showing all tests.
    
    **Example:**
    ```bash
    curl "http://localhost:8000/api/student/tests?student_id=student_001"
    ```
    """
    try:
        print(f"\n📚 GET /api/student/tests")
        print(f"Student: {student_id}")
        
        result = await student_service.get_available_tests(
            student_id=student_id
        )
        
        return SuccessResponse(
            status=ResponseStatus.SUCCESS,
            message=f"Found {result['total_tests']} tests ({result.get('completed_tests', []).__len__()} completed)",
            data=result
        )
        
    except ValueError as e:
        print(f"❌ Error: {str(e)}")
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# Health Check
# ============================================================================

@router.get("/health")
async def student_health_check():
    """
    Health check for student service
    
    Quick endpoint to verify student service is operational.
    """
    return {
        "status": "healthy",
        "service": "student",
        "timestamp": datetime.utcnow().isoformat()
    }

