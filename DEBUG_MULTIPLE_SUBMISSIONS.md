# Debug Multiple Submissions Issue

## Check 1: How many submissions exist for this test?

Run in MongoDB:
```javascript
db.submissions.find({
  "test_id": "test_694a759ee8a85ba8f1f3d459"
}, {
  "submission_id": 1,
  "student_id": 1,
  "processing_status": 1,
  "status_message": 1,
  "_id": 0
}).pretty()
```

**Expected:** 2 submissions (if you uploaded 2 answer sheets)

---

## Check 2: What's the processing status?

```javascript
db.submissions.find({
  "test_id": "test_694a759ee8a85ba8f1f3d459"
}, {
  "submission_id": 1,
  "processing_status": 1,
  "status_message": 1,
  "student_id": 1,
  "processing_metadata.student_found": 1,
  "_id": 0
}).pretty()
```

**Look for:**
- `processing_status`: Should be "completed" for both
- `student_id`: Should be populated for both (if metadata extracted)
- `student_found`: Should be `true`

---

## Check 3: How many evaluations exist?

```javascript
db.evaluations.find({
  "test_id": "test_694a759ee8a85ba8f1f3d459"
}, {
  "evaluation_id": 1,
  "submission_id": 1,
  "student_id": 1,
  "total_final_score": 1,
  "_id": 0
}).pretty()
```

**Expected:** 2 evaluations (one per submission)

---

## Check 4: Check backend logs

Look in your backend terminal for lines like:

```
📥 Step 1: Fetching submission from database...
  ✓ Submission found
  Test ID: test_694a759ee8a85ba8f1f3d459

👤 Step 6: Extracting student metadata...
✓ Metadata Extracted:
  Name: [Student Name]
  Roll Number: [Roll Number]
  Class: [Class]

👨‍🎓 Step 7: Finding/creating student record...
  ✓ Created new student: [student_id]
  OR
  ✓ Found existing student: [student_id]
```

You should see **2 separate processing runs** if you uploaded 2 submissions.

---

## Common Issues:

### Issue 1: Only 1 submission uploaded
**Symptom:** Only 1 record in submissions collection
**Cause:** Second upload might have failed or wasn't completed
**Solution:** Check upload page, re-upload second answer sheet

### Issue 2: Second submission failed processing
**Symptom:** 2 submissions but only 1 with status="completed"
**Cause:** Processing error, metadata extraction failed
**Solution:** Check error_message in submission, check backend logs

### Issue 3: Same student uploaded twice
**Symptom:** 2 submissions, 2 evaluations, but only 1 student record
**Cause:** Both answer sheets from same student (same roll number)
**Solution:** This is actually correct behavior! Same student = 1 record

### Issue 4: Metadata extraction failed
**Symptom:** Submission exists but student_id is null
**Cause:** Student name/roll number not detected in PDF
**Solution:** 
- Check if PDF has student info clearly written
- Check backend logs for metadata extraction errors
- May need to manually add student info

---

## Solutions:

### If Second Submission Doesn't Exist:
1. Go to Upload page: http://localhost:3000/upload
2. Select the test
3. Upload the second student's answer sheet again

### If Second Submission Failed:
1. Check submission_id from database
2. Go to Processing page: http://localhost:3000/processing
3. Enter the submission_id
4. Click "Reprocess Submission"

### If Metadata Extraction Failed:
The submission processed but couldn't read student info. You have options:

**Option A: Manual Entry (Need to implement)**
Create an endpoint to manually update student info for a submission.

**Option B: Reprocess with better quality PDF**
If the handwriting was unclear, ask student to rewrite name/roll number more clearly.

---

## Next Steps:

1. Run the MongoDB queries above
2. Share the results here
3. Check backend logs for any errors
4. Based on findings, we'll fix the issue

---

**Most Likely Cause:**
If you truly uploaded 2 different students' answer sheets:
- Check if second submission exists in database
- If it exists, check its processing_status
- If status is "failed" or "processing", that's why you don't see evaluation

The system should handle multiple students correctly - there might be a processing error for the second submission.

