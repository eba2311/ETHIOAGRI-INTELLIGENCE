/**
 * ETHIOAGRI INTELLIGENCE - React Application Root
 * 
 * Main application component with routing, authentication, and layout
 */

import React, { useEffect, useState } from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import { Provider } from 'react-redux';
import { ThemeProvider, createTheme } from '@mui/material/styles';
import CssBaseline from '@mui/material/CssBaseline';
import Box from '@mui/material/Box';

// Store
import store from './store/store';

// Services
import authService from './services/authService';
import { setupWebSocket } from './services/websocketService';

// Pages
import LoginPage from './pages/LoginPage';
import DashboardPage from './pages/DashboardPage';
import ReportsPage from './pages/ReportsPage';
import SettingsPage from './pages/SettingsPage';
import OperationsPage from './pages/OperationsPage';
import CommandCenterPage from './pages/CommandCenterPage';
import ForecastsPage from './pages/ForecastsPage';
import InventoryOpsPage from './pages/InventoryOpsPage';
import PurchasingPage from './pages/PurchasingPage';
import AnalyticsPage from './pages/AnalyticsPage';
import UsersPage from './pages/UsersPage';

// Layout
import MainLayout from './components/Layout/MainLayout';

// Protected Route
import ProtectedRoute from './components/Common/ProtectedRoute';

// Themes
import { lightTheme, darkTheme } from './styles/theme';

// i18n
import { useTranslation } from './i18n/I18nProvider';

const App = () => {
  const [isAuthenticated, setIsAuthenticated] = useState(false);
  const [isDarkMode, setIsDarkMode] = useState(false);
  const [loading, setLoading] = useState(true);
  const { direction } = useTranslation();

  // Check authentication on mount
  useEffect(() => {
    const checkAuth = async () => {
      try {
        const token = localStorage.getItem('token');
        if (token) {
          const isValid = await authService.validateToken(token);
          setIsAuthenticated(isValid);
          if (isValid) setupWebSocket(token);
        } else {
          setIsAuthenticated(false);
        }
      } catch (error) {
        console.error('Auth check failed:', error);
        setIsAuthenticated(false);
      } finally {
        setLoading(false);
      }
    };

    checkAuth();
  }, []);

  const theme = createTheme({ ...(isDarkMode ? darkTheme : lightTheme), direction });

  const handleThemeToggle = () => {
    setIsDarkMode(!isDarkMode);
  };

  const handleLogin = () => {
    setIsAuthenticated(true);
    const token = localStorage.getItem('token');
    if (token && !import.meta.env.DEV) {
      setupWebSocket(token);
    }
  };

  const handleLogout = () => {
    setIsAuthenticated(false);
    localStorage.removeItem('token');
    localStorage.removeItem('user');
  };

  if (loading) {
    return (
      <Box
        display="flex"
        justifyContent="center"
        alignItems="center"
        minHeight="100vh"
      >
        <div className="spinner">Loading...</div>
      </Box>
    );
  }

  return (
    <Provider store={store}>
      <ThemeProvider theme={theme}>
        <CssBaseline />
        <Router>
          {isAuthenticated ? (
            <MainLayout onThemeToggle={handleThemeToggle} onLogout={handleLogout}>
              <Routes>
                {/* Dashboard Routes */}
                <Route
                  path="/dashboard"
                  element={
                    <ProtectedRoute>
                      <DashboardPage />
                    </ProtectedRoute>
                  }
                />

                {/* Executive Dashboard */}
                <Route
                  path="/dashboard/executive"
                  element={
                    <ProtectedRoute>
                      <DashboardPage dashboardType="executive" />
                    </ProtectedRoute>
                  }
                />

                {/* Forecasting Dashboard */}
                <Route
                  path="/dashboard/forecasting"
                  element={
                    <ProtectedRoute>
                      <DashboardPage dashboardType="forecasting" />
                    </ProtectedRoute>
                  }
                />

                {/* Inventory Dashboard */}
                <Route
                  path="/dashboard/inventory"
                  element={
                    <ProtectedRoute>
                      <DashboardPage dashboardType="inventory" />
                    </ProtectedRoute>
                  }
                />

                {/* Purchasing Dashboard */}
                <Route
                  path="/dashboard/purchasing"
                  element={
                    <ProtectedRoute>
                      <DashboardPage dashboardType="purchasing" />
                    </ProtectedRoute>
                  }
                />

                {/* Financial Dashboard */}
                <Route
                  path="/dashboard/financial"
                  element={
                    <ProtectedRoute>
                      <DashboardPage dashboardType="financial" />
                    </ProtectedRoute>
                  }
                />

                {/* Geographic Dashboard */}
                <Route
                  path="/dashboard/geographic"
                  element={
                    <ProtectedRoute>
                      <DashboardPage dashboardType="geographic" />
                    </ProtectedRoute>
                  }
                />

                {/* Reports */}
                <Route
                  path="/reports"
                  element={
                    <ProtectedRoute>
                      <ReportsPage />
                    </ProtectedRoute>
                  }
                />

                {/* Operations */}
                <Route
                  path="/operations"
                  element={
                    <ProtectedRoute>
                      <OperationsPage />
                    </ProtectedRoute>
                  }
                />

                <Route
                  path="/command-center"
                  element={
                    <ProtectedRoute>
                      <CommandCenterPage />
                    </ProtectedRoute>
                  }
                />

                <Route path="/forecasts" element={<ProtectedRoute><ForecastsPage /></ProtectedRoute>} />
                <Route path="/inventory" element={<ProtectedRoute><InventoryOpsPage /></ProtectedRoute>} />
                <Route path="/purchasing" element={<ProtectedRoute><PurchasingPage /></ProtectedRoute>} />
                <Route path="/analytics" element={<ProtectedRoute><AnalyticsPage /></ProtectedRoute>} />
                <Route path="/users" element={<ProtectedRoute><UsersPage /></ProtectedRoute>} />

                {/* Settings */}
                <Route
                  path="/settings"
                  element={
                    <ProtectedRoute>
                      <SettingsPage />
                    </ProtectedRoute>
                  }
                />

                {/* Redirect to dashboard */}
                <Route path="/" element={<Navigate to="/dashboard" replace />} />
              </Routes>
            </MainLayout>
          ) : (
            <Routes>
              <Route path="/login" element={<LoginPage onLogin={handleLogin} />} />
              <Route path="*" element={<Navigate to="/login" replace />} />
            </Routes>
          )}
        </Router>
      </ThemeProvider>
    </Provider>
  );
};

export default App;
