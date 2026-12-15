/**
 * Executive Dashboard Component
 * 
 * High-level business overview for executives
 * Displays: Revenue, Profit, Growth KPIs and key analytics charts
 */

import React, { useEffect, useCallback } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import {
  Box,
  Grid,
  Paper,
  Typography,
  CircularProgress,
  Alert,
  Container,
} from '@mui/material';
import RefreshIcon from '@mui/icons-material/Refresh';
import { IconButton } from '@mui/material';

// Redux actions
import {
  fetchExecutiveSummary,
  fetchSalesTrend,
  fetchRegionalPerformance,
} from '../../store/slices/dashboardSlice';

// Components
import KPICard from '../Widgets/KPICard';
import LineChart from '../Charts/LineChart';
import HeatMap from '../Charts/HeatMap';
import BarChart from '../Charts/BarChart';
import { useWebSocket } from '../../hooks/useWebSocket';
import DataTable from '../Tables/DataTable';

const ExecutiveDashboard = () => {
  const dispatch = useDispatch();
  const { executive, dashboard } = useSelector((state) => ({
    executive: state.dashboard.executive,
    dashboard: state.dashboard,
  }));

  // WebSocket updates
  const { metrics } = useWebSocket();

  // Fetch data on mount
  useEffect(() => {
    const loadData = async () => {
      try {
        await Promise.all([
          dispatch(fetchExecutiveSummary()),
          dispatch(fetchSalesTrend({ days: 30, interval: 'DAILY' })),
          dispatch(fetchRegionalPerformance()),
        ]);
      } catch (error) {
        console.error('Failed to load executive dashboard:', error);
      }
    };

    loadData();
  }, [dispatch]);

  // Handle refresh
  const handleRefresh = useCallback(() => {
    dispatch(fetchExecutiveSummary());
    dispatch(fetchSalesTrend({ days: 30, interval: 'DAILY' }));
    dispatch(fetchRegionalPerformance());
  }, [dispatch]);

  // Auto-refresh every 30 seconds
  useEffect(() => {
    if (!dashboard.realTimeUpdates) return;

    const interval = setInterval(() => {
      handleRefresh();
    }, dashboard.refreshInterval);

    return () => clearInterval(interval);
  }, [dashboard.refreshInterval, dashboard.realTimeUpdates, handleRefresh]);

  if (executive.loading && !executive.summary) {
    return (
      <Box display="flex" justifyContent="center" alignItems="center" minHeight="400px">
        <CircularProgress />
      </Box>
    );
  }

  const summary = executive.summary || {};
  const salesData = executive.salesTrend || [];
  const regionalData = executive.regionalPerformance || [];

  return (
    <Container maxWidth="lg" sx={{ py: 4 }}>
      {/* Header */}
      <Box
        display="flex"
        justifyContent="space-between"
        alignItems="center"
        mb={4}
      >
        <Box>
          <Typography variant="h4" component="h1" gutterBottom>
            Executive Dashboard
          </Typography>
          <Typography variant="body2" color="textSecondary">
            Real-time business metrics and KPIs
          </Typography>
        </Box>
        <IconButton
          onClick={handleRefresh}
          disabled={executive.loading}
          title="Refresh data"
        >
          <RefreshIcon />
        </IconButton>
      </Box>

      {/* KPI Cards */}
      <Grid container spacing={3} mb={4}>
        <Grid item xs={12} sm={6} md={3}>
          <KPICard
            title="Total Revenue"
            value={`$${(summary.total_revenue || 0).toLocaleString('en-US', {
              maximumFractionDigits: 0,
            })}`}
            change={`${(summary.growth_rate_percent || 0).toFixed(1)}%`}
            changeType={summary.growth_rate_percent > 0 ? 'positive' : 'negative'}
            icon="💰"
          />
        </Grid>

        <Grid item xs={12} sm={6} md={3}>
          <KPICard
            title="Net Profit"
            value={`$${(summary.net_profit || 0).toLocaleString('en-US', {
              maximumFractionDigits: 0,
            })}`}
            change={`${(summary.profit_margin_percent || 0).toFixed(1)}% margin`}
            changeType="positive"
            icon="📈"
          />
        </Grid>

        <Grid item xs={12} sm={6} md={3}>
          <KPICard
            title="Total Orders"
            value={`${summary.total_orders || 0}`}
            change={`Avg: $${(summary.average_order_value || 0).toLocaleString(
              'en-US',
              { maximumFractionDigits: 0 }
            )}`}
            changeType="neutral"
            icon="📦"
          />
        </Grid>

        <Grid item xs={12} sm={6} md={3}>
          <KPICard
            title="Growth Rate"
            value={`${(summary.growth_rate_percent || 0).toFixed(1)}%`}
            change="Month over Month"
            changeType={summary.growth_rate_percent > 0 ? 'positive' : 'negative'}
            icon="🎯"
          />
        </Grid>
      </Grid>

      {/* Charts */}
      <Grid container spacing={3} mb={4}>
        {/* Sales Trend */}
        <Grid item xs={12} md={8}>
          <Paper sx={{ p: 3 }}>
            <Typography variant="h6" gutterBottom>
              Sales Trend (30 Days)
            </Typography>
            <LineChart
              data={salesData}
              dataKey="total_sales"
              xAxisKey="date"
              height={300}
              color="#8884d8"
              loading={executive.loading}
            />
          </Paper>
        </Grid>

        {/* Financial Health */}
        <Grid item xs={12} md={4}>
          <Paper sx={{ p: 3 }}>
            <Typography variant="h6" gutterBottom>
              Financial Health
            </Typography>
            <Box sx={{ mt: 2 }}>
              <Box display="flex" justifyContent="space-between" mb={2}>
                <Typography variant="body2">Revenue</Typography>
                <Typography variant="body2" fontWeight="bold">
                  ${(summary.total_revenue || 0).toLocaleString('en-US', {
                    maximumFractionDigits: 0,
                  })}
                </Typography>
              </Box>
              <Box display="flex" justifyContent="space-between" mb={2}>
                <Typography variant="body2">Profit</Typography>
                <Typography variant="body2" fontWeight="bold" color="success.main">
                  ${(summary.net_profit || 0).toLocaleString('en-US', {
                    maximumFractionDigits: 0,
                  })}
                </Typography>
              </Box>
              <Box display="flex" justifyContent="space-between">
                <Typography variant="body2">Margin</Typography>
                <Typography variant="body2" fontWeight="bold">
                  {(summary.profit_margin_percent || 0).toFixed(1)}%
                </Typography>
              </Box>
            </Box>
          </Paper>
        </Grid>
      </Grid>

      {/* Regional Performance */}
      <Grid item xs={12}>
        <Paper sx={{ p: 3 }}>
          <Typography variant="h6" gutterBottom>
            Regional Performance
          </Typography>
          <DataTable
            columns={[
              { id: 'region_name', label: 'Region', minWidth: 170 },
              {
                id: 'total_revenue',
                label: 'Revenue',
                minWidth: 150,
                align: 'right',
                format: (value) => `$${value.toLocaleString()}`,
              },
              {
                id: 'num_orders',
                label: 'Orders',
                minWidth: 100,
                align: 'right',
              },
              {
                id: 'growth_percent',
                label: 'Growth %',
                minWidth: 100,
                align: 'right',
                format: (value) => `${value.toFixed(1)}%`,
              },
              {
                id: 'ranking',
                label: 'Rank',
                minWidth: 80,
                align: 'center',
              },
            ]}
            rows={regionalData}
            loading={executive.loading}
          />
        </Paper>
      </Grid>

      {/* Last Updated */}
      <Box mt={4} display="flex" justifyContent="flex-end">
        <Typography variant="caption" color="textSecondary">
          Last updated: {new Date(dashboard.lastUpdated || Date.now()).toLocaleTimeString()}
        </Typography>
      </Box>
    </Container>
  );
};

export default ExecutiveDashboard;
