/**
 * Upload Status Redux Slice
 * 
 * Manages state for retrieving upload status, tests list, and submissions list
 */

import { createSlice, createAsyncThunk } from '@reduxjs/toolkit';
import { uploadAPI } from '../../api/endpoints';

// Helper function to sanitize payload and remove non-serializable values
const sanitizePayload = (payload) => {
  // Handle null/undefined
  if (payload === null || payload === undefined) {
    return payload;
  }
  
  // Handle primitives
  if (typeof payload !== 'object') {
    return payload;
  }
  
  // Handle File/Blob objects
  if (payload instanceof File || payload instanceof Blob) {
    return null; // Remove File/Blob objects
  }
  
  // Handle Date objects (keep them, they're serializable)
  if (payload instanceof Date) {
    return payload;
  }
  
  // Handle arrays
  if (Array.isArray(payload)) {
    return payload.map(sanitizePayload);
  }
  
  // Handle objects
  const sanitized = {};
  for (const [key, value] of Object.entries(payload)) {
    // Skip File/Blob objects
    if (value instanceof File || value instanceof Blob) {
      continue;
    }
    
    // Recursively sanitize nested objects
    if (value !== null && typeof value === 'object') {
      sanitized[key] = sanitizePayload(value);
    } else {
      sanitized[key] = value;
    }
  }
  
  return sanitized;
};

// ============================================================================
// Async Thunks - API Calls
// ============================================================================

// Get upload status for a specific test
export const fetchTestUploadStatus = createAsyncThunk(
  'uploadStatus/fetchTestUploadStatus',
  async (testId, { rejectWithValue }) => {
    try {
      const response = await uploadAPI.getTestUploadStatus(testId);
      return response.data;
    } catch (error) {
      return rejectWithValue(error.message || 'Failed to fetch test upload status');
    }
  }
);

// List all tests with upload status
export const fetchTestsWithUploadStatus = createAsyncThunk(
  'uploadStatus/fetchTestsWithUploadStatus',
  async (teacherId = null, { rejectWithValue }) => {
    try {
      const response = await uploadAPI.listTestsWithUploadStatus(teacherId);
      return response.data;
    } catch (error) {
      return rejectWithValue(error.message || 'Failed to fetch tests');
    }
  }
);

// List submissions with filters
export const fetchSubmissions = createAsyncThunk(
  'uploadStatus/fetchSubmissions',
  async (params = {}, { rejectWithValue }) => {
    try {
      const response = await uploadAPI.listSubmissions(params);
      return response.data;
    } catch (error) {
      return rejectWithValue(error.message || 'Failed to fetch submissions');
    }
  }
);

// ============================================================================
// Upload Status Slice
// ============================================================================

const uploadStatusSlice = createSlice({
  name: 'uploadStatus',
  initialState: {
    // Test upload status (single test)
    testUploadStatus: null,
    testUploadStatusLoading: false,
    testUploadStatusError: null,
    
    // Tests list with upload status
    tests: [],
    testsLoading: false,
    testsError: null,
    
    // Submissions list
    submissions: [],
    submissionsTotal: 0,
    submissionsLimit: 50,
    submissionsOffset: 0,
    submissionsLoading: false,
    submissionsError: null,
    submissionsFilters: {
      test_id: null,
      status: null,
    },
  },
  reducers: {
    clearTestUploadStatus: (state) => {
      state.testUploadStatus = null;
      state.testUploadStatusError = null;
    },
    clearTests: (state) => {
      state.tests = [];
      state.testsError = null;
    },
    clearSubmissions: (state) => {
      state.submissions = [];
      state.submissionsError = null;
    },
    setSubmissionsFilters: (state, action) => {
      state.submissionsFilters = { ...state.submissionsFilters, ...action.payload };
    },
    resetUploadStatus: (state) => {
      state.testUploadStatus = null;
      state.tests = [];
      state.submissions = [];
      state.testUploadStatusError = null;
      state.testsError = null;
      state.submissionsError = null;
    },
  },
  extraReducers: (builder) => {
    // Test Upload Status
    builder
      .addCase(fetchTestUploadStatus.pending, (state) => {
        state.testUploadStatusLoading = true;
        state.testUploadStatusError = null;
      })
      .addCase(fetchTestUploadStatus.fulfilled, (state, action) => {
        state.testUploadStatusLoading = false;
        // Sanitize payload to remove non-serializable values (File objects)
        const sanitizedPayload = sanitizePayload(action.payload);
        state.testUploadStatus = sanitizedPayload;
      })
      .addCase(fetchTestUploadStatus.rejected, (state, action) => {
        state.testUploadStatusLoading = false;
        state.testUploadStatusError = action.payload;
      });
    
    // Tests List
    builder
      .addCase(fetchTestsWithUploadStatus.pending, (state) => {
        state.testsLoading = true;
        state.testsError = null;
      })
      .addCase(fetchTestsWithUploadStatus.fulfilled, (state, action) => {
        state.testsLoading = false;
        state.tests = action.payload.items || [];
      })
      .addCase(fetchTestsWithUploadStatus.rejected, (state, action) => {
        state.testsLoading = false;
        state.testsError = action.payload;
      });
    
    // Submissions List
    builder
      .addCase(fetchSubmissions.pending, (state) => {
        state.submissionsLoading = true;
        state.submissionsError = null;
      })
      .addCase(fetchSubmissions.fulfilled, (state, action) => {
        state.submissionsLoading = false;
        state.submissions = action.payload.items || [];
        state.submissionsTotal = action.payload.total || 0;
        state.submissionsLimit = action.payload.limit || 50;
        state.submissionsOffset = action.payload.offset || 0;
      })
      .addCase(fetchSubmissions.rejected, (state, action) => {
        state.submissionsLoading = false;
        state.submissionsError = action.payload;
      });
  },
});

export const {
  clearTestUploadStatus,
  clearTests,
  clearSubmissions,
  setSubmissionsFilters,
  resetUploadStatus,
} = uploadStatusSlice.actions;

export default uploadStatusSlice.reducer;

