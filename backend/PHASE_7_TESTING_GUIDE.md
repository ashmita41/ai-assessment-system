# Phase 7 Testing Guide: Teacher APIs

## Prerequisites

Before testing, ensure:
1. Server is running: `cd backend && python -m app.main`
2. You have completed Phase 6 (evaluations exist in database)
3. MongoDB is running and connected
4. You have at least one processed submission with evaluations

## Quick Server Check

```bash
# Test server health
curl http://localhost:8000/health

# Test teacher service health
curl http://localhost:8000/api/teacher/health
```

Expected response:
```json
{
  "status": "healthy",
  "service": "teacher",
  "timestamp": "2025-12-22T..."
}
```

---

## Test 1: Review Queue

### Get All Review Items

```bash
curl -X GET "http://localhost:8000/api/teacher/review-queue" \
  -H "accept: application/json"
```

### Filter by Priority

```bash
# Get only high-priority items
curl -X GET "http://localhost:8000/api/teacher/review-queue?priority=high" \
  -H "accept: application/json"

# Get medium-priority items
curl -X GET "http://localhost:8000/api/teacher/review-queue?priority=medium" \
  -H "accept: application/json"

# Get low-priority items
curl -X GET "http://localhost:8000/api/teacher/review-queue?priority=low" \
  -H "accept: application/json"
```

### Pagination

```bash
# Get first 10 items
curl -X GET "http://localhost:8000/api/teacher/review-queue?limit=10&offset=0" \
  -H "accept: application/json"

# Get next 10 items
curl -X GET "http://localhost:8000/api/teacher/review-queue?limit=10&offset=10" \
  -H "accept: application/json"
```

### Expected Response Structure

```json
{
  "status": "success",
  "message": "Retrieved N review items",
  "data": {
    "total_items": 15,
    "high_priority": 5,
    "medium_priority": 7,
    "low_priority": 3,
    "items": [
      {
        "submission_id": "sub_...",
        "evaluation_id": "eval_...",
        "question_number": 1,
        "student_id": "student_001",
        "student_name": "Rahul Sharma",
        "roll_number": "001",
        "class_section": "5A",
        "question_text": "What is photosynthesis?",
        "model_answer": "Process by which plants make food...",
        "max_marks": 10,
        "student_answer": "Plants make food from sunlight...",
        "ai_score": 7.5,
        "ai_justification": "Good understanding shown...",
        "key_points_matched": ["sunlight", "food production"],
        "key_points_missed": ["chlorophyll", "carbon dioxide"],
        "ai_confidence": 0.55,
        "confidence_level": "low",
        "priority": "high",
        "review_reason": "Low AI confidence in evaluation",
        "cheating_flags": [],
        "evaluated_at": "2025-12-22T...",
        "flagged_at": "2025-12-22T..."
      }
    ],
    "pagination": {
      "limit": 50,
      "offset": 0,
      "has_more": false
    }
  }
}
```

### What to Verify

- ✅ Items are sorted by priority (high → medium → low)
- ✅ Confidence levels match priority (low confidence = high priority)
- ✅ All required fields are present
- ✅ Student information is correctly populated
- ✅ Pagination works correctly

---

## Test 2: Score Override (Single Answer)

### Get an Evaluation ID

First, get an evaluation ID from the review queue or from processing results:

```bash
# Option 1: From review queue
curl -X GET "http://localhost:8000/api/teacher/review-queue?limit=1"

# Option 2: From processing results (from Phase 5)
curl -X GET "http://localhost:8000/api/processing/results/{submission_id}"
```

### Override a Score

```bash
curl -X POST "http://localhost:8000/api/teacher/override-score" \
  -H "Content-Type: application/json" \
  -H "accept: application/json" \
  -d '{
    "evaluation_id": "eval_YOUR_EVALUATION_ID",
    "question_number": 1,
    "new_score": 9.0,
    "teacher_comment": "Excellent explanation! Covered all key points.",
    "teacher_id": "teacher_001",
    "override_reason": "full_credit"
  }'
```

### Test Different Scenarios

**Increase Score:**
```bash
curl -X POST "http://localhost:8000/api/teacher/override-score" \
  -H "Content-Type: application/json" \
  -d '{
    "evaluation_id": "eval_...",
    "question_number": 1,
    "new_score": 10.0,
    "teacher_comment": "Perfect answer, deserves full marks",
    "teacher_id": "teacher_001",
    "override_reason": "full_credit"
  }'
```

**Decrease Score:**
```bash
curl -X POST "http://localhost:8000/api/teacher/override-score" \
  -H "Content-Type: application/json" \
  -d '{
    "evaluation_id": "eval_...",
    "question_number": 2,
    "new_score": 5.0,
    "teacher_comment": "Missing critical concepts",
    "teacher_id": "teacher_001",
    "override_reason": "partial_credit"
  }'
```

**Zero Score:**
```bash
curl -X POST "http://localhost:8000/api/teacher/override-score" \
  -H "Content-Type: application/json" \
  -d '{
    "evaluation_id": "eval_...",
    "question_number": 3,
    "new_score": 0.0,
    "teacher_comment": "Incorrect answer",
    "teacher_id": "teacher_001",
    "override_reason": "incorrect"
  }'
```

### Expected Response

```json
{
  "status": "success",
  "message": "Score successfully overridden",
  "data": {
    "evaluation_id": "eval_...",
    "question_number": 1,
    "old_score": 7.5,
    "new_score": 9.0,
    "score_change": 1.5,
    "total_score_before": 67.5,
    "total_score_after": 69.0,
    "percentage_before": 67.5,
    "percentage_after": 69.0,
    "updated_by": "teacher_001",
    "updated_at": "2025-12-22T..."
  }
}
```

### Verify in Database

```javascript
// In MongoDB Compass or Shell
db.evaluations.findOne({evaluation_id: "eval_..."})

// Check these fields:
// - answer_evaluations[N].teacher_score (should be new score)
// - answer_evaluations[N].teacher_comment (should be your comment)
// - answer_evaluations[N].teacher_reviewed_at (should be recent timestamp)
// - answer_evaluations[N].needs_review (should be false)
// - total_final_score (should be updated)
// - reviewed_by (should be teacher_001)
```

---

## Test 3: Bulk Score Override

### Override Multiple Answers at Once

```bash
curl -X POST "http://localhost:8000/api/teacher/bulk-override" \
  -H "Content-Type: application/json" \
  -H "accept: application/json" \
  -d '{
    "evaluation_id": "eval_YOUR_EVALUATION_ID",
    "teacher_id": "teacher_001",
    "overrides": [
      {
        "question_number": 1,
        "new_score": 9.0,
        "comment": "Very good answer",
        "reason": "full_credit"
      },
      {
        "question_number": 2,
        "new_score": 7.5,
        "comment": "Good but could be more detailed",
        "reason": "partial_credit"
      },
      {
        "question_number": 3,
        "new_score": 10.0,
        "comment": "Perfect!",
        "reason": "full_credit"
      }
    ]
  }'
```

### Expected Response

```json
{
  "status": "success",
  "message": "Bulk override completed: 3 successful, 0 failed",
  "data": {
    "evaluation_id": "eval_...",
    "successful": 3,
    "failed": 0,
    "total_score_before": 65.0,
    "total_score_after": 76.5,
    "percentage_before": 65.0,
    "percentage_after": 76.5,
    "details": [
      {
        "question_number": 1,
        "status": "success",
        "old_score": 7.0,
        "new_score": 9.0
      },
      {
        "question_number": 2,
        "status": "success",
        "old_score": 6.0,
        "new_score": 7.5
      },
      {
        "question_number": 3,
        "status": "success",
        "old_score": 8.0,
        "new_score": 10.0
      }
    ]
  }
}
```

### What to Verify

- ✅ All overrides are processed
- ✅ Total score is correctly recalculated
- ✅ Each question's score is updated
- ✅ Failed overrides are reported (if any)

---

## Test 4: Class Performance Analytics

### Get Class Performance for a Test

```bash
# Get the test_id from a submission
curl -X GET "http://localhost:8000/api/processing/stats"

# Then get class performance
curl -X GET "http://localhost:8000/api/teacher/class-performance/test_YOUR_TEST_ID" \
  -H "accept: application/json"
```

### Expected Response

```json
{
  "status": "success",
  "message": "Class performance calculated for 25 students",
  "data": {
    "test_id": "test_class5_science_2024",
    "test_name": "Science",
    "total_max_marks": 100,
    "total_students": 25,
    "submitted": 25,
    "pending": 0,
    "average_score": 72.5,
    "average_percentage": 72.5,
    "median_score": 75.0,
    "highest_score": 95.0,
    "lowest_score": 45.0,
    "pass_rate": 88.0,
    "pass_threshold": 50.0,
    "score_distribution": {
      "90-100": 5,
      "80-89": 7,
      "70-79": 6,
      "60-69": 4,
      "50-59": 2,
      "below_50": 1
    },
    "question_statistics": [
      {
        "question_number": 1,
        "question_text": "What is photosynthesis?",
        "max_marks": 10,
        "average_score": 8.5,
        "median_score": 9.0,
        "highest_score": 10.0,
        "lowest_score": 5.0,
        "fully_correct": 15,
        "partially_correct": 8,
        "incorrect": 2,
        "difficulty": "easy",
        "average_percentage": 85.0
      },
      {
        "question_number": 2,
        "question_text": "Explain the water cycle",
        "max_marks": 10,
        "average_score": 6.5,
        "median_score": 7.0,
        "highest_score": 10.0,
        "lowest_score": 2.0,
        "fully_correct": 8,
        "partially_correct": 12,
        "incorrect": 5,
        "difficulty": "medium",
        "average_percentage": 65.0
      }
    ],
    "needs_review_count": 8,
    "cheating_flags_count": 2
  }
}
```

### What to Analyze

- ✅ Class average and median
- ✅ Score distribution (bell curve expected)
- ✅ Pass rate (should reflect difficulty)
- ✅ Per-question difficulty (easy questions should have high averages)
- ✅ Questions needing teacher attention (low averages = tough questions)

---

## Test 5: Student Performance Report

### Get Individual Student's Performance History

```bash
# Get student_id from any submission
curl -X GET "http://localhost:8000/api/processing/stats"

# Get student performance
curl -X GET "http://localhost:8000/api/teacher/student-performance/student_YOUR_STUDENT_ID" \
  -H "accept: application/json"
```

### With Optional Filters

```bash
# Limit to last 5 tests
curl -X GET "http://localhost:8000/api/teacher/student-performance/student_001?limit=5"

# Filter by specific test
curl -X GET "http://localhost:8000/api/teacher/student-performance/student_001?test_id=test_..."

# Both filters
curl -X GET "http://localhost:8000/api/teacher/student-performance/student_001?test_id=test_...&limit=10"
```

### Expected Response

```json
{
  "status": "success",
  "message": "Student performance retrieved: 8 tests analyzed",
  "data": {
    "student_id": "student_001",
    "student_name": "Rahul Sharma",
    "roll_number": "001",
    "class_section": "5A",
    "tests_taken": 8,
    "average_percentage": 75.5,
    "highest_percentage": 92.0,
    "lowest_percentage": 58.0,
    "trend": "improving",
    "recent_tests": [
      {
        "test_id": "test_science_2024",
        "test_name": null,
        "score": 85.0,
        "max_marks": 100,
        "percentage": 85.0,
        "date": "2025-12-22T...",
        "needs_review": false,
        "reviewed": true
      },
      {
        "test_id": "test_math_2024",
        "test_name": null,
        "score": 72.0,
        "max_marks": 100,
        "percentage": 72.0,
        "date": "2025-12-20T...",
        "needs_review": false,
        "reviewed": true
      }
    ],
    "strong_topics": [],
    "weak_topics": []
  }
}
```

### Trend Analysis

- **improving**: Recent scores higher than older scores
- **declining**: Recent scores lower than older scores  
- **stable**: Consistent performance
- **insufficient_data**: Less than 3 tests

---

## Test 6: Teacher Dashboard Statistics

### Get Dashboard Summary

```bash
curl -X GET "http://localhost:8000/api/teacher/stats/summary" \
  -H "accept: application/json"
```

### Expected Response

```json
{
  "status": "success",
  "message": "Dashboard statistics retrieved",
  "data": {
    "total_review_items": 25,
    "high_priority": 8,
    "medium_priority": 12,
    "low_priority": 5,
    "last_updated": "2025-12-22T...",
    "test_filter": null
  }
}
```

---

## Complete Testing Workflow

### Scenario: Teacher Reviews and Corrects a Submission

```bash
# Step 1: Check dashboard
curl http://localhost:8000/api/teacher/stats/summary

# Step 2: Get review queue
curl "http://localhost:8000/api/teacher/review-queue?priority=high&limit=5"

# Step 3: Review first item and override if needed
# (Copy evaluation_id and question_number from response)
curl -X POST "http://localhost:8000/api/teacher/override-score" \
  -H "Content-Type: application/json" \
  -d '{
    "evaluation_id": "eval_from_step2",
    "question_number": 1,
    "new_score": 9.0,
    "teacher_comment": "Better than AI thought",
    "teacher_id": "teacher_001"
  }'

# Step 4: Review entire submission at once
curl -X POST "http://localhost:8000/api/teacher/bulk-override" \
  -H "Content-Type: application/json" \
  -d '{
    "evaluation_id": "eval_from_step2",
    "teacher_id": "teacher_001",
    "overrides": [
      {"question_number": 1, "new_score": 9.0, "comment": "Good"},
      {"question_number": 2, "new_score": 7.5, "comment": "Needs work"},
      {"question_number": 3, "new_score": 10.0, "comment": "Perfect"}
    ]
  }'

# Step 5: Check class performance
curl "http://localhost:8000/api/teacher/class-performance/test_YOUR_TEST_ID"

# Step 6: Check specific student's history
curl "http://localhost:8000/api/teacher/student-performance/student_001"
```

---

## Verification Checklist

### Review Queue
- [ ] Returns items with needs_review=true
- [ ] Items sorted by priority
- [ ] High priority for low confidence (<0.60)
- [ ] Pagination works correctly
- [ ] Can filter by test_id
- [ ] Can filter by priority

### Score Override
- [ ] Successfully updates score
- [ ] Recalculates total score
- [ ] Updates percentage
- [ ] Adds teacher comment
- [ ] Sets teacher_id
- [ ] Updates timestamp
- [ ] Removes from review queue (needs_review=false)
- [ ] Handles invalid evaluation_id
- [ ] Handles invalid question_number

### Bulk Override
- [ ] Processes all overrides
- [ ] Reports success/failure per item
- [ ] Correctly calculates total score
- [ ] Faster than individual calls
- [ ] Handles partial failures gracefully

### Class Performance
- [ ] Calculates correct averages
- [ ] Score distribution makes sense
- [ ] Per-question statistics accurate
- [ ] Difficulty levels calculated correctly
- [ ] Handles empty test (no submissions)
- [ ] Returns reasonable pass rate

### Student Performance
- [ ] Shows test history
- [ ] Calculates trends correctly
- [ ] Orders tests by date (recent first)
- [ ] Respects limit parameter
- [ ] Filters by test_id if provided
- [ ] Handles student with no tests

---

## Common Issues and Solutions

### Issue: Review queue is empty
**Solution**: Make sure you've processed submissions with Phase 6 evaluation pipeline
```bash
curl -X POST "http://localhost:8000/api/processing/submit" \
  -H "Content-Type: application/json" \
  -d '{"submission_id": "YOUR_SUBMISSION_ID", "force": true}'
```

### Issue: "Evaluation not found"
**Solution**: Get a valid evaluation_id from review queue or processing results
```bash
curl "http://localhost:8000/api/teacher/review-queue?limit=1"
```

### Issue: Score override doesn't update total
**Solution**: Check that the evaluation document has the correct structure with answer_evaluations array

### Issue: Class performance shows 0 students
**Solution**: Ensure submissions have been evaluated (check evaluations collection)
```javascript
db.evaluations.countDocuments({test_id: "YOUR_TEST_ID"})
```

---

## Next Steps

After successful testing:
1. Verify database updates using MongoDB Compass
2. Test error cases (invalid IDs, missing fields)
3. Check API documentation at http://localhost:8000/docs
4. Review Phase 7 implementation logs
5. Proceed to Phase 8 or commit Phase 7 changes

---

## Quick Reference: All Endpoints

```bash
# Health check
GET  /api/teacher/health

# Review queue
GET  /api/teacher/review-queue
GET  /api/teacher/review-queue?priority=high
GET  /api/teacher/review-queue?test_id=TEST_ID
GET  /api/teacher/review-queue?limit=10&offset=0

# Score override
POST /api/teacher/override-score
POST /api/teacher/bulk-override

# Analytics
GET  /api/teacher/class-performance/{test_id}
GET  /api/teacher/student-performance/{student_id}
GET  /api/teacher/student-performance/{student_id}?test_id=TEST_ID&limit=10

# Dashboard
GET  /api/teacher/stats/summary
GET  /api/teacher/stats/summary?test_id=TEST_ID
```

