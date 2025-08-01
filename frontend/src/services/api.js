import axios from 'axios';

// Base URL for API - defaults to backend port
const BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:5000';

// Create axios instance with default config
const api = axios.create({
  baseURL: BASE_URL,
  timeout: 10000,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request interceptor to add auth token
api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('auth_token');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => {
    return Promise.reject(error);
  }
);

// Response interceptor to handle errors
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      // Token expired or invalid
      localStorage.removeItem('auth_token');
      window.location.href = '/login';
    }
    return Promise.reject(error);
  }
);

// Auth API
export const authAPI = {
  login: (credentials) => api.post('/auth/login', credentials),
  register: (userData) => api.post('/auth/register', userData),
  logout: () => api.post('/auth/logout'),
  getProfile: () => api.get('/auth/profile'),
  updateProfile: (updates) => api.put('/auth/profile', updates),
  changePassword: (passwordData) => api.post('/auth/change-password', passwordData),
  verifyToken: () => api.post('/auth/verify-token'),
};

// Lessons API
export const lessonsAPI = {
  getLessons: (params = {}) => api.get('/api/lessons', { params }),
  getLesson: (lessonId, language) => api.get(`/api/lessons/${lessonId}`, { params: { language } }),
  getLessonQuestions: (lessonId, language) => api.get(`/api/lessons/${lessonId}/questions`, { params: { language } }),
  getSubjects: () => api.get('/api/subjects'),
};

// Quiz API
export const quizAPI = {
  submitQuiz: (quizData) => api.post('/api/quiz/submit', quizData),
};

// Recommendations API
export const recommendationsAPI = {
  getNextTopic: () => api.get('/api/recommendations/next-topic'),
};

// Progress API
export const progressAPI = {
  getProgress: () => api.get('/api/progress'),
};

// Health check
export const healthAPI = {
  check: () => api.get('/health'),
};

export default api;