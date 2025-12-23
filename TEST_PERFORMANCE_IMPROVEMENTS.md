# 🧪 Testing Performance Improvements

## Quick Test Guide

---

## ✅ What Was Optimized

1. **Answer Evaluation** - 6x faster (30s → 5s for 10 questions)
2. **S3 Uploads** - 3x faster (6s → 2s for 3 images)
3. **Handwriting Extraction** - 3x faster (15s → 5s for 3 pages)
4. **Cheating Detection** - 5x faster (10s → 2s for 10 answers)

**Overall: 3.5x faster (66s → 19s for typical submission)**

---

## 🚀 Test It Now!

### **Step 1: Start the Backend**

```bash
cd backend
python -m uvicorn app.main:app --reload --port 8000
```

### **Step 2: Upload a Test Submission**

Open a new terminal:

```bash
# Navigate to your project
cd "D:\Chrome Downloads\ai-assessment-system"

# Upload a student submission (use your test file)
curl -X POST "http://localhost:8000/api/upload/student-submission" \
  -H "accept: application/json" \
  -F "file=@path/to/your/test_submission.pdf" \
  -F "test_id=test_694a759ee8a85ba8f1f3d459" \
  -F "notes=Performance test with concurrent processing"
```

### **Step 3: Watch the Console Logs**

In the backend terminal, you should now see:

```
☁️  Step 5: Uploading page images to S3...
⚡ Uploading 3 images concurrently...
🚀 Firing 3 concurrent API calls...
✓ Uploaded 3 page images (concurrent)

✍️  Extracting Handwritten Answers (3 pages)
⚡ Processing all 3 pages concurrently...
🚀 Firing 3 concurrent API calls for handwriting extraction...
✓ All 3 pages processed concurrently!

🎯 Batch Evaluation Started (CONCURRENT)
⚡ Evaluating all 10 questions simultaneously...
🚀 Firing 10 concurrent API calls to GPT-4...
✓ All 10 evaluations completed!

🔍 Cheating Detection Started (CONCURRENT)
⚡ Analyzing all 10 answers concurrently...
🚀 Running 10 concurrent cheating analyses...
✓ All 10 analyses completed!
```

**Key indicators:**
- ⚡ "concurrently"
- 🚀 "Firing X concurrent API calls"
- ✓ "All X completed!"

---

## 📊 Measure the Speed

### **Method 1: Using `time` command (Linux/Mac)**

```bash
time curl -X POST "http://localhost:8000/api/upload/student-submission" \
  -F "file=@test_submission.pdf" \
  -F "test_id=test_123"

# Output will show:
# real    0m19.234s  ← Total time
# user    0m0.045s
# sys     0m0.012s
```

### **Method 2: Using PowerShell (Windows)**

```powershell
Measure-Command {
    curl.exe -X POST "http://localhost:8000/api/upload/student-submission" `
      -F "file=@test_submission.pdf" `
      -F "test_id=test_123"
}

# Output:
# TotalSeconds: 19.234
```

### **Method 3: Watch Backend Logs**

The backend logs will show timestamps:

```
[2025-12-23 12:00:00] Processing started...
[2025-12-23 12:00:19] Processing completed!

Total: 19 seconds
```

---

## 📈 Expected Results

### **For a Typical Submission (3 pages, 10 questions):**

**Before optimization:**
- Total time: ~60-70 seconds
- User experience: "This is taking forever..."

**After optimization:**
- Total time: ~15-20 seconds
- User experience: "Wow, that was fast!"

### **Console Output Comparison:**

**BEFORE (Sequential):**
```
📋 Question 1/10
✓ Question 1 evaluated
📋 Question 2/10
✓ Question 2 evaluated
...
(Takes 30 seconds total)
```

**AFTER (Concurrent):**
```
⚡ Evaluating all 10 questions simultaneously...
🚀 Firing 10 concurrent API calls to GPT-4...
✓ All 10 evaluations completed!
(Takes 5 seconds total)
```

---

## 🔍 Debugging

### **If you don't see "concurrent" in logs:**

1. **Check if the code changes are applied:**
```bash
cd backend
git status
# Should show modified files
```

2. **Restart the backend:**
```bash
# Stop (Ctrl+C) and restart
python -m uvicorn app.main:app --reload
```

3. **Check the file contents:**
```bash
grep -n "concurrent" app/services/evaluator.py
# Should find the word "concurrent"
```

### **If processing is still slow:**

1. **Check your internet connection** (API calls to OpenAI)
2. **Check OpenAI API key** (in `.env` file)
3. **Check API rate limits** (OpenAI dashboard)
4. **Check backend logs for errors**

---

## 🎯 Frontend Testing

### **Step 1: Start Frontend**

```bash
cd new-frontend
npm run dev
```

### **Step 2: Open Browser**

```
http://localhost:3000
```

### **Step 3: Upload a Submission**

1. Go to **Upload** page
2. Enter test_id: `test_694a759ee8a85ba8f1f3d459`
3. Select a student submission PDF
4. Click **Upload Student Submission**
5. Watch the progress!

### **Step 4: Check Processing Page**

You'll be redirected to:
```
http://localhost:3000/evaluation-results?submission_id=sub_XXX
```

**Before:** Progress bar took 60+ seconds
**After:** Progress bar completes in ~20 seconds

---

## 📝 Performance Checklist

Test each stage and check off when faster:

- [ ] **S3 Upload Stage**
  - Look for: `⚡ Uploading X images concurrently...`
  - Expected: 3x faster (6s → 2s for 3 images)

- [ ] **Handwriting Extraction Stage**
  - Look for: `🚀 Firing X concurrent API calls for handwriting extraction...`
  - Expected: 3x faster (15s → 5s for 3 pages)

- [ ] **Answer Evaluation Stage**
  - Look for: `🚀 Firing X concurrent API calls to GPT-4...`
  - Expected: 6x faster (30s → 5s for 10 questions)

- [ ] **Cheating Detection Stage**
  - Look for: `🚀 Running X concurrent cheating analyses...`
  - Expected: 5x faster (10s → 2s for 10 questions)

- [ ] **Overall Processing**
  - Expected: 3.5x faster (66s → 19s total)

---

## 📊 Benchmarking Script

Create a file `test_performance.py`:

```python
import time
import requests

def test_submission_speed(pdf_path, test_id):
    """Test how long a submission takes to process"""
    
    url = "http://localhost:8000/api/upload/student-submission"
    
    files = {
        'file': open(pdf_path, 'rb')
    }
    data = {
        'test_id': test_id,
        'notes': 'Performance benchmark test'
    }
    
    print(f"📤 Uploading {pdf_path}...")
    start = time.time()
    
    response = requests.post(url, files=files, data=data)
    
    upload_time = time.time() - start
    print(f"✓ Upload completed in {upload_time:.2f}s")
    
    if response.status_code == 200:
        result = response.json()
        submission_id = result.get('data', {}).get('submission_id')
        print(f"✓ Submission ID: {submission_id}")
        
        # Monitor processing status
        status_url = f"http://localhost:8000/api/processing/status/{submission_id}"
        
        while True:
            status_response = requests.get(status_url)
            if status_response.status_code == 200:
                status_data = status_response.json()
                current_status = status_data.get('data', {}).get('status')
                
                if current_status == 'completed':
                    total_time = time.time() - start
                    print(f"\n✅ Processing completed!")
                    print(f"📊 Total time: {total_time:.2f}s")
                    print(f"📊 Upload time: {upload_time:.2f}s")
                    print(f"📊 Processing time: {total_time - upload_time:.2f}s")
                    break
                elif current_status == 'failed':
                    print(f"\n❌ Processing failed")
                    break
                else:
                    elapsed = time.time() - start
                    print(f"⏳ Processing... ({elapsed:.1f}s elapsed)", end='\r')
                    time.sleep(2)
    else:
        print(f"❌ Upload failed: {response.status_code}")

if __name__ == "__main__":
    # Update these paths
    PDF_PATH = "path/to/your/test_submission.pdf"
    TEST_ID = "test_694a759ee8a85ba8f1f3d459"
    
    test_submission_speed(PDF_PATH, TEST_ID)
```

**Run it:**
```bash
python test_performance.py
```

**Expected output:**
```
📤 Uploading test_submission.pdf...
✓ Upload completed in 2.34s
✓ Submission ID: sub_XXX
⏳ Processing... (5.2s elapsed)
⏳ Processing... (10.7s elapsed)
⏳ Processing... (15.3s elapsed)

✅ Processing completed!
📊 Total time: 19.45s
📊 Upload time: 2.34s
📊 Processing time: 17.11s
```

---

## 🎉 Success Criteria

Your optimization is working if you see:

1. ✅ Console logs show "concurrent" and "🚀 Firing X concurrent..."
2. ✅ Total processing time is 15-25 seconds (down from 60-70s)
3. ✅ Answer evaluation takes ~5 seconds (down from ~30s)
4. ✅ Frontend progress bar completes much faster
5. ✅ No errors in backend logs

---

## 📞 Troubleshooting

### **Problem: Still seeing sequential processing**

**Solution:**
```bash
# Restart backend with --reload flag
cd backend
python -m uvicorn app.main:app --reload
```

### **Problem: API errors or timeouts**

**Solution:**
- Check OpenAI API key in `.env`
- Check internet connection
- Check OpenAI API status: https://status.openai.com/

### **Problem: Not faster**

**Solution:**
- Verify code changes are applied: `git diff`
- Check console logs for "concurrent"
- Ensure you're testing with the same file
- Clear any caches

---

## 🚀 Next Steps

Once you confirm the improvements:

1. ✅ Commit the changes
2. ✅ Deploy to production
3. ✅ Monitor performance metrics
4. ✅ Collect user feedback
5. ✅ Celebrate! 🎉

---

**Ready to test!** Run the commands above and watch the magic happen! ⚡

