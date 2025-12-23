# How to Check Where Second Submission Failed

## 🔍 **Step-by-Step Log Analysis**

### **1. Check Your Backend Terminal**

Look for lines that show submission processing. You should see **2 separate blocks** like this:

```
======================================================================
🚀 Starting Submission Processing
======================================================================
Submission ID: sub_694a75f4787e9119f0a2cd60    <-- First submission
Started at: 2025-12-23 11:00:33
...
✅ Processing Complete!
Student ID: f907fd98-fdef-47
```

Then another block for the second submission:
```
======================================================================
🚀 Starting Submission Processing
======================================================================
Submission ID: sub_XXXXXXXXX                   <-- Second submission (MISSING?)
Started at: 2025-12-23 11:XX:XX
```

### **2. Search for Upload Confirmation**

In your backend logs, search for:
```
📝 Student Submission Upload:
```

You should see **2 upload confirmations** if you uploaded 2 PDFs.

Example:
```
======================================================================
📝 Student Submission Upload: Student1.pdf
   Test ID: test_694a759ee8a85ba8f1f3d459
======================================================================
✓ Created submission record: sub_694a75f4787e9119f0a2cd60

...later...

======================================================================
📝 Student Submission Upload: Student2.pdf
   Test ID: test_694a759ee8a85ba8f1f3d459
======================================================================
✓ Created submission record: sub_XXXXXXXXX      <-- Look for this!
```

### **3. Check for Errors**

Search for these error patterns in your logs:

**Pattern 1: Upload Error**
```
❌ Error uploading submission
```

**Pattern 2: Processing Error**
```
❌ Processing Failed!
Error: [error message]
```

**Pattern 3: Metadata Extraction Error**
```
✗ Error extracting metadata: [error]
⚠️  No roll number found, cannot create student record
```

---

## 🔎 **Common Failure Points**

### **Failure Point A: Upload Stage**
If second upload failed, you'll see:
- Only 1 "Student Submission Upload" log entry
- Error message right after second upload attempt

**Cause:** Network error, file too large, invalid PDF

### **Failure Point B: Metadata Extraction**
If metadata extraction failed, you'll see:
```
👤 Step 6: Extracting student metadata...
✗ Error extracting metadata: [error]
  ✓ Metadata extracted
    Name: None              <-- Failed to extract
    Roll Number: None       <-- Failed to extract
    Class: None             <-- Failed to extract

👨‍🎓 Step 7: Finding/creating student record...
  ⚠️  No roll number found, cannot create student record
```

**Cause:** Student name/roll not clearly written, PDF quality issues

### **Failure Point C: Processing Timeout**
If processing is stuck, you'll see:
```
🚀 Starting Submission Processing
Submission ID: sub_XXXXX
Started at: 2025-12-23 11:XX:XX

[No completion message]
```

**Cause:** OpenAI API timeout, network issues

---

## 🛠️ **Quick Checks**

### **Check 1: Count Submission IDs in Logs**

In your terminal, search for: `Created submission record:`

You should find **2 occurrences** if both uploaded successfully.

### **Check 2: Count Processing Starts**

Search for: `🚀 Starting Submission Processing`

You should find **2 occurrences** if both started processing.

### **Check 3: Count Processing Completions**

Search for: `✅ Processing Complete!`

You should find **2 occurrences** if both completed.

---

## 📊 **MongoDB Quick Check**

Run this to see all submissions:

```javascript
// In MongoDB shell or Compass
db.submissions.find({
  "test_id": "test_694a759ee8a85ba8f1f3d459"
}, {
  "submission_id": 1,
  "student_id": 1,
  "processing_status": 1,
  "combined_pdf_s3_url": 1,
  "created_at": 1,
  "_id": 0
}).pretty()
```

**What to look for:**
- How many documents? (Should be 2)
- Both have `processing_status: "completed"`?
- Both have `student_id` populated?

---

## 🎯 **Expected vs Actual**

### **Expected (2 Submissions):**
```javascript
// Submission 1
{
  "submission_id": "sub_694a75f4787e9119f0a2cd60",
  "student_id": "f907fd98-fdef-47",
  "processing_status": "completed",
  "combined_pdf_s3_url": "...Student1.pdf"
}

// Submission 2
{
  "submission_id": "sub_XXXXXXXXX",
  "student_id": "YYYYYY",
  "processing_status": "completed",
  "combined_pdf_s3_url": "...Student2.pdf"
}
```

### **If Submission 2 Missing:**
Only 1 document returned → Upload never completed

### **If Submission 2 Has Errors:**
```javascript
{
  "submission_id": "sub_XXXXXXXXX",
  "student_id": null,                    // ⚠️ Not extracted
  "processing_status": "failed",         // ⚠️ Failed
  "error_message": "..."                 // Check this!
}
```

---

## 🚨 **Most Likely Scenarios**

### **Scenario 1: Only 1 Upload** (90% likely)
- Only 1 submission in DB
- Only 1 "Student Submission Upload" in logs
- **Solution:** Upload second answer sheet again

### **Scenario 2: Second Upload Failed**
- 2 upload attempts in logs, but 2nd shows error
- Only 1 submission in DB
- **Solution:** Check error message, fix issue, re-upload

### **Scenario 3: Processing Failed**
- 2 submissions in DB
- 2nd has `processing_status: "failed"`
- **Solution:** Use "Reprocess" button in Processing page

### **Scenario 4: Stuck in Processing**
- 2 submissions in DB
- 2nd has `processing_status: "processing"` for >5 minutes
- **Solution:** Restart backend, reprocess submission

---

## ✅ **Action Items**

1. **Check backend terminal logs** - Count upload/processing entries
2. **Run MongoDB query** - See how many submissions exist
3. **Share findings** - Tell me:
   - How many submissions in DB?
   - Processing status of each?
   - Any error messages?

Then I can help you fix the specific issue!

---

## 🔄 **If You Need to Reprocess**

If second submission exists but failed:

1. Go to: http://localhost:3000/processing
2. Enter the submission_id (from MongoDB)
3. Click "Reprocess Submission"
4. Monitor backend logs for errors

---

**Let me know what you find in the logs and DB!** 📋

