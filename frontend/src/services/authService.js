/**
 * Authentication Service
 *
 * Wraps all auth-related API calls.
 */

import api from './api';

const authService = {
  /**
   * Log in with email + password.
   * @param {string} email
   * @param {string} password
   * @returns {Promise<{access_token: string, user: object}>}
   */
  async login(email, password) {
    const response = await api.post('/api/v1/auth/login', { email, password });
    const { tokens, user } = response.data;
    const access_token = tokens?.access_token;
    if (access_token) {
      localStorage.setItem('token', access_token);
    }
    if (tokens?.refresh_token) {
      localStorage.setItem('refresh_token', tokens.refresh_token);
    }
    if (user) {
      localStorage.setItem('user', JSON.stringify(user));
    }
    return response.data;
  },

  /**
   * Clear local session data.
   */
  logout() {
    localStorage.removeItem('token');
    localStorage.removeItem('user');
  },

  /**
   * Validate a token by calling the /me endpoint.
   * Returns true when the token is accepted, false otherwise.
   * @param {string} token
   * @returns {Promise<boolean>}
   */
  async validateToken(token) {
    try {
      const response = await api.get('/api/v1/auth/me', {
        headers: { Authorization: `Bearer ${token}` },
      });
      // Persist the latest user object returned by the server
      if (response.data) {
        localStorage.setItem('user', JSON.stringify(response.data));
      }
      return true;
    } catch {
      return false;
    }
  },

  /**
   * Register a new user account.
   * @param {{username: string, email: string, password: string, full_name?: string}} data
   * @returns {Promise<object>}
   */
  async register(data) {
    const response = await api.post('/api/v1/auth/register', data);
    return response.data;
  },

  /**
   * Refresh the current access token.
   * @returns {Promise<{access_token: string}>}
   */
  async refreshToken() {
    const response = await api.post('/api/v1/auth/refresh');
    const { access_token } = response.data;
    if (access_token) {
      localStorage.setItem('token', access_token);
    }
    return response.data;
  },
};

export default authService;
