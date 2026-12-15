import axios from 'axios';
import AsyncStorage from '@react-native-async-storage/async-storage';

import { API_URL } from '../config';

export const TOKEN_KEY = 'ethioagri_access_token';
export const REFRESH_TOKEN_KEY = 'ethioagri_refresh_token';
export const USER_KEY = 'ethioagri_user';

const api = axios.create({
  baseURL: API_URL,
  timeout: 20000,
  headers: { 'Content-Type': 'application/json' },
});

api.interceptors.request.use(async (config) => {
  const token = await AsyncStorage.getItem(TOKEN_KEY);
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    const message =
      error.response?.data?.detail ||
      error.response?.data?.message ||
      error.message ||
      'Network request failed';
    return Promise.reject(new Error(message));
  }
);

export const authApi = {
  login: (email, password) => api.post('/auth/login', { email, password }),
  me: () => api.get('/auth/me'),
  changePassword: (currentPassword, newPassword, confirmPassword) =>
    api.post('/auth/change-password', {
      current_password: currentPassword,
      new_password: newPassword,
      confirm_password: confirmPassword,
    }),
};

export const mobileApi = {
  quickSummary: () => api.get('/mobile/quick-summary'),
  alerts: (limit = 20) => api.get('/mobile/alerts', { params: { limit } }),
  forecasts: (limit = 20, status = undefined) =>
    api.get('/mobile/forecasts', { params: { limit, ...(status ? { status } : {}) } }),
  registerDevice: (payload) => api.post('/mobile/devices/register', payload),
  deregisterDevice: (deviceToken) =>
    api.delete(`/mobile/devices/${encodeURIComponent(deviceToken)}`),
  updatePreferences: (deviceId, preferences) =>
    api.patch(`/mobile/devices/${deviceId}/preferences`, preferences),
  regions: () => api.get('/mobile/geographic/regions'),
  zones: (regionId) => api.get(`/mobile/geographic/regions/${regionId}/zones`),
  districts: (zoneId) =>
    api.get(`/mobile/geographic/zones/${zoneId}/districts`),
  kebeles: (districtId) =>
    api.get(`/mobile/geographic/districts/${districtId}/kebeles`),
};

export default api;
