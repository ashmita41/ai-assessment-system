# AI Assessment System - Backend

Automated AI-powered assessment system for handwritten student answer sheets using GPT-4 Vision API.

---

## 🚀 **Quick Start**

| If you want to... | Open this document |
|------------------|-------------------|
| **Start from scratch** | → [START_HERE.md](START_HERE.md) |
| **Setup the system** | → [SETUP_CHECKLIST.md](SETUP_CHECKLIST.md) |
| **Test the system** | → [TESTING_GUIDE.md](TESTING_GUIDE.md) |
| **Quick commands** | → [QUICK_TEST_REFERENCE.md](QUICK_TEST_REFERENCE.md) |
| **Understand architecture** | → [ARCHITECTURE.md](ARCHITECTURE.md) |
| **See all docs** | → [TESTING_SUMMARY.md](TESTING_SUMMARY.md) |

**Not sure where to start?** → Open **[START_HERE.md](START_HERE.md)**

---

## 📋 Table of Contents

- [Overview](#overview)
- [Features](#features)
- [Tech Stack](#tech-stack)
- [Project Structure](#project-structure)
- [Setup Instructions](#setup-instructions)
- [Running the Application](#running-the-application)
- [API Documentation](#api-documentation)
- [Development Workflow](#development-workflow)
- [Environment Variables](#environment-variables)
- [Troubleshooting](#troubleshooting)

---

## 🎯 Overview

This system automates the evaluation of handwritten student answer sheets by:
1. Processing uploaded PDF submissions containing multiple students' answers
2. Using GPT-4 Vision to extract handwritten text
3. Evaluating answers against teacher-provided answer keys
4. Providing confidence-based scoring with teacher review for uncertain evaluations
5. Generating detailed analytics for both students and teachers

---

## ✨ Features

### Core Functionality
- 📄 **PDF Processing**: Split combined PDFs, convert pages to images
- 🤖 **AI Text Extraction**: GPT-4 Vision for handwriting recognition
- ✅ **Automated Evaluation**: AI-powered answer scoring with rubrics
- 🎯 **Confidence-Based Review**: Flags low-confidence evaluations for teacher review
- 👨‍🏫 **Teacher Dashboard**: Review, override scores, view analytics
- 👨‍🎓 **Student Results**: Detailed feedback and performance insights
- 📊 **Analytics**: Class performance, weak concepts, trends

### MVP Features (No Auth, Simple Implementation)
- Basic file upload endpoints
- Background task processing (no queue system)
- Simple error handling and logging
- Direct API access (no authentication)
- Single-tenant design

---

## 🛠️ Tech Stack

- **Framework**: FastAPI 0.104.1 (Python 3.10+)
- **Database**: MongoDB (via PyMongo)
- **Storage**: AWS S3 (via Boto3)
- **AI**: OpenAI GPT-4 Vision API
- **PDF Processing**: PyPDF2, pdf2image, Pillow
- **Server**: Uvicorn (ASGI)

---

## 📁 Project Structure

```
backend/
├── app/
│   ├── __init__.py              # Package initializer
│   ├── main.py                  # FastAPI application entry point
│   ├── config.py                # Configuration management
│   ├── database.py              # MongoDB connection
│   │
│   ├── models/                  # Pydantic models (API validation)
│   │   └── __init__.py
│   │
│   ├── routes/                  # API endpoints
│   │   ├── __init__.py
│   │   ├── upload.py           # File upload endpoints
│   │   ├── processing.py       # Processing triggers
│   │   ├── teacher.py          # Teacher dashboard APIs
│   │   └── student.py          # Student results APIs
│   │
│   ├── services/                # Business logic
│   │   ├── __init__.py
│   │   ├── pdf_processor.py
│   │   ├── gpt_vision_service.py
│   │   ├── evaluator.py
│   │   └── ...
│   │
│   ├── utils/                   # Utilities
│   │   ├── __init__.py
│   │   ├── s3_handler.py       # AWS S3 operations
│   │   ├── logger.py           # Logging utilities
│   │   └── error_handlers.py   # Custom exceptions
│   │
│   └── schemas/                 # MongoDB schemas
│       └── __init__.py
│
├── tests/                       # Test files
├── requirements.txt             # Python dependencies
├── .env.example                 # Environment variables template
├── .gitignore                   # Git ignore rules
├── README.md                    # This file
├── PROJECT_PLAN.md              # Detailed implementation plan
└── DEVELOPMENT_LOG.md           # Development progress log
```

---

## 🚀 Setup Instructions

### Prerequisites

1. **Python 3.10 or higher**
   ```bash
   python --version
   ```

2. **MongoDB** (MongoDB Atlas recommended for cloud)
   - Create account at https://cloud.mongodb.com/
   - Create a free cluster
   - Get connection string

3. **AWS S3** 
   - Create AWS account
   - Create S3 bucket
   - Create IAM user with S3 access
   - Get access key and secret key

4. **OpenAI API Key**
   - Create account at https://platform.openai.com/
   - Generate API key

5. **Poppler** (for PDF to image conversion)
   - **Ubuntu/Debian**: `sudo apt-get install poppler-utils`
   - **macOS**: `brew install poppler`
   - **Windows**: Download from https://github.com/oschwartz10612/poppler-windows

### Installation Steps

1. **Clone the repository**
   ```bash
   cd backend
   ```

2. **Create virtual environment**
   ```bash
   python -m venv venv
   
   # Activate virtual environment
   # Windows:
   venv\Scripts\activate
   
   # macOS/Linux:
   source venv/bin/activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment variables**
   ```bash
   # Copy example environment file
   cp .env.example .env
   
   # Edit .env and fill in your credentials
   # - MongoDB URI
   # - AWS credentials
   # - OpenAI API key
   ```

5. **Verify configuration**
   ```bash
   python -c "from app.config import get_settings; get_settings()"
   ```
   You should see: "✓ Configuration loaded successfully"

---

## 🏃 Running the Application

### Development Mode (with auto-reload)

```bash
# Method 1: Using uvicorn directly
uvicorn app.main:app --reload --port 8000

# Method 2: Running main.py
python app/main.py

# Method 3: Using FastAPI CLI
fastapi dev app/main.py
```

### Production Mode

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4
```

### Accessing the Application

- **API Base URL**: http://localhost:8000
- **Interactive API Docs (Swagger)**: http://localhost:8000/docs
- **Alternative Docs (ReDoc)**: http://localhost:8000/redoc
- **Health Check**: http://localhost:8000/health

---

## 📚 API Documentation

### System Endpoints

- `GET /` - Welcome message
- `GET /health` - Health check

### Upload Endpoints (Coming Soon)

- `POST /api/upload/question-paper` - Upload question paper PDF
- `POST /api/upload/answer-key` - Upload answer key PDF
- `POST /api/upload/student-submission` - Upload student submission PDF

### Processing Endpoints (Coming Soon)

- `POST /api/process/submission/{submission_id}` - Trigger evaluation
- `GET /api/process/status/{submission_id}` - Check processing status

### Teacher Endpoints (Coming Soon)

- `GET /api/teacher/pending-reviews/{test_id}` - Get pending reviews
- `PATCH /api/teacher/override-score` - Override AI score
- `GET /api/teacher/class-summary/{test_id}` - Class analytics

### Student Endpoints (Coming Soon)

- `GET /api/student/result/{student_id}/{test_id}` - Get results

---

## 🔄 Development Workflow

### Branch Strategy

```
main                    # Production-ready code
  └── stage            # Integration testing
      └── feature/*    # Feature branches
```

### Creating a New Feature

```bash
# Create feature branch from stage
git checkout stage
git checkout -b feature/your-feature-name

# Make changes, commit
git add .
git commit -m "[Module] Description of changes"

# Push to remote
git push origin feature/your-feature-name

# After review, merge to stage
git checkout stage
git merge feature/your-feature-name
```

### Commit Message Format

```
[Module] Brief description

Detailed explanation of changes

Changes:
- Change 1
- Change 2
```

---

## 🔐 Environment Variables

Create a `.env` file in the `backend/` directory:

```env
# Application
APP_ENV=development
DEBUG=True
API_PORT=8000
LOG_LEVEL=INFO

# MongoDB
MONGODB_URI=mongodb+srv://username:password@cluster.mongodb.net/
DATABASE_NAME=ai_assessment_system

# AWS S3
AWS_ACCESS_KEY_ID=your_access_key
AWS_SECRET_ACCESS_KEY=your_secret_key
AWS_REGION=us-east-1
S3_BUCKET_NAME=your-bucket-name

# OpenAI
OPENAI_API_KEY=sk-your-api-key
GPT_MODEL=gpt-4-vision-preview
GPT_TEMPERATURE=0.2

# Processing
MAX_PAGES_PER_STUDENT=20
MAX_FILE_SIZE_MB=50
```

**Important**: 
- Never commit `.env` file to git
- Use different `.env` files for development and production
- Keep credentials secure

---

## 🐛 Troubleshooting

### Common Issues

#### 1. Module Import Errors

**Problem**: `ImportError: cannot import name 'X'`

**Solution**: Ensure all `__init__.py` files exist
```bash
# Check if __init__.py exists in all packages
find app -type d -exec test -e {}/__init__.py \; -print
```

#### 2. MongoDB Connection Failed

**Problem**: `ServerSelectionTimeoutError`

**Solutions**:
- Verify MongoDB URI is correct
- Check network access (IP whitelist in MongoDB Atlas)
- Ensure credentials are valid
- Test connection: `python -c "from app.database import check_database_health; print(check_database_health())"`

#### 3. AWS S3 Errors

**Problem**: `NoCredentialsError` or `AccessDenied`

**Solutions**:
- Verify AWS credentials in `.env`
- Check IAM user has S3 permissions
- Ensure bucket exists and region is correct
- Test: `aws s3 ls s3://your-bucket-name` (requires AWS CLI)

#### 4. OpenAI API Errors

**Problem**: `AuthenticationError` or `RateLimitError`

**Solutions**:
- Verify API key is correct
- Check account has available credits
- Implement retry logic (already included)
- Monitor usage at https://platform.openai.com/usage

#### 5. PDF Processing Errors

**Problem**: `pdf2image` fails to convert PDF

**Solution**: Install Poppler
- **Ubuntu**: `sudo apt-get install poppler-utils`
- **macOS**: `brew install poppler`
- **Windows**: Download from GitHub and add to PATH

#### 6. Port Already in Use

**Problem**: `Address already in use`

**Solution**:
```bash
# Find process using port 8000
# Windows:
netstat -ano | findstr :8000

# macOS/Linux:
lsof -i :8000

# Kill the process or use a different port
uvicorn app.main:app --port 8001
```

---

## 📖 Additional Documentation

- **[PROJECT_PLAN.md](PROJECT_PLAN.md)**: Complete implementation plan with all phases
- **[DEVELOPMENT_LOG.md](DEVELOPMENT_LOG.md)**: Detailed development progress and learning notes
- **[API_DOCS.md](API_DOCS.md)**: Complete API endpoint documentation (coming soon)
- **[ARCHITECTURE.md](ARCHITECTURE.md)**: System architecture and design decisions (coming soon)

---

## 🧪 Testing

### Automated Tests (Coming in Phase 10)
```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=app tests/

# Run specific test file
pytest tests/test_e2e.py
```

### Manual Testing (Phase 1-4 Complete)

**Comprehensive Testing Guide**:
📖 See **[TESTING_GUIDE.md](TESTING_GUIDE.md)** for complete testing instructions

**Quick Reference**:
📋 See **[QUICK_TEST_REFERENCE.md](QUICK_TEST_REFERENCE.md)** for common commands

**What Can Be Tested Now**:
- ✅ Phase 1: Foundation (Health checks, API docs)
- ✅ Phase 2: Database (MongoDB connection, collections)
- ✅ Phase 3: PDF Upload (Question paper, answer key, submissions)
- ✅ Phase 4: GPT-4 Vision (Question parsing, answer extraction, handwriting recognition)

**Quick Test**:
```bash
# 1. Start server
python app/main.py

# 2. Check health
curl http://localhost:8000/health

# 3. View API docs
# Open: http://localhost:8000/docs
```

---

## 📝 License

This project is for educational and assessment purposes.

---

## 👥 Support

For issues and questions:
1. Check [TROUBLESHOOTING.md](TROUBLESHOOTING.md)
2. Review [DEVELOPMENT_LOG.md](DEVELOPMENT_LOG.md)
3. Check API documentation at `/docs` when server is running

---

## 🎯 Current Status

**Phase 1: Foundation & Setup** ✅ Complete
- [x] Project structure created
- [x] Configuration management
- [x] MongoDB connection
- [x] AWS S3 integration
- [x] FastAPI application
- [x] Health check endpoints

**Next Phase**: PDF Processing Module

---

**Last Updated**: December 21, 2025  
**Version**: 1.0.0

