/**
 * Redux Store Configuration
 * 
 * Central state management for ETHIOAGRI INTELLIGENCE dashboard
 */

import { configureStore } from '@reduxjs/toolkit';
import dashboardReducer from './slices/dashboardSlice';
import authReducer from './slices/authSlice';
import notificationReducer from './slices/notificationSlice';
import filterReducer from './slices/filterSlice';
import settingsReducer from './slices/settingsSlice';

const store = configureStore({
  reducer: {
    dashboard: dashboardReducer,
    auth: authReducer,
    notification: notificationReducer,
    filters: filterReducer,
    settings: settingsReducer,
  },
  middleware: (getDefaultMiddleware) =>
    getDefaultMiddleware({
      serializableCheck: {
        ignoredActions: ['notification/addNotification'],
        ignoredPaths: ['notification.notifications'],
      },
    }),
});

export default store;
