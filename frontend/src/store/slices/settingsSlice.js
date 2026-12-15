/**
 * Settings Redux Slice
 *
 * User-configurable application preferences.
 */

import { createSlice } from '@reduxjs/toolkit';

const initialState = {
  theme: 'light',           // 'light' | 'dark'
  language: 'en',           // ISO 639-1 language code
  refreshInterval: 30000,   // milliseconds
  autoRefresh: true,
  notifications: true,
  compactView: false,
};

const settingsSlice = createSlice({
  name: 'settings',
  initialState,

  reducers: {
    /**
     * @param {'light'|'dark'} action.payload
     */
    setTheme(state, action) {
      state.theme = action.payload;
    },

    /**
     * @param {string} action.payload  language code
     */
    setLanguage(state, action) {
      state.language = action.payload;
    },

    /**
     * @param {number} action.payload  interval in milliseconds
     */
    setRefreshInterval(state, action) {
      state.refreshInterval = action.payload;
    },

    toggleAutoRefresh(state) {
      state.autoRefresh = !state.autoRefresh;
    },

    toggleNotifications(state) {
      state.notifications = !state.notifications;
    },

    toggleCompactView(state) {
      state.compactView = !state.compactView;
    },
  },
});

export const {
  setTheme,
  setLanguage,
  setRefreshInterval,
  toggleAutoRefresh,
  toggleNotifications,
  toggleCompactView,
} = settingsSlice.actions;

export default settingsSlice.reducer;
