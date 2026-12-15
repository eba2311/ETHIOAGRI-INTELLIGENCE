/**
 * InventoryDashboard Component
 *
 * KPIs: Total Inventory Value, Coverage Days, Low-Stock Items, Overstock Items
 * Charts:
 *  - ABC analysis pie (A=green, B=yellow, C=red)
 *  - Stock levels data table with status badges
 *  - Warehouse utilisation bar chart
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
  Chip,
  CircularProgress,
} from '@mui/material';
import RefreshIcon from '@mui/icons-material/Refresh';

import {
  fetchInventoryHealth,
} from '../../store/slices/dashboardSlice';
import dashboardService from '../../services/dashboardService';

import KPICard from '../Widgets/KPICard';
import PieChart from '../Charts/PieChart';
import BarChart from '../Charts/BarChart';
import DataTable from '../Tables/DataTable';
import ErrorAlert from '../Common/ErrorAlert';
import { formatCurrency } from '../../utils/formatters';

const ABC_COLORS = ['#388e3c', '#fbc02d', '#d32f2f'];

const STOCK_COLUMNS = [
  { id: 'product_name', label: 'Product', minWidth: 160 },
  {
    id: 'current_stock',
    label: 'Stock',
    minWidth: 100,
    align: 'right',
    format: (v) => v?.toLocaleString() ?? '—',
  },
  {
    id: 'reorder_point',
    label: 'Reorder Point',
    minWidth: 120,
    align: 'right',
    format: (v) => v?.toLocaleString() ?? '—',
  },
  { id: 'coverage_days', label: 'Days Cover', minWidth: 110, align: 'right' },
  {
    id: 'status',
    label: 'Status',
    minWidth: 110,
    align: 'center',
    format: (v) => {
      const map = {
        low: { label: 'Low', color: 'error' },
        normal: { label: 'Normal', color: 'success' },
        overstock: { label: 'Overstock', color: 'warning' },
      };
      const cfg = map[v?.toLowerCase()] || { label: v, color: 'default' };
      return <Chip label={cfg.label} color={cfg.color} size="small" />;
    },
  },
];

const InventoryDashboard = () => {
  const dispatch = useDispatch();
  const inventory = useSelector((s) => s.dashboard.inventory);
  const settings = useSelector((s) => s.settings);

  const [abcData, setAbcData] = React.useState([]);
  const [stockLevels, setStockLevels] = React.useState([]);
  const [warehouseData, setWarehouseData] = React.useState([]);
  const [extraLoading, setExtraLoading] = React.useState(false);

  const loadAll = useCallback(async () => {
    setExtraLoading(true);
    dispatch(fetchInventoryHealth());
    try {
      const [abc, stock] = await Promise.all([
        dashboardService.getAbcAnalysis(),
        dashboardService.getStockLevels(),
      ]);
      // ABC data may be an object { A: ..., B: ..., C: ... } or an array
      if (Array.isArray(abc)) {
        setAbcData(abc);
      } else if (abc && typeof abc === 'object') {
        setAbcData(
          Object.entries(abc).map(([name, value]) => ({ name, value: Number(value) }))
        );
      }
      setStockLevels(Array.isArray(stock) ? stock : []);
      // Build warehouse utilisation from stock levels
      const whMap = {};
      (Array.isArray(stock) ? stock : []).forEach((item) => {
        const wh = item.warehouse_name || 'Main';
        if (!whMap[wh]) whMap[wh] = 0;
        whMap[wh] += Number(item.current_stock) || 0;
      });
      setWarehouseData(
        Object.entries(whMap).map(([name, total_stock]) => ({ name, total_stock }))
      );
    } catch {
      // charts show empty state
    } finally {
      setExtraLoading(false);
    }
  }, [dispatch]);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  useEffect(() => {
    if (!settings.autoRefresh) return;
    const timer = setInterval(loadAll, settings.refreshInterval);
    return () => clearInterval(timer);
  }, [loadAll, settings.autoRefresh, settings.refreshInterval]);

  const health = inventory.health || {};
  const loading = inventory.loading || extraLoading;

  if (loading && !inventory.health && stockLevels.length === 0) {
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
            Inventory Dashboard
          </Typography>
          <Typography variant="body2" color="text.secondary">
            Stock health, ABC classification, and warehouse utilisation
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
            title="Total Inventory Value"
            value={formatCurrency(health.total_value)}
            change="Current stock"
            changeType="neutral"
            icon="🏭"
          />
        </Grid>
        <Grid item xs={12} sm={6} md={3}>
          <KPICard
            title="Coverage Days"
            value={`${Number(health.avg_coverage_days ?? 0).toFixed(0)} days`}
            change="Average across SKUs"
            changeType={health.avg_coverage_days >= 30 ? 'positive' : 'negative'}
            icon="📅"
          />
        </Grid>
        <Grid item xs={12} sm={6} md={3}>
          <KPICard
            title="Low Stock Items"
            value={(health.low_stock_count ?? 0).toLocaleString()}
            change="Below reorder point"
            changeType={health.low_stock_count > 0 ? 'negative' : 'positive'}
            icon="⚠️"
          />
        </Grid>
        <Grid item xs={12} sm={6} md={3}>
          <KPICard
            title="Overstock Items"
            value={(health.overstock_count ?? 0).toLocaleString()}
            change="Above max level"
            changeType={health.overstock_count > 0 ? 'negative' : 'positive'}
            icon="📦"
          />
        </Grid>
      </Grid>

      {/* ABC pie + warehouse bar */}
      <Grid container spacing={3} mb={4}>
        <Grid item xs={12} md={5}>
          <Paper sx={{ p: 3 }}>
            <Typography variant="h6" gutterBottom>
              ABC Classification
            </Typography>
            <PieChart
              data={abcData}
              nameKey="name"
              valueKey="value"
              colors={ABC_COLORS}
              height={280}
              loading={extraLoading}
            />
          </Paper>
        </Grid>
        <Grid item xs={12} md={7}>
          <Paper sx={{ p: 3 }}>
            <Typography variant="h6" gutterBottom>
              Warehouse Stock Levels
            </Typography>
            <BarChart
              data={warehouseData}
              dataKey="total_stock"
              xAxisKey="name"
              height={280}
              color="#1976d2"
              loading={extraLoading}
            />
          </Paper>
        </Grid>
      </Grid>

      {/* Stock levels table */}
      <Grid container spacing={3}>
        <Grid item xs={12}>
          <Paper sx={{ p: 3 }}>
            <Typography variant="h6" gutterBottom>
              Stock Levels by Product
            </Typography>
            <DataTable
              columns={STOCK_COLUMNS}
              rows={stockLevels}
              loading={extraLoading}
            />
          </Paper>
        </Grid>
      </Grid>
    </Container>
  );
};

export default InventoryDashboard;
