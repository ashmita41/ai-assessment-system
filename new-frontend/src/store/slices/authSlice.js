/**
 * Auth Redux Slice
 * 
 * Manages authentication state and user information
 */

import { createSlice } from '@reduxjs/toolkit';

const authSlice = createSlice({
  name: 'auth',
  initialState: {
    user: {
      id: 'teacher_001',
      name: 'Dr. Smith',
      role: 'teacher', // 'teacher' or 'student'
      email: 'teacher@school.edu',
    },
    isAuthenticated: true,
  },
  reducers: {
    setUser: (state, action) => {
      state.user = action.payload;
      state.isAuthenticated = true;
    },
    logout: (state) => {
      state.user = null;
      state.isAuthenticated = false;
    },
    switchRole: (state, action) => {
      const role = action.payload;
      if (role === 'teacher') {
        state.user = {
          id: 'teacher_001',
          name: 'Dr. Smith',
          role: 'teacher',
          email: 'teacher@school.edu',
        };
      } else if (role === 'student') {
        state.user = {
          id: 'student_001',
          name: 'John Doe',
          role: 'student',
          email: 'student@school.edu',
        };
      }
    },
  },
});

export const { setUser, logout, switchRole } = authSlice.actions;
export default authSlice.reducer;

