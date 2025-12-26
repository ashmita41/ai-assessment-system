/**
 * API Endpoints
 * 
 * Centralized API endpoint definitions matching backend routes
 */

import axiosClient from './axiosClient';

// Health Check
export const checkHealth = () => axiosClient.get('/health');

// Teacher Endpoints (Evaluations)
export const teacherAPI = {
  // Evaluations Queue (formerly review-queue)
  getReviewQueue: (params = {}) => axiosClient.get('/api/teacher/evaluations', { params }),
  getEvaluationResults: (submissionId) => axiosClient.get(`/api/teacher/evaluation-results/${submissionId}`),
  getSubmissionStudents: (submissionId) => axiosClient.get(`/api/teacher/submission-students/${submissionId}`),
  getReportCard: (submissionId) => axiosClient.get(`/api/teacher/report-card/${submissionId}`),
  overrideScore: (data) => axiosClient.post('/api/teacher/override-score', data),
  bulkOverrideScores: (data) => axiosClient.post('/api/teacher/bulk-override', data),
  getClassPerformance: (testId) => axiosClient.get(`/api/teacher/class-performance/${testId}`),
  getStudentPerformance: (studentId, params = {}) => 
    axiosClient.get(`/api/teacher/student-performance/${studentId}`, { params }),
  getDashboardStats: (testId = null) => {
    const params = testId ? { test_id: testId } : {};
    return axiosClient.get('/api/teacher/stats/summary', { params });
  },
  checkHealth: () => axiosClient.get('/api/teacher/health'),
};

// Student Endpoints
export const studentAPI = {
  getTestResult: (testId, studentId) => 
    axiosClient.get(`/api/student/result/${testId}`, { params: { student_id: studentId } }),
  getAnswerDetail: (evaluationId, questionNumber, studentId) => 
    axiosClient.get(`/api/student/answer/${evaluationId}/${questionNumber}`, {
      params: { student_id: studentId },
    }),
  getPerformanceHistory: (studentId, limit = 10) => 
    axiosClient.get('/api/student/history', { params: { student_id: studentId, limit } }),
  getPeerComparison: (testId, studentId) => 
    axiosClient.get(`/api/student/comparison/${testId}`, { params: { student_id: studentId } }),
  getImprovementSuggestions: (testId, studentId) => 
    axiosClient.get(`/api/student/suggestions/${testId}`, { params: { student_id: studentId } }),
  getAvailableTests: (studentId) => 
    axiosClient.get('/api/student/tests', { params: { student_id: studentId } }),
  checkHealth: () => axiosClient.get('/api/student/health'),
};

// Test Endpoints
export const testsAPI = {
  // Create a new test (metadata only)
  createTest: (data) => axiosClient.post('/api/tests', data),
  // List tests (optional filters: teacher_id, status)
  listTests: (params = {}) => axiosClient.get('/api/tests', { params }),
};

// Upload Endpoints
export const uploadAPI = {
  uploadQuestionPaper: (formData, onProgress) => 
    axiosClient.post('/api/upload/question-paper', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
      onUploadProgress: (progressEvent) => {
        if (onProgress && progressEvent.total) {
          const percentCompleted = Math.round(
            (progressEvent.loaded * 100) / progressEvent.total
          );
          onProgress(percentCompleted);
        }
      },
    }),
  uploadAnswerKey: (formData, onProgress) => 
    axiosClient.post('/api/upload/answer-key', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
      onUploadProgress: (progressEvent) => {
        if (onProgress && progressEvent.total) {
          const percentCompleted = Math.round(
            (progressEvent.loaded * 100) / progressEvent.total
          );
          onProgress(percentCompleted);
        }
      },
    }),
  uploadStudentSubmission: (formData, onProgress) => 
    axiosClient.post('/api/upload/student-submission', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
      onUploadProgress: (progressEvent) => {
        if (onProgress && progressEvent.total) {
          const percentCompleted = Math.round(
            (progressEvent.loaded * 100) / progressEvent.total
          );
          onProgress(percentCompleted);
        }
      },
    }),
  validateFile: (formData) => 
    axiosClient.post('/api/upload/validate', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    }),
  // New GET endpoints for retrieving upload data
  getTestUploadStatus: (testId) => 
    axiosClient.get(`/api/upload/status/${testId}`),
  listTestsWithUploadStatus: (teacherId = null) => {
    const params = teacherId ? { teacher_id: teacherId } : {};
    return axiosClient.get('/api/upload/tests', { params });
  },
  listSubmissions: (params = {}) => 
    axiosClient.get('/api/upload/submissions', { params }),
};

// Processing Endpoints
export const processingAPI = {
  startProcessing: (submissionId, force = false) => 
    axiosClient.post(`/api/processing/submit/${submissionId}?force=${force}`),
  getProcessingStatus: (submissionId) => 
    axiosClient.get(`/api/processing/status/${submissionId}`),
  getProcessingResults: (submissionId) => 
    axiosClient.get(`/api/processing/results/${submissionId}`),
  reprocessSubmission: (submissionId) => 
    axiosClient.post(`/api/processing/reprocess/${submissionId}`),
  getProcessingStats: (testId = null) => {
    const params = testId ? { test_id: testId } : {};
    return axiosClient.get('/api/processing/stats', { params });
  },
};

