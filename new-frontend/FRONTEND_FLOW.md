# Frontend Flow Documentation

## Overview
The frontend has been redesigned to provide a **streamlined, connected workflow** that maps directly to the AI Assessment System's evaluation pipeline.

## User Flow Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                         TEACHER WORKFLOW                        │
└─────────────────────────────────────────────────────────────────┘

Step 1: TEST SETUP
┌──────────────┐
│   Dashboard  │ ─────► "Test Management" Card (Primary Action)
└──────┬───────┘
       │
       ▼
┌──────────────┐        ┌──────────────────────────────────┐
│  Tests Page  │ ────►  │  Create New Test Dialog          │
│              │        │  - Subject, Name, Total Marks    │
└──────┬───────┘        │  - Generates unique test_id      │
       │                └──────────────────────────────────┘
       │
       │ After creation, test appears in table
       │
       ▼
┌─────────────────────────────────────────────────────────────┐
│  Tests Table (Expandable Rows)                             │
│  - Shows: Test ID, Subject, QP status, AK status           │
│  - Quick Actions: Upload Materials, View Class Performance │
└─────────────────────────────────────────────────────────────┘


Step 2: UPLOAD QUESTION PAPER & ANSWER KEY
┌──────────────┐
│  Tests Page  │ ─────► Click "Upload Materials"
└──────┬───────┘
       │
       │ Redirects to: /upload?test_id=<TEST_ID>
       │
       ▼
┌──────────────┐        ┌───────────────────────────┐
│ Upload Page  │ ────►  │  Test ID Pre-filled ✓     │
│              │        │  - Question Paper Tab     │
│              │        │  - Answer Key Tab         │
└──────────────┘        └───────────────────────────┘
       │
       │ Upload complete
       │
       ▼
  Backend: POST /api/upload/question-paper
  Backend: POST /api/upload/answer-key
  - Stores S3 URLs in test document
  - Parses question structure


Step 3: UPLOAD STUDENT SUBMISSIONS (Combined PDF)
┌──────────────┐
│ Upload Page  │ ─────► Student Submission Tab
└──────┬───────┘        - Test ID already filled
       │                - Upload combined PDF
       │
       ▼
  Backend: POST /api/upload/student-submission
  - Creates submission document(s)
  - Returns submission_id
       │
       │ Auto-redirect to /processing?submission_id=<ID>
       │
       ▼
┌──────────────────┐
│  Processing Page │ ────► Submission ID pre-filled ✓
│                  │       - Auto-starts status polling
│                  │       - Shows progress bar
└──────────────────┘


Step 4: PROCESSING & AI EVALUATION (Backend Pipeline)
┌───────────────────────────────────────────────────────────┐
│  Processing Pipeline (evaluation_pipeline.py)             │
│                                                             │
│  1. PDF Segmentation (split by student)                   │
│  2. Handwriting Extraction (OCR + GPT-4 Vision)           │
│  3. Answer Alignment (match to questions)                 │
│  4. AI Evaluation (evaluator.py)                          │
│     ├─► High Confidence → Auto-score                      │
│     ├─► Low Confidence → Flag for review                  │
│     └─► Cheating Detection → Auto-zero/warning           │
│  5. Store results in submissions + evaluations collection │
└───────────────────────────────────────────────────────────┘
       │
       │ Processing complete
       │
       ▼
┌──────────────────┐
│  Processing Page │ ────► Status: "Completed" ✓
│                  │       - View Results button enabled
└──────────────────┘


Step 5: TEACHER REVIEW (Low Confidence Items)
┌──────────────┐
│   Dashboard  │ ─────► "Evaluations" Card
└──────┬───────┘
       │
       ▼
┌────────────────────┐        ┌──────────────────────────┐
│  Evaluations Page  │ ────►  │  Prioritized Queue       │
│                    │        │  - High Priority (Red)   │
│                    │        │  - Medium Priority       │
│                    │        │  - Low Priority          │
└────────────────────┘        └──────────────────────────┘
       │
       │ Click "Override" button
       │
       ▼
  Backend: POST /api/teacher/override-score
  - Updates score with teacher comment
  - Logs override for audit trail


Step 6: ANALYTICS & INSIGHTS
┌──────────────┐
│  Tests Page  │ ─────► Click "View Class Performance"
└──────┬───────┘        (Only enabled if submissions > 0)
       │
       │ Redirects to: /class-performance?test_id=<TEST_ID>
       │
       ▼
┌─────────────────────────┐   Backend: GET /api/teacher/class-performance/{test_id}
│  Class Performance Page │   - Average score, pass rate
│                         │   - Question-wise stats
│                         │   - Top performers
└─────────────────────────┘


ALTERNATE: View Student Performance
┌──────────────┐
│  Tests Page  │ ─────► Click "View Analytics" → Enter Student ID
└──────┬───────┘
       │
       │ Redirects to: /student-performance?student_id=<ID>
       │
       ▼
┌──────────────────────────┐   Backend: GET /api/teacher/student-performance/{student_id}
│  Student Performance Page│   - Tests taken, average score
│                          │   - Test results table
│                          │   - Strengths and weaknesses
└──────────────────────────┘
```

---

## Page Structure

### 1. **Dashboard** (`/`)
**Purpose:** High-level overview and quick access to main workflows

**Teacher View:**
- **Stats Cards:** Total tests, pending reviews, total submissions, average score
- **Quick Actions:**
  - **Test Management** (Primary) → Links to `/tests`
  - **Evaluations** → Links to `/evaluations`

### 2. **Tests Page** (`/tests`) ⭐ PRIMARY WORKFLOW HUB
**Purpose:** Complete test lifecycle management

**Features:**
- **Create New Test:** Dialog with subject, name, total marks, description
- **Tests Table:** 
  - Columns: Test ID, Subject, QP status, AK status, Submission count, Status
  - Expandable rows with quick actions
- **Quick Actions per Test:**
  - "Upload Materials" → Redirects to `/upload?test_id=<TEST_ID>`
  - "View Class Performance" → Redirects to `/class-performance?test_id=<TEST_ID>`
- **Global Analytics Dialog:**
  - Class Performance (select test)
  - Student Performance (enter student ID)

**Backend Integration:**
- `POST /api/tests` - Create test
- `GET /api/upload/tests` - List tests with upload status

### 3. **Upload Page** (`/upload`)
**Purpose:** Upload question papers, answer keys, and student submissions

**Features:**
- **Three Tabs:** Question Paper, Answer Key, Student Submission
- **Test ID Pre-fill:** Reads `?test_id=` from URL if coming from Tests page
- **File Upload:** Drag & drop PDF support
- **Progress Tracking:** Real-time upload progress
- **Auto-redirect:** After student submission upload, redirects to Processing page

**Backend Integration:**
- `POST /api/upload/question-paper`
- `POST /api/upload/answer-key`
- `POST /api/upload/student-submission`

### 4. **Processing Page** (`/processing`)
**Purpose:** Monitor submission processing pipeline

**Features:**
- **Submission ID Pre-fill:** Reads `?submission_id=` from URL
- **Auto-polling:** Polls status every 3 seconds if processing/pending
- **Progress Bar:** Shows processing percentage
- **Actions:** Trigger processing, reprocess, view results
- **Statistics:** Overall processing stats (success rate, total submissions)

**Backend Integration:**
- `POST /api/processing/submit/{submission_id}`
- `GET /api/processing/status/{submission_id}`
- `POST /api/processing/reprocess/{submission_id}`
- `GET /api/processing/results/{submission_id}`
- `GET /api/processing/stats`

### 5. **Evaluations Page** (`/evaluations`)
**Purpose:** Review and override AI evaluations

**Features:**
- **Priority Stats:** High/Medium/Low priority counts
- **Filters:** Test ID, Priority level
- **Evaluations Table:** All items needing review
- **Override Dialog:** Change score with teacher comment

**Backend Integration:**
- `GET /api/teacher/evaluations`
- `POST /api/teacher/override-score`
- `POST /api/teacher/bulk-override`

### 6. **Class Performance Page** (`/class-performance?test_id=<TEST_ID>`)
**Purpose:** Class-level analytics for a specific test

**Features:**
- **Overview Stats:** Average score, pass rate, highest/lowest scores
- **Question-wise Performance:** Table showing avg score and difficulty per question
- **Top Performers:** Leaderboard

**Backend Integration:**
- `GET /api/teacher/class-performance/{test_id}`

### 7. **Student Performance Page** (`/student-performance?student_id=<STUDENT_ID>`)
**Purpose:** Individual student analytics across all tests

**Features:**
- **Overview Stats:** Tests taken, average score, best score, tests passed
- **Test Results Table:** All tests with scores and percentages
- **Strengths & Weaknesses:** Topic-wise performance breakdown

**Backend Integration:**
- `GET /api/teacher/student-performance/{student_id}`

### 8. **Submissions Page** (`/submissions`) [SECONDARY]
**Purpose:** View and filter all submissions

**Features:**
- **Filters:** Test ID, Status
- **Submissions Table:** All submissions with status
- **View Button:** Redirects to `/processing?submission_id=<ID>`

**Backend Integration:**
- `GET /api/upload/submissions`

---

## Navigation Structure

### Teacher Navigation (Navbar)
```
┌────────────────────────────────────────────────────┐
│  [Dashboard] [Tests] [Evaluations] [Processing]   │
└────────────────────────────────────────────────────┘
```

**Rationale:**
- **Dashboard:** Overview and quick links
- **Tests:** Primary workflow hub (create, upload, analytics)
- **Evaluations:** Review low-confidence AI evaluations
- **Processing:** Monitor submission processing status

### Removed from Primary Nav:
- **Upload:** Accessed via Tests page for context-aware workflow
- **Submissions:** Accessible via direct URL or Tests page

---

## Smart Redirections & Context Passing

### 1. **Test → Upload**
```
/tests → Click "Upload Materials" → /upload?test_id=<TEST_ID>
```
- Test ID automatically pre-filled in all tabs
- User sees alert: "Working on: <TEST_ID>"

### 2. **Upload → Processing**
```
/upload → Upload Student Submission → /processing?submission_id=<NEW_ID>
```
- Submission ID automatically pre-filled
- Auto-starts status polling

### 3. **Submissions → Processing**
```
/submissions → Click "View" → /processing?submission_id=<ID>
```
- Submission ID pre-filled
- Shows current status

### 4. **Tests → Class Performance**
```
/tests → Select test → Click "View Class Performance" → /class-performance?test_id=<TEST_ID>
```
- Fetches class analytics for that test
- Back button returns to Tests page

### 5. **Tests → Student Performance**
```
/tests → Click "View Analytics" → Enter Student ID → /student-performance?student_id=<ID>
```
- Fetches student's performance across all tests

---

## State Management (Redux Slices)

### 1. **authSlice**
- `user` (name, email, role)
- `switchRole()` for dev mode

### 2. **dashboardSlice**
- `teacherStats` (total tests, pending reviews, avg score)
- `studentData` (available tests, recent history)

### 3. **uploadSlice**
- `questionPaper` (file, testId, uploading, progress, result, error)
- `answerKey` (same structure)
- `submission` (same structure + studentCount, notes)

### 4. **uploadStatusSlice**
- `tests` (list with upload status)
- `submissions` (list with filters)
- `testStatus` (detailed status for a test)

### 5. **processingSlice**
- `status` (submission status, progress, message)
- `results` (extracted answers, metadata)
- `stats` (total, success rate, status breakdown)

### 6. **evaluationsSlice**
- `evaluations` (queue with priority)
- `classPerformance` (analytics for a test)
- `studentPerformance` (analytics for a student)

---

## Backend API Mapping

### **Test Management**
- `POST /api/tests` - Create test
- `GET /api/tests` - List tests

### **Upload**
- `POST /api/upload/question-paper`
- `POST /api/upload/answer-key`
- `POST /api/upload/student-submission`
- `GET /api/upload/tests` - List tests with upload status
- `GET /api/upload/submissions` - List submissions

### **Processing**
- `POST /api/processing/submit/{submission_id}`
- `GET /api/processing/status/{submission_id}`
- `POST /api/processing/reprocess/{submission_id}`
- `GET /api/processing/results/{submission_id}`
- `GET /api/processing/stats`

### **Teacher/Evaluations**
- `GET /api/teacher/evaluations`
- `POST /api/teacher/override-score`
- `POST /api/teacher/bulk-override`
- `GET /api/teacher/class-performance/{test_id}`
- `GET /api/teacher/student-performance/{student_id}`
- `GET /api/teacher/dashboard-stats`

### **Student**
- `GET /api/student/result/{test_id}`
- `GET /api/student/history`
- `GET /api/student/comparison/{test_id}`
- `GET /api/student/suggestions/{test_id}`
- `GET /api/student/tests`

---

## Design Principles

### 1. **Progressive Disclosure**
- Only show relevant actions based on test state
- "View Class Performance" disabled if no submissions

### 2. **Context Preservation**
- Pass IDs via URL query parameters
- Pre-fill forms when context is available

### 3. **Minimal Navigation**
- 4 main sections for teachers
- Deep-linked pages (analytics) accessible via workflow

### 4. **Visual Feedback**
- Loading states with spinners
- Progress bars for uploads and processing
- Color-coded status chips
- Alerts for important context

### 5. **Error Handling**
- Graceful fallbacks for missing data
- Clear error messages
- "Back" buttons to return to safe state

---

## Future Enhancements

1. **Real-time Updates:** WebSocket for live processing status
2. **Batch Operations:** Bulk upload of multiple submission files
3. **Export Features:** Download performance reports as PDF/Excel
4. **Student Portal:** Full implementation of student-facing pages
5. **Notifications:** Alert teachers when evaluations need review
6. **History Tracking:** Audit log for all score overrides

---

## Running the Frontend

```bash
cd new-frontend
npm install
npm run dev
```

Frontend runs on: `http://localhost:3000`  
Backend proxy: `http://localhost:8000` (configured in `vite.config.js`)

---

## Tech Stack

- **Framework:** React 18 (JavaScript, not TypeScript)
- **Build Tool:** Vite
- **UI Library:** Material UI (MUI) v5
- **Icons:** @mui/icons-material
- **State Management:** Redux Toolkit
- **Routing:** React Router DOM v6
- **HTTP Client:** Axios
- **Styling:** Tailwind CSS (utilities) + MUI theme

---

## File Structure

```
new-frontend/
├── src/
│   ├── api/
│   │   ├── axiosClient.js      # Axios instance with interceptors
│   │   └── endpoints.js         # API functions
│   ├── components/
│   │   ├── layout/
│   │   │   ├── Navbar.jsx       # Top navigation
│   │   │   ├── Footer.jsx       # Site footer
│   │   │   └── Layout.jsx       # Wrapper component
│   │   └── upload/
│   │       └── TestUploadStatus.jsx  # Shows test upload status
│   ├── pages/
│   │   ├── Dashboard.jsx        # Role-based dashboard
│   │   ├── Tests.jsx            # ⭐ Workflow hub
│   │   ├── Upload.jsx           # File upload interface
│   │   ├── Processing.jsx       # Processing monitor
│   │   ├── Evaluations.jsx      # Review queue
│   │   ├── ClassPerformance.jsx # Class analytics
│   │   ├── StudentPerformance.jsx # Student analytics
│   │   └── Submissions.jsx      # Submissions list
│   ├── store/
│   │   ├── store.js             # Redux store config
│   │   └── slices/              # Redux slices
│   │       ├── authSlice.js
│   │       ├── dashboardSlice.js
│   │       ├── uploadSlice.js
│   │       ├── uploadStatusSlice.js
│   │       ├── processingSlice.js
│   │       └── evaluationsSlice.js
│   ├── theme/
│   │   └── theme.js             # MUI custom theme
│   ├── App.jsx                  # Root component with routes
│   └── main.jsx                 # Entry point
├── vite.config.js               # Vite config (proxy, MUI optimization)
├── package.json
└── README.md
```

---

**Last Updated:** December 2025  
**Maintained By:** AI Assessment System Team

