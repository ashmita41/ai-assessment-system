# Testing Phase - Document Guide

**Purpose**: Navigate all testing documentation easily  
**Status**: Ready for testing Phase 1-4  
**Date**: December 21, 2025

---

## 📚 Documentation Index

### 🚀 START HERE

1. **SETUP_CHECKLIST.md** ⭐
   - Complete step-by-step setup guide
   - Cloud service configuration
   - Prerequisites verification
   - First-time setup checklist
   - **Read This First!**

2. **TESTING_GUIDE.md** ⭐
   - Comprehensive testing manual (105 pages)
   - All curl commands
   - Step-by-step tests for each phase
   - Expected outputs
   - Troubleshooting guide
   - **Your Main Testing Reference**

3. **QUICK_TEST_REFERENCE.md** ⭐
   - Quick command reference
   - Common cURL commands
   - Fast lookup for frequent tasks
   - **Use This During Testing**

### 📖 Understanding the System

4. **ARCHITECTURE.md**
   - Complete system architecture
   - Data flow diagrams
   - Database schemas
   - Technology stack
   - Performance considerations
   - **Read for Understanding**

5. **PROJECT_PLAN.md**
   - 12-phase implementation plan
   - Phase dependencies
   - Review points
   - **Reference for Overall Progress**

6. **README.md**
   - Project overview
   - Setup instructions
   - API documentation
   - Deployment guide
   - **Standard Project Docs**

### 📝 Progress Tracking

7. **DEVELOPMENT_LOG.md**
   - Detailed implementation log
   - What was built and why
   - Technical decisions
   - Learning resource
   - **Read to Learn Implementation Details**

8. **STATUS.md**
   - Current project status
   - Completed phases
   - Next steps
   - **Check Progress Here**

---

## 🎯 Quick Start Path

### For First-Time Setup (Never run this before)

```
1. Read: SETUP_CHECKLIST.md (complete all steps)
   ↓
2. Start server
   ↓
3. Read: TESTING_GUIDE.md (start testing)
   ↓
4. Use: QUICK_TEST_REFERENCE.md (for commands)
```

### For Testing (Setup already done)

```
1. Start server: python app/main.py
   ↓
2. Open: QUICK_TEST_REFERENCE.md
   ↓
3. Run tests from TESTING_GUIDE.md
   ↓
4. Check TROUBLESHOOTING if issues
```

### For Understanding (Want to learn the system)

```
1. Read: ARCHITECTURE.md (understand design)
   ↓
2. Read: DEVELOPMENT_LOG.md (learn implementation)
   ↓
3. Read: PROJECT_PLAN.md (see full scope)
```

---

## 📋 Testing Checklist Overview

### Prerequisites ✅
- [ ] Python 3.10+ installed
- [ ] Poppler installed
- [ ] MongoDB Atlas account created
- [ ] AWS S3 bucket created
- [ ] OpenAI API key obtained
- [ ] `.env` file configured

### Environment Setup ✅
- [ ] Virtual environment created
- [ ] Dependencies installed
- [ ] Server starts successfully
- [ ] Health check passes

### Phase 1 Tests ✅
- [ ] Health endpoint works
- [ ] API docs accessible
- [ ] MongoDB connected
- [ ] S3 configured

### Phase 2 Tests ✅
- [ ] Collections created
- [ ] Indexes created
- [ ] Test data inserted

### Phase 3 Tests ✅
- [ ] PDF validation works
- [ ] Question paper uploads
- [ ] Answer key uploads
- [ ] Student submissions upload
- [ ] Files visible in S3

### Phase 4 Tests ✅
- [ ] Questions parsed correctly
- [ ] Answer key parsed
- [ ] Student metadata extracted
- [ ] Handwriting extracted
- [ ] All data in MongoDB

---

## 🔍 What Each Document Covers

### SETUP_CHECKLIST.md (40 pages)
**Sections**:
1. System Prerequisites
2. Cloud Services Setup (MongoDB, S3, OpenAI)
3. Project Setup
4. Configuration
5. First Run
6. Prepare Test Files
7. Troubleshooting

**When to Use**: First-time setup, environment issues

### TESTING_GUIDE.md (105 pages)
**Sections**:
1. What We've Built (Phase 1-4 overview)
2. Prerequisites
3. Environment Setup
4. Starting the Application
5. Testing Phase 1: Foundation
6. Testing Phase 2: Database
7. Testing Phase 3: PDF Upload
8. Testing Phase 4: GPT-4 Vision
9. End-to-End Test Scenario
10. Troubleshooting

**When to Use**: During testing, troubleshooting

### QUICK_TEST_REFERENCE.md (5 pages)
**Sections**:
1. Quick Start
2. Quick Tests (cURL)
3. Create Test in MongoDB
4. Test GPT-4 Vision
5. Common Checks
6. Common Issues
7. .env Template
8. Test Workflow

**When to Use**: Quick command lookup during testing

### ARCHITECTURE.md (50 pages)
**Sections**:
1. System Architecture Diagram
2. Data Flow (6 detailed flows)
3. Database Schema (all collections)
4. Security & Access
5. S3 Bucket Structure
6. Processing Pipeline Status
7. Technology Stack
8. Performance Considerations
9. Monitoring & Logging
10. Scalability
11. API Endpoints
12. Current State Summary

**When to Use**: Understanding system design, troubleshooting complex issues

---

## 🧪 Test Files You Need

Place these in `backend/test_files/`:

1. **question_paper.pdf**
   - Teacher's question paper
   - Should have clear questions
   - Include question numbers
   - Include marks for each question

2. **answer_key.pdf**
   - Teacher's model answers
   - Should have answer for each question
   - Include key points

3. **student_submission.pdf**
   - One student's handwritten answers
   - First page should have student info
   - Clear handwriting (as much as possible)
   - Answer numbers visible

---

## 🎨 Testing Flow Visualization

```
START
  ↓
[Read SETUP_CHECKLIST.md]
  ↓
[Complete Prerequisites]
  ↓
[Setup MongoDB, S3, OpenAI]
  ↓
[Configure .env file]
  ↓
[Install dependencies]
  ↓
[Start server]
  ↓
[Health check ✓]
  ↓
[Open TESTING_GUIDE.md]
  ↓
┌─────────────────────────┐
│ Phase 1: Foundation     │
│ - Health check          │
│ - API docs              │
│ - Database connection   │
└────────┬────────────────┘
         ↓
┌─────────────────────────┐
│ Phase 2: Database       │
│ - Collections           │
│ - Indexes               │
└────────┬────────────────┘
         ↓
┌─────────────────────────┐
│ Phase 3: PDF Upload     │
│ - Validate PDF          │
│ - Upload question paper │
│ - Upload answer key     │
│ - Upload submission     │
└────────┬────────────────┘
         ↓
┌─────────────────────────┐
│ Phase 4: GPT-4 Vision   │
│ - Parse questions       │
│ - Parse answers         │
│ - Extract metadata      │
│ - Extract handwriting   │
└────────┬────────────────┘
         ↓
[All Tests Pass ✓]
  ↓
[Document Results]
  ↓
[Get Approval]
  ↓
[Proceed to Phase 5]
  ↓
END
```

---

## 💡 Tips for Successful Testing

### Before You Start
1. ✅ Complete **SETUP_CHECKLIST.md** fully
2. ✅ Verify all prerequisites
3. ✅ Have test PDFs ready
4. ✅ Have API keys ready

### During Testing
1. 📝 Keep **QUICK_TEST_REFERENCE.md** open
2. 📖 Follow **TESTING_GUIDE.md** step by step
3. 🔍 Check server logs for errors
4. 💾 Document any issues

### If Something Goes Wrong
1. 🛑 Don't panic!
2. 📋 Check TESTING_GUIDE.md troubleshooting section
3. 🔍 Review server logs
4. ✅ Verify .env configuration
5. 🔄 Try restarting server
6. 📞 Check specific service (MongoDB/S3/OpenAI)

### Best Practices
1. Test one phase at a time
2. Verify each step before moving on
3. Keep track of what works
4. Document any errors
5. Use provided scripts for complex tests
6. Check MongoDB/S3 after each upload

---

## 📊 Expected Test Duration

| Phase | Time Required | API Costs |
|-------|--------------|-----------|
| Setup (first time) | 30-60 min | $0 |
| Phase 1 Tests | 5 min | $0 |
| Phase 2 Tests | 5 min | $0 |
| Phase 3 Tests | 10 min | $0 |
| Phase 4 Tests | 20-30 min | $0.50-$2 |
| End-to-End | 15 min | $0.50-$1 |
| **Total** | **1.5-2 hours** | **$1-$3** |

**Note**: Phase 4 uses GPT-4 Vision which has API costs

---

## 🎯 Success Criteria

Your system is working correctly when:

### Foundation (Phase 1)
✅ Server starts without errors  
✅ Health check returns "healthy"  
✅ API docs load at /docs  
✅ MongoDB shows "connected"  

### Database (Phase 2)
✅ Collections created in MongoDB  
✅ Indexes created properly  
✅ Can insert test documents  

### PDF Upload (Phase 3)
✅ PDFs validate successfully  
✅ Files upload to S3  
✅ Records created in MongoDB  
✅ Can see files in S3 console  

### GPT-4 Vision (Phase 4)
✅ Questions extracted correctly  
✅ Answer key parsed successfully  
✅ Student metadata extracted  
✅ Handwriting converted to text  
✅ All data stored in MongoDB  

### End-to-End
✅ Complete workflow runs start to finish  
✅ All extractions accurate  
✅ Data ready for evaluation  
✅ No critical errors  

---

## 🚨 Common Issues Quick Fix

| Symptom | Quick Fix | Document |
|---------|-----------|----------|
| Server won't start | Check .env file | SETUP_CHECKLIST.md p.32 |
| Database error | Verify MongoDB URI | TESTING_GUIDE.md p.85 |
| S3 upload fails | Check AWS credentials | TESTING_GUIDE.md p.88 |
| Poppler error | Install/add to PATH | SETUP_CHECKLIST.md p.8 |
| GPT error | Verify API key & credits | TESTING_GUIDE.md p.90 |
| Import error | Reinstall dependencies | SETUP_CHECKLIST.md p.28 |

---

## 📞 Support Resources

### Documentation
- **Setup Issues**: SETUP_CHECKLIST.md
- **Testing Problems**: TESTING_GUIDE.md → Troubleshooting
- **Understanding System**: ARCHITECTURE.md
- **Quick Commands**: QUICK_TEST_REFERENCE.md

### External Resources
- **MongoDB**: https://docs.mongodb.com/
- **AWS S3**: https://docs.aws.amazon.com/s3/
- **OpenAI**: https://platform.openai.com/docs/
- **FastAPI**: https://fastapi.tiangolo.com/

### Logs to Check
1. Server logs (terminal output)
2. MongoDB Atlas logs
3. AWS CloudTrail (S3 operations)
4. OpenAI usage dashboard

---

## ✅ Final Checklist Before Testing

```
Setup Complete:
[ ] All prerequisites installed
[ ] Cloud services configured
[ ] .env file filled correctly
[ ] Dependencies installed
[ ] Virtual environment activated

Ready to Test:
[ ] Server starts successfully
[ ] Health check passes
[ ] Test PDFs prepared
[ ] Documentation open
[ ] Coffee ready ☕

Let's Go! 🚀
```

---

## 🎓 Learning Path

If you want to understand how everything works:

1. **Quick Overview** (15 min)
   - Read: ARCHITECTURE.md → System Architecture
   - Read: ARCHITECTURE.md → Data Flow

2. **Detailed Learning** (2-3 hours)
   - Read: DEVELOPMENT_LOG.md (all phases)
   - Read: PROJECT_PLAN.md
   - Review: Actual code files

3. **Hands-On** (2-3 hours)
   - Follow: TESTING_GUIDE.md
   - Experiment: Modify prompts
   - Test: Different PDFs

---

## 📝 Document Quick Reference

| Need to... | Open This Document |
|------------|-------------------|
| Setup for first time | SETUP_CHECKLIST.md |
| Test the system | TESTING_GUIDE.md |
| Find a command quickly | QUICK_TEST_REFERENCE.md |
| Understand architecture | ARCHITECTURE.md |
| Learn what was built | DEVELOPMENT_LOG.md |
| Check progress | STATUS.md |
| See full plan | PROJECT_PLAN.md |
| General info | README.md |

---

**Ready to start?** → Open **SETUP_CHECKLIST.md**  
**Already setup?** → Open **TESTING_GUIDE.md**  
**Just need a command?** → Open **QUICK_TEST_REFERENCE.md**

**Good luck testing! 🚀**

---

**Version**: 1.0  
**Last Updated**: December 21, 2025  
**Status**: Ready for Testing

