/**
 * FinancialDashboard Component
 *
 * KPIs: Revenue, Expenses, Net Profit, Profit Margin %
 * Charts:
 *  - Revenue vs Expense overlay line chart (two lines)
 *  - Expense breakdown pie chart
 *  - Profit trend area chart
 */

import React, { useEffect, useCallback } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import {
  Box,
  Grid,
  Paper,
  Typography,
  Container,
  IconButton,
  CircularProgress,
} from '@mui/material';
import RefreshIcon from '@mui/icons-material/Refresh';

import { fetchFinancialSummary } from '../../store/slices/dashboardSlice';
import dashboardService from '../../services/dashboardService';

import KPICard from '../Widgets/KPICard';
import LineChart from '../Charts/LineChart';
import PieChart from '../Charts/PieChart';
import AreaChart from '../Charts/AreaChart';
import ErrorAlert from '../Common/ErrorAlert';
import { formatCurrency, formatPercent } from '../../utils/formatters';
import { CHART_COLORS } from '../../utils/constants';

const FinancialDashboard = () => {
  const dispatch = useDispatch();
  const financial = useSelector((s) => s.dashboard.financial);
  const settings = useSelector((s) => s.settings);

  const [revenueVsExpense, setRevenueVsExpense] = React.useState([]);
  const [expenseBreakdown, setExpenseBreakdown] = React.useState([]);
  const [profitTrend, setProfitTrend] = React.useState([]);
  const [extraLoading, setExtraLoading] = React.useState(false);

  const loadAll = useCallback(async () => {
    setExtraLoading(true);
    dispatch(fetchFinancialSummary({ period: 'MONTHLY' }));
    try {
      // Revenue vs expense: derive from sales trend
      const trend = await dashboardService.getSalesTrend({ days: 180, interval: 'MONTHLY' });
      if (Array.isArray(trend)) {
        setRevenueVsExpense(trend);
        // Profit trend — same data with profit key
        setProfitTrend(trend);
      }
      // Expense breakdown from summary (populated once summary arrives)
    } catch {
      // empty state shown
    } finally {
      setExtraLoading(false);
    }
  }, [dispatch]);

  // Build expense breakdown once summary is available
  useEffect(() => {
    const summary = financial.summary;
    if (!summary) return;
    const categories = summary.expense_categories || summary.expenseBreakdown || {};
    const data = Array.isArray(categories)
      ? categories
      : Object.entries(categories).map(([name, value]) => ({
          name,
          value: Number(value),
        }));
    if (data.length) setExpenseBreakdown(data);
  }, [financial.summary]);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  useEffect(() => {
    if (!settings.autoRefresh) return;
    const timer = setInterval(loadAll, settings.refreshInterval);
    return () => clearInterval(timer);
  }, [loadAll, settings.autoRefresh, settings.refreshInterval]);

  const summary = financial.summary || {};
  const loading = financial.loading || extraLoading;
  const margin = Number(summary.profit_margin_percent ?? 0);

  if (loading && !financial.summary) {
    return (
      <Box display="flex" justifyContent="center" alignItems="center" minHeight={400}>
        <CircularProgress />
      </Box>
    );
  }

  return (
    <Container maxWidth="lg" sx={{ py: 4 }}>
      <Box display="flex" justifyContent="space-between" alignItems="center" mb={4}>
        <Box>
          <Typography variant="h4" fontWeight={700}>
            Financial Dashboard
          </Typography>
          <Typography variant="body2" color="text.secondary">
            Revenue, expenses, and profitability overview
          </Typography>
        </Box>
        <IconButton onClick={loadAll} disabled={loading} title="Refresh">
          <RefreshIcon />
        </IconButton>
      </Box>

      {/* KPIs */}
      <Grid container spacing={3} mb={4}>
        <Grid item xs={12} sm={6} md={3}>
          <KPICard
            title="Total Revenue"
            value={formatCurrency(summary.total_revenue)}
            change={`${Number(summary.growth_rate_percent ?? 0).toFixed(1)}% growth`}
            changeType={summary.growth_rate_percent > 0 ? 'positive' : 'negative'}
            icon="💰"
          />
        </Grid>
        <Grid item xs={12} sm={6} md={3}>
          <KPICard
            title="Total Expenses"
            value={formatCurrency(summary.total_expenses)}
            change="Operating costs"
            changeType="neutral"
            icon="📤"
          />
        </Grid>
        <Grid item xs={12} sm={6} md={3}>
          <KPICard
            title="Net Profit"
            value={formatCurrency(summary.net_profit)}
            change={`${formatPercent(margin)} margin`}
            changeType={summary.net_profit > 0 ? 'positive' : 'negative'}
            icon="📈"
          />
        </Grid>
        <Grid item xs={12} sm={6} md={3}>
          <KPICard
            title="Profit Margin"
            value={formatPercent(margin)}
            change="Net / Revenue"
            changeType={margin >= 10 ? 'positive' : margin >= 0 ? 'neutral' : 'negative'}
            icon="🎯"
          />
        </Grid>
      </Grid>

      {/* Revenue vs Expense line + Expense pie */}
      <Grid container spacing={3} mb={4}>
        <Grid item xs={12} md={8}>
          <Paper sx={{ p: 3 }}>
            <Typography variant="h6" gutterBottom>
              Revenue vs Expenses (6 Months)
            </Typography>
            <LineChart
              data={revenueVsExpense}
              multiple
              dataKeys={['total_revenue', 'total_expenses']}
              colors={['#1976d2', '#d32f2f']}
              xAxisKey="date"
              height={280}
              loading={extraLoading}
            />
          </Paper>
        </Grid>
        <Grid item xs={12} md={4}>
          <Paper sx={{ p: 3 }}>
            <Typography variant="h6" gutterBottom>
              Expense Breakdown
            </Typography>
            <PieChart
              data={expenseBreakdown}
              nameKey="name"
              valueKey="value"
              colors={CHART_COLORS}
              height={280}
              loading={loading}
            />
          </Paper>
        </Grid>
      </Grid>

      {/* Profit trend area */}
      <Grid container spacing={3}>
        <Grid item xs={12}>
          <Paper sx={{ p: 3 }}>
            <Typography variant="h6" gutterBottom>
              Profit Trend
            </Typography>
            <AreaChart
              data={profitTrend}
              dataKey="net_profit"
              xAxisKey="date"
              height={260}
              color="#388e3c"
              loading={extraLoading}
            />
          </Paper>
        </Grid>
      </Grid>
    </Container>
  );
};

export default FinancialDashboard;
