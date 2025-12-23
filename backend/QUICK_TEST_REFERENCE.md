# Quick Test Reference Card

**Quick reference for testing AI Assessment System (Phases 1-4)**

---

## 🚀 Quick Start

```bash
# 1. Navigate to backend
cd backend

# 2. Activate virtual environment
venv\Scripts\activate  # Windows
source venv/bin/activate  # Mac/Linux

# 3. Start server
python app/main.py

# 4. Open API docs
# http://localhost:8000/docs
```

---

## 🧪 Quick Tests (cURL)

### Health Check
```bash
curl http://localhost:8000/health
```

### Validate PDF
```bash
curl -X POST http://localhost:8000/api/upload/validate \
  -F "file=@test_files/question_paper.pdf" \
  -F "upload_type=question_paper"
```

### Upload Question Paper
```bash
curl -X POST http://localhost:8000/api/upload/question-paper \
  -F "file=@test_files/question_paper.pdf" \
  -F "test_id=test_demo_001"
```

### Upload Answer Key
```bash
curl -X POST http://localhost:8000/api/upload/answer-key \
  -F "file=@test_files/answer_key.pdf" \
  -F "test_id=test_demo_001"
```

### Upload Student Submission
```bash
curl -X POST http://localhost:8000/api/upload/student-submission \
  -F "file=@test_files/student_answers.pdf" \
  -F "test_id=test_demo_001" \
  -F "student_count=1"
```

---

## 🗄️ Create Test in MongoDB

**Python script** (`create_test.py`):
```python
from pymongo import MongoClient
from datetime import datetime
import os
from dotenv import load_dotenv

load_dotenv()

client = MongoClient(os.getenv('MONGODB_URI'))
db = client[os.getenv('DATABASE_NAME')]

db.tests.insert_one({
    "test_id": "test_demo_001",
    "teacher_id": "teacher_001",
    "subject": "Science",
    "total_marks": 50,
    "test_name": "Demo Test",
    "status": "draft",
    "upload_timestamp": datetime.utcnow()
})
print("✓ Test created: test_demo_001")
```

---

## 🤖 Test GPT-4 Vision

**Question Parser** (`test_questions.py`):
```python
import asyncio
from app.services.question_parser import QuestionParser

async def test():
    parser = QuestionParser()
    # Replace with your actual image URLs from S3
    image_urls = ["https://your-s3-url/page1.png"]
    questions = await parser.parse_question_paper(image_urls)
    print(f"Found {len(questions)} questions")
    for q in questions:
        print(f"Q{q.q_num}: {q.q_text[:50]}... ({q.max_marks} marks)")

asyncio.run(test())
```

**Answer Key Parser** (`test_answers.py`):
```python
import asyncio
from app.services.answer_key_parser import AnswerKeyParser

async def test():
    parser = AnswerKeyParser()
    image_urls = ["https://your-s3-url/page1.png"]
    answers = await parser.parse_answer_key(image_urls)
    print(f"Found {len(answers)} answers")
    for a in answers:
        print(f"Ans {a.q_num}: {a.model_answer[:50]}...")

asyncio.run(test())
```

**Metadata Extractor** (`test_metadata.py`):
```python
import asyncio
from app.services.metadata_extractor import MetadataExtractor

async def test():
    extractor = MetadataExtractor()
    first_page_url = "https://your-s3-url/page1.png"
    metadata = await extractor.extract_metadata(first_page_url)
    print(f"Name: {metadata.name}")
    print(f"Roll: {metadata.roll_number}")
    print(f"Class: {metadata.class_section}")

asyncio.run(test())
```

**Handwriting Extractor** (`test_handwriting.py`):
```python
import asyncio
from app.services.handwriting_extractor import HandwritingExtractor

async def test():
    extractor = HandwritingExtractor()
    page_urls = [
        "https://your-s3-url/page1.png",
        "https://your-s3-url/page2.png"
    ]
    answers = await extractor.extract_answers(page_urls)
    print(f"Found {len(answers)} answers")
    for a in answers:
        words = len(a['extracted_text'].split())
        print(f"Ans {a['answer_number']}: {words} words")

asyncio.run(test())
```

---

## 📊 Common Checks

### Check MongoDB
```bash
# Connect to MongoDB
mongosh "your-connection-string"

# List collections
show collections

# Count documents
db.tests.countDocuments()
db.submissions.countDocuments()

# Find test
db.tests.findOne({"test_id": "test_demo_001"})
```

### Check S3
```bash
# List files (using AWS CLI)
aws s3 ls s3://ai-assessment-bucket/question-papers/
aws s3 ls s3://ai-assessment-bucket/answer-keys/
aws s3 ls s3://ai-assessment-bucket/student-submissions/
```

### Check Logs
```bash
# Server logs show in terminal where you started the server
# Look for:
# ✓ Success messages
# ✗ Error messages
# 📤 API calls
# 📥 Responses
```

---

## ⚠️ Common Issues

| Issue | Quick Fix |
|-------|-----------|
| Server won't start | Check `.env` file |
| Database error | Verify MongoDB URI |
| S3 error | Check AWS credentials |
| Poppler error | Install poppler-utils |
| GPT error | Check OpenAI API key |
| Upload rejected | Check file size < 50MB |

---

## 📝 .env Template

```env
# MongoDB
MONGODB_URI=mongodb+srv://user:pass@cluster.mongodb.net/
DATABASE_NAME=ai_assessment_system

# AWS S3
AWS_ACCESS_KEY_ID=AKIAXXXXX
AWS_SECRET_ACCESS_KEY=xxxxxx
AWS_REGION=us-east-1
S3_BUCKET_NAME=ai-assessment-bucket

# OpenAI
OPENAI_API_KEY=sk-xxxxx
GPT_MODEL=gpt-4-vision-preview

# App
APP_ENV=development
DEBUG=True
API_PORT=8000
```

---

## 🎯 Test Workflow

1. ✅ Create test in MongoDB
2. ✅ Upload question paper
3. ✅ Upload answer key
4. ✅ Upload student submission
5. ✅ Convert PDFs to images
6. ✅ Run GPT-4 Vision extraction
7. ✅ Verify results

---

**For detailed instructions**: See `TESTING_GUIDE.md`

