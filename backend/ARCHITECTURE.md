# AI Assessment System - Architecture Overview

**Current State**: Phase 1-4 Complete  
**Last Updated**: December 21, 2025

---

## 🏗️ System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                      AI ASSESSMENT SYSTEM                        │
└─────────────────────────────────────────────────────────────────┘

┌─────────────┐      ┌──────────────┐      ┌──────────────┐
│   Teacher   │      │   Student    │      │    Admin     │
│  (Uploads)  │      │ (No direct   │      │  (Future)    │
│             │      │  interaction)│      │              │
└──────┬──────┘      └──────────────┘      └──────┬───────┘
       │                                           │
       │  Upload PDFs                              │
       ▼                                           ▼
┌─────────────────────────────────────────────────────────────┐
│                     FastAPI Backend                          │
│  ┌─────────────────────────────────────────────────────┐    │
│  │                 app/main.py                          │    │
│  │  - CORS, Logging, Error Handling                     │    │
│  │  - Lifespan management                               │    │
│  └──────────────────┬──────────────────────────────────┘    │
│                     │                                        │
│  ┌──────────────────┴──────────────────┐                    │
│  │          Routes (app/routes/)        │                    │
│  │  - upload.py (Phase 3)               │                    │
│  │  - tests.py (Phase 5+)               │                    │
│  │  - students.py (Phase 5+)            │                    │
│  │  - submissions.py (Phase 5+)         │                    │
│  │  - evaluations.py (Phase 6+)         │                    │
│  └──────────────────┬──────────────────┘                    │
│                     │                                        │
│  ┌──────────────────┴──────────────────┐                    │
│  │        Services (app/services/)      │                    │
│  │  ┌────────────────────────────────┐ │                    │
│  │  │  PDF Processing                 │ │                    │
│  │  │  - pdf_processor.py             │ │                    │
│  │  │  - PDF → Images (200 DPI)       │ │                    │
│  │  │  - Validation, Splitting        │ │                    │
│  │  └────────────────────────────────┘ │                    │
│  │  ┌────────────────────────────────┐ │                    │
│  │  │  GPT-4 Vision Services          │ │                    │
│  │  │  - gpt_vision_service.py (Base) │ │                    │
│  │  │  - question_parser.py           │ │                    │
│  │  │  - answer_key_parser.py         │ │                    │
│  │  │  - metadata_extractor.py        │ │                    │
│  │  │  - handwriting_extractor.py     │ │                    │
│  │  └────────────────────────────────┘ │                    │
│  │  ┌────────────────────────────────┐ │                    │
│  │  │  Future Services (Phase 5+)     │ │                    │
│  │  │  - evaluator.py                 │ │                    │
│  │  │  - alignment.py                 │ │                    │
│  │  │  - report_generator.py          │ │                    │
│  │  └────────────────────────────────┘ │                    │
│  └──────────────────┬──────────────────┘                    │
│                     │                                        │
│  ┌──────────────────┴──────────────────┐                    │
│  │         Utils (app/utils/)           │                    │
│  │  - s3_handler.py (S3 operations)     │                    │
│  │  - validators.py (Input validation)  │                    │
│  └──────────────────┬──────────────────┘                    │
│                     │                                        │
│  ┌──────────────────┴──────────────────┐                    │
│  │      Models (app/models/)            │                    │
│  │  - test.py (46 Pydantic models)      │                    │
│  │  - student.py                        │                    │
│  │  - submission.py                     │                    │
│  │  - evaluation.py                     │                    │
│  │  - common.py                         │                    │
│  └──────────────────┬──────────────────┘                    │
│                     │                                        │
│  ┌──────────────────┴──────────────────┐                    │
│  │      Database (app/database.py)      │                    │
│  │  - Connection pooling                │                    │
│  │  - Index management                  │                    │
│  │  - Health checks                     │                    │
│  └──────────────────┬──────────────────┘                    │
│                     │                                        │
│  ┌──────────────────┴──────────────────┐                    │
│  │      Config (app/config.py)          │                    │
│  │  - Environment variables             │                    │
│  │  - Pydantic settings                 │                    │
│  └─────────────────────────────────────┘                    │
└──────────────┬──────────────────┬────────────────┬──────────┘
               │                  │                │
               ▼                  ▼                ▼
    ┌──────────────┐   ┌──────────────┐   ┌──────────────┐
    │   MongoDB    │   │    AWS S3     │   │ OpenAI API   │
    │   (Atlas)    │   │  (Storage)    │   │ (GPT-4 Vision)│
    │              │   │               │   │              │
    │ Collections: │   │ Folders:      │   │ Models:      │
    │ - tests      │   │ - questions   │   │ - gpt-4-vision│
    │ - students   │   │ - answers     │   │ - gpt-4o     │
    │ - submissions│   │ - submissions │   │              │
    │ - evaluations│   │ - extracted   │   │              │
    │ - logs       │   │               │   │              │
    └──────────────┘   └──────────────┘   └──────────────┘
```

---

## 📊 Data Flow

### 1. Question Paper Upload Flow (Phase 3)

```
Teacher uploads PDF
        ↓
┌───────────────────────────────┐
│ API: POST /upload/question-   │
│      paper                     │
└───────┬───────────────────────┘
        ↓
┌───────────────────────────────┐
│ Validate PDF                   │
│ - Size < 50MB                  │
│ - Valid PDF format             │
│ - Not corrupted                │
└───────┬───────────────────────┘
        ↓
┌───────────────────────────────┐
│ Upload to S3                   │
│ Folder: question-papers/       │
│ Name: {test_id}_question.pdf   │
└───────┬───────────────────────┘
        ↓
┌───────────────────────────────┐
│ Update MongoDB                 │
│ tests collection               │
│ - question_paper_s3_url        │
│ - status: 'uploaded'           │
└───────┬───────────────────────┘
        ↓
   Return S3 URL
```

### 2. Answer Key Upload Flow (Phase 3)

```
Teacher uploads PDF
        ↓
┌───────────────────────────────┐
│ API: POST /upload/answer-key   │
└───────┬───────────────────────┘
        ↓
┌───────────────────────────────┐
│ Validate PDF                   │
└───────┬───────────────────────┘
        ↓
┌───────────────────────────────┐
│ Upload to S3                   │
│ Folder: answer-keys/           │
└───────┬───────────────────────┘
        ↓
┌───────────────────────────────┐
│ Update MongoDB                 │
│ tests collection               │
│ - answer_key_s3_url            │
└───────────────────────────────┘
```

### 3. Student Submission Upload Flow (Phase 3)

```
Teacher uploads PDF (single/batch)
        ↓
┌───────────────────────────────┐
│ API: POST /upload/student-     │
│      submission                │
└───────┬───────────────────────┘
        ↓
┌───────────────────────────────┐
│ Validate PDF                   │
│ - Size, format                 │
│ - Expected student count       │
└───────┬───────────────────────┘
        ↓
┌───────────────────────────────┐
│ Upload to S3                   │
│ Folder: student-submissions/   │
└───────┬───────────────────────┘
        ↓
┌───────────────────────────────┐
│ Create submission record       │
│ submissions collection         │
│ - status: 'pending'            │
│ - batch_id                     │
└───────┬───────────────────────┘
        ↓
   Return batch_id
```

### 4. Question Paper Parsing Flow (Phase 4)

```
S3 URL (question paper PDF)
        ↓
┌───────────────────────────────┐
│ pdf_processor.py               │
│ - Download from S3             │
│ - Convert PDF → Images (200DPI)│
│ - Optimize for GPT-4 Vision    │
└───────┬───────────────────────┘
        ↓
┌───────────────────────────────┐
│ Upload images to S3            │
│ Folder: extracted-pages/       │
└───────┬───────────────────────┘
        ↓
┌───────────────────────────────┐
│ question_parser.py             │
│ - Send images to GPT-4 Vision  │
│ - Extract questions            │
│   * Question number            │
│   * Question text              │
│   * Max marks                  │
└───────┬───────────────────────┘
        ↓
┌───────────────────────────────┐
│ Validate extracted data        │
│ - Sequence check               │
│ - Duplicate check              │
│ - Marks validation             │
└───────┬───────────────────────┘
        ↓
┌───────────────────────────────┐
│ Store in MongoDB               │
│ tests.question_structure       │
└───────────────────────────────┘
```

### 5. Answer Key Parsing Flow (Phase 4)

```
S3 URL (answer key PDF)
        ↓
┌───────────────────────────────┐
│ Convert PDF → Images           │
└───────┬───────────────────────┘
        ↓
┌───────────────────────────────┐
│ answer_key_parser.py           │
│ - Send to GPT-4 Vision         │
│ - Extract model answers        │
│   * Question number            │
│   * Model answer text          │
│   * Key points                 │
└───────┬───────────────────────┘
        ↓
┌───────────────────────────────┐
│ Store in MongoDB               │
│ tests.answer_key_data          │
└───────────────────────────────┘
```

### 6. Student Answer Extraction Flow (Phase 4)

```
S3 URL (student submission PDF)
        ↓
┌───────────────────────────────┐
│ Convert PDF → Images           │
│ (all pages)                    │
└───────┬───────────────────────┘
        ↓
┌───────────────────────────────┐
│ metadata_extractor.py          │
│ - Extract from page 1          │
│   * Student name               │
│   * Roll number                │
│   * Class/section              │
│   * Date                       │
└───────┬───────────────────────┘
        ↓
┌───────────────────────────────┐
│ handwriting_extractor.py       │
│ - Process all pages            │
│ - Extract handwritten text     │
│ - Identify answer numbers      │
│ - Map to pages                 │
└───────┬───────────────────────┘
        ↓
┌───────────────────────────────┐
│ Store in MongoDB               │
│ submissions collection         │
│ - student_metadata             │
│ - extracted_answers            │
│ - status: 'extracted'          │
└───────────────────────────────┘
```

---

## 🗂️ Database Schema

### Collection: `tests`

```javascript
{
  _id: ObjectId,
  test_id: "test_2025_001",              // Unique identifier
  teacher_id: "teacher_001",
  subject: "Science",
  test_name: "Chapter 5 Assessment",
  total_marks: 50,
  status: "active",                      // draft, active, completed
  
  // From Phase 3
  question_paper_s3_url: "https://...",
  answer_key_s3_url: "https://...",
  
  // From Phase 4
  question_structure: [
    {
      q_num: 1,
      q_text: "What is photosynthesis?",
      max_marks: 5.0,
      page_numbers: [1]
    }
  ],
  answer_key_data: [
    {
      q_num: 1,
      model_answer: "Photosynthesis is...",
      key_points: ["definition", "process", "importance"]
    }
  ],
  
  upload_timestamp: ISODate,
  created_at: ISODate,
  updated_at: ISODate
}
```

### Collection: `students`

```javascript
{
  _id: ObjectId,
  student_id: "stu_001",
  name: "Rajesh Kumar",
  roll_number: "2025-SC-001",
  class_section: "10-A",
  contact_email: "rajesh@school.edu",
  
  created_at: ISODate,
  updated_at: ISODate
}
```

### Collection: `submissions`

```javascript
{
  _id: ObjectId,
  submission_id: "sub_abc123",
  test_id: "test_2025_001",
  student_id: "stu_001",
  batch_id: "batch_xyz789",
  
  // From Phase 3
  submission_s3_url: "https://...",
  status: "extracted",                   // pending, extracted, evaluated
  
  // From Phase 4
  student_metadata: {
    name: "Rajesh Kumar",
    roll_number: "2025-SC-001",
    class_section: "10-A",
    date: "2025-01-15",
    confidence: "high"
  },
  extracted_answers: [
    {
      answer_number: 1,
      extracted_text: "Photosynthesis is the process...",
      source_pages: [1],
      word_count: 45,
      confidence: "high"
    }
  ],
  
  // From Phase 5+ (future)
  evaluations: [...],
  total_score: 0,
  
  upload_timestamp: ISODate,
  processing_started_at: ISODate,
  processing_completed_at: ISODate,
  created_at: ISODate
}
```

### Collection: `evaluations`

```javascript
{
  _id: ObjectId,
  evaluation_id: "eval_001",
  submission_id: "sub_abc123",
  test_id: "test_2025_001",
  
  // From Phase 6 (future)
  answer_evaluations: [
    {
      question_number: 1,
      student_answer: "...",
      model_answer: "...",
      score_awarded: 4.0,
      max_marks: 5.0,
      feedback: "Good answer, missing key point...",
      alignment_flag: "aligned",
      confidence: "high"
    }
  ],
  
  total_score: 42.0,
  total_marks: 50.0,
  percentage: 84.0,
  
  evaluation_timestamp: ISODate,
  created_at: ISODate
}
```

---

## 🔐 Security & Access

### Current Security Measures

1. **Environment Variables**: All credentials in `.env`
2. **MongoDB**: Connection string with authentication
3. **AWS S3**: IAM user with limited permissions
4. **OpenAI**: API key authentication
5. **Private S3**: Block public access enabled

### Future Security (Phase 8+)

- JWT authentication
- Role-based access control
- API rate limiting
- Request validation
- Input sanitization
- HTTPS/SSL
- Audit logging

---

## 📁 S3 Bucket Structure

```
ai-assessment-bucket/
├── question-papers/
│   ├── test_001_question_paper.pdf
│   └── test_002_question_paper.pdf
│
├── answer-keys/
│   ├── test_001_answer_key.pdf
│   └── test_002_answer_key.pdf
│
├── student-submissions/
│   ├── sub_abc123_student_submission.pdf
│   └── sub_xyz789_student_submission.pdf
│
└── extracted-pages/
    ├── test_001_qp_page_1.png
    ├── test_001_qp_page_2.png
    ├── sub_abc123_page_1.png
    └── sub_abc123_page_2.png
```

---

## 🔄 Processing Pipeline Status

### ✅ Phase 1-4 Complete

**Can Do Now**:
1. ✅ Upload question papers
2. ✅ Upload answer keys
3. ✅ Upload student submissions
4. ✅ Convert PDFs to images
5. ✅ Parse questions with AI
6. ✅ Parse answer keys with AI
7. ✅ Extract student metadata
8. ✅ Extract handwritten answers
9. ✅ Store all data in database

### 🚧 Phase 5+ (Coming Soon)

**Cannot Do Yet**:
1. ❌ Answer alignment (match student answer to question)
2. ❌ AI evaluation (score answers)
3. ❌ Teacher review workflow
4. ❌ Generate reports
5. ❌ Analytics dashboard
6. ❌ Batch processing automation
7. ❌ Email notifications
8. ❌ User authentication

---

## 🛠️ Technology Stack

### Backend Framework
- **FastAPI** (0.104.1): Modern Python web framework
- **Uvicorn** (0.24.0): ASGI server
- **Pydantic** (2.5.0): Data validation

### Database
- **MongoDB** (via PyMongo 4.6.0): Document database
- **Motor**: Async MongoDB driver (future)

### File Storage
- **AWS S3** (via Boto3 1.29.0): Cloud storage
- **Presigned URLs**: Secure file access

### AI/ML
- **OpenAI API** (1.3.0): GPT-4 Vision
- **PDF Processing**:
  - PyPDF2 (3.0.1): PDF manipulation
  - pdf2image (1.16.3): PDF to image conversion
  - Pillow (10.1.0): Image processing

### Utilities
- **python-dotenv** (1.0.0): Environment variables
- **python-multipart** (0.0.6): File uploads

---

## 📈 Performance Considerations

### Current State (Phase 1-4)

**PDF Processing**:
- 200 DPI conversion: ~2-5 seconds per page
- Image optimization: ~1 second per page
- S3 upload: ~1-3 seconds per file

**GPT-4 Vision**:
- API call: ~5-15 seconds per image
- Retry logic: 3 attempts with backoff
- Rate limits: 500 requests/minute (varies by tier)

**Database**:
- MongoDB Atlas: M0 Free tier
- Connection pooling: Max 100 connections
- Indexes on all query fields

### Bottlenecks

1. **GPT-4 Vision API**: Slowest component
   - Cost: ~$0.01-0.05 per image
   - Latency: 5-15 seconds per call
   - Solution: Batch processing (Phase 7)

2. **PDF to Image Conversion**: CPU intensive
   - Poppler dependency
   - Solution: Background tasks (Phase 6)

3. **Large PDFs**: Memory usage
   - 50MB limit per file
   - Solution: Streaming (future)

---

## 🔍 Monitoring & Logging

### Current Logging

**Application Logs**:
```python
# In app/main.py
@app.middleware("http")
async def log_requests(request, call_next):
    # Logs all API requests
    # Includes: method, path, processing time
```

**Service Logs**:
```python
# In services
logger.info(f"Processing page {page_num}")
logger.error(f"Failed to parse: {error}")
```

**What's Logged**:
- API requests/responses
- Database operations
- S3 operations
- GPT-4 Vision calls
- Errors and exceptions

### Future Monitoring (Phase 9)

- Prometheus metrics
- Grafana dashboards
- Error tracking (Sentry)
- Performance monitoring
- Cost tracking

---

## 🚀 Scalability

### Current Limitations

1. **Single Server**: No horizontal scaling
2. **Synchronous Processing**: Sequential operations
3. **No Queue System**: Direct processing
4. **No Caching**: Every request hits services

### Future Scaling (Phase 11)

1. **Horizontal Scaling**:
   - Multiple FastAPI instances
   - Load balancer
   - Docker/Kubernetes

2. **Async Processing**:
   - Background task queue (Celery)
   - Redis for caching
   - Websockets for real-time updates

3. **Database Scaling**:
   - MongoDB sharding
   - Read replicas
   - Caching layer

---

## 📚 API Endpoints

### Implemented (Phase 1-4)

```
GET  /                     # Welcome message
GET  /health               # Health check

POST /api/upload/validate               # Pre-upload validation
POST /api/upload/question-paper         # Upload question paper
POST /api/upload/answer-key             # Upload answer key
POST /api/upload/student-submission     # Upload student submission
```

### Coming Soon (Phase 5+)

```
# Tests
GET    /api/tests                       # List all tests
POST   /api/tests                       # Create test
GET    /api/tests/{test_id}             # Get test details
PUT    /api/tests/{test_id}             # Update test
DELETE /api/tests/{test_id}             # Delete test

# Students
GET    /api/students                    # List students
POST   /api/students                    # Add student
GET    /api/students/{student_id}       # Student details

# Submissions
GET    /api/submissions/{submission_id}  # Get submission
GET    /api/submissions/status/{batch_id}# Batch status

# Evaluations
POST   /api/evaluate                     # Start evaluation
GET    /api/evaluations/{eval_id}        # Get results
PUT    /api/evaluations/{eval_id}        # Modify scores

# Reports
GET    /api/reports/student/{id}         # Student report
GET    /api/reports/class/{test_id}      # Class analytics
```

---

## 🎯 Current State Summary

### What Works ✅

| Component | Status | Description |
|-----------|--------|-------------|
| FastAPI Server | ✅ | Running, documented |
| MongoDB | ✅ | Connected, indexed |
| AWS S3 | ✅ | Upload/download working |
| PDF Processing | ✅ | Convert, validate, optimize |
| Question Parser | ✅ | Extract questions from images |
| Answer Key Parser | ✅ | Extract model answers |
| Metadata Extractor | ✅ | Extract student info |
| Handwriting Extractor | ✅ | Extract handwritten text |
| Data Models | ✅ | 46 Pydantic models |
| Validation | ✅ | Input/file validation |
| Error Handling | ✅ | Global exception handling |
| Logging | ✅ | Request/service logging |

### What's Next 🚧

| Phase | Component | Description |
|-------|-----------|-------------|
| 5 | Answer Alignment | Map student answers to questions |
| 6 | AI Evaluation | Score answers with GPT-4 |
| 7 | Teacher Review | UI for manual review |
| 8 | Report Generation | PDF reports, analytics |
| 9 | Notifications | Email alerts |
| 10 | Testing | Unit, integration tests |
| 11 | Optimization | Caching, queues |
| 12 | Deployment | Production setup |

---

**Version**: 1.0  
**Documentation**: Complete for Phase 1-4  
**Ready for**: Phase 5 Development

