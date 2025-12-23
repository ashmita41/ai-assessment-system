# AI Assessment System - Complete Testing Guide

**Version**: Phase 1-4 Complete  
**Last Updated**: December 21, 2025  
**Status**: Ready for End-to-End Testing

---

## 📋 Table of Contents

1. [What We've Built](#what-weve-built)
2. [Prerequisites](#prerequisites)
3. [Environment Setup](#environment-setup)
4. [Starting the Application](#starting-the-application)
5. [Testing Phase 1: Foundation](#testing-phase-1-foundation)
6. [Testing Phase 2: Database](#testing-phase-2-database)
7. [Testing Phase 3: PDF Upload](#testing-phase-3-pdf-upload)
8. [Testing Phase 4: GPT-4 Vision](#testing-phase-4-gpt-4-vision)
9. [End-to-End Test Scenario](#end-to-end-test-scenario)
10. [Troubleshooting](#troubleshooting)

---

## 🎯 What We've Built

### Phase 1: Foundation & Setup ✅
**Components**:
- FastAPI application with automatic API docs
- MongoDB connection and indexing
- AWS S3 file storage integration
- Configuration management
- Health check endpoints

**What Works**:
- Server starts and runs
- Database connects
- S3 uploads/downloads work
- Health status checking

---

### Phase 2: Database & Storage Layer ✅
**Components**:
- 46 Pydantic models for data validation
- 5 MongoDB collection schemas
- Complete data validation layer
- API request/response models

**What Works**:
- Data validation on all inputs
- Type-safe models
- MongoDB document structures defined
- Clear error messages

---

### Phase 3: PDF Processing Module ✅
**Components**:
- PDF to image conversion (200 DPI)
- PDF validation (size, format, pages)
- Image optimization for AI
- 4 upload API endpoints
- 20+ validation functions

**What Works**:
- Upload question papers
- Upload answer keys
- Upload student submissions
- Pre-upload validation
- S3 storage organized by type

---

### Phase 4: GPT-4 Vision Integration ✅
**Components**:
- GPT-4 Vision API service
- Question paper parser
- Answer key parser
- Student metadata extractor
- Handwriting extractor

**What Works**:
- Extract questions from images
- Extract model answers from images
- Extract student information
- Extract handwritten answers
- Batch processing
- Quality assessment

---

## 📦 Prerequisites

### System Requirements

1. **Python 3.10 or higher**
   ```bash
   python --version
   # Should output: Python 3.10.x or higher
   ```

2. **Poppler** (for PDF processing)
   - **Windows**: Download from https://github.com/oschwartz10612/poppler-windows
     - Extract to `C:\poppler`
     - Add `C:\poppler\Library\bin` to PATH
   - **macOS**: `brew install poppler`
   - **Linux**: `sudo apt-get install poppler-utils`

3. **Git** (for version control)
   ```bash
   git --version
   ```

### Cloud Services Required

1. **MongoDB Atlas** (Free Tier Available)
   - Sign up: https://cloud.mongodb.com/
   - Create a cluster
   - Get connection string

2. **AWS S3** (Free Tier Available)
   - AWS Account: https://aws.amazon.com/
   - Create S3 bucket
   - Create IAM user with S3 access
   - Get access key & secret key

3. **OpenAI API** (Requires Payment)
   - Sign up: https://platform.openai.com/
   - Add payment method
   - Generate API key
   - Check you have GPT-4 Vision access

---

## ⚙️ Environment Setup

### Step 1: Navigate to Backend Directory

```bash
cd "D:\Chrome Downloads\ai-assessment-system\backend"
```

### Step 2: Create Virtual Environment

```bash
# Create virtual environment
python -m venv venv

# Activate it
# Windows PowerShell:
.\venv\Scripts\Activate.ps1

# Windows CMD:
venv\Scripts\activate.bat

# macOS/Linux:
source venv/bin/activate
```

### Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

**Expected Output**:
```
Successfully installed fastapi-0.104.1 uvicorn-0.24.0 pymongo-4.6.0...
```

### Step 4: Configure Environment Variables

Create `.env` file in `backend/` directory:

```bash
# Copy template
copy .env.example .env
```

Edit `.env` file with your actual credentials:

```env
# ============================================================================
# Application Configuration
# ============================================================================
APP_ENV=development
DEBUG=True
API_PORT=8000
API_HOST=0.0.0.0
LOG_LEVEL=INFO

# ============================================================================
# MongoDB Configuration
# ============================================================================
# Replace with your MongoDB Atlas connection string
MONGODB_URI=mongodb+srv://username:password@cluster0.xxxxx.mongodb.net/?retryWrites=true&w=majority
DATABASE_NAME=ai_assessment_system

# ============================================================================
# AWS S3 Configuration
# ============================================================================
# Replace with your AWS credentials
AWS_ACCESS_KEY_ID=AKIAXXXXXXXXXXXXX
AWS_SECRET_ACCESS_KEY=xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
AWS_REGION=us-east-1
S3_BUCKET_NAME=ai-assessment-bucket

# Folder structure (don't change unless needed)
S3_QUESTION_PAPERS_FOLDER=question-papers
S3_ANSWER_KEYS_FOLDER=answer-keys
S3_SUBMISSIONS_FOLDER=student-submissions
S3_EXTRACTED_PAGES_FOLDER=extracted-pages

# ============================================================================
# OpenAI Configuration
# ============================================================================
# Replace with your OpenAI API key
OPENAI_API_KEY=sk-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
GPT_MODEL=gpt-4-vision-preview
GPT_MAX_TOKENS=4096
GPT_TEMPERATURE=0.2

# ============================================================================
# Processing Configuration
# ============================================================================
MAX_PAGES_PER_STUDENT=20
MAX_FILE_SIZE_MB=50
PROCESSING_TIMEOUT_SECONDS=300

# ============================================================================
# Retry Configuration
# ============================================================================
MAX_RETRIES=3
RETRY_DELAY_SECONDS=2
```

### Step 5: Create S3 Bucket

Using AWS Console or AWS CLI:

```bash
# Using AWS CLI (if installed)
aws s3 mb s3://ai-assessment-bucket --region us-east-1

# Set public access block (keep private)
aws s3api put-public-access-block \
  --bucket ai-assessment-bucket \
  --public-access-block-configuration \
  "BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true"
```

**Or manually**:
1. Go to AWS Console → S3
2. Click "Create bucket"
3. Name: `ai-assessment-bucket` (must match .env)
4. Region: `us-east-1` (must match .env)
5. Keep "Block all public access" checked
6. Click "Create bucket"

---

## 🚀 Starting the Application

### Method 1: Direct Run

```bash
python app/main.py
```

### Method 2: Using Uvicorn

```bash
uvicorn app.main:app --reload --port 8000
```

### Expected Output

```
======================================================================
🚀 AI Assessment System Starting...
======================================================================
✓ Configuration loaded successfully
✓ Environment: development
✓ Debug Mode: True
✓ Database: ai_assessment_system
✓ S3 Bucket: ai-assessment-bucket
✓ GPT Model: gpt-4-vision-preview

✓ Successfully connected to MongoDB
✓ Database initialized successfully
✓ Database health check passed

📊 Application Configuration:
   Environment: development
   Debug Mode: True
   Port: 8000
   Database: ai_assessment_system
   S3 Bucket: ai-assessment-bucket
   GPT Model: gpt-4-vision-preview

✓ API routes registered successfully
✓ Application startup complete!
📝 API Documentation: http://localhost:8000/docs
🔍 Health Check: http://localhost:8000/health
======================================================================

INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
```

### If You See Errors

**Configuration Error**:
- Check your `.env` file has all required variables
- Verify credentials are correct

**Database Connection Failed**:
- Verify MongoDB URI is correct
- Check IP whitelist in MongoDB Atlas
- Ensure network connectivity

**Poppler Not Found**:
- Install poppler-utils for your OS
- Add to PATH on Windows
- Restart terminal after installation

---

## 🧪 Testing Phase 1: Foundation

### Test 1.1: Health Check

**Purpose**: Verify API is running and database is connected

```bash
curl http://localhost:8000/health
```

**Expected Response**:
```json
{
  "status": "healthy",
  "api": "running",
  "database": "connected",
  "version": "1.0.0",
  "environment": "development"
}
```

### Test 1.2: Root Endpoint

```bash
curl http://localhost:8000/
```

**Expected Response**:
```json
{
  "message": "Welcome to AI Assessment System API",
  "version": "1.0.0",
  "documentation": "/docs",
  "health_check": "/health",
  "status": "operational"
}
```

### Test 1.3: API Documentation

Open in browser: http://localhost:8000/docs

**Expected**:
- Swagger UI interface
- List of all endpoints
- Interactive API testing

### Test 1.4: Database Connection

Check server logs for:
```
✓ Successfully connected to MongoDB
✓ Database initialized successfully
✓ Database health check passed
```

### Test 1.5: S3 Connection

**Manual Test** (Optional):
```bash
# Using Python
python -c "from app.utils.s3_handler import get_s3_client; client = get_s3_client(); print('S3 Connection:', client.list_buckets())"
```

---

## 🗄️ Testing Phase 2: Database

### Test 2.1: Create Test Record

**Purpose**: Verify MongoDB write operations

```bash
curl -X POST http://localhost:8000/api/test-db \
  -H "Content-Type: application/json" \
  -d '{
    "teacher_id": "teacher_test_001",
    "subject": "Science",
    "total_marks": 50
  }'
```

**Note**: This endpoint doesn't exist yet (will create in Phase 5+), but database structure is ready.

### Test 2.2: Verify Collections

Using MongoDB Compass or CLI:

```bash
# MongoDB Shell
mongosh "your-connection-string"

# List databases
show dbs

# Use our database
use ai_assessment_system

# List collections
show collections

# Should show: tests, students, submissions, evaluations, logs
```

### Test 2.3: Check Indexes

```bash
# In MongoDB Shell
db.tests.getIndexes()
db.students.getIndexes()
db.submissions.getIndexes()
db.evaluations.getIndexes()
```

**Expected**: Indexes on test_id, student_id, etc.

---

## 📄 Testing Phase 3: PDF Upload

### Prepare Test Files

You mentioned you have:
1. Question paper PDF
2. Answer key PDF
3. Student answer sheet PDF (1 student)

Place these in a `test_files/` directory for easy access.

### Test 3.1: Validate PDF (Pre-upload Check)

**Purpose**: Test PDF before uploading

```bash
curl -X POST http://localhost:8000/api/upload/validate \
  -F "file=@test_files/question_paper.pdf" \
  -F "upload_type=question_paper"
```

**Expected Response**:
```json
{
  "status": "success",
  "message": "PDF is valid and ready for upload",
  "data": {
    "filename": "question_paper.pdf",
    "page_count": 5,
    "file_size_mb": 2.34,
    "is_valid": true
  }
}
```

**If Invalid**:
```json
{
  "detail": "Invalid PDF: File size (52.5 MB) exceeds maximum (20 MB)"
}
```

### Test 3.2: Create Test First

Before uploading files, we need a test record.

**Using MongoDB directly** (for now):

```javascript
// In MongoDB Shell or Compass
db.tests.insertOne({
  "test_id": "test_demo_001",
  "teacher_id": "teacher_001",
  "subject": "Science",
  "total_marks": 50,
  "test_name": "Chapter 5 Assessment",
  "status": "draft",
  "upload_timestamp": new Date()
})
```

**Or using Python**:

```python
from pymongo import MongoClient
from datetime import datetime
import os
from dotenv import load_dotenv

load_dotenv()

client = MongoClient(os.getenv('MONGODB_URI'))
db = client[os.getenv('DATABASE_NAME')]

test_doc = {
    "test_id": "test_demo_001",
    "teacher_id": "teacher_001",
    "subject": "Science",
    "total_marks": 50,
    "test_name": "Chapter 5 Assessment",
    "status": "draft",
    "upload_timestamp": datetime.utcnow()
}

result = db.tests.insert_one(test_doc)
print(f"Test created: {test_doc['test_id']}")
```

### Test 3.3: Upload Question Paper

```bash
curl -X POST http://localhost:8000/api/upload/question-paper \
  -F "file=@test_files/question_paper.pdf" \
  -F "test_id=test_demo_001"
```

**Expected Response**:
```json
{
  "status": "success",
  "message": "Question paper uploaded successfully",
  "data": {
    "test_id": "test_demo_001",
    "question_paper_s3_url": "https://ai-assessment-bucket.s3.us-east-1.amazonaws.com/question-papers/question_paper_abc123_question_paper.pdf",
    "status": "uploaded",
    "message": "Question paper uploaded successfully. 5 pages detected."
  },
  "timestamp": "2025-12-21T10:30:00"
}
```

**Verify**:
1. Check S3 bucket for file in `question-papers/` folder
2. Check MongoDB `tests` collection for updated `question_paper_s3_url`

### Test 3.4: Upload Answer Key

```bash
curl -X POST http://localhost:8000/api/upload/answer-key \
  -F "file=@test_files/answer_key.pdf" \
  -F "test_id=test_demo_001"
```

**Expected Response**:
```json
{
  "status": "success",
  "message": "Answer key uploaded successfully",
  "data": {
    "test_id": "test_demo_001",
    "answer_key_s3_url": "https://ai-assessment-bucket.s3.us-east-1.amazonaws.com/answer-keys/answer_key_xyz789_answer_key.pdf",
    "status": "uploaded",
    "message": "Answer key uploaded successfully. 5 pages detected."
  }
}
```

### Test 3.5: Upload Student Submission

```bash
curl -X POST http://localhost:8000/api/upload/student-submission \
  -F "file=@test_files/student_answers.pdf" \
  -F "test_id=test_demo_001" \
  -F "student_count=1" \
  -F "notes=Test submission for demo"
```

**Expected Response**:
```json
{
  "status": "success",
  "message": "Student submission uploaded successfully",
  "data": {
    "batch_id": "sub_abc123",
    "test_id": "test_demo_001",
    "submission_ids": ["sub_abc123"],
    "total_submissions": 1,
    "status": "pending",
    "message": "Submission uploaded successfully. 3 pages detected. Processing will begin shortly."
  }
}
```

**Verify**:
1. File in S3 `student-submissions/` folder
2. Record in MongoDB `submissions` collection
3. Status is `pending`

---

## 🤖 Testing Phase 4: GPT-4 Vision

### Prerequisites for Phase 4 Testing

**Important**: These tests will consume OpenAI API credits!
- Estimate: $0.10 - $0.50 per test run
- Ensure you have API credits available

### Test 4.1: Convert PDF to Images

First, we need to convert uploaded PDFs to images for GPT-4 Vision.

**Create test script** (`test_pdf_conversion.py`):

```python
import asyncio
from app.services.pdf_processor import get_pdf_processor
from app.utils.s3_handler import download_file_from_s3
import os
from dotenv import load_dotenv

load_dotenv()

async def test_pdf_conversion():
    # Get S3 URLs from previous uploads
    # Replace with actual URLs from Test 3.3, 3.4, 3.5
    
    question_paper_url = "https://..."  # From Test 3.3
    answer_key_url = "https://..."      # From Test 3.4
    submission_url = "https://..."       # From Test 3.5
    
    processor = get_pdf_processor()
    
    # Test question paper
    print("Converting question paper...")
    pdf_bytes = await download_file_from_s3(question_paper_url)
    images = await processor.pdf_to_images(pdf_bytes)
    print(f"✓ Converted {len(images)} pages")
    
    return images  # Returns list of image bytes

# Run test
asyncio.run(test_pdf_conversion())
```

**Run**:
```bash
python test_pdf_conversion.py
```

### Test 4.2: Parse Question Paper

**Create test script** (`test_question_parser.py`):

```python
import asyncio
from app.services.pdf_processor import get_pdf_processor
from app.services.question_parser import QuestionParser
from app.utils.s3_handler import download_file_from_s3, upload_file_to_s3
import os
from dotenv import load_dotenv

load_dotenv()

async def test_question_parsing():
    # Step 1: Get question paper from S3
    question_paper_url = "https://..."  # From Test 3.3
    
    # Step 2: Convert to images
    processor = get_pdf_processor()
    pdf_bytes = await download_file_from_s3(question_paper_url)
    image_bytes_list = await processor.pdf_to_images(pdf_bytes)
    
    # Step 3: Upload images to S3
    image_urls = []
    for idx, img_bytes in enumerate(image_bytes_list, 1):
        s3_url = await upload_file_to_s3(
            img_bytes,
            f"question_paper_page_{idx}.png",
            "extracted-pages",
            "image/png"
        )
        image_urls.append(s3_url)
        print(f"✓ Uploaded page {idx}: {s3_url}")
    
    # Step 4: Parse with GPT-4 Vision
    parser = QuestionParser()
    questions = await parser.parse_question_paper(image_urls)
    
    # Step 5: Display results
    print(f"\n{'='*70}")
    print(f"QUESTION PARSING RESULTS")
    print(f"{'='*70}")
    print(f"Total Questions: {len(questions)}")
    
    for q in questions:
        print(f"\nQ{q.q_num}: {q.q_text[:100]}...")
        print(f"  Max Marks: {q.max_marks}")
    
    # Validation
    is_valid, warnings = parser.validate_questions(questions)
    print(f"\nValidation: {'✓ PASS' if is_valid else '✗ FAIL'}")
    if warnings:
        print("Warnings:")
        for w in warnings:
            print(f"  - {w}")
    
    return questions

# Run test
questions = asyncio.run(test_question_parsing())
```

**Run**:
```bash
python test_question_parser.py
```

**Expected Output**:
```
Converting question paper to images...
✓ Converted page 1 to PNG (245678 bytes)
✓ Converted page 2 to PNG (198432 bytes)
...
✓ Uploaded page 1: https://...
✓ Uploaded page 2: https://...

======================================================================
📄 Parsing Question Paper (2 pages)
======================================================================

📄 Processing page 1/2
📤 Sending request to GPT-4 Vision (attempt 1/3)
✓ Received response from GPT-4 Vision
  Tokens used: 1234
✓ Found 3 questions on page 1
  Q1: What is the water cycle?... (5 marks)
  Q2: Explain evaporation... (10 marks)
  Q3: Draw and label the water cycle diagram... (5 marks)

📄 Processing page 2/2
...

======================================================================
✓ Total Questions Extracted: 5
======================================================================

QUESTION PARSING RESULTS
Total Questions: 5

Q1: What is the water cycle? Explain all its stages in detail...
  Max Marks: 5.0

Q2: Explain the process of evaporation with examples...
  Max Marks: 10.0
...

Validation: ✓ PASS
```

### Test 4.3: Parse Answer Key

**Create test script** (`test_answer_key_parser.py`):

```python
import asyncio
from app.services.pdf_processor import get_pdf_processor
from app.services.answer_key_parser import AnswerKeyParser
from app.utils.s3_handler import download_file_from_s3, upload_file_to_s3

async def test_answer_key_parsing():
    # Get answer key from S3
    answer_key_url = "https://..."  # From Test 3.4
    
    # Convert to images
    processor = get_pdf_processor()
    pdf_bytes = await download_file_from_s3(answer_key_url)
    image_bytes_list = await processor.pdf_to_images(pdf_bytes)
    
    # Upload images
    image_urls = []
    for idx, img_bytes in enumerate(image_bytes_list, 1):
        s3_url = await upload_file_to_s3(
            img_bytes,
            f"answer_key_page_{idx}.png",
            "extracted-pages",
            "image/png"
        )
        image_urls.append(s3_url)
    
    # Parse with GPT-4 Vision
    parser = AnswerKeyParser()
    answers = await parser.parse_answer_key(image_urls)
    
    # Display results
    print(f"\n{'='*70}")
    print(f"ANSWER KEY PARSING RESULTS")
    print(f"{'='*70}")
    print(f"Total Answers: {len(answers)}")
    
    for ans in answers:
        print(f"\nAns {ans.q_num}: {ans.model_answer[:150]}...")
    
    return answers

answers = asyncio.run(test_answer_key_parsing())
```

### Test 4.4: Extract Student Metadata

**Create test script** (`test_metadata_extractor.py`):

```python
import asyncio
from app.services.pdf_processor import get_pdf_processor
from app.services.metadata_extractor import MetadataExtractor
from app.utils.s3_handler import download_file_from_s3, upload_file_to_s3

async def test_metadata_extraction():
    # Get student submission from S3
    submission_url = "https://..."  # From Test 3.5
    
    # Convert to images
    processor = get_pdf_processor()
    pdf_bytes = await download_file_from_s3(submission_url)
    image_bytes_list = await processor.pdf_to_images(pdf_bytes)
    
    # Upload first page (where metadata usually is)
    first_page_bytes = image_bytes_list[0]
    first_page_url = await upload_file_to_s3(
        first_page_bytes,
        "student_page_1.png",
        "extracted-pages",
        "image/png"
    )
    
    # Extract metadata with GPT-4 Vision
    extractor = MetadataExtractor()
    metadata = await extractor.extract_metadata(first_page_url)
    
    # Display results
    print(f"\n{'='*70}")
    print(f"STUDENT METADATA EXTRACTION RESULTS")
    print(f"{'='*70}")
    print(f"Name: {metadata.name or 'Not found'}")
    print(f"Roll Number: {metadata.roll_number or 'Not found'}")
    print(f"Class: {metadata.class_section or 'Not found'}")
    print(f"Date: {metadata.date or 'Not found'}")
    print(f"Confidence: {metadata.confidence}")
    print(f"Complete: {metadata.is_complete()}")
    
    return metadata

metadata = asyncio.run(test_metadata_extraction())
```

### Test 4.5: Extract Handwritten Answers

**Create test script** (`test_handwriting_extractor.py`):

```python
import asyncio
from app.services.pdf_processor import get_pdf_processor
from app.services.handwriting_extractor import HandwritingExtractor
from app.utils.s3_handler import download_file_from_s3, upload_file_to_s3

async def test_handwriting_extraction():
    # Get student submission from S3
    submission_url = "https://..."  # From Test 3.5
    
    # Convert to images
    processor = get_pdf_processor()
    pdf_bytes = await download_file_from_s3(submission_url)
    image_bytes_list = await processor.pdf_to_images(pdf_bytes)
    
    # Upload all pages
    page_urls = []
    for idx, img_bytes in enumerate(image_bytes_list, 1):
        s3_url = await upload_file_to_s3(
            img_bytes,
            f"student_page_{idx}.png",
            "extracted-pages",
            "image/png"
        )
        page_urls.append(s3_url)
    
    # Extract answers with GPT-4 Vision
    extractor = HandwritingExtractor()
    answers = await extractor.extract_answers(page_urls)
    
    # Display results
    print(f"\n{'='*70}")
    print(f"HANDWRITING EXTRACTION RESULTS")
    print(f"{'='*70}")
    print(f"Total Answers: {len(answers)}")
    
    for ans in answers:
        print(f"\n{'='*50}")
        print(f"Answer {ans['answer_number']}:")
        print(f"{'='*50}")
        print(ans['extracted_text'][:300] + "...")
        print(f"\nWord Count: {len(ans['extracted_text'].split())}")
        print(f"Source Pages: {ans.get('source_pages', [])}")
        
        # Quality check
        quality = extractor.assess_answer_quality(ans)
        if quality['warnings']:
            print(f"⚠️  Warnings: {', '.join(quality['warnings'])}")
    
    return answers

answers = asyncio.run(test_handwriting_extraction())
```

---

## 🎯 End-to-End Test Scenario

### Complete Test Flow

This test runs through the entire workflow with your actual PDFs.

**Create** (`test_end_to_end.py`):

```python
import asyncio
from pymongo import MongoClient
from datetime import datetime
import os
from dotenv import load_dotenv

from app.services.pdf_processor import get_pdf_processor
from app.services.question_parser import QuestionParser
from app.services.answer_key_parser import AnswerKeyParser
from app.services.metadata_extractor import MetadataExtractor
from app.services.handwriting_extractor import HandwritingExtractor
from app.utils.s3_handler import download_file_from_s3, upload_file_to_s3

load_dotenv()

# MongoDB connection
client = MongoClient(os.getenv('MONGODB_URI'))
db = client[os.getenv('DATABASE_NAME')]

async def run_end_to_end_test():
    print("="*70)
    print("AI ASSESSMENT SYSTEM - END-TO-END TEST")
    print("="*70)
    
    # Configuration
    test_id = "test_demo_001"
    question_paper_url = "YOUR_S3_URL_FROM_TEST_3.3"
    answer_key_url = "YOUR_S3_URL_FROM_TEST_3.4"
    submission_url = "YOUR_S3_URL_FROM_TEST_3.5"
    
    # Initialize services
    processor = get_pdf_processor()
    
    # ========================================================================
    # STEP 1: Parse Question Paper
    # ========================================================================
    print("\n" + "="*70)
    print("STEP 1: Parsing Question Paper")
    print("="*70)
    
    # Download and convert
    qp_bytes = await download_file_from_s3(question_paper_url)
    qp_images = await processor.pdf_to_images(qp_bytes)
    
    # Upload images
    qp_image_urls = []
    for idx, img in enumerate(qp_images, 1):
        url = await upload_file_to_s3(
            img, f"qp_page_{idx}.png", "extracted-pages", "image/png"
        )
        qp_image_urls.append(url)
    
    # Parse questions
    question_parser = QuestionParser()
    questions = await question_parser.parse_question_paper(qp_image_urls)
    
    print(f"✓ Extracted {len(questions)} questions")
    total_marks = sum(q.max_marks for q in questions)
    print(f"✓ Total marks: {total_marks}")
    
    # Update database
    db.tests.update_one(
        {"test_id": test_id},
        {"$set": {
            "question_structure": [q.dict() for q in questions],
            "total_marks": total_marks
        }}
    )
    
    # ========================================================================
    # STEP 2: Parse Answer Key
    # ========================================================================
    print("\n" + "="*70)
    print("STEP 2: Parsing Answer Key")
    print("="*70)
    
    # Download and convert
    ak_bytes = await download_file_from_s3(answer_key_url)
    ak_images = await processor.pdf_to_images(ak_bytes)
    
    # Upload images
    ak_image_urls = []
    for idx, img in enumerate(ak_images, 1):
        url = await upload_file_to_s3(
            img, f"ak_page_{idx}.png", "extracted-pages", "image/png"
        )
        ak_image_urls.append(url)
    
    # Parse answer key
    answer_key_parser = AnswerKeyParser()
    model_answers = await answer_key_parser.parse_answer_key(ak_image_urls)
    
    print(f"✓ Extracted {len(model_answers)} model answers")
    
    # Update database
    db.tests.update_one(
        {"test_id": test_id},
        {"$set": {
            "answer_key_data": [a.dict() for a in model_answers]
        }}
    )
    
    # ========================================================================
    # STEP 3: Extract Student Metadata
    # ========================================================================
    print("\n" + "="*70)
    print("STEP 3: Extracting Student Metadata")
    print("="*70)
    
    # Download and convert
    sub_bytes = await download_file_from_s3(submission_url)
    sub_images = await processor.pdf_to_images(sub_bytes)
    
    # Upload images
    sub_image_urls = []
    for idx, img in enumerate(sub_images, 1):
        url = await upload_file_to_s3(
            img, f"student_page_{idx}.png", "extracted-pages", "image/png"
        )
        sub_image_urls.append(url)
    
    # Extract metadata from first page
    metadata_extractor = MetadataExtractor()
    metadata = await metadata_extractor.extract_metadata(sub_image_urls[0])
    
    print(f"✓ Student Name: {metadata.name}")
    print(f"✓ Roll Number: {metadata.roll_number}")
    print(f"✓ Class: {metadata.class_section}")
    print(f"✓ Confidence: {metadata.confidence}")
    
    # ========================================================================
    # STEP 4: Extract Student Answers
    # ========================================================================
    print("\n" + "="*70)
    print("STEP 4: Extracting Handwritten Answers")
    print("="*70)
    
    # Extract all answers
    handwriting_extractor = HandwritingExtractor()
    student_answers = await handwriting_extractor.extract_answers(sub_image_urls)
    
    print(f"✓ Extracted {len(student_answers)} answers")
    
    for ans in student_answers:
        word_count = len(ans['extracted_text'].split())
        print(f"  Ans {ans['answer_number']}: {word_count} words")
    
    # ========================================================================
    # SUMMARY
    # ========================================================================
    print("\n" + "="*70)
    print("TEST COMPLETE - SUMMARY")
    print("="*70)
    print(f"Test ID: {test_id}")
    print(f"Questions Parsed: {len(questions)}")
    print(f"Model Answers: {len(model_answers)}")
    print(f"Student: {metadata.name} ({metadata.roll_number})")
    print(f"Student Answers: {len(student_answers)}")
    print(f"\nStatus: ✅ Ready for Evaluation (Phase 5+)")
    print("="*70)
    
    return {
        "questions": questions,
        "model_answers": model_answers,
        "student_metadata": metadata,
        "student_answers": student_answers
    }

# Run the test
if __name__ == "__main__":
    result = asyncio.run(run_end_to_end_test())
```

**Run**:
```bash
python test_end_to_end.py
```

**Expected**: Complete extraction of all data ready for evaluation!

---

## 🐛 Troubleshooting

### Issue 1: "Configuration Error"
**Symptom**: Server won't start
**Solutions**:
1. Check `.env` file exists
2. Verify all required variables set
3. Check for typos in variable names
4. Ensure no extra spaces

### Issue 2: "Database connection failed"
**Symptom**: `ServerSelectionTimeoutError`
**Solutions**:
1. Verify MongoDB URI correct
2. Check IP whitelist (MongoDB Atlas → Network Access)
3. Test connection: `mongosh "your-uri"`
4. Check network/firewall

### Issue 3: "Poppler not found"
**Symptom**: `pdf2image` fails
**Solutions**:
1. Install poppler for your OS
2. Add to PATH (Windows)
3. Restart terminal
4. Test: `pdftoppm -v`

### Issue 4: "OpenAI API Error"
**Symptom**: GPT-4 Vision calls fail
**Solutions**:
1. Verify API key correct
2. Check you have credits
3. Verify GPT-4 Vision access
4. Check rate limits
5. View usage: https://platform.openai.com/usage

### Issue 5: "S3 Access Denied"
**Symptom**: Can't upload to S3
**Solutions**:
1. Verify AWS credentials
2. Check IAM user has S3 permissions
3. Verify bucket exists
4. Check bucket region matches .env

### Issue 6: "File too large"
**Symptom**: Upload rejected
**Solutions**:
1. Check file size < 50MB
2. Compress PDF if needed
3. Reduce page count if test
4. Adjust `MAX_FILE_SIZE_MB` in .env

---

## 📊 Success Criteria

Your system is working correctly if:

✅ Health check returns "healthy"  
✅ API docs load at /docs  
✅ PDFs upload successfully  
✅ Files appear in S3 bucket  
✅ MongoDB collections populated  
✅ Questions extracted correctly  
✅ Answer key parsed  
✅ Student metadata extracted  
✅ Handwritten answers extracted  
✅ No errors in server logs  

---

## 📝 Test Results Checklist

Copy this checklist and mark as you test:

```
Phase 1 - Foundation
[ ] Health check works
[ ] API docs accessible
[ ] MongoDB connected
[ ] S3 configured

Phase 2 - Database
[ ] Collections created
[ ] Indexes created
[ ] Can insert test data

Phase 3 - PDF Upload
[ ] Validation works
[ ] Question paper uploads
[ ] Answer key uploads
[ ] Student submission uploads
[ ] Files in S3
[ ] Records in MongoDB

Phase 4 - GPT-4 Vision
[ ] Question parsing works
[ ] Answer key parsing works
[ ] Metadata extraction works
[ ] Handwriting extraction works
[ ] Quality assessment works
[ ] Batch processing works

End-to-End
[ ] Complete workflow runs
[ ] All data extracted
[ ] Ready for Phase 5
```

---

## 🚀 Next Steps

After successful testing:

1. **Document any issues** encountered
2. **Save test results** for reference
3. **Commit code** to git
4. **Get approval** for Phase 5
5. **Proceed to Phase 5**: Answer Extraction & Alignment

---

**Testing Guide Version**: 1.0  
**Last Updated**: December 21, 2025  
**Status**: Ready for Testing

