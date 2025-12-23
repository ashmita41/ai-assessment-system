# Test Material Parsing Integration

## Overview

The system now **automatically parses** question papers and answer keys when they are uploaded through the API. This eliminates the need for manual parsing scripts and ensures that test materials are ready for evaluation immediately after upload.

---

## Architecture

### Flow Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                    UPLOAD & AUTO-PARSE FLOW                     │
└─────────────────────────────────────────────────────────────────┘

STEP 1: Teacher Uploads Question Paper
┌──────────────────┐
│  POST /api/      │
│  upload/         │ ──► 1. Validate PDF
│  question-paper  │     2. Upload to S3
└────────┬─────────┘     3. Update test doc (S3 URL)
         │                4. Return success response
         │
         ▼
   Background Task (Async)
   ┌─────────────────────────────────────┐
   │  parse_question_paper()             │
   │  ├─ Download PDF from S3            │
   │  ├─ Convert PDF → Images            │
   │  ├─ Upload images to S3             │
   │  ├─ Parse with GPT-4 Vision         │
   │  └─ Update test doc:                │
   │     • question_structure[]          │
   │     • total_marks (calculated)      │
   │     • status = "active" (if ready)  │
   └─────────────────────────────────────┘


STEP 2: Teacher Uploads Answer Key
┌──────────────────┐
│  POST /api/      │
│  upload/         │ ──► 1. Validate PDF
│  answer-key      │     2. Upload to S3
└────────┬─────────┘     3. Update test doc (S3 URL)
         │                4. Return success response
         │
         ▼
   Background Task (Async)
   ┌─────────────────────────────────────┐
   │  parse_answer_key()                 │
   │  ├─ Download PDF from S3            │
   │  ├─ Convert PDF → Images            │
   │  ├─ Upload images to S3             │
   │  ├─ Parse with GPT-4 Vision         │
   │  └─ Update test doc:                │
   │     • answer_key_data[]             │
   │     • status = "active" (if ready)  │
   └─────────────────────────────────────┘


STEP 3: Evaluation Ready ✓
┌──────────────────────────────────────┐
│  Test Document (MongoDB)             │
│  ├─ question_structure: [...]  ✓    │
│  ├─ answer_key_data: [...]     ✓    │
│  ├─ total_marks: 50 (calculated) ✓  │
│  └─ status: "active"           ✓    │
└──────────────────────────────────────┘
         │
         ▼
   Ready for Student Submissions!
   Student submissions can now be:
   - Uploaded
   - Processed
   - Evaluated with AI
```

---

## Components

### 1. **TestMaterialParser Service**
**File:** `backend/app/services/test_material_parser.py`

**Purpose:** Handles automatic parsing of uploaded PDFs

**Key Methods:**
```python
async def parse_question_paper(test_id: str, s3_url: str) -> Dict
    """
    Parse question paper and update test document
    
    Extracts:
    - question_structure: List[{q_num, q_text, max_marks}]
    - total_marks: Sum of all max_marks (calculated, not static)
    
    Updates test.status to "active" if both QP and AK are parsed
    """

async def parse_answer_key(test_id: str, s3_url: str) -> Dict
    """
    Parse answer key and update test document
    
    Extracts:
    - answer_key_data: List[{q_num, model_answer}]
    
    Updates test.status to "active" if both QP and AK are parsed
    """
```

**Key Feature:** The service automatically calculates `total_marks` by summing all `max_marks` from parsed questions. This is **not static** and is derived from actual question data.

### 2. **Upload API Endpoints**
**File:** `backend/app/routes/upload.py`

**Modified Endpoints:**
- `POST /api/upload/question-paper`
- `POST /api/upload/answer-key`

**Changes:**
- Added `background_tasks.add_task()` to trigger parsing after upload
- Updated response messages to indicate "Parsing in progress..."
- Integrated `get_test_material_parser()` singleton

### 3. **Database Schema**
**Collection:** `tests`

**Auto-Populated Fields:**
```javascript
{
  "test_id": "test_694a4d9a75d3f401dda059b3",
  "teacher_id": "teacher_001",
  "subject": "Science",
  
  // ✅ CALCULATED (not static)
  "total_marks": 50,  // Sum of all question max_marks
  
  // ✅ AUTO-PARSED from question paper
  "question_structure": [
    {
      "q_num": 1,
      "q_text": "Explain photosynthesis.",
      "max_marks": 5
    },
    // ... more questions
  ],
  
  // ✅ AUTO-PARSED from answer key
  "answer_key_data": [
    {
      "q_num": 1,
      "model_answer": "Photosynthesis is the process..."
    },
    // ... more answers
  ],
  
  // ✅ AUTO-UPDATED
  "status": "active",  // "draft" → "active" when both parsed
  
  // Upload URLs (set immediately on upload)
  "question_paper_s3_url": "https://...",
  "answer_key_s3_url": "https://...",
  
  // Metadata
  "created_at": ISODate("..."),
  "updated_at": ISODate("...")
}
```

---

## Usage Example

### Teacher Workflow

**Step 1: Create Test**
```bash
curl -X POST "http://localhost:8000/api/tests" \
  -H "Content-Type: application/json" \
  -d '{
    "teacher_id": "teacher_001",
    "subject": "Science",
    "test_name": "Class 6 - Unit Test",
    "total_marks": 0
  }'
```

**Response:**
```json
{
  "status": "success",
  "data": {
    "test_id": "test_694a4d9a75d3f401dda059b3",
    "status": "draft"
  }
}
```

**Step 2: Upload Question Paper**
```bash
curl -X POST "http://localhost:8000/api/upload/question-paper" \
  -F "file=@question_paper.pdf" \
  -F "test_id=test_694a4d9a75d3f401dda059b3"
```

**Response:**
```json
{
  "status": "success",
  "message": "Question paper uploaded successfully",
  "data": {
    "test_id": "test_694a4d9a75d3f401dda059b3",
    "question_paper_s3_url": "https://...",
    "status": "uploaded",
    "message": "Question paper uploaded successfully. 2 pages detected. Parsing in progress..."
  }
}
```

**Background Process (Automatic):**
```
[Background Task Started]
📄 Parsing Question Paper for Test: test_694a4d9a75d3f401dda059b3
  [1/4] Downloading PDF from S3...
  ✓ Downloaded (1992 bytes)
  [2/4] Converting PDF to images...
  ✓ Converted to 2 images
  [3/4] Uploading images to S3...
    ✓ Uploaded page 1
    ✓ Uploaded page 2
  [4/4] Parsing with GPT-4 Vision...
  ✓ Extracted 10 questions
    Q1: Explain photosynthesis. (Max: 5)
    Q2: What is the chemical formula of water? (Max: 2)
    ... (8 more questions)
  💾 Updating test document...
  ✓ Test document updated!
    Questions: 10
    Total Marks: 50  ← CALCULATED from questions
✅ Question Paper Parsed Successfully!
```

**Step 3: Upload Answer Key**
```bash
curl -X POST "http://localhost:8000/api/upload/answer-key" \
  -F "file=@answer_key.pdf" \
  -F "test_id=test_694a4d9a75d3f401dda059b3"
```

**Response:**
```json
{
  "status": "success",
  "message": "Answer key uploaded successfully",
  "data": {
    "test_id": "test_694a4d9a75d3f401dda059b3",
    "answer_key_s3_url": "https://...",
    "status": "uploaded",
    "message": "Answer key uploaded successfully. 2 pages detected. Parsing in progress..."
  }
}
```

**Background Process (Automatic):**
```
[Background Task Started]
🔑 Parsing Answer Key for Test: test_694a4d9a75d3f401dda059b3
  [1/4] Downloading PDF from S3...
  ✓ Downloaded (2283 bytes)
  [2/4] Converting PDF to images...
  ✓ Converted to 2 images
  [3/4] Uploading images to S3...
    ✓ Uploaded page 1
    ✓ Uploaded page 2
  [4/4] Parsing with GPT-4 Vision...
  ✓ Extracted 10 model answers
    Q1: Photosynthesis is the process by which plants make food...
    Q2: The chemical formula of water is H2O...
    ... (8 more answers)
  💾 Updating test document...
  ✓ Test document updated!
    Answers: 10
✅ Answer Key Parsed Successfully!
✅ Test status changed to "active" (both QP and AK parsed)
```

**Step 4: Verify Test is Ready**
```bash
curl "http://localhost:8000/api/upload/status/test_694a4d9a75d3f401dda059b3"
```

**Response:**
```json
{
  "status": "success",
  "data": {
    "test_id": "test_694a4d9a75d3f401dda059b3",
    "question_paper_uploaded": true,
    "answer_key_uploaded": true,
    "question_count": 10,
    "answer_count": 10,
    "total_marks": 50,
    "status": "active",
    "ready_for_submissions": true
  }
}
```

---

## Key Benefits

### 1. **Automatic Parsing**
- No manual scripts needed
- Happens in background (non-blocking)
- Teacher gets immediate response

### 2. **Dynamic Total Marks**
- `total_marks` is **calculated** from parsed questions
- Always accurate (sum of all `max_marks`)
- No manual entry required

### 3. **Status Management**
- Test starts as `"draft"`
- Becomes `"active"` when both QP and AK are parsed
- Frontend can disable submission uploads until `"active"`

### 4. **Error Handling**
- If parsing fails, error is logged in test document
- Teacher can re-upload to retry
- System remains stable

### 5. **Evaluation Ready**
- Once parsed, test is ready for AI evaluation
- `evaluation_pipeline.py` uses `question_structure` and `answer_key_data`
- No additional setup needed

---

## Error Handling

### Parsing Failures

If parsing fails (e.g., poor image quality, GPT-4 timeout):

**Test Document Update:**
```javascript
{
  "test_id": "test_...",
  "parsing_error": "Failed to parse question paper: Timeout",
  "status": "draft",  // Remains draft
  "updated_at": ISODate("...")
}
```

**Teacher Action:**
- Re-upload the PDF (better quality)
- Check backend logs for details
- Contact support if persistent

### Network Issues

If S3 download fails:
- Background task will fail
- Error logged to console
- Teacher can retry upload

---

## Migration from Standalone Script

### Old Approach (Manual)
```bash
# Edit parse_test_materials.py with S3 URLs
python backend/parse_test_materials.py
```

**Problems:**
- Manual process
- Required code changes
- Not scalable
- Prone to errors

### New Approach (Automatic)
```bash
# Just upload via API
curl -X POST "/api/upload/question-paper" -F "file=@qp.pdf" -F "test_id=..."
curl -X POST "/api/upload/answer-key" -F "file=@ak.pdf" -F "test_id=..."
```

**Benefits:**
- ✅ Fully automatic
- ✅ No code changes needed
- ✅ Scalable to any number of tests
- ✅ Error handling built-in
- ✅ Frontend integration ready

---

## Testing

### Manual Test

1. **Start Backend:**
   ```bash
   cd backend
   python -m uvicorn app.main:app --reload
   ```

2. **Create Test:**
   ```bash
   curl -X POST "http://localhost:8000/api/tests" \
     -H "Content-Type: application/json" \
     -d '{"teacher_id": "teacher_001", "subject": "Test"}'
   ```

3. **Upload Question Paper:**
   ```bash
   curl -X POST "http://localhost:8000/api/upload/question-paper" \
     -F "file=@test_qp.pdf" \
     -F "test_id=<TEST_ID_FROM_STEP_2>"
   ```

4. **Check Logs:**
   - Watch backend console for parsing progress
   - Look for "✅ Question Paper Parsed Successfully!"

5. **Upload Answer Key:**
   ```bash
   curl -X POST "http://localhost:8000/api/upload/answer-key" \
     -F "file=@test_ak.pdf" \
     -F "test_id=<TEST_ID_FROM_STEP_2>"
   ```

6. **Verify Database:**
   ```bash
   # Check MongoDB
   db.tests.findOne({test_id: "<TEST_ID>"})
   # Should have question_structure and answer_key_data populated
   ```

---

## Monitoring

### Background Task Logs

Watch backend console for parsing progress:
```
📄 Parsing Question Paper for Test: test_...
  [1/4] Downloading PDF from S3...
  ✓ Downloaded (1992 bytes)
  ...
✅ Question Paper Parsed Successfully!
```

### Database Checks

```javascript
// Check if test is ready for submissions
db.tests.findOne(
  {test_id: "test_..."},
  {question_structure: 1, answer_key_data: 1, total_marks: 1, status: 1}
)

// Should return:
{
  "question_structure": [...],  // Non-empty
  "answer_key_data": [...],     // Non-empty
  "total_marks": 50,            // Calculated
  "status": "active"            // Ready!
}
```

---

## Troubleshooting

### Issue: Parsing Never Completes

**Symptoms:**
- Upload succeeds
- No parsing logs appear
- `question_structure` remains empty

**Causes:**
- Background tasks not working
- OpenAI API key missing/invalid
- S3 credentials issue

**Solutions:**
1. Check `.env` file for `OPENAI_API_KEY`
2. Check `.env` file for AWS credentials
3. Check backend logs for errors
4. Try re-uploading

### Issue: Total Marks is 0

**Cause:** Questions have `max_marks = 0` or parsing failed

**Solution:**
1. Check if `question_structure` is populated
2. Verify PDF quality (readable text/images)
3. Re-upload with better quality PDF

### Issue: Status Stays "draft"

**Cause:** Only one of QP or AK uploaded

**Solution:**
- Upload both question paper AND answer key
- Status will change to "active" after both are parsed

---

## Future Enhancements

1. **Real-time Progress Updates:**
   - WebSocket for live parsing progress
   - Frontend shows "25% parsed..."

2. **Retry Mechanism:**
   - Auto-retry on parsing failures
   - Exponential backoff

3. **Validation:**
   - Check if question numbers match between QP and AK
   - Warn if mismatch detected

4. **Caching:**
   - Cache parsed images to avoid re-upload
   - Speed up reprocessing

---

**Last Updated:** December 2025  
**Version:** 1.0  
**Status:** ✅ Production Ready

