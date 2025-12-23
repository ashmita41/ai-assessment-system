# AI Assessment System - Backend Implementation Plan

## 🎯 Project Overview

**Project Name**: AI Assessment System Backend  
**Tech Stack**: Python FastAPI, MongoDB, AWS S3, GPT-4 Vision API  
**Purpose**: Automated evaluation of handwritten student answer sheets using AI

---

## 📊 System Architecture

### Core Components
1. **Upload Layer**: Handle PDF uploads (question papers, answer keys, student submissions)
2. **PDF Processing**: Split combined PDFs, convert to images
3. **GPT-4 Vision Integration**: Extract text from handwritten content
4. **Evaluation Engine**: AI-based answer evaluation with confidence scoring
5. **Teacher Dashboard**: Review, override, and analytics
6. **Student Portal**: Results and performance insights
7. **Storage Layer**: MongoDB (metadata) + AWS S3 (files)

### Data Flow
```
PDF Upload → S3 Storage → Page Segmentation → GPT-4 Vision (Text Extraction) 
→ Answer Alignment → AI Evaluation → Teacher Review → Final Results → Analytics
```

---

## 🗂️ Database Schema (MongoDB)

### Collection 1: `tests`
```json
{
  "_id": "ObjectId",
  "test_id": "string (unique)",
  "teacher_id": "string",
  "subject": "string",
  "total_marks": "number",
  "question_paper_s3_url": "string",
  "answer_key_s3_url": "string",
  "question_structure": [
    {
      "q_num": "number",
      "q_text": "string",
      "max_marks": "number"
    }
  ],
  "answer_key_data": [
    {
      "q_num": "number",
      "model_answer": "string"
    }
  ],
  "upload_timestamp": "datetime",
  "status": "draft/active/completed"
}
```

### Collection 2: `students`
```json
{
  "_id": "ObjectId",
  "student_id": "string (unique)",
  "name": "string",
  "roll_number": "string",
  "class_section": "string",
  "created_at": "datetime"
}
```

### Collection 3: `submissions`
```json
{
  "_id": "ObjectId",
  "submission_id": "string (unique)",
  "test_id": "string (ref: tests)",
  "student_id": "string (ref: students)",
  "combined_pdf_s3_url": "string",
  "extracted_pages": ["array of S3 image URLs"],
  "processing_status": "pending/processing/completed/failed",
  "error_message": "string (if failed)",
  "submission_timestamp": "datetime",
  "processed_at": "datetime"
}
```

### Collection 4: `evaluations`
```json
{
  "_id": "ObjectId",
  "evaluation_id": "string (unique)",
  "submission_id": "string (ref: submissions)",
  "student_id": "string (ref: students)",
  "test_id": "string (ref: tests)",
  "answers": [
    {
      "question_number": "number",
      "extracted_text": "string",
      "ai_score": "number",
      "max_marks": "number",
      "confidence_level": "high/medium/low",
      "needs_review": "boolean",
      "teacher_override": "number (null if not overridden)",
      "feedback": "string",
      "reasoning": "string",
      "is_suspicious": "boolean",
      "alignment_flag": "matched/mismatch/missing"
    }
  ],
  "total_score": "number",
  "max_total_score": "number",
  "teacher_reviewed": "boolean",
  "teacher_modifications": [
    {
      "question_number": "number",
      "old_score": "number",
      "new_score": "number",
      "reason": "string",
      "timestamp": "datetime"
    }
  ],
  "created_at": "datetime",
  "updated_at": "datetime"
}
```

### Collection 5: `logs` (Error tracking)
```json
{
  "_id": "ObjectId",
  "log_type": "error/warning/info",
  "module": "string",
  "message": "string",
  "trace": "string",
  "timestamp": "datetime"
}
```

---

## 📁 Project Structure

```
backend/
├── app/
│   ├── __init__.py                    # Package initializer
│   ├── main.py                        # FastAPI application entry point
│   ├── config.py                      # Configuration and environment variables
│   ├── database.py                    # MongoDB connection and utilities
│   │
│   ├── models/                        # Pydantic models for request/response
│   │   ├── __init__.py
│   │   ├── test.py                    # Test model
│   │   ├── student.py                 # Student model
│   │   ├── submission.py              # Submission model
│   │   └── evaluation.py              # Evaluation model
│   │
│   ├── routes/                        # API endpoints
│   │   ├── __init__.py
│   │   ├── upload.py                  # File upload endpoints
│   │   ├── processing.py              # Processing trigger endpoints
│   │   ├── teacher.py                 # Teacher dashboard endpoints
│   │   └── student.py                 # Student results endpoints
│   │
│   ├── services/                      # Business logic layer
│   │   ├── __init__.py
│   │   ├── pdf_processor.py           # PDF to image conversion
│   │   ├── gpt_vision_service.py      # GPT-4 Vision API integration
│   │   ├── metadata_extractor.py      # Student info extraction
│   │   ├── question_parser.py         # Question paper parsing
│   │   ├── answer_key_parser.py       # Answer key parsing
│   │   ├── handwriting_extractor.py   # Student answer extraction
│   │   ├── answer_aligner.py          # Answer alignment logic
│   │   ├── evaluator.py               # AI evaluation engine
│   │   ├── cheating_detector.py       # Suspicious content detection
│   │   ├── evaluation_pipeline.py     # Complete evaluation orchestration
│   │   └── student_analytics.py       # Student performance analytics
│   │
│   ├── utils/                         # Helper utilities
│   │   ├── __init__.py
│   │   ├── s3_handler.py              # AWS S3 operations
│   │   ├── logger.py                  # Logging configuration
│   │   ├── error_handlers.py          # Custom exceptions
│   │   └── validators.py              # Input validation helpers
│   │
│   └── schemas/                       # MongoDB document schemas
│       ├── __init__.py
│       └── db_schemas.py              # Database schema definitions
│
├── tests/                             # Unit and integration tests
│   ├── __init__.py
│   └── test_e2e.py                    # End-to-end test script
│
├── requirements.txt                   # Python dependencies
├── .env.example                       # Environment variables template
├── .gitignore                         # Git ignore rules
├── README.md                          # Setup and usage guide
├── ARCHITECTURE.md                    # System architecture documentation
├── API_DOCS.md                        # API endpoint documentation
├── DEVELOPMENT_LOG.md                 # Development progress tracker
├── PROJECT_PLAN.md                    # This file - implementation plan
└── TROUBLESHOOTING.md                 # Common issues and solutions
```

---

## 🚀 Implementation Phases

### **Phase 1: Foundation & Setup** ✅
**Branch**: `feature/project-setup`

**Steps**:
1. Create project structure
2. Install dependencies (requirements.txt)
3. Set up configuration (config.py)
4. Create .env template
5. Initialize FastAPI app with health check
6. Add comprehensive inline comments

**Review Point**: Test FastAPI server runs successfully

---

### **Phase 2: Database & Storage Layer** 🔄
**Branch**: `feature/database-storage`

**Steps**:
1. Create Pydantic models for all collections
2. Implement MongoDB connection (database.py)
3. Create CRUD utilities
4. Implement AWS S3 handler (s3_handler.py)
5. Test S3 upload/download

**Review Point**: Verify MongoDB connection and S3 operations

---

### **Phase 3: PDF Processing Module** 📄
**Branch**: `feature/pdf-processing`

**Steps**:
1. Create PDF to image converter
2. Implement page extraction
3. Build upload endpoints
4. Test with sample PDFs

**Review Point**: Upload PDF and verify images in S3

---

### **Phase 4: GPT-4 Vision Integration** 🤖
**Branch**: `feature/gpt-vision`

**Steps**:
1. Set up OpenAI client
2. Create metadata extractor
3. Build question parser
4. Build answer key parser
5. Add retry logic

**Review Point**: Test GPT-4 Vision with sample images

---

### **Phase 5: Answer Extraction & Alignment** 📝
**Branch**: `feature/answer-extraction`

**Steps**:
1. Implement handwriting extractor
2. Build answer alignment engine
3. Create processing endpoint
4. Add background task processing

**Review Point**: Extract and align sample student answers

---

### **Phase 6: AI Evaluation Engine** 🎯
**Branch**: `feature/evaluation-engine`

**Steps**:
1. Create core evaluator
2. Implement confidence router
3. Add cheating detector
4. Build evaluation pipeline

**Review Point**: Generate evaluation scores for test submission

---

### **Phase 7: Teacher APIs** 👨‍🏫
**Branch**: `feature/teacher-apis`

**Steps**:
1. Create review endpoints
2. Implement override functionality
3. Build analytics endpoints
4. Add class performance summary

**Review Point**: Test teacher workflow end-to-end

---

### **Phase 8: Student APIs & Analytics** 👨‍🎓
**Branch**: `feature/student-apis`

**Steps**:
1. Create result endpoints
2. Build analytics generator
3. Add performance comparison

**Review Point**: Generate student report

---

### **Phase 9: Error Handling & Logging** ⚠️
**Branch**: `feature/error-handling`

**Steps**:
1. Set up logging
2. Create error handlers
3. Add retry logic
4. Implement validation

**Review Point**: Test error scenarios

---

### **Phase 10: Integration & Testing** 🧪
**Branch**: `feature/integration-testing`

**Steps**:
1. Create E2E test script
2. Add API documentation
3. Update README
4. Final documentation

**Review Point**: Full system demonstration

---

### **Phase 11: Deployment Preparation** 🚀
**Branch**: `feature/deployment-prep`

**Steps**:
1. Production configuration
2. Docker setup (optional)
3. Deployment guide

**Review Point**: Deploy to staging

---

### **Phase 12: Final Merge** ✅
**Branches**: `stage` → `main`

**Steps**:
1. Merge all features to stage
2. Integration testing
3. Final review
4. Merge to main

---

## 🔑 Environment Variables

```env
# MongoDB Configuration
MONGODB_URI=mongodb+srv://username:password@cluster.mongodb.net/
DATABASE_NAME=ai_assessment_system

# AWS S3 Configuration
AWS_ACCESS_KEY_ID=your_access_key
AWS_SECRET_ACCESS_KEY=your_secret_key
AWS_REGION=us-east-1
S3_BUCKET_NAME=ai-assessment-bucket

# OpenAI Configuration
OPENAI_API_KEY=sk-your-api-key
GPT_MODEL=gpt-4-vision-preview

# Application Configuration
APP_ENV=development
DEBUG=True
API_PORT=8000
LOG_LEVEL=INFO
```

---

## 📡 API Endpoints Summary

### Upload Endpoints
- `POST /api/upload/question-paper` - Upload question paper PDF
- `POST /api/upload/answer-key` - Upload answer key PDF
- `POST /api/upload/student-submission` - Upload combined student submission PDF

### Processing Endpoints
- `POST /api/process/submission/{submission_id}` - Trigger evaluation processing
- `GET /api/process/status/{submission_id}` - Check processing status

### Teacher Endpoints
- `GET /api/teacher/pending-reviews/{test_id}` - Get submissions needing review
- `PATCH /api/teacher/override-score` - Override AI score
- `POST /api/teacher/approve-all/{test_id}` - Bulk approve scores
- `GET /api/teacher/class-summary/{test_id}` - Class performance analytics
- `GET /api/teacher/question-analysis/{test_id}/{question_number}` - Question-wise analysis

### Student Endpoints
- `GET /api/student/result/{student_id}/{test_id}` - Get individual result
- `GET /api/student/analytics/{student_id}/{test_id}` - Get performance insights

### System Endpoints
- `GET /health` - Health check
- `GET /docs` - Swagger API documentation

---

## 🎨 GPT-4 Vision Prompts

### Student Metadata Extraction
```
Analyze this handwritten student answer sheet page.
Extract the following information if present:
1. Student Name
2. Roll Number
3. Class/Section
4. Date (if visible)

Return ONLY a JSON object in this exact format:
{
  "name": "student name or null",
  "roll_number": "roll number or null",
  "class_section": "class or null",
  "date": "date or null"
}
```

### Question Paper Parsing
```
Analyze this question paper page.
Extract all questions with their details.

Return ONLY a JSON array in this exact format:
[
  {
    "q_num": 1,
    "q_text": "full question text",
    "max_marks": 5
  },
  ...
]

If no questions are found, return an empty array [].
```

### Answer Key Parsing
```
Analyze this answer key page.
Extract model answers for each question.

Return ONLY a JSON array in this exact format:
[
  {
    "q_num": 1,
    "model_answer": "complete model answer text"
  },
  ...
]

If no answers are found, return an empty array [].
```

### Student Answer Extraction
```
Analyze this handwritten student answer page.
Extract all answers with their question/answer numbers.

Look for patterns like:
- "Ans 1:" or "Answer 1:" or "Q1:" or "1."
- Extract the complete handwritten text after each marker

Return ONLY a JSON array in this exact format:
[
  {
    "answer_number": 1,
    "extracted_text": "complete handwritten answer text"
  },
  ...
]

If no answers are found, return an empty array [].
```

### Answer Evaluation
```
You are an experienced teacher evaluating a student's answer.

Question: {q_text}
Maximum Marks: {max_marks}
Model Answer: {model_answer}
Student Answer: {extracted_text}

Evaluate the student's answer and provide:
1. Score (0 to {max_marks})
2. Confidence level (high/medium/low)
3. Brief feedback for the student
4. Reasoning for your evaluation

Return ONLY a JSON object in this exact format:
{
  "score": <number>,
  "confidence": "high|medium|low",
  "feedback": "brief feedback for student",
  "reasoning": "explanation of scoring"
}

Guidelines:
- Award partial marks for partially correct answers
- Mark confidence as "low" if answer is unclear, ambiguous, or you're uncertain
- Be fair but strict
```

### Cheating Detection
```
Analyze this student answer for suspicious patterns:

Student Answer: {extracted_text}

Check for:
1. Completely empty or meaningless text
2. Nonsensical gibberish
3. Copy-paste artifacts (like "copied from...")
4. Obvious patterns suggesting the answer is not genuine

Return ONLY a JSON object in this exact format:
{
  "is_suspicious": true/false,
  "reason": "explanation if suspicious, empty string if not"
}
```

### Student Analytics Generation
```
Analyze this student's complete test evaluation:

Student's Performance:
{evaluation_data}

Identify:
1. Weakest chapters/topics (based on low scores)
2. Common mistake patterns
3. Specific areas needing improvement
4. Recommended practice areas

Return ONLY a JSON object in this exact format:
{
  "weak_concepts": ["concept1", "concept2", ...],
  "common_mistakes": ["mistake1", "mistake2", ...],
  "recommendations": ["recommendation1", "recommendation2", ...]
}
```

---

## 🔄 Git Workflow

### Branch Naming Convention
- Feature branches: `feature/module-name`
- Bug fixes: `bugfix/issue-description`
- Hotfixes: `hotfix/critical-issue`

### Commit Message Format
```
[Module] Brief description

Detailed explanation of what was done and why.

Changes:
- Change 1
- Change 2
```

### Merge Strategy
1. Feature branches → `stage` (after review)
2. All features complete on `stage` → `main` (final approval)

---

## 🧪 Testing Strategy

### Manual Testing Checklist
1. ✅ Health check endpoint responds
2. ✅ MongoDB connection established
3. ✅ S3 upload/download works
4. ✅ PDF uploads successfully
5. ✅ Pages extracted to images
6. ✅ GPT-4 Vision extracts text
7. ✅ Questions parsed correctly
8. ✅ Answer key parsed correctly
9. ✅ Student answers extracted
10. ✅ Answers aligned with questions
11. ✅ Evaluation scores generated
12. ✅ Teacher can override scores
13. ✅ Student results generated
14. ✅ Analytics calculated correctly

---

## 📚 Learning Resources

### FastAPI
- Official Docs: https://fastapi.tiangolo.com/
- Background Tasks: https://fastapi.tiangolo.com/tutorial/background-tasks/

### MongoDB with Python
- PyMongo Docs: https://pymongo.readthedocs.io/
- Motor (Async): https://motor.readthedocs.io/

### AWS S3
- Boto3 Docs: https://boto3.amazonaws.com/v1/documentation/api/latest/index.html

### OpenAI GPT-4 Vision
- API Docs: https://platform.openai.com/docs/guides/vision

---

## 🎯 Success Criteria

MVP is complete when:
1. ✅ Teacher can upload question paper + answer key
2. ✅ Teacher can upload combined student submissions
3. ✅ System automatically evaluates all answers
4. ✅ Teacher can review and override scores
5. ✅ Students can view their results
6. ✅ Basic analytics are generated
7. ✅ System handles errors gracefully
8. ✅ All APIs documented and tested

---

## 🚧 Out of Scope for MVP

- User authentication/authorization
- Rate limiting
- Redis caching
- Message queues (Celery/RabbitMQ)
- Email notifications
- Frontend application
- Advanced security features
- Load balancing
- Multi-tenancy

---

## 📝 Notes

- **Why no OCR?**: Using GPT-4 Vision directly simplifies architecture and provides better accuracy
- **Why FastAPI?**: Fast, modern, automatic API docs, async support
- **Why MongoDB?**: Flexible schema, easy to iterate during development
- **Why S3?**: Scalable file storage, cost-effective
- **Background Tasks**: Using FastAPI's BackgroundTasks instead of Celery for MVP simplicity

---

**Document Version**: 1.0  
**Last Updated**: December 21, 2025  
**Status**: Active Development

