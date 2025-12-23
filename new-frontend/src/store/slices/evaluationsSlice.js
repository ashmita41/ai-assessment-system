/**
 * Evaluations Redux Slice
 * 
 * Manages state for teacher evaluations:
 * - Review queue (evaluations needing review)
 * - Score overrides
 * - Bulk operations
 * - Performance analytics
 */

import { createSlice, createAsyncThunk } from '@reduxjs/toolkit';
import { teacherAPI } from '../../api/endpoints';

// ============================================================================
// Async Thunks - API Calls
// ============================================================================

// Get Evaluations Queue (formerly review-queue)
export const fetchEvaluations = createAsyncThunk(
  'evaluations/fetchEvaluations',
  async (params = {}, { rejectWithValue }) => {
    try {
      const response = await teacherAPI.getReviewQueue(params);
      return response.data;
    } catch (error) {
      return rejectWithValue(error.message || 'Failed to fetch evaluations');
    }
  }
);

// Override Score
export const overrideScore = createAsyncThunk(
  'evaluations/overrideScore',
  async (overrideData, { rejectWithValue }) => {
    try {
      const response = await teacherAPI.overrideScore(overrideData);
      return response.data;
    } catch (error) {
      return rejectWithValue(error.message || 'Failed to override score');
    }
  }
);

// Bulk Override Scores
export const bulkOverrideScores = createAsyncThunk(
  'evaluations/bulkOverrideScores',
  async (bulkData, { rejectWithValue }) => {
    try {
      const response = await teacherAPI.bulkOverrideScores(bulkData);
      return response.data;
    } catch (error) {
      return rejectWithValue(error.message || 'Failed to bulk override scores');
    }
  }
);

// Get Class Performance
export const fetchClassPerformance = createAsyncThunk(
  'evaluations/fetchClassPerformance',
  async (testId, { rejectWithValue }) => {
    try {
      const response = await teacherAPI.getClassPerformance(testId);
      return response.data;
    } catch (error) {
      return rejectWithValue(error.message || 'Failed to fetch class performance');
    }
  }
);

// Get Student Performance
export const fetchStudentPerformance = createAsyncThunk(
  'evaluations/fetchStudentPerformance',
  async ({ studentId, testId = null, limit = 10 }, { rejectWithValue }) => {
    try {
      const params = testId ? { test_id: testId, limit } : { limit };
      const response = await teacherAPI.getStudentPerformance(studentId, params);
      return response.data;
    } catch (error) {
      return rejectWithValue(error.message || 'Failed to fetch student performance');
    }
  }
);

// Get Dashboard Stats
export const fetchDashboardStats = createAsyncThunk(
  'evaluations/fetchDashboardStats',
  async (testId = null, { rejectWithValue }) => {
    try {
      const response = await teacherAPI.getDashboardStats(testId);
      return response.data;
    } catch (error) {
      return rejectWithValue(error.message || 'Failed to fetch dashboard stats');
    }
  }
);

// ============================================================================
// Evaluations Slice
// ============================================================================

const evaluationsSlice = createSlice({
  name: 'evaluations',
  initialState: {
    // Evaluations Queue
    evaluations: [],
    totalItems: 0,
    highPriority: 0,
    mediumPriority: 0,
    lowPriority: 0,
    evaluationsLoading: false,
    evaluationsError: null,
    filters: {
      test_id: null,
      priority: null,
      limit: 50,
      offset: 0,
    },
    
    // Score Override
    overrideLoading: false,
    overrideError: null,
    lastOverride: null,
    
    // Bulk Override
    bulkOverrideLoading: false,
    bulkOverrideError: null,
    
    // Performance Analytics
    classPerformance: null,
    classPerformanceLoading: false,
    classPerformanceError: null,
    
    studentPerformance: null,
    studentPerformanceLoading: false,
    studentPerformanceError: null,
    
    // Dashboard Stats
    dashboardStats: null,
    dashboardStatsLoading: false,
    dashboardStatsError: null,
  },
  reducers: {
    setFilters: (state, action) => {
      state.filters = { ...state.filters, ...action.payload };
    },
    clearFilters: (state) => {
      state.filters = {
        test_id: null,
        priority: null,
        limit: 50,
        offset: 0,
      };
    },
    clearEvaluations: (state) => {
      state.evaluations = [];
      state.evaluationsError = null;
    },
    clearOverride: (state) => {
      state.lastOverride = null;
      state.overrideError = null;
    },
    clearPerformance: (state) => {
      state.classPerformance = null;
      state.studentPerformance = null;
      state.classPerformanceError = null;
      state.studentPerformanceError = null;
    },
    resetEvaluations: (state) => {
      state.evaluations = [];
      state.totalItems = 0;
      state.highPriority = 0;
      state.mediumPriority = 0;
      state.lowPriority = 0;
      state.evaluationsError = null;
      state.overrideError = null;
      state.bulkOverrideError = null;
    },
  },
  extraReducers: (builder) => {
    // Fetch Evaluations
    builder
      .addCase(fetchEvaluations.pending, (state) => {
        state.evaluationsLoading = true;
        state.evaluationsError = null;
      })
      .addCase(fetchEvaluations.fulfilled, (state, action) => {
        state.evaluationsLoading = false;
        const data = action.payload;
        state.evaluations = data.items || [];
        state.totalItems = data.total_items || 0;
        state.highPriority = data.high_priority || 0;
        state.mediumPriority = data.medium_priority || 0;
        state.lowPriority = data.low_priority || 0;
      })
      .addCase(fetchEvaluations.rejected, (state, action) => {
        state.evaluationsLoading = false;
        state.evaluationsError = action.payload;
      });
    
    // Override Score
    builder
      .addCase(overrideScore.pending, (state) => {
        state.overrideLoading = true;
        state.overrideError = null;
      })
      .addCase(overrideScore.fulfilled, (state, action) => {
        state.overrideLoading = false;
        state.lastOverride = action.payload;
        // Refresh evaluations after override
      })
      .addCase(overrideScore.rejected, (state, action) => {
        state.overrideLoading = false;
        state.overrideError = action.payload;
      });
    
    // Bulk Override Scores
    builder
      .addCase(bulkOverrideScores.pending, (state) => {
        state.bulkOverrideLoading = true;
        state.bulkOverrideError = null;
      })
      .addCase(bulkOverrideScores.fulfilled, (state, action) => {
        state.bulkOverrideLoading = false;
        state.lastOverride = action.payload;
      })
      .addCase(bulkOverrideScores.rejected, (state, action) => {
        state.bulkOverrideLoading = false;
        state.bulkOverrideError = action.payload;
      });
    
    // Fetch Class Performance
    builder
      .addCase(fetchClassPerformance.pending, (state) => {
        state.classPerformanceLoading = true;
        state.classPerformanceError = null;
      })
      .addCase(fetchClassPerformance.fulfilled, (state, action) => {
        state.classPerformanceLoading = false;
        state.classPerformance = action.payload;
      })
      .addCase(fetchClassPerformance.rejected, (state, action) => {
        state.classPerformanceLoading = false;
        state.classPerformanceError = action.payload;
      });
    
    // Fetch Student Performance
    builder
      .addCase(fetchStudentPerformance.pending, (state) => {
        state.studentPerformanceLoading = true;
        state.studentPerformanceError = null;
      })
      .addCase(fetchStudentPerformance.fulfilled, (state, action) => {
        state.studentPerformanceLoading = false;
        state.studentPerformance = action.payload;
      })
      .addCase(fetchStudentPerformance.rejected, (state, action) => {
        state.studentPerformanceLoading = false;
        state.studentPerformanceError = action.payload;
      });
    
    // Fetch Dashboard Stats
    builder
      .addCase(fetchDashboardStats.pending, (state) => {
        state.dashboardStatsLoading = true;
        state.dashboardStatsError = null;
      })
      .addCase(fetchDashboardStats.fulfilled, (state, action) => {
        state.dashboardStatsLoading = false;
        state.dashboardStats = action.payload;
      })
      .addCase(fetchDashboardStats.rejected, (state, action) => {
        state.dashboardStatsLoading = false;
        state.dashboardStatsError = action.payload;
      });
  },
});

export const {
  setFilters,
  clearFilters,
  clearEvaluations,
  clearOverride,
  clearPerformance,
  resetEvaluations,
} = evaluationsSlice.actions;

export default evaluationsSlice.reducer;

