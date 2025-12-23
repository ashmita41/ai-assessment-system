# Phase 7: Teacher APIs - Implementation Plan

## 🎯 Overview

**Phase**: 7 of 12  
**Branch**: `feature/teacher-apis`  
**Status**: Planning  
**Dependencies**: Phase 6 (AI Evaluation Engine) ✅

### Purpose
Implement teacher-facing APIs for reviewing AI evaluations, overriding scores, and viewing class analytics.

### Key Objectives
1. ✅ Create review endpoints for flagged answers
2. ✅ Implement score override functionality
3. ✅ Build class analytics endpoints
4. ✅ Add bulk operations for efficiency

---

## 📊 What We're Building

### API Endpoints to Create

#### 1. Review Endpoints
- `GET /api/teacher/review-queue` - Get questions needing review
- `GET /api/teacher/evaluation/{evaluation_id}` - Get evaluation details
- `GET /api/teacher/submission/{submission_id}/details` - Full submission details

#### 2. Override Endpoints
- `POST /api/teacher/override-score` - Override single answer score
- `POST /api/teacher/bulk-override` - Override multiple scores at once
- `POST /api/teacher/approve-evaluation` - Approve AI scores
- `POST /api/teacher/reject-evaluation` - Reject and require manual review

#### 3. Analytics Endpoints
- `GET /api/teacher/class-performance/{test_id}` - Class-wide statistics
- `GET /api/teacher/student-performance/{student_id}` - Student history
- `GET /api/teacher/question-analytics/{test_id}` - Per-question difficulty

---

## 🏗️ Implementation Steps

### Step 7.1: Create Teacher Routes

**File**: `backend/app/routes/teacher.py`

**What it does**:
- All teacher-facing API endpoints
- Review queue management
- Score override handling
- Analytics data retrieval

**Key Routes**:
```python
router = APIRouter(prefix="/api/teacher", tags=["teacher"])

@router.get("/review-queue")
async def get_review_queue(
    test_id: Optional[str] = None,
    priority: Optional[str] = None  # high, medium, low
) -> ReviewQueueResponse

@router.get("/evaluation/{evaluation_id}")
async def get_evaluation_details(
    evaluation_id: str
) -> EvaluationDetailsResponse

@router.post("/override-score")
async def override_score(
    data: ScoreOverride
) -> SuccessResponse

@router.post("/bulk-override")
async def bulk_override(
    data: BulkScoreOverride
) -> BulkOverrideResponse

@router.get("/class-performance/{test_id}")
async def get_class_performance(
    test_id: str
) -> ClassPerformanceResponse
```

---

### Step 7.2: Create Teacher Service

**File**: `backend/app/services/teacher_service.py`

**What it does**:
- Business logic for teacher operations
- Review queue generation
- Score override processing
- Analytics calculations

**Key Methods**:
```python
class TeacherService:
    async def get_review_queue(
        test_id: Optional[str] = None,
        priority: Optional[str] = None
    ) -> List[ReviewItem]
    
    async def override_answer_score(
        evaluation_id: str,
        question_number: int,
        new_score: float,
        teacher_comment: str,
        teacher_id: str
    ) -> EvaluationResult
    
    async def calculate_class_analytics(
        test_id: str
    ) -> ClassAnalytics
```

---

### Step 7.3: Add Teacher Models

**File**: `backend/app/models/teacher.py`

**What it defines**:
- Request/response models for teacher endpoints
- Review queue items
- Override requests
- Analytics responses

**Key Models**:
```python
class ScoreOverride(BaseModel):
    evaluation_id: str
    question_number: int
    new_score: float
    teacher_comment: str
    teacher_id: str

class ReviewQueueItem(BaseModel):
    submission_id: str
    evaluation_id: str
    student_name: str
    question_number: int
    question_text: str
    student_answer: str
    ai_score: float
    ai_justification: str
    confidence_level: str
    priority: str  # high, medium, low

class ClassPerformance(BaseModel):
    test_id: str
    total_students: int
    average_score: float
    highest_score: float
    lowest_score: float
    pass_rate: float
    question_statistics: List[QuestionStats]
```

---

### Step 7.4: Update Evaluation Model

**File**: `backend/app/schemas/db_schemas.py`

**What to add**:
- Teacher review fields in evaluations collection
- Audit trail for score changes

**Schema Updates**:
```javascript
// evaluations collection
{
  "answer_evaluations": [
    {
      // ... existing fields ...
      
      // Teacher Review (Phase 7)
      "teacher_score": 4.5,
      "teacher_comment": "Good answer but missed one point",
      "teacher_id": "teacher_abc123",
      "teacher_reviewed_at": "2025-12-22T12:00:00Z",
      "override_reason": "Student explained concept well",
      
      // Final score now considers override
      "final_score": 4.5  // teacher_score if set, else ai_score
    }
  ],
  
  // Overall review status
  "review_status": "completed",  // pending, in_progress, completed
  "reviewed_by": "teacher_abc123",
  "reviewed_at": "2025-12-22T12:00:00Z",
  "total_final_score": 45.0  // Updated after teacher review
}
```

---

## 📋 Detailed Endpoints

### 1. GET /api/teacher/review-queue

**Purpose**: Get all evaluations needing teacher review

**Query Parameters**:
- `test_id` (optional): Filter by specific test
- `priority` (optional): high/medium/low
- `limit` (optional): Number of items
- `offset` (optional): Pagination

**Response**:
```json
{
  "status": "success",
  "data": {
    "total_items": 25,
    "items": [
      {
        "submission_id": "sub_123",
        "evaluation_id": "eval_123",
        "student_name": "Ankita Gupta",
        "question_number": 2,
        "question_text": "Describe the water cycle",
        "student_answer": "",
        "model_answer": "Water evaporates...",
        "ai_score": 0,
        "max_marks": 5,
        "ai_confidence": 0.3,
        "confidence_level": "low",
        "priority": "high",
        "cheating_flags": ["empty_response"]
      }
    ]
  }
}
```

---

### 2. POST /api/teacher/override-score

**Purpose**: Override AI score for a single answer

**Request Body**:
```json
{
  "evaluation_id": "eval_123",
  "question_number": 2,
  "new_score": 3.0,
  "teacher_comment": "Student explained verbally, partial credit given",
  "teacher_id": "teacher_abc"
}
```

**What it does**:
1. Validates teacher_id and evaluation_id
2. Updates answer_evaluation for that question
3. Recalculates total_final_score
4. Updates review_status if all questions reviewed
5. Creates audit log entry

**Response**:
```json
{
  "status": "success",
  "message": "Score updated successfully",
  "data": {
    "evaluation_id": "eval_123",
    "question_number": 2,
    "old_score": 0,
    "new_score": 3.0,
    "total_score_before": 18.0,
    "total_score_after": 21.0,
    "percentage_before": 36.0,
    "percentage_after": 42.0
  }
}
```

---

### 3. POST /api/teacher/bulk-override

**Purpose**: Override multiple scores at once

**Request Body**:
```json
{
  "evaluation_id": "eval_123",
  "teacher_id": "teacher_abc",
  "overrides": [
    {
      "question_number": 2,
      "new_score": 3.0,
      "comment": "Partial credit"
    },
    {
      "question_number": 5,
      "new_score": 4.5,
      "comment": "Good answer"
    }
  ]
}
```

**Response**:
```json
{
  "status": "success",
  "message": "2 scores updated successfully",
  "data": {
    "successful": 2,
    "failed": 0,
    "total_score": 25.5,
    "percentage": 51.0
  }
}
```

---

### 4. GET /api/teacher/class-performance/{test_id}

**Purpose**: Get overall class statistics for a test

**Response**:
```json
{
  "status": "success",
  "data": {
    "test_id": "Class_5_Science_Test",
    "test_name": "Class 5 Science Test",
    "total_students": 30,
    "submitted": 28,
    "pending": 2,
    "average_score": 38.5,
    "average_percentage": 77.0,
    "highest_score": 48.0,
    "lowest_score": 22.0,
    "median_score": 39.0,
    "pass_rate": 85.7,
    "score_distribution": {
      "90-100": 5,
      "80-89": 8,
      "70-79": 10,
      "60-69": 3,
      "50-59": 2,
      "below_50": 0
    },
    "question_statistics": [
      {
        "question_number": 1,
        "question_text": "What is photosynthesis?",
        "max_marks": 5,
        "average_score": 4.2,
        "difficulty": "easy",
        "fully_correct": 18,
        "partially_correct": 8,
        "incorrect": 2
      }
    ]
  }
}
```

---

### 5. GET /api/teacher/student-performance/{student_id}

**Purpose**: Get individual student's performance history

**Query Parameters**:
- `test_id` (optional): Filter by test
- `limit` (optional): Number of records

**Response**:
```json
{
  "status": "success",
  "data": {
    "student_id": "bd25bd4e-f7fb-47",
    "student_name": "Ankita Gupta",
    "roll_number": "3",
    "class_section": "6th",
    "tests_taken": 5,
    "average_percentage": 72.5,
    "highest_percentage": 85.0,
    "lowest_percentage": 36.0,
    "trend": "improving",
    "recent_tests": [
      {
        "test_id": "Class_5_Science_Test",
        "test_name": "Science Test",
        "score": 18.0,
        "max_marks": 50.0,
        "percentage": 36.0,
        "date": "2025-12-22",
        "needs_review": true
      }
    ]
  }
}
```

---

## 🔄 Data Flow

```
Teacher Dashboard
       ↓
GET /teacher/review-queue
       ↓
Display flagged answers
       ↓
Teacher reviews answer
       ↓
POST /teacher/override-score
       ↓
Update evaluation in MongoDB
       ↓
Recalculate total score
       ↓
Update submission status
       ↓
Notify student (Phase 8)
```

---

## 🎯 Success Criteria

Phase 7 is complete when:
- ✅ Teachers can view review queue sorted by priority
- ✅ Teachers can override individual scores with comments
- ✅ Teachers can bulk approve/override scores
- ✅ Class analytics show accurate statistics
- ✅ Student performance history is accessible
- ✅ All score changes are audited
- ✅ Total scores recalculate correctly after overrides

---

## 📚 Files to Create/Modify

### New Files (2)
1. `backend/app/routes/teacher.py` - Teacher API endpoints
2. `backend/app/services/teacher_service.py` - Business logic
3. `backend/app/models/teacher.py` - Teacher-specific models

### Files to Modify (2)
1. `backend/app/main.py` - Register teacher router
2. `backend/app/schemas/db_schemas.py` - Add teacher review fields

### Documentation Updates
1. `backend/DEVELOPMENT_LOG.md` - Track Phase 7 changes
2. API documentation with teacher endpoints

---

## 💡 Implementation Notes

### Score Override Logic
```python
def recalculate_total_score(evaluation_id: str):
    """
    Recalculate total score after teacher override
    
    For each answer:
    - Use teacher_score if present
    - Otherwise use ai_score
    
    Sum all final_scores to get total_final_score
    """
    pass
```

### Review Queue Priority
```python
Priority Order:
1. HIGH: Low confidence (< 0.60)
2. HIGH: Cheating flags detected
3. MEDIUM: Empty/incomplete answers
4. LOW: Optional reviews (0.60-0.84 confidence)
```

### Audit Trail
Every score override should log:
- Who (teacher_id)
- When (timestamp)
- What (old_score → new_score)
- Why (teacher_comment)

---

## 🧪 Testing Strategy

### Test Case 1: Override Single Score
1. Get evaluation with low confidence answer
2. Override score with teacher comment
3. Verify total score updated
4. Verify percentage recalculated

### Test Case 2: Bulk Override
1. Get evaluation with multiple flagged answers
2. Override 3 scores at once
3. Verify all scores updated
4. Verify audit log created for each

### Test Case 3: Class Analytics
1. Upload 5 student submissions
2. Process all 5
3. Request class performance
4. Verify statistics are correct

---

**Ready to Start Phase 7 Implementation?** 🚀

Let's build the teacher dashboard APIs!

