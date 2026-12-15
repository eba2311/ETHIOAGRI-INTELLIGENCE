/**
 * DashboardPage Component
 *
 * Routes to the correct dashboard based on the `dashboardType` prop or the
 * `:type` URL parameter. Falls back to ExecutiveDashboard.
 *
 * Navigation tabs allow switching dashboards without leaving the page.
 *
 * Props:
 *  dashboardType  {string}  Optional override (used when route is explicit)
 */

import React from 'react';
import PropTypes from 'prop-types';
import { useParams, useNavigate, useLocation } from 'react-router-dom';
import { Box, Tabs, Tab, useMediaQuery, useTheme, Alert, Typography } from '@mui/material';

// Dashboard components
import ExecutiveDashboard from '../components/Dashboard/ExecutiveDashboard';
import ForecastingDashboard from '../components/Dashboard/ForecastingDashboard';
import InventoryDashboard from '../components/Dashboard/InventoryDashboard';
import PurchasingDashboard from '../components/Dashboard/PurchasingDashboard';
import FinancialDashboard from '../components/Dashboard/FinancialDashboard';
import GeographicDashboard from '../components/Dashboard/GeographicDashboard';

const TABS = [
  { key: 'executive',   label: 'Executive',   path: '/dashboard/executive' },
  { key: 'forecasting', label: 'Forecasting', path: '/dashboard/forecasting' },
  { key: 'inventory',   label: 'Inventory',   path: '/dashboard/inventory' },
  { key: 'purchasing',  label: 'Purchasing',  path: '/dashboard/purchasing' },
  { key: 'financial',   label: 'Financial',   path: '/dashboard/financial' },
  { key: 'geographic',  label: 'Geographic',  path: '/dashboard/geographic' },
];

const DASHBOARD_MAP = {
  executive:   <ExecutiveDashboard />,
  forecasting: <ForecastingDashboard />,
  inventory:   <InventoryDashboard />,
  purchasing:  <PurchasingDashboard />,
  financial:   <FinancialDashboard />,
  geographic:  <GeographicDashboard />,
};

class DashboardErrorBoundary extends React.Component {
  constructor(props) {
    super(props);
    this.state = { error: null };
  }
  static getDerivedStateFromError(error) {
    return { error };
  }
  componentDidCatch(error, info) {
    console.error('Dashboard render error:', error, info);
  }
  render() {
    if (this.state.error) {
      return (
        <Box sx={{ p: 3 }}>
          <Alert severity="warning" sx={{ mb: 2 }}>
            Dashboard component failed to render. Showing fallback.
          </Alert>
          <Typography variant="body2" sx={{ whiteSpace: 'pre-wrap' }}>
            {String(this.state.error?.message || this.state.error)}
          </Typography>
        </Box>
      );
    }
    return this.props.children;
  }
}

const DashboardPage = ({ dashboardType: propType }) => {
  const { type: paramType } = useParams();
  const navigate = useNavigate();
  const location = useLocation();
  const theme = useTheme();
  const isMobile = useMediaQuery(theme.breakpoints.down('sm'));

  // Determine active dashboard key
  const activeType =
    propType ||
    paramType ||
    // Infer from pathname: /dashboard/inventory → 'inventory'
    location.pathname.split('/').pop() ||
    'executive';

  const resolved = DASHBOARD_MAP[activeType] ? activeType : 'executive';

  const handleTabChange = (_, newIndex) => {
    navigate(TABS[newIndex].path);
  };

  const activeIndex = TABS.findIndex((t) => t.key === resolved);

  return (
    <Box sx={{ minHeight: '60vh', backgroundColor: 'background.default' }}>
      {/* Navigation Tabs */}
      <Box
        sx={{
          borderBottom: 1,
          borderColor: 'divider',
          mb: 0,
          backgroundColor: 'background.paper',
          position: 'sticky',
          top: 64,
          zIndex: 100,
        }}
      >
        <Tabs
          value={activeIndex === -1 ? 0 : activeIndex}
          onChange={handleTabChange}
          variant={isMobile ? 'scrollable' : 'standard'}
          scrollButtons={isMobile ? 'auto' : false}
          allowScrollButtonsMobile
          textColor="primary"
          indicatorColor="primary"
        >
          {TABS.map((tab) => (
            <Tab key={tab.key} label={tab.label} />
          ))}
        </Tabs>
      </Box>

      {/* Dashboard content */}
      <DashboardErrorBoundary key={resolved}>
        <Box>{DASHBOARD_MAP[resolved]}</Box>
      </DashboardErrorBoundary>
    </Box>
  );
};

DashboardPage.propTypes = {
  dashboardType: PropTypes.string,
};

export default DashboardPage;
