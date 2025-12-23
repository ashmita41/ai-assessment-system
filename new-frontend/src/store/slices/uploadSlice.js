/**
 * Upload Redux Slice
 * 
 * Manages upload state for all upload types:
 * - Question Paper
 * - Answer Key
 * - Student Submissions
 */

import { createSlice, createAsyncThunk } from '@reduxjs/toolkit';
import { uploadAPI } from '../../api/endpoints';

// ============================================================================
// Async Thunks - API Calls
// ============================================================================

// Upload Question Paper
export const uploadQuestionPaper = createAsyncThunk(
  'upload/uploadQuestionPaper',
  async ({ file, testId }, { rejectWithValue, dispatch }) => {
    try {
      const formData = new FormData();
      formData.append('file', file);
      formData.append('test_id', testId);

      const response = await uploadAPI.uploadQuestionPaper(formData, (progress) => {
        dispatch(setQuestionPaperProgress(progress));
      });
      return response.data;
    } catch (error) {
      return rejectWithValue(error.message || 'Failed to upload question paper');
    }
  }
);

// Upload Answer Key
export const uploadAnswerKey = createAsyncThunk(
  'upload/uploadAnswerKey',
  async ({ file, testId }, { rejectWithValue, dispatch }) => {
    try {
      const formData = new FormData();
      formData.append('file', file);
      formData.append('test_id', testId);

      const response = await uploadAPI.uploadAnswerKey(formData, (progress) => {
        dispatch(setAnswerKeyProgress(progress));
      });
      return response.data;
    } catch (error) {
      return rejectWithValue(error.message || 'Failed to upload answer key');
    }
  }
);

// Upload Student Submission
export const uploadStudentSubmission = createAsyncThunk(
  'upload/uploadStudentSubmission',
  async ({ file, testId, studentCount, notes }, { rejectWithValue, dispatch }) => {
    try {
      const formData = new FormData();
      formData.append('file', file);
      formData.append('test_id', testId);
      if (studentCount) formData.append('student_count', studentCount.toString());
      if (notes) formData.append('notes', notes);

      const response = await uploadAPI.uploadStudentSubmission(formData, (progress) => {
        dispatch(setSubmissionProgress(progress));
      });
      return response.data;
    } catch (error) {
      return rejectWithValue(error.message || 'Failed to upload student submission');
    }
  }
);

// Validate PDF
export const validatePDF = createAsyncThunk(
  'upload/validatePDF',
  async ({ file, uploadType }, { rejectWithValue }) => {
    try {
      const formData = new FormData();
      formData.append('file', file);
      formData.append('upload_type', uploadType);

      const response = await uploadAPI.validateFile(formData);
      return response.data;
    } catch (error) {
      return rejectWithValue(error.message || 'PDF validation failed');
    }
  }
);

// ============================================================================
// Upload Slice
// ============================================================================

const uploadSlice = createSlice({
  name: 'upload',
  initialState: {
    // Question Paper Upload
    questionPaper: {
      file: null,
      testId: '',
      uploading: false,
      progress: 0,
      result: null,
      error: null,
    },
    
    // Answer Key Upload
    answerKey: {
      file: null,
      testId: '',
      uploading: false,
      progress: 0,
      result: null,
      error: null,
    },
    
    // Student Submission Upload
    submission: {
      file: null,
      testId: '',
      studentCount: null,
      notes: '',
      uploading: false,
      progress: 0,
      result: null,
      error: null,
    },
    
    // Validation
    validation: {
      validating: false,
      result: null,
      error: null,
    },
  },
  reducers: {
    // Question Paper
    setQuestionPaperFile: (state, action) => {
      state.questionPaper.file = action.payload;
      state.questionPaper.error = null;
    },
    setQuestionPaperTestId: (state, action) => {
      state.questionPaper.testId = action.payload;
    },
    setQuestionPaperProgress: (state, action) => {
      state.questionPaper.progress = action.payload;
    },
    clearQuestionPaper: (state) => {
      state.questionPaper = {
        file: null,
        testId: '',
        uploading: false,
        progress: 0,
        result: null,
        error: null,
      };
    },
    
    // Answer Key
    setAnswerKeyFile: (state, action) => {
      state.answerKey.file = action.payload;
      state.answerKey.error = null;
    },
    setAnswerKeyTestId: (state, action) => {
      state.answerKey.testId = action.payload;
    },
    setAnswerKeyProgress: (state, action) => {
      state.answerKey.progress = action.payload;
    },
    clearAnswerKey: (state) => {
      state.answerKey = {
        file: null,
        testId: '',
        uploading: false,
        progress: 0,
        result: null,
        error: null,
      };
    },
    
    // Student Submission
    setSubmissionFile: (state, action) => {
      state.submission.file = action.payload;
      state.submission.error = null;
    },
    setSubmissionTestId: (state, action) => {
      state.submission.testId = action.payload;
    },
    setSubmissionStudentCount: (state, action) => {
      state.submission.studentCount = action.payload;
    },
    setSubmissionNotes: (state, action) => {
      state.submission.notes = action.payload;
    },
    setSubmissionProgress: (state, action) => {
      state.submission.progress = action.payload;
    },
    clearSubmission: (state) => {
      state.submission = {
        file: null,
        testId: '',
        studentCount: null,
        notes: '',
        uploading: false,
        progress: 0,
        result: null,
        error: null,
      };
    },
    
    // Clear all uploads
    clearAllUploads: (state) => {
      state.questionPaper = {
        file: null,
        testId: '',
        uploading: false,
        progress: 0,
        result: null,
        error: null,
      };
      state.answerKey = {
        file: null,
        testId: '',
        uploading: false,
        progress: 0,
        result: null,
        error: null,
      };
      state.submission = {
        file: null,
        testId: '',
        studentCount: null,
        notes: '',
        uploading: false,
        progress: 0,
        result: null,
        error: null,
      };
    },
  },
  extraReducers: (builder) => {
    // Question Paper Upload
    builder
      .addCase(uploadQuestionPaper.pending, (state) => {
        state.questionPaper.uploading = true;
        state.questionPaper.progress = 0;
        state.questionPaper.error = null;
      })
      .addCase(uploadQuestionPaper.fulfilled, (state, action) => {
        state.questionPaper.uploading = false;
        state.questionPaper.progress = 100;
        state.questionPaper.result = action.payload;
      })
      .addCase(uploadQuestionPaper.rejected, (state, action) => {
        state.questionPaper.uploading = false;
        state.questionPaper.error = action.payload;
      });
    
    // Answer Key Upload
    builder
      .addCase(uploadAnswerKey.pending, (state) => {
        state.answerKey.uploading = true;
        state.answerKey.progress = 0;
        state.answerKey.error = null;
      })
      .addCase(uploadAnswerKey.fulfilled, (state, action) => {
        state.answerKey.uploading = false;
        state.answerKey.progress = 100;
        state.answerKey.result = action.payload;
      })
      .addCase(uploadAnswerKey.rejected, (state, action) => {
        state.answerKey.uploading = false;
        state.answerKey.error = action.payload;
      });
    
    // Student Submission Upload
    builder
      .addCase(uploadStudentSubmission.pending, (state) => {
        state.submission.uploading = true;
        state.submission.progress = 0;
        state.submission.error = null;
      })
      .addCase(uploadStudentSubmission.fulfilled, (state, action) => {
        state.submission.uploading = false;
        state.submission.progress = 100;
        state.submission.result = action.payload;
      })
      .addCase(uploadStudentSubmission.rejected, (state, action) => {
        state.submission.uploading = false;
        state.submission.error = action.payload;
      });
    
    // Validation
    builder
      .addCase(validatePDF.pending, (state) => {
        state.validation.validating = true;
        state.validation.error = null;
      })
      .addCase(validatePDF.fulfilled, (state, action) => {
        state.validation.validating = false;
        state.validation.result = action.payload;
      })
      .addCase(validatePDF.rejected, (state, action) => {
        state.validation.validating = false;
        state.validation.error = action.payload;
      });
  },
});

export const {
  setQuestionPaperFile,
  setQuestionPaperTestId,
  setQuestionPaperProgress,
  clearQuestionPaper,
  setAnswerKeyFile,
  setAnswerKeyTestId,
  setAnswerKeyProgress,
  clearAnswerKey,
  setSubmissionFile,
  setSubmissionTestId,
  setSubmissionStudentCount,
  setSubmissionNotes,
  setSubmissionProgress,
  clearSubmission,
  clearAllUploads,
} = uploadSlice.actions;

export default uploadSlice.reducer;

