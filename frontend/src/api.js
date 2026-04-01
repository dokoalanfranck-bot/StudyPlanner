import axios from 'axios';

const api = axios.create({
  baseURL: '/api',
  headers: { 'Content-Type': 'application/json' },
});

// Attach token
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('access_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Handle 401 - try refresh
api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const original = error.config;
    if (error.response?.status === 401 && !original._retry) {
      original._retry = true;
      const refreshToken = localStorage.getItem('refresh_token');
      if (refreshToken) {
        try {
          const res = await axios.post('/api/auth/refresh', {
            refresh_token: refreshToken,
          });
          localStorage.setItem('access_token', res.data.access_token);
          localStorage.setItem('refresh_token', res.data.refresh_token);
          original.headers.Authorization = `Bearer ${res.data.access_token}`;
          return api(original);
        } catch {
          localStorage.removeItem('access_token');
          localStorage.removeItem('refresh_token');
          window.location.href = '/login';
        }
      }
    }
    return Promise.reject(error);
  }
);

// Auth
export const register = (data) => api.post('/auth/register', data);
export const login = (data) => api.post('/auth/login', data);
export const getMe = () => api.get('/auth/me');

// Upload
export const uploadPdf = (file) => {
  const form = new FormData();
  form.append('file', file);
  return api.post('/upload/', form, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });
};
export const getSchedules = () => api.get('/upload/schedules');
export const getSchedule = (id) => api.get(`/upload/schedules/${id}`);
export const updateCourse = (id, data) => api.put(`/upload/courses/${id}`, data);
export const updateDifficulties = (updates) => api.put('/upload/difficulties', { updates });
export const validateSchedule = (id) => api.put(`/upload/schedules/${id}/validate`);

// Preferences
export const getPreferences = () => api.get('/preferences/');
export const updatePreferences = (data) => api.put('/preferences/', data);

// Generate
export const generatePlan = (data) => api.post('/generate/', data);
export const getPlans = () => api.get('/generate/plans');
export const getPlan = (id) => api.get(`/generate/plans/${id}`);
export const deletePlan = (id) => api.delete(`/generate/plans/${id}`);

// Export
export const exportPdf = (planId) =>
  api.get(`/export/${planId}/pdf`, { responseType: 'blob' });
export const exportExcel = (planId) =>
  api.get(`/export/${planId}/excel`, { responseType: 'blob' });

// Admin
export const adminStats = () => api.get('/admin/stats');
export const adminUsers = () => api.get('/admin/users');
export const adminSetPlan = (userId, plan) => api.put(`/admin/users/${userId}/plan`, { plan });
export const adminToggleAdmin = (userId) => api.put(`/admin/users/${userId}/toggle_admin`);
export const adminToggleActive = (userId) => api.put(`/admin/users/${userId}/toggle_active`);
export const promoteSelf = () => api.post('/admin/promote_self');
export const upgradeSelf = () => api.post('/account/upgrade');

export default api;
