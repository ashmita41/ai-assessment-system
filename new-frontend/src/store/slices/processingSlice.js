/**
 * Processing Redux Slice
 * 
 * Manages state for submission processing:
 * - Trigger processing
 * - Monitor status
 * - Get results
 * - View statistics
 */

import { createSlice, createAsyncThunk } from '@reduxjs/toolkit';
import { processingAPI } from '../../api/endpoints';

// ============================================================================
// Async Thunks - API Calls
// ============================================================================

// Trigger Processing
export const triggerProcessing = createAsyncThunk(
  'processing/triggerProcessing',
  async ({ submissionId, force = false }, { rejectWithValue }) => {
    try {
      const response = await processingAPI.startProcessing(submissionId, force);
      return response.data;
    } catch (error) {
      return rejectWithValue(error.message || 'Failed to trigger processing');
    }
  }
);

// Get Processing Status
export const fetchProcessingStatus = createAsyncThunk(
  'processing/fetchProcessingStatus',
  async (submissionId, { rejectWithValue }) => {
    try {
      const response = await processingAPI.getProcessingStatus(submissionId);
      return response.data;
    } catch (error) {
      return rejectWithValue(error.message || 'Failed to fetch processing status');
    }
  }
);

// Reprocess Submission
export const reprocessSubmission = createAsyncThunk(
  'processing/reprocessSubmission',
  async (submissionId, { rejectWithValue }) => {
    try {
      const response = await processingAPI.reprocessSubmission(submissionId);
      return response.data;
    } catch (error) {
      return rejectWithValue(error.message || 'Failed to reprocess submission');
    }
  }
);

// Get Processing Results
export const fetchProcessingResults = createAsyncThunk(
  'processing/fetchProcessingResults',
  async (submissionId, { rejectWithValue }) => {
    try {
      const response = await processingAPI.getProcessingResults(submissionId);
      return response.data;
    } catch (error) {
      return rejectWithValue(error.message || 'Failed to fetch processing results');
    }
  }
);

// Get Processing Stats
export const fetchProcessingStats = createAsyncThunk(
  'processing/fetchProcessingStats',
  async (testId = null, { rejectWithValue }) => {
    try {
      const response = await processingAPI.getProcessingStats(testId);
      return response.data;
    } catch (error) {
      return rejectWithValue(error.message || 'Failed to fetch processing stats');
    }
  }
);

// ============================================================================
// Processing Slice
// ============================================================================

const processingSlice = createSlice({
  name: 'processing',
  initialState: {
    // Current submission being processed
    currentSubmission: null,
    status: null,
    statusLoading: false,
    statusError: null,
    
    // Processing results
    results: null,
    resultsLoading: false,
    resultsError: null,
    
    // Processing stats
    stats: null,
    statsLoading: false,
    statsError: null,
    
    // Action states
    triggering: false,
    triggerError: null,
    reprocessing: false,
    reprocessError: null,
  },
  reducers: {
    clearStatus: (state) => {
      state.status = null;
      state.statusError = null;
    },
    clearResults: (state) => {
      state.results = null;
      state.resultsError = null;
    },
    clearStats: (state) => {
      state.stats = null;
      state.statsError = null;
    },
    setCurrentSubmission: (state, action) => {
      state.currentSubmission = action.payload;
    },
    resetProcessing: (state) => {
      state.currentSubmission = null;
      state.status = null;
      state.results = null;
      state.stats = null;
      state.statusError = null;
      state.resultsError = null;
      state.statsError = null;
    },
  },
  extraReducers: (builder) => {
    // Trigger Processing
    builder
      .addCase(triggerProcessing.pending, (state) => {
        state.triggering = true;
        state.triggerError = null;
      })
      .addCase(triggerProcessing.fulfilled, (state, action) => {
        state.triggering = false;
        state.currentSubmission = action.payload.submission_id;
      })
      .addCase(triggerProcessing.rejected, (state, action) => {
        state.triggering = false;
        state.triggerError = action.payload;
      });
    
    // Fetch Processing Status
    builder
      .addCase(fetchProcessingStatus.pending, (state) => {
        state.statusLoading = true;
        state.statusError = null;
      })
      .addCase(fetchProcessingStatus.fulfilled, (state, action) => {
        state.statusLoading = false;
        state.status = action.payload;
        state.currentSubmission = action.payload.submission_id;
      })
      .addCase(fetchProcessingStatus.rejected, (state, action) => {
        state.statusLoading = false;
        state.statusError = action.payload;
      });
    
    // Reprocess Submission
    builder
      .addCase(reprocessSubmission.pending, (state) => {
        state.reprocessing = true;
        state.reprocessError = null;
      })
      .addCase(reprocessSubmission.fulfilled, (state, action) => {
        state.reprocessing = false;
        state.currentSubmission = action.payload.submission_id;
      })
      .addCase(reprocessSubmission.rejected, (state, action) => {
        state.reprocessing = false;
        state.reprocessError = action.payload;
      });
    
    // Fetch Processing Results
    builder
      .addCase(fetchProcessingResults.pending, (state) => {
        state.resultsLoading = true;
        state.resultsError = null;
      })
      .addCase(fetchProcessingResults.fulfilled, (state, action) => {
        state.resultsLoading = false;
        state.results = action.payload;
      })
      .addCase(fetchProcessingResults.rejected, (state, action) => {
        state.resultsLoading = false;
        state.resultsError = action.payload;
      });
    
    // Fetch Processing Stats
    builder
      .addCase(fetchProcessingStats.pending, (state) => {
        state.statsLoading = true;
        state.statsError = null;
      })
      .addCase(fetchProcessingStats.fulfilled, (state, action) => {
        state.statsLoading = false;
        state.stats = action.payload;
      })
      .addCase(fetchProcessingStats.rejected, (state, action) => {
        state.statsLoading = false;
        state.statsError = action.payload;
      });
  },
});

export const {
  clearStatus,
  clearResults,
  clearStats,
  setCurrentSubmission,
  resetProcessing,
} = processingSlice.actions;

export default processingSlice.reducer;

