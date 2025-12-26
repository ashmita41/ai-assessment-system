"""
Teacher API Routes - FastAPI endpoints for teacher operations

This module provides REST API endpoints for:
- Review queue management
- Score overrides (single and bulk)
- Class performance analytics
- Student performance reports
- Test statistics

All endpoints return consistent APIResponse format with proper error handling.

Author: Saathi AI Team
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
# Evaluations Endpoints (formerly Review Queue)
# ============================================================================

@router.get("/evaluation-results/{submission_id}", response_model=SuccessResponse)
async def get_evaluation_results(submission_id: str):
    """
    Get evaluation results for a specific submission
    
    Returns complete evaluation data including:
    - All answer evaluations
    - Flagged answers that need review
    - Total scores and percentages
    - Cheating risk assessment
    - Student metadata (name, roll number, class)
    """
    try:
        from app.database import get_collection
        from app.schemas.db_schemas import COLLECTION_EVALUATIONS, COLLECTION_SUBMISSIONS, COLLECTION_STUDENTS
        
        print(f"\n{'='*70}")
        print(f"📊 GET /api/teacher/evaluation-results/{submission_id}")
        print(f"{'='*70}")
        
        evaluations_coll = get_collection(COLLECTION_EVALUATIONS)
        submissions_coll = get_collection(COLLECTION_SUBMISSIONS)
        students_coll = get_collection(COLLECTION_STUDENTS)
        
        # Get evaluation data
        evaluation = evaluations_coll.find_one({"submission_id": submission_id})
        
        if not evaluation:
            raise HTTPException(
                status_code=404,
                detail=f"No evaluation found for submission: {submission_id}"
            )
        
        # Get submission data for student info
        submission = submissions_coll.find_one({"submission_id": submission_id})
        
        # Clean MongoDB _id
        if "_id" in evaluation:
            evaluation["_id"] = str(evaluation["_id"])
        
        # Add student info if available
        if submission:
            student_id = submission.get("student_id")
            evaluation["student_id"] = student_id
            
            # Get student details from students collection
            if student_id:
                student = students_coll.find_one({"student_id": student_id})
                if student:
                    evaluation["student_name"] = student.get("name")
                    evaluation["student_roll_number"] = student.get("roll_number")
                    evaluation["student_class"] = student.get("class_section")
            
            # Also check processing metadata for extracted info
            if not evaluation.get("student_name"):
                metadata = submission.get("processing_metadata", {})
                evaluation["student_name"] = metadata.get("student_name")
        
        return SuccessResponse(
            status=ResponseStatus.SUCCESS,
            message="Evaluation results retrieved successfully",
            data=evaluation
        )
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/submission-students/{submission_id}", response_model=SuccessResponse)
async def get_submission_students(submission_id: str):
    """
    Get all students (child submissions) for a parent submission
    
    Returns list of students with their submission IDs, names, scores, and percentages.
    Useful for displaying student cards when a submission contains multiple students.
    
    **Use Case:**
    When a parent submission contains multiple students, get all child submissions
    to display them as cards for individual report card viewing.
    
    **Example:**
    ```bash
    curl http://localhost:8000/api/teacher/submission-students/sub_694b7b21a28ea10e42a13d65
    ```
    """
    try:
        from app.database import get_collection
        from app.schemas.db_schemas import COLLECTION_EVALUATIONS, COLLECTION_SUBMISSIONS, COLLECTION_STUDENTS
        
        print(f"\n{'='*70}")
        print(f"📊 GET /api/teacher/submission-students/{submission_id}")
        print(f"{'='*70}")
        
        submissions_coll = get_collection(COLLECTION_SUBMISSIONS)
        evaluations_coll = get_collection(COLLECTION_EVALUATIONS)
        students_coll = get_collection(COLLECTION_STUDENTS)
        
        # Get parent submission
        parent_submission = submissions_coll.find_one({"submission_id": submission_id})
        if not parent_submission:
            raise HTTPException(
                status_code=404,
                detail=f"Submission not found: {submission_id}"
            )
        
        # Check if this is a multi-student submission
        child_submission_ids = parent_submission.get("child_submissions", [])
        is_multi_student = parent_submission.get("is_multi_student", False)
        
        students_data = []
        
        # If multi-student, get all child submissions
        if is_multi_student and child_submission_ids:
            for child_submission_id in child_submission_ids:
                child_submission = submissions_coll.find_one({"submission_id": child_submission_id})
                if not child_submission:
                    continue
                
                student_id = child_submission.get("student_id")
                evaluation = evaluations_coll.find_one({"submission_id": child_submission_id})
                
                # Get student details
                student_name = None
                student_roll = None
                student_class = None
                
                if student_id:
                    student = students_coll.find_one({"student_id": student_id})
                    if student:
                        student_name = student.get("name")
                        student_roll = student.get("roll_number")
                        student_class = student.get("class_section")
                
                # Also check processing metadata
                if not student_name:
                    metadata = child_submission.get("processing_metadata", {})
                    student_name = metadata.get("student_name")
                    student_roll = metadata.get("roll_number")
                
                # Get scores from evaluation
                total_score = None
                max_marks = None
                percentage = None
                
                if evaluation:
                    total_score = evaluation.get("total_final_score") or evaluation.get("total_ai_score")
                    max_marks = evaluation.get("total_max_marks")
                    percentage = evaluation.get("percentage")
                
                # Also check submission for scores
                if total_score is None:
                    total_score = child_submission.get("ai_score")
                    max_marks = child_submission.get("max_marks")
                    percentage = child_submission.get("percentage")
                
                students_data.append({
                    "submission_id": child_submission_id,
                    "student_id": student_id,
                    "student_name": student_name or "Unknown",
                    "roll_number": student_roll or "N/A",
                    "class_section": student_class or "N/A",
                    "total_score": total_score or 0,
                    "max_marks": max_marks or 0,
                    "percentage": percentage or 0
                })
        else:
            # Single student submission - return parent submission info
            student_id = parent_submission.get("student_id")
            evaluation = evaluations_coll.find_one({"submission_id": submission_id})
            
            # Get student details
            student_name = None
            student_roll = None
            student_class = None
            
            if student_id:
                student = students_coll.find_one({"student_id": student_id})
                if student:
                    student_name = student.get("name")
                    student_roll = student.get("roll_number")
                    student_class = student.get("class_section")
            
            # Check processing metadata
            if not student_name:
                metadata = parent_submission.get("processing_metadata", {})
                student_name = metadata.get("student_name")
                student_roll = metadata.get("roll_number")
            
            # Get scores
            total_score = None
            max_marks = None
            percentage = None
            
            if evaluation:
                total_score = evaluation.get("total_final_score") or evaluation.get("total_ai_score")
                max_marks = evaluation.get("total_max_marks")
                percentage = evaluation.get("percentage")
            
            if total_score is None:
                total_score = parent_submission.get("ai_score")
                max_marks = parent_submission.get("max_marks")
                percentage = parent_submission.get("percentage")
            
            students_data.append({
                "submission_id": submission_id,
                "student_id": student_id,
                "student_name": student_name or "Unknown",
                "roll_number": student_roll or "N/A",
                "class_section": student_class or "N/A",
                "total_score": total_score or 0,
                "max_marks": max_marks or 0,
                "percentage": percentage or 0
            })
        
        return SuccessResponse(
            status=ResponseStatus.SUCCESS,
            message=f"Found {len(students_data)} student(s)",
            data={
                "students": students_data,
                "parent_submission_id": submission_id,
                "test_id": parent_submission.get("test_id"),
                "is_multi_student": is_multi_student
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/report-card/{submission_id}", response_model=SuccessResponse)
async def generate_report_card(submission_id: str):
    """
    Generate comprehensive report card with AI feedback
    
    Returns:
    - Student details (name, roll number, class)
    - Overall score and percentage
    - Question-wise performance with feedback
    - Comprehensive AI-generated feedback including:
      * Overall performance analysis
      * Strengths identified
      * Areas for improvement
      * Specific recommendations
      * Personalized encouragement
    """
    try:
        from app.database import get_collection
        from app.schemas.db_schemas import COLLECTION_EVALUATIONS, COLLECTION_SUBMISSIONS, COLLECTION_STUDENTS, COLLECTION_TESTS
        from app.services.gpt_vision_service import get_gpt_vision_service
        
        print(f"\n{'='*70}")
        print(f"📊 Generating Report Card for: {submission_id}")
        print(f"{'='*70}")
        
        evaluations_coll = get_collection(COLLECTION_EVALUATIONS)
        submissions_coll = get_collection(COLLECTION_SUBMISSIONS)
        students_coll = get_collection(COLLECTION_STUDENTS)
        tests_coll = get_collection(COLLECTION_TESTS)
        
        # Get all data
        evaluation = evaluations_coll.find_one({"submission_id": submission_id})
        if not evaluation:
            raise HTTPException(status_code=404, detail="Evaluation not found")
            
        submission = submissions_coll.find_one({"submission_id": submission_id})
        test = tests_coll.find_one({"test_id": evaluation.get("test_id")})
        
        # Get student info
        student_info = {}
        if submission and submission.get("student_id"):
            student = students_coll.find_one({"student_id": submission["student_id"]})
            if student:
                student_info = {
                    "name": student.get("name", "Unknown"),
                    "roll_number": student.get("roll_number", "N/A"),
                    "class_section": student.get("class_section", "N/A")
                }
        
        # Generate comprehensive feedback using GPT
        gpt_service = get_gpt_vision_service()
        
        feedback_prompt = f"""
You are an experienced teacher reviewing a student's test performance. Generate a comprehensive, encouraging, and constructive report.

Student: {student_info.get('name', 'Unknown')}
Class: {student_info.get('class_section', 'N/A')}
Subject: {test.get('subject', 'General') if test else 'General'}
Score: {evaluation.get('total_final_score', 0)}/{evaluation.get('total_max_marks', 0)} ({evaluation.get('percentage', 0)}%)

Question-wise Performance:
{chr(10).join([f"Q{ans['question_number']}: {ans['final_score']}/{ans['max_marks']} - {ans['ai_justification'][:100]}..." for ans in evaluation.get('answer_evaluations', [])])}

Generate a comprehensive report with these sections:

1. **Overall Performance**: Brief summary of the student's performance
2. **Strengths**: 2-3 specific strengths demonstrated
3. **Areas for Improvement**: 2-3 specific areas that need work
4. **Recommendations**: 3-4 actionable steps for improvement
5. **Encouragement**: Personalized motivational message

Be specific, constructive, and encouraging. Use the student's name. Keep it concise but meaningful.

Return as JSON:
{{
  "overall_performance": "...",
  "strengths": ["...", "..."],
  "areas_for_improvement": ["...", "..."],
  "recommendations": ["...", "..."],
  "encouragement": "..."
}}
"""
        
        # Use OpenAI client directly for text generation
        import openai
        import json
        import re
        from app.config import get_settings
        
        settings = get_settings()
        client = openai.AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
        
        response = await client.chat.completions.create(
            model=settings.GPT_MODEL,
            messages=[
                {
                    "role": "system",
                    "content": "You are an expert teacher providing comprehensive feedback on student performance."
                },
                {
                    "role": "user",
                    "content": feedback_prompt
                }
            ],
            temperature=0.7,
            max_tokens=1000
        )
        
        # Extract content from response
        content = response.choices[0].message.content
        
        # Strip markdown code blocks if present
        content = re.sub(r'^```json\s*', '', content)
        content = re.sub(r'\s*```$', '', content)
        
        comprehensive_feedback = json.loads(content)
        
        # Build report card
        report_card = {
            "submission_id": submission_id,
            "student": student_info,
            "test": {
                "test_id": evaluation.get("test_id"),
                "subject": test.get("subject") if test else "General",
                "test_name": test.get("test_name") if test else "Test",
                "total_marks": evaluation.get("total_max_marks", 0)
            },
            "performance": {
                "total_score": evaluation.get("total_final_score", 0),
                "total_max_marks": evaluation.get("total_max_marks", 0),
                "percentage": evaluation.get("percentage", 0),
                "status": "Pass" if evaluation.get("percentage", 0) >= 40 else "Needs Improvement"
            },
            "question_wise_analysis": [
                {
                    "question_number": ans["question_number"],
                    "question": ans["question_text"],
                    "score": ans["final_score"],
                    "max_marks": ans["max_marks"],
                    "percentage": (ans["final_score"] / ans["max_marks"] * 100) if ans["max_marks"] > 0 else 0,
                    "feedback": ans["ai_justification"],
                    "confidence": ans["confidence_level"]
                }
                for ans in evaluation.get("answer_evaluations", [])
            ],
            "comprehensive_feedback": comprehensive_feedback,
            "generated_at": datetime.utcnow().isoformat()
        }
        
        print(f"✓ Report card generated successfully")
        
        return SuccessResponse(
            status=ResponseStatus.SUCCESS,
            message="Report card generated successfully",
            data=report_card
        )
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/evaluations", response_model=SuccessResponse)
async def get_evaluations(
    test_id: Optional[str] = Query(None, description="Filter by test ID"),
    priority: Optional[str] = Query(
        None,
        description="Filter by priority (high/medium/low)",
        regex="^(high|medium/low)$"
    ),
    limit: int = Query(50, ge=1, le=100, description="Items per page"),
    offset: int = Query(0, ge=0, description="Pagination offset")
):
    """
    Get prioritized evaluations queue for teacher
    
    Returns answers that need teacher review, sorted by priority.
    
    **Priority Levels:**
    - HIGH: Low AI confidence or cheating flags
    - MEDIUM: Empty answers or borderline confidence
    - LOW: Optional quality check
    
    **Use Case:**
    Teacher logs in and sees all answers needing attention, sorted by urgency.
    
    **Example:**
    ```bash
    curl "http://localhost:8000/api/teacher/evaluations?priority=high&limit=10"
    ```
    """
    try:
        print(f"\n{'='*70}")
        print("📋 GET /api/teacher/evaluations")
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
        from app.database import get_collection
        from app.schemas.db_schemas import COLLECTION_TESTS, COLLECTION_SUBMISSIONS
        
        print(f"\n{'='*70}")
        print("📊 GET /api/teacher/stats/summary")
        print(f"{'='*70}")
        
        tests_coll = get_collection(COLLECTION_TESTS)
        submissions_coll = get_collection(COLLECTION_SUBMISSIONS)
        
        # Get evaluations queue counts
        evaluations_data = await teacher_service.get_review_queue(
            test_id=test_id,
            limit=1  # We only need counts
        )
        
        # Get total tests count
        test_query = {}
        if test_id:
            test_query["test_id"] = test_id
        total_tests = tests_coll.count_documents(test_query)
        
        # Get submissions count
        submission_query = {}
        if test_id:
            submission_query["test_id"] = test_id
        total_submissions = submissions_coll.count_documents(submission_query)
        
        # Calculate average score from completed submissions
        completed_submissions = list(submissions_coll.find(
            {**submission_query, "processing_status": "completed", "percentage": {"$exists": True}},
            {"percentage": 1}
        ).limit(100))
        
        average_score = None
        if completed_submissions:
            avg = sum(s.get("percentage", 0) for s in completed_submissions) / len(completed_submissions)
            average_score = round(avg, 1)
        
        summary = {
            "total_tests": total_tests,
            "pending_reviews": evaluations_data["total_items"],
            "total_submissions": total_submissions,
            "average_score": average_score,
            "high_priority": evaluations_data["high_priority"],
            "medium_priority": evaluations_data["medium_priority"],
            "low_priority": evaluations_data["low_priority"],
            "last_updated": datetime.utcnow().isoformat(),
            "test_filter": test_id
        }
        
        print(f"✓ Stats: {total_tests} tests, {total_submissions} submissions, {evaluations_data['total_items']} pending reviews")
        
        return SuccessResponse(
            status=ResponseStatus.SUCCESS,
            message="Dashboard statistics retrieved",
            data=summary
        )
        
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        import traceback
        traceback.print_exc()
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

