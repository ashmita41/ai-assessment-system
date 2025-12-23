# Setup Checklist - AI Assessment System

**Complete this checklist before testing**

---

## ☑️ Phase 1: System Prerequisites

### Python Installation
- [ ] Python 3.10+ installed
- [ ] Check version: `python --version`
- [ ] Output should be: `Python 3.10.x` or higher

### Poppler Installation (Required for PDF processing)

**Windows**:
- [ ] Download: https://github.com/oschwartz10612/poppler-windows/releases
- [ ] Extract to `C:\poppler`
- [ ] Add `C:\poppler\Library\bin` to PATH
- [ ] Restart terminal
- [ ] Verify: `pdftoppm -v` (should show version)

**macOS**:
- [ ] Install: `brew install poppler`
- [ ] Verify: `pdftoppm -v`

**Linux**:
- [ ] Install: `sudo apt-get install poppler-utils`
- [ ] Verify: `pdftoppm -v`

### Git
- [ ] Git installed
- [ ] Check: `git --version`

---

## ☑️ Phase 2: Cloud Services Setup

### MongoDB Atlas (Database)

1. **Create Account**
   - [ ] Go to: https://cloud.mongodb.com/
   - [ ] Sign up for free account
   - [ ] Verify email

2. **Create Cluster**
   - [ ] Click "Build a Database"
   - [ ] Select "M0 Free" tier
   - [ ] Choose cloud provider & region (closest to you)
   - [ ] Cluster name: `ai-assessment-cluster`
   - [ ] Click "Create"

3. **Create Database User**
   - [ ] Go to: Database Access
   - [ ] Click "Add New Database User"
   - [ ] Authentication Method: Password
   - [ ] Username: `ai_admin`
   - [ ] Password: Generate secure password (save it!)
   - [ ] Database User Privileges: Atlas admin
   - [ ] Click "Add User"

4. **Whitelist IP Address**
   - [ ] Go to: Network Access
   - [ ] Click "Add IP Address"
   - [ ] Click "Allow Access from Anywhere" (for testing)
   - [ ] Or add your specific IP
   - [ ] Click "Confirm"

5. **Get Connection String**
   - [ ] Go to: Database → Connect
   - [ ] Choose "Connect your application"
   - [ ] Driver: Python, Version: 3.6 or later
   - [ ] Copy connection string
   - [ ] Example: `mongodb+srv://ai_admin:<password>@ai-assessment-cluster.xxxxx.mongodb.net/?retryWrites=true&w=majority`
   - [ ] Replace `<password>` with actual password
   - [ ] Save this for .env file

---

### AWS S3 (File Storage)

1. **Create AWS Account**
   - [ ] Go to: https://aws.amazon.com/
   - [ ] Sign up (free tier available)
   - [ ] Complete verification

2. **Create S3 Bucket**
   - [ ] Go to: S3 Console
   - [ ] Click "Create bucket"
   - [ ] Bucket name: `ai-assessment-bucket` (must be globally unique)
   - [ ] If taken, try: `ai-assessment-bucket-yourname-2025`
   - [ ] Region: `us-east-1` (or closest to you)
   - [ ] Block all public access: ✅ (keep checked)
   - [ ] Bucket Versioning: Enable (optional)
   - [ ] Click "Create bucket"
   - [ ] Save bucket name for .env

3. **Create IAM User**
   - [ ] Go to: IAM Console → Users
   - [ ] Click "Add users"
   - [ ] User name: `ai-assessment-s3-user`
   - [ ] Access type: ✅ Access key - Programmatic access
   - [ ] Click "Next: Permissions"

4. **Set Permissions**
   - [ ] Click "Attach existing policies directly"
   - [ ] Search: `AmazonS3FullAccess`
   - [ ] Check the box
   - [ ] Click "Next: Tags" → "Next: Review" → "Create user"

5. **Get Access Keys**
   - [ ] **IMPORTANT**: Download CSV or copy keys NOW (can't retrieve later)
   - [ ] Access Key ID: `AKIAXXXXXXXXXXXXX`
   - [ ] Secret Access Key: `xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx`
   - [ ] Save these for .env file

---

### OpenAI API (AI Processing)

1. **Create OpenAI Account**
   - [ ] Go to: https://platform.openai.com/
   - [ ] Sign up or log in

2. **Add Payment Method**
   - [ ] Go to: Settings → Billing
   - [ ] Add payment method
   - [ ] Add initial credit ($10-20 recommended for testing)

3. **Verify GPT-4 Vision Access**
   - [ ] Go to: Settings → Limits
   - [ ] Check: GPT-4 models available
   - [ ] If not, you may need to upgrade tier or wait

4. **Create API Key**
   - [ ] Go to: API keys
   - [ ] Click "Create new secret key"
   - [ ] Name: `AI Assessment System`
   - [ ] Copy key: `sk-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx`
   - [ ] **IMPORTANT**: Save immediately (can't retrieve later)
   - [ ] Save for .env file

5. **Set Usage Limits** (Optional but recommended)
   - [ ] Go to: Settings → Billing → Usage limits
   - [ ] Set monthly hard limit: $50 (or your preference)
   - [ ] Set email notifications

---

## ☑️ Phase 3: Project Setup

### Clone/Navigate to Project
```bash
cd "D:\Chrome Downloads\ai-assessment-system\backend"
```
- [ ] In correct directory
- [ ] See `app/`, `requirements.txt`, etc.

### Create Virtual Environment
```bash
python -m venv venv
```
- [ ] Command completed
- [ ] `venv/` folder created

### Activate Virtual Environment

**Windows PowerShell**:
```bash
.\venv\Scripts\Activate.ps1
```

**Windows CMD**:
```bash
venv\Scripts\activate.bat
```

**Mac/Linux**:
```bash
source venv/bin/activate
```

- [ ] Command completed
- [ ] Prompt shows `(venv)` prefix

### Install Dependencies
```bash
pip install -r requirements.txt
```
- [ ] Command completed
- [ ] No errors
- [ ] See: "Successfully installed..." messages

---

## ☑️ Phase 4: Configuration

### Create .env File

1. **Copy template**:
   ```bash
   copy .env.example .env   # Windows
   cp .env.example .env     # Mac/Linux
   ```
   - [ ] `.env` file created

2. **Edit .env file** with your values:

```env
# ============================================================================
# MongoDB Configuration
# ============================================================================
MONGODB_URI=mongodb+srv://ai_admin:YOUR_PASSWORD@ai-assessment-cluster.xxxxx.mongodb.net/?retryWrites=true&w=majority
DATABASE_NAME=ai_assessment_system

# ============================================================================
# AWS S3 Configuration
# ============================================================================
AWS_ACCESS_KEY_ID=AKIAXXXXXXXXXXXXX
AWS_SECRET_ACCESS_KEY=xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
AWS_REGION=us-east-1
S3_BUCKET_NAME=ai-assessment-bucket

# Folder structure (keep as is)
S3_QUESTION_PAPERS_FOLDER=question-papers
S3_ANSWER_KEYS_FOLDER=answer-keys
S3_SUBMISSIONS_FOLDER=student-submissions
S3_EXTRACTED_PAGES_FOLDER=extracted-pages

# ============================================================================
# OpenAI Configuration
# ============================================================================
OPENAI_API_KEY=sk-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
GPT_MODEL=gpt-4-vision-preview
GPT_MAX_TOKENS=4096
GPT_TEMPERATURE=0.2

# ============================================================================
# Application Configuration
# ============================================================================
APP_ENV=development
DEBUG=True
API_PORT=8000
API_HOST=0.0.0.0
LOG_LEVEL=INFO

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

**Checklist**:
- [ ] `MONGODB_URI` filled (with actual password)
- [ ] `DATABASE_NAME` set
- [ ] `AWS_ACCESS_KEY_ID` filled
- [ ] `AWS_SECRET_ACCESS_KEY` filled
- [ ] `AWS_REGION` matches your S3 bucket region
- [ ] `S3_BUCKET_NAME` matches your bucket name
- [ ] `OPENAI_API_KEY` filled
- [ ] All other values look correct
- [ ] No `<placeholder>` text remaining
- [ ] File saved

---

## ☑️ Phase 5: First Run

### Start the Server
```bash
python app/main.py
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

**Checklist**:
- [ ] Server started without errors
- [ ] See all ✓ checkmarks
- [ ] MongoDB connected
- [ ] No error messages
- [ ] Server running on port 8000

### Quick Health Check

**Open new terminal** (keep server running in first):

```bash
curl http://localhost:8000/health
```

**Expected**:
```json
{
  "status": "healthy",
  "api": "running",
  "database": "connected",
  "version": "1.0.0",
  "environment": "development"
}
```

**Checklist**:
- [ ] Status: "healthy"
- [ ] Database: "connected"
- [ ] No errors

### Open API Documentation

In browser: http://localhost:8000/docs

**Checklist**:
- [ ] Page loads
- [ ] See Swagger UI
- [ ] See API endpoints listed
- [ ] Can expand sections

---

## ☑️ Phase 6: Prepare Test Files

### Organize Your PDFs

Create test folder:
```bash
mkdir test_files
```

Copy your PDFs:
- [ ] `test_files/question_paper.pdf` (teacher's question paper)
- [ ] `test_files/answer_key.pdf` (teacher's answer key)
- [ ] `test_files/student_submission.pdf` (1 student's answers)

### Verify PDFs
- [ ] All PDFs under 50MB
- [ ] PDFs not corrupted
- [ ] Can open in PDF reader
- [ ] Question paper has clear questions
- [ ] Answer key has clear answers
- [ ] Student submission has clear handwriting

---

## ☑️ Phase 7: Ready to Test!

If all above checked ✅, you're ready to test!

**Next Steps**:
1. 📖 Open **TESTING_GUIDE.md**
2. 📋 Or use **QUICK_TEST_REFERENCE.md**
3. 🧪 Start with Phase 1 tests
4. 📊 Work through all phases

---

## 🆘 If Something Went Wrong

### Can't Start Server
**Check**:
- [ ] Virtual environment activated
- [ ] All dependencies installed
- [ ] .env file exists and filled
- [ ] No typos in .env

### Database Connection Failed
**Check**:
- [ ] MongoDB URI correct
- [ ] Password in URI matches (no < >)
- [ ] IP whitelisted in MongoDB Atlas
- [ ] Internet connection working

### S3 Errors
**Check**:
- [ ] AWS credentials correct
- [ ] Bucket name correct
- [ ] Bucket region matches .env
- [ ] IAM user has S3 permissions

### OpenAI Errors
**Check**:
- [ ] API key correct
- [ ] Payment method added
- [ ] Credits available
- [ ] GPT-4 Vision access enabled

### Poppler Errors
**Check**:
- [ ] Poppler installed
- [ ] PATH updated (Windows)
- [ ] Terminal restarted after install
- [ ] Test: `pdftoppm -v`

---

## 📞 Get Help

If stuck:
1. Check error message carefully
2. Look in troubleshooting section of TESTING_GUIDE.md
3. Review this checklist - did you miss something?
4. Check server logs for specific errors
5. Verify all credentials again

---

## ✅ Setup Complete!

When all above checked ✅:
- **Status**: Ready for Testing
- **Next**: Proceed to TESTING_GUIDE.md
- **Documentation**: README.md, PROJECT_PLAN.md
- **Quick Reference**: QUICK_TEST_REFERENCE.md

---

**Version**: 1.0  
**Last Updated**: December 21, 2025

