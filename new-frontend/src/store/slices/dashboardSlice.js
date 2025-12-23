/**
 * Dashboard Redux Slice
 * 
 * Manages dashboard state and API calls
 */

import { createSlice, createAsyncThunk } from '@reduxjs/toolkit';
import { teacherAPI, studentAPI } from '../../api/endpoints';

// Async Thunks
export const fetchTeacherStats = createAsyncThunk(
  'dashboard/fetchTeacherStats',
  async (testId = null, { rejectWithValue }) => {
    try {
      const response = await teacherAPI.getDashboardStats(testId);
      return response.data;
    } catch (error) {
      return rejectWithValue(error.message || 'Failed to fetch dashboard stats');
    }
  }
);

export const fetchStudentDashboard = createAsyncThunk(
  'dashboard/fetchStudentDashboard',
  async (studentId, { rejectWithValue }) => {
    try {
      const [testsResponse, historyResponse] = await Promise.all([
        studentAPI.getAvailableTests(studentId),
        studentAPI.getPerformanceHistory(studentId, 5),
      ]);
      
      return {
        availableTests: testsResponse.data || [],
        recentHistory: historyResponse.data || [],
      };
    } catch (error) {
      return rejectWithValue(error.message || 'Failed to fetch student dashboard');
    }
  }
);

const dashboardSlice = createSlice({
  name: 'dashboard',
  initialState: {
    teacherStats: null,
    teacherStatsLoading: false,
    teacherStatsError: null,
    studentData: null,
    studentDataLoading: false,
    studentDataError: null,
  },
  reducers: {
    clearErrors: (state) => {
      state.teacherStatsError = null;
      state.studentDataError = null;
    },
    resetDashboard: (state) => {
      state.teacherStats = null;
      state.studentData = null;
      state.teacherStatsError = null;
      state.studentDataError = null;
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(fetchTeacherStats.pending, (state) => {
        state.teacherStatsLoading = true;
        state.teacherStatsError = null;
      })
      .addCase(fetchTeacherStats.fulfilled, (state, action) => {
        state.teacherStatsLoading = false;
        state.teacherStats = action.payload;
      })
      .addCase(fetchTeacherStats.rejected, (state, action) => {
        state.teacherStatsLoading = false;
        state.teacherStatsError = action.payload;
      })
      .addCase(fetchStudentDashboard.pending, (state) => {
        state.studentDataLoading = true;
        state.studentDataError = null;
      })
      .addCase(fetchStudentDashboard.fulfilled, (state, action) => {
        state.studentDataLoading = false;
        state.studentData = action.payload;
      })
      .addCase(fetchStudentDashboard.rejected, (state, action) => {
        state.studentDataLoading = false;
        state.studentDataError = action.payload;
      });
  },
});

export const { clearErrors, resetDashboard } = dashboardSlice.actions;
export default dashboardSlice.reducer;

