/**
 * Notification Redux Slice
 *
 * Tracks in-app notifications received from WebSocket alerts or user actions.
 * Valid types: 'info' | 'success' | 'warning' | 'error' | 'alert'
 */

import { createSlice } from '@reduxjs/toolkit';

const initialState = {
  /** @type {Array<{id: string, type: string, title: string, message: string, timestamp: string, read: boolean}>} */
  notifications: [],
  unreadCount: 0,
};

const notificationSlice = createSlice({
  name: 'notification',
  initialState,

  reducers: {
    /**
     * Add a new notification.
     * @param {{id: string, type: string, title: string, message: string, timestamp: string}} action.payload
     */
    addNotification(state, action) {
      const notification = {
        read: false,
        ...action.payload,
        // Guarantee a timestamp even if the caller omits it
        timestamp: action.payload.timestamp || new Date().toISOString(),
      };
      // Prepend so newest appears first
      state.notifications.unshift(notification);
      state.unreadCount += 1;
    },

    /**
     * Mark a single notification as read.
     * @param {string} action.payload  notification id
     */
    markRead(state, action) {
      const target = state.notifications.find((n) => n.id === action.payload);
      if (target && !target.read) {
        target.read = true;
        state.unreadCount = Math.max(0, state.unreadCount - 1);
      }
    },

    /** Mark every notification as read. */
    markAllRead(state) {
      state.notifications.forEach((n) => {
        n.read = true;
      });
      state.unreadCount = 0;
    },

    /**
     * Remove a notification by id.
     * @param {string} action.payload  notification id
     */
    removeNotification(state, action) {
      const index = state.notifications.findIndex((n) => n.id === action.payload);
      if (index !== -1) {
        const wasUnread = !state.notifications[index].read;
        state.notifications.splice(index, 1);
        if (wasUnread) {
          state.unreadCount = Math.max(0, state.unreadCount - 1);
        }
      }
    },

    /** Remove all notifications. */
    clearAll(state) {
      state.notifications = [];
      state.unreadCount = 0;
    },
  },
});

export const {
  addNotification,
  markRead,
  markAllRead,
  removeNotification,
  clearAll,
} = notificationSlice.actions;

export default notificationSlice.reducer;
