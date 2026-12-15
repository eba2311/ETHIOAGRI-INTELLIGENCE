/**
 * PurchasingDashboard Component
 *
 * KPIs: Total Spending, Open POs, Avg Lead Time, # Suppliers
 * Charts:
 *  - Spending trend (AreaChart)
 *  - Supplier performance table with star ratings
 *  - PO status donut pie chart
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
  Rating,
  CircularProgress,
} from '@mui/material';
import RefreshIcon from '@mui/icons-material/Refresh';

import {
  fetchPurchasingSummary,
} from '../../store/slices/dashboardSlice';
import dashboardService from '../../services/dashboardService';

import KPICard from '../Widgets/KPICard';
import AreaChart from '../Charts/AreaChart';
import PieChart from '../Charts/PieChart';
import DataTable from '../Tables/DataTable';
import ErrorAlert from '../Common/ErrorAlert';
import { formatCurrency } from '../../utils/formatters';
import { CHART_COLORS } from '../../utils/constants';

const SUPPLIER_COLUMNS = [
  { id: 'supplier_name', label: 'Supplier', minWidth: 160 },
  {
    id: 'total_orders',
    label: 'Orders',
    minWidth: 80,
    align: 'right',
    format: (v) => v?.toLocaleString() ?? '—',
  },
  {
    id: 'on_time_rate',
    label: 'On-Time %',
    minWidth: 100,
    align: 'right',
    format: (v) => `${Number(v ?? 0).toFixed(1)}%`,
  },
  {
    id: 'avg_lead_time_days',
    label: 'Lead Time',
    minWidth: 100,
    align: 'right',
    format: (v) => `${Number(v ?? 0).toFixed(1)} days`,
  },
  {
    id: 'rating',
    label: 'Rating',
    minWidth: 130,
    format: (v) => (
      <Rating value={Number(v ?? 0)} max={5} precision={0.5} readOnly size="small" />
    ),
  },
];

const PurchasingDashboard = () => {
  const dispatch = useDispatch();
  const purchasing = useSelector((s) => s.dashboard.purchasing);
  const settings = useSelector((s) => s.settings);

  const [spendingTrend, setSpendingTrend] = React.useState([]);
  const [supplierPerf, setSupplierPerf] = React.useState([]);
  const [poStatusData, setPoStatusData] = React.useState([]);
  const [extraLoading, setExtraLoading] = React.useState(false);

  const loadAll = useCallback(async () => {
    setExtraLoading(true);
    dispatch(fetchPurchasingSummary({ period_days: 90 }));
    try {
      const [trend, suppliers] = await Promise.all([
        dashboardService.getSalesTrend({ days: 90, interval: 'WEEKLY' }),
        dashboardService.getSupplierPerformance({ period_days: 90 }),
      ]);
      setSpendingTrend(Array.isArray(trend) ? trend : []);
      setSupplierPerf(Array.isArray(suppliers) ? suppliers : []);
      // Build PO status pie from summary
    } catch {
      // charts show empty state
    } finally {
      setExtraLoading(false);
    }
  }, [dispatch]);

  // Once purchasing summary loads, derive PO status pie
  useEffect(() => {
    const summary = purchasing.summary;
    if (!summary) return;
    const poStatus = summary.po_status || {};
    const data = Object.entries(poStatus).map(([name, value]) => ({
      name,
      value: Number(value),
    }));
    if (data.length) setPoStatusData(data);
  }, [purchasing.summary]);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  useEffect(() => {
    if (!settings.autoRefresh) return;
    const timer = setInterval(loadAll, settings.refreshInterval);
    return () => clearInterval(timer);
  }, [loadAll, settings.autoRefresh, settings.refreshInterval]);

  const summary = purchasing.summary || {};
  const loading = purchasing.loading || extraLoading;

  if (loading && !purchasing.summary && supplierPerf.length === 0) {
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
            Purchasing Dashboard
          </Typography>
          <Typography variant="body2" color="text.secondary">
            Procurement spending, supplier performance, and PO status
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
            title="Total Spending"
            value={formatCurrency(summary.total_spending)}
            change="Last 90 days"
            changeType="neutral"
            icon="💳"
          />
        </Grid>
        <Grid item xs={12} sm={6} md={3}>
          <KPICard
            title="Open Purchase Orders"
            value={(summary.open_pos ?? 0).toLocaleString()}
            change="Pending delivery"
            changeType="neutral"
            icon="📋"
          />
        </Grid>
        <Grid item xs={12} sm={6} md={3}>
          <KPICard
            title="Avg Lead Time"
            value={`${Number(summary.avg_lead_time_days ?? 0).toFixed(1)} days`}
            change="Supplier to warehouse"
            changeType={
              summary.avg_lead_time_days <= 7
                ? 'positive'
                : summary.avg_lead_time_days <= 14
                ? 'neutral'
                : 'negative'
            }
            icon="🚚"
          />
        </Grid>
        <Grid item xs={12} sm={6} md={3}>
          <KPICard
            title="Active Suppliers"
            value={(summary.num_suppliers ?? 0).toLocaleString()}
            change="In period"
            changeType="neutral"
            icon="🏪"
          />
        </Grid>
      </Grid>

      {/* Spending trend + PO status */}
      <Grid container spacing={3} mb={4}>
        <Grid item xs={12} md={8}>
          <Paper sx={{ p: 3 }}>
            <Typography variant="h6" gutterBottom>
              Spending Trend (90 Days)
            </Typography>
            <AreaChart
              data={spendingTrend}
              dataKey="total_sales"
              xAxisKey="date"
              height={280}
              color="#7b1fa2"
              loading={extraLoading}
            />
          </Paper>
        </Grid>
        <Grid item xs={12} md={4}>
          <Paper sx={{ p: 3 }}>
            <Typography variant="h6" gutterBottom>
              PO Status Breakdown
            </Typography>
            <PieChart
              data={poStatusData}
              nameKey="name"
              valueKey="value"
              colors={CHART_COLORS}
              height={280}
              loading={loading}
            />
          </Paper>
        </Grid>
      </Grid>

      {/* Supplier performance table */}
      <Grid container spacing={3}>
        <Grid item xs={12}>
          <Paper sx={{ p: 3 }}>
            <Typography variant="h6" gutterBottom>
              Supplier Performance
            </Typography>
            <DataTable
              columns={SUPPLIER_COLUMNS}
              rows={supplierPerf}
              loading={extraLoading}
            />
          </Paper>
        </Grid>
      </Grid>
    </Container>
  );
};

export default PurchasingDashboard;
