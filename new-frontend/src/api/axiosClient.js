/**
 * Axios Client Configuration
 * 
 * Centralized HTTP client for API calls with interceptors
 * Handles backend response format: { status, message, data, timestamp }
 */

import axios from 'axios';

const axiosClient = axios.create({
  baseURL: import.meta.env.VITE_API_URL || 'http://localhost:8000',
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request interceptor
axiosClient.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('token');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    
    if (import.meta.env.DEV) {
      console.log(`📤 ${config.method?.toUpperCase()} ${config.url}`);
    }
    
    return config;
  },
  (error) => {
    console.error('Request error:', error);
    return Promise.reject(error);
  }
);

// Response interceptor
axiosClient.interceptors.response.use(
  (response) => {
    const backendResponse = response.data;
    
    if (import.meta.env.DEV) {
      console.log(`📥 Response:`, backendResponse);
    }
    
    // Extract data field from backend response
    if (backendResponse && typeof backendResponse === 'object' && 'data' in backendResponse) {
      return {
        ...response,
        data: backendResponse.data,
        status: backendResponse.status,
        message: backendResponse.message,
      };
    }
    
    return response;
  },
  (error) => {
    if (error.response) {
      const { status, data } = error.response;
      const errorMessage = data?.message || data?.detail || 'An error occurred';
      
      return Promise.reject({
        status,
        message: errorMessage,
        data: data?.data || null,
      });
    } else if (error.request) {
      return Promise.reject({
        status: 0,
        message: 'Network error. Please check your connection.',
      });
    } else {
      return Promise.reject({
        status: 0,
        message: error.message || 'An unexpected error occurred',
      });
    }
  }
);

export default axiosClient;

