# Quick Start Guide - AI Assessment System

## 🚀 Get Started in 5 Minutes

### Step 1: Install Dependencies
```bash
cd backend

# Create virtual environment
python -m venv venv

# Activate it
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

# Install packages
pip install -r requirements.txt
```

### Step 2: Configure Environment
```bash
# Copy environment template
copy .env.example .env   # Windows
# OR
cp .env.example .env     # macOS/Linux

# Edit .env file and fill in:
# - MONGODB_URI (get from MongoDB Atlas)
# - AWS credentials (from AWS IAM)
# - OPENAI_API_KEY (from OpenAI platform)
```

### Step 3: Initialize Git (First Time Only)
```bash
# Initialize repository
git init

# Create main branch
git checkout -b main

# Stage all files
git add .

# First commit
git commit -m "[Setup] Initial project structure - Phase 1 complete"

# Create stage branch
git checkout -b stage

# Create feature branch for next phase
git checkout -b feature/project-setup
```

### Step 4: Run the Application
```bash
# Method 1: Direct run
python app/main.py

# Method 2: Using uvicorn
uvicorn app.main:app --reload --port 8000
```

### Step 5: Test It Works
Open your browser:
- **API Docs**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/health

You should see:
```json
{
  "status": "healthy",
  "api": "running",
  "database": "connected",
  "version": "1.0.0",
  "environment": "development"
}
```

---

## 🎯 What We Have Now

### Phase 1: Foundation ✅ COMPLETE

**15 Files Created**:
1. Documentation (4 files)
   - PROJECT_PLAN.md
   - DEVELOPMENT_LOG.md
   - README.md
   - QUICK_START.md

2. Configuration (3 files)
   - requirements.txt
   - .env.example
   - .gitignore

3. Application Code (8 files)
   - app/__init__.py
   - app/config.py
   - app/database.py
   - app/main.py
   - app/models/__init__.py
   - app/routes/__init__.py
   - app/services/__init__.py
   - app/utils/__init__.py
   - app/utils/s3_handler.py

**Total Lines of Code**: ~1,500 lines (with comprehensive comments)

---

## 📋 Before Moving to Phase 2

### Checklist
- [ ] All dependencies installed successfully
- [ ] .env file configured with real credentials
- [ ] FastAPI server runs without errors
- [ ] Health check endpoint returns "healthy"
- [ ] Database connection successful
- [ ] Git repository initialized
- [ ] First commit made

### If You See Errors

#### "Configuration Error"
➡️ Check your .env file has all required variables

#### "Database health check failed"
➡️ Verify MongoDB URI is correct and IP is whitelisted

#### "Module not found"
➡️ Run: `pip install -r requirements.txt`

#### "Poppler not found"
➡️ Install poppler-utils for your OS (see README.md)

---

## 🎬 Next Steps

Once Phase 1 is tested and approved:

### Phase 2: Database & Storage Layer
**Branch**: `feature/database-storage`

We'll create:
1. Pydantic models for all collections
2. Database CRUD utilities
3. S3 integration tests

### Timeline
- Phase 1: ✅ Complete
- Phase 2: 📅 Ready to start
- Estimated time: 2-3 hours

---

## 📞 Need Help?

1. Check `TROUBLESHOOTING.md` (coming soon)
2. Review `DEVELOPMENT_LOG.md` for detailed explanations
3. Check API docs at http://localhost:8000/docs

---

## 🎓 What You Learned in Phase 1

### Technical Skills
- [x] FastAPI application structure
- [x] Pydantic Settings for configuration
- [x] MongoDB connection management
- [x] AWS S3 integration
- [x] Middleware implementation
- [x] Lifespan management
- [x] Error handling patterns

### Best Practices
- [x] Documentation-driven development
- [x] Configuration separation (env variables)
- [x] Singleton pattern (database connection)
- [x] Type hints and validation
- [x] Comprehensive inline comments
- [x] Modular project structure

---

**Ready to proceed to Phase 2?** 🚀

Get approval, then run:
```bash
git checkout -b feature/database-storage
```

