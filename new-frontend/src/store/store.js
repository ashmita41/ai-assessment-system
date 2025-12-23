/**
 * Redux Store Configuration
 * 
 * Centralized state management using Redux Toolkit
 */

import { configureStore } from '@reduxjs/toolkit';
import authReducer from './slices/authSlice';
import dashboardReducer from './slices/dashboardSlice';
import uploadReducer from './slices/uploadSlice';
import uploadStatusReducer from './slices/uploadStatusSlice';
import processingReducer from './slices/processingSlice';
import evaluationsReducer from './slices/evaluationsSlice';

export const store = configureStore({
  reducer: {
    auth: authReducer,
    dashboard: dashboardReducer,
    upload: uploadReducer,
    uploadStatus: uploadStatusReducer,
    processing: processingReducer,
    evaluations: evaluationsReducer,
  },
  middleware: (getDefaultMiddleware) =>
    getDefaultMiddleware({
      serializableCheck: {
        ignoredActions: ['dashboard/fetchStats/pending'],
      },
    }),
  devTools: import.meta.env.DEV,
});

export default store;

