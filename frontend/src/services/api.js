/**
 * Axios API Instance
 *
 * Pre-configured Axios instance with:
 *  - Base URL pointing to the backend
 *  - JWT Bearer token injection from localStorage
 *  - 401 response handler that clears session and redirects to /login
 */

import axios from 'axios';

const configuredApiUrl = import.meta.env.VITE_API_URL?.replace(/\/api\/v1\/?$/, '');
const productionApiUrl =
  typeof window !== 'undefined'
    ? `${window.location.protocol === 'https:' ? 'https:' : 'http:'}//${window.location.hostname}:8000`
    : 'http://localhost:8000';
const API_BASE_URL =
  configuredApiUrl || (import.meta.env.DEV ? '' : productionApiUrl);

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
  timeout: 15000,
});

// ─── Request interceptor ────────────────────────────────────────────────────
api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('token');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => Promise.reject(error)
);

// ─── Response interceptor ───────────────────────────────────────────────────
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('token');
      localStorage.removeItem('user');
      window.location.href = '/login';
    }
    return Promise.reject(error);
  }
);

export default api;
