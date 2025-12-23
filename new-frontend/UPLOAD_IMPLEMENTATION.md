# Upload Implementation - Complete Guide

## 📋 Overview

Comprehensive upload system with three upload types:
1. **Question Paper** - Upload test question papers
2. **Answer Key** - Upload model answer keys
3. **Student Submission** - Upload student answer sheets

---

## 🏗️ Architecture

### Backend API Endpoints

#### 1. Question Paper Upload
```
POST /api/upload/question-paper
Content-Type: multipart/form-data

Form Fields:
- file: PDF file
- test_id: Test identifier

Response:
{
  "status": "success",
  "message": "Question paper uploaded successfully",
  "data": {
    "test_id": "Class_5_Science_Test",
    "question_paper_s3_url": "https://...",
    "status": "uploaded",
    "message": "Question paper uploaded successfully. 5 pages detected."
  }
}
```

#### 2. Answer Key Upload
```
POST /api/upload/answer-key
Content-Type: multipart/form-data

Form Fields:
- file: PDF file
- test_id: Test identifier

Response:
{
  "status": "success",
  "message": "Answer key uploaded successfully",
  "data": {
    "test_id": "Class_5_Science_Test",
    "answer_key_s3_url": "https://...",
    "status": "uploaded",
    "message": "Answer key uploaded successfully. 5 pages detected."
  }
}
```

#### 3. Student Submission Upload
```
POST /api/upload/student-submission
Content-Type: multipart/form-data

Form Fields:
- file: PDF file
- test_id: Test identifier
- student_count: Optional number of students
- notes: Optional notes

Response:
{
  "status": "success",
  "message": "Student submission uploaded successfully",
  "data": {
    "batch_id": "sub_694915d566a0daccaffc6ac7",
    "test_id": "Class_5_Science_Test",
    "submission_ids": ["sub_694915d566a0daccaffc6ac7"],
    "total_submissions": 1,
    "status": "pending",
    "message": "Submission uploaded successfully. 10 pages detected. Processing will begin shortly."
  }
}
```

#### 4. Validate PDF (Pre-upload)
```
POST /api/upload/validate
Content-Type: multipart/form-data

Form Fields:
- file: PDF file
- upload_type: "question_paper" | "answer_key" | "submission"

Response:
{
  "status": "success",
  "message": "PDF is valid and ready for upload",
  "data": {
    "filename": "test.pdf",
    "page_count": 5,
    "file_size_mb": 2.1,
    "is_valid": true
  }
}
```

---

## 🎨 Frontend Implementation

### Redux State Structure

```javascript
{
  upload: {
    questionPaper: {
      file: File | null,
      testId: string,
      uploading: boolean,
      progress: number (0-100),
      result: object | null,
      error: string | null,
    },
    answerKey: {
      file: File | null,
      testId: string,
      uploading: boolean,
      progress: number (0-100),
      result: object | null,
      error: string | null,
    },
    submission: {
      file: File | null,
      testId: string,
      studentCount: number | null,
      notes: string,
      uploading: boolean,
      progress: number (0-100),
      result: object | null,
      error: string | null,
    },
    validation: {
      validating: boolean,
      result: object | null,
      error: string | null,
    },
  }
}
```

### Redux Actions

**Question Paper:**
- `setQuestionPaperFile(file)` - Set selected file
- `setQuestionPaperTestId(testId)` - Set test ID
- `setQuestionPaperProgress(progress)` - Update upload progress
- `uploadQuestionPaper({ file, testId })` - Start upload (async)
- `clearQuestionPaper()` - Reset state

**Answer Key:**
- `setAnswerKeyFile(file)` - Set selected file
- `setAnswerKeyTestId(testId)` - Set test ID
- `setAnswerKeyProgress(progress)` - Update upload progress
- `uploadAnswerKey({ file, testId })` - Start upload (async)
- `clearAnswerKey()` - Reset state

**Student Submission:**
- `setSubmissionFile(file)` - Set selected file
- `setSubmissionTestId(testId)` - Set test ID
- `setSubmissionStudentCount(count)` - Set student count
- `setSubmissionNotes(notes)` - Set notes
- `setSubmissionProgress(progress)` - Update upload progress
- `uploadStudentSubmission({ file, testId, studentCount, notes })` - Start upload (async)
- `clearSubmission()` - Reset state

**Validation:**
- `validatePDF({ file, uploadType })` - Validate PDF (async)

---

## 🎯 UI Features

### Upload Page Components

1. **Tab Navigation**
   - Material UI Tabs component
   - Three tabs: Question Paper, Answer Key, Student Submission
   - Icons for each tab type

2. **File Upload Area**
   - Drag & drop zone
   - Click to browse
   - File preview with name and size
   - Remove file option

3. **Form Fields**
   - Test ID input (required for all)
   - Student Count input (optional, submission only)
   - Notes textarea (optional, submission only)

4. **Progress Tracking**
   - Linear progress bar
   - Percentage display
   - Real-time updates during upload

5. **Feedback**
   - Success alerts with S3 URL
   - Error alerts with error messages
   - Info alerts with instructions

6. **Actions**
   - Upload button (disabled when invalid)
   - Clear button (reset form)

---

## 🔄 Upload Flow

### Question Paper Flow
```
1. User selects tab "Question Paper"
2. User enters Test ID
3. User selects/drops PDF file
4. File validation (client-side)
5. User clicks "Upload File"
6. Redux dispatch uploadQuestionPaper()
7. Progress updates (0-100%)
8. Success: Show S3 URL and status
9. Error: Show error message
```

### Answer Key Flow
```
1. User selects tab "Answer Key"
2. User enters Test ID
3. User selects/drops PDF file
4. File validation (client-side)
5. User clicks "Upload File"
6. Redux dispatch uploadAnswerKey()
7. Progress updates (0-100%)
8. Success: Show S3 URL and status
9. Error: Show error message
```

### Student Submission Flow
```
1. User selects tab "Student Submission"
2. User enters Test ID
3. User selects/drops PDF file
4. User optionally enters student count
5. User optionally enters notes
6. File validation (client-side)
7. User clicks "Upload File"
8. Redux dispatch uploadStudentSubmission()
9. Progress updates (0-100%)
10. Success: Show batch_id and submission_ids
11. Error: Show error message
```

---

## ✅ Validation Rules

### Client-Side Validation
- File type: Only PDF allowed
- File selection: Required before upload
- Test ID: Required before upload

### Server-Side Validation
- PDF format validation
- File size limits (50MB default)
- Page count limits (50 pages for QP/Answer Key)
- Test existence check
- Question paper/answer key check (for submissions)

---

## 🎨 Design Decisions

### Why Tabs?
- **Clear separation** of upload types
- **Better UX** - one type at a time
- **Less confusion** - focused interface
- **Material UI standard** - familiar pattern

### Why Drag & Drop?
- **Modern UX** - users expect it
- **Faster** - no need to browse folders
- **Visual feedback** - drag state changes
- **Accessible** - fallback to click

### Why Progress Tracking?
- **User feedback** - know upload is working
- **Large files** - can take time
- **Error detection** - stuck uploads visible
- **Professional** - expected feature

### Why Separate Redux Slices?
- **Independent state** - each upload type isolated
- **No conflicts** - can upload multiple types
- **Clear organization** - easy to find state
- **Scalable** - easy to add new upload types

---

## 📱 Responsive Design

- **Mobile**: Single column, full-width inputs
- **Tablet**: Optimized spacing
- **Desktop**: Maximum width container, comfortable spacing

---

## 🚀 Usage Example

```javascript
// In component
import { useDispatch, useSelector } from 'react-redux';
import { uploadQuestionPaper } from '../store/slices/uploadSlice';

const MyComponent = () => {
  const dispatch = useDispatch();
  const { questionPaper } = useSelector((state) => state.upload);

  const handleUpload = () => {
    dispatch(uploadQuestionPaper({
      file: questionPaper.file,
      testId: questionPaper.testId,
    }));
  };

  return (
    <div>
      {questionPaper.uploading && (
        <ProgressBar value={questionPaper.progress} />
      )}
      {questionPaper.result && (
        <SuccessMessage data={questionPaper.result} />
      )}
      {questionPaper.error && (
        <ErrorMessage message={questionPaper.error} />
      )}
    </div>
  );
};
```

---

## 🔧 API Integration

All upload endpoints are configured in:
- `src/api/endpoints.js` - Upload API functions
- `src/api/axiosClient.js` - Axios configuration

Backend response format is automatically extracted:
```javascript
// Backend returns:
{
  "status": "success",
  "message": "...",
  "data": { ... }
}

// Frontend receives:
response.data = { ... }  // Automatically extracted
```

---

## 📊 State Management Flow

```
User Action
    ↓
Component dispatches action
    ↓
Redux Thunk (async)
    ↓
API Call with progress callback
    ↓
Progress updates Redux state
    ↓
Component re-renders with progress
    ↓
API Response
    ↓
Redux state updated with result
    ↓
Component shows success/error
```

---

## 🎯 Best Practices Implemented

1. ✅ **Separation of Concerns** - API, state, UI separated
2. ✅ **Error Handling** - Try/catch in thunks, error states
3. ✅ **Loading States** - Uploading flags, progress tracking
4. ✅ **User Feedback** - Success/error alerts, progress bars
5. ✅ **Validation** - Client and server-side validation
6. ✅ **Accessibility** - ARIA labels, keyboard navigation
7. ✅ **Responsive** - Mobile-first design
8. ✅ **Type Safety** - Consistent data structures
9. ✅ **Reusability** - Shared components, DRY code
10. ✅ **Documentation** - Inline comments, clear naming

---

## 🐛 Error Handling

### Common Errors

1. **File Type Error**
   - Message: "Only PDF files are allowed"
   - Solution: Select PDF file

2. **Test Not Found**
   - Message: "Test not found: {test_id}"
   - Solution: Check test ID, create test first

3. **Missing Question Paper/Answer Key**
   - Message: "Test must have a question paper before accepting submissions"
   - Solution: Upload question paper and answer key first

4. **File Too Large**
   - Message: "Invalid PDF: File size exceeds limit"
   - Solution: Compress PDF or split into smaller files

5. **Network Error**
   - Message: "Network error. Please check your connection."
   - Solution: Check internet connection, retry

---

## 🔮 Future Enhancements

1. **Bulk Upload** - Upload multiple files at once
2. **Upload History** - Show previous uploads
3. **File Preview** - Preview PDF before upload
4. **Resume Upload** - Resume interrupted uploads
5. **Upload Queue** - Queue multiple uploads
6. **Progress Persistence** - Save progress across page reloads
7. **Upload Templates** - Save common upload settings
8. **Validation Preview** - Show validation results before upload

---

## 📝 Notes

- All uploads are asynchronous
- Processing happens in background
- Use submission_id or batch_id to check status
- S3 URLs are returned immediately
- File metadata is stored in database
- Progress tracking is real-time
- Errors are user-friendly

---

**Status**: ✅ Complete and Production Ready


