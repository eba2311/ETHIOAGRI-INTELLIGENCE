import React, { useCallback, useEffect, useState } from 'react';
import {
  Alert,
  Box,
  Container,
  Grid,
  IconButton,
  Paper,
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableRow,
  Typography,
} from '@mui/material';
import RefreshIcon from '@mui/icons-material/Refresh';

import api from '../services/api';

const number = (value) => new Intl.NumberFormat().format(Number(value || 0));

const MetricCard = ({ label, value, color = 'primary.main' }) => (
  <Paper sx={{ p: 2, height: '100%' }}>
    <Typography variant="body2" color="text.secondary">{label}</Typography>
    <Typography variant="h4" sx={{ color, mt: 1, fontWeight: 700 }}>{number(value)}</Typography>
  </Paper>
);

const SimpleTable = ({ title, headers, rows, emptyText }) => (
  <Paper sx={{ p: 2, height: '100%' }}>
    <Typography variant="h6" sx={{ mb: 1 }}>{title}</Typography>
    <Box sx={{ overflowX: 'auto' }}>
      <Table size="small">
        <TableHead>
          <TableRow>{headers.map((header) => <TableCell key={header}>{header}</TableCell>)}</TableRow>
        </TableHead>
        <TableBody>
          {rows.length === 0 ? (
            <TableRow><TableCell colSpan={headers.length}>{emptyText}</TableCell></TableRow>
          ) : rows.map((row, index) => (
            <TableRow key={row.id || index}>
              {row.cells.map((cell, cellIndex) => <TableCell key={cellIndex}>{cell}</TableCell>)}
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </Box>
  </Paper>
);

const CommandCenterPage = () => {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const load = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const response = await api.get('/api/v1/dashboard/command-center');
      setData(response.data);
    } catch (err) {
      setError(err.response?.data?.detail || err.message || 'Unable to load command center');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { load(); }, [load]);

  const summary = data?.summary || {};
  const lowStockRows = (data?.low_stock || []).map((item) => ({
    id: item.stock_id,
    cells: [item.product_name, number(item.quantity), number(item.reorder_point), number(item.suggested_reorder)],
  }));
  const purchaseRows = (data?.purchase_queue || []).map((item) => ({
    id: item.order_id,
    cells: [item.order_number, item.supplier_name, item.status, number(item.total_amount)],
  }));
  const forecastRows = (data?.forecast_queue || []).map((item) => ({
    id: item.forecast_id,
    cells: [item.product_name, item.status, number(item.predicted_quantity), `${number(item.confidence_level * 100)}%`],
  }));

  return (
    <Container maxWidth="xl" sx={{ py: 4 }}>
      <Box display="flex" justifyContent="space-between" alignItems="center" mb={3}>
        <Box>
          <Typography variant="h4" fontWeight={700}>Command Center</Typography>
          <Typography variant="body2" color="text.secondary">
            Prioritized operational issues across inventory, purchasing, and forecasting
          </Typography>
        </Box>
        <IconButton onClick={load} disabled={loading} aria-label="Refresh command center">
          <RefreshIcon />
        </IconButton>
      </Box>

      {error && <Alert severity="error" sx={{ mb: 2 }}>{error}</Alert>}

      <Grid container spacing={2} mb={3}>
        <Grid item xs={12} sm={6} md={3}>
          <MetricCard label="Low Stock Items" value={summary.low_stock_count} color="warning.main" />
        </Grid>
        <Grid item xs={12} sm={6} md={3}>
          <MetricCard label="Pending Purchase Orders" value={summary.pending_purchase_orders} color="info.main" />
        </Grid>
        <Grid item xs={12} sm={6} md={3}>
          <MetricCard label="Pending Forecasts" value={summary.pending_forecasts} color="success.main" />
        </Grid>
        <Grid item xs={12} sm={6} md={3}>
          <MetricCard label="Recent Audit Events" value={summary.recent_audit_events} />
        </Grid>
      </Grid>

      <Grid container spacing={2}>
        <Grid item xs={12} md={6}>
          <SimpleTable title="Low-stock reorder queue" headers={['Product', 'On Hand', 'Reorder Point', 'Suggested']} rows={lowStockRows} emptyText="No low-stock items" />
        </Grid>
        <Grid item xs={12} md={6}>
          <SimpleTable title="Purchase approval queue" headers={['Order', 'Supplier', 'Status', 'Amount']} rows={purchaseRows} emptyText="No pending purchase orders" />
        </Grid>
        <Grid item xs={12}>
          <SimpleTable title="Forecast review queue" headers={['Product', 'Status', 'Predicted', 'Confidence']} rows={forecastRows} emptyText="No pending forecasts" />
        </Grid>
      </Grid>
    </Container>
  );
};

export default CommandCenterPage;
