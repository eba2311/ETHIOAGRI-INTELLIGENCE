import React, { useCallback, useEffect, useState } from 'react';
import {
  Alert,
  Box,
  Button,
  Container,
  Grid,
  IconButton,
  Paper,
  Typography,
} from '@mui/material';
import RefreshIcon from '@mui/icons-material/Refresh';

import api from '../services/api';
import DataTable from '../components/Tables/DataTable';
import KPICard from '../components/Widgets/KPICard';
import { errorMessage, extractList } from '../utils/apiHelpers';

const AnalyticsPage = () => {
  const [accuracy, setAccuracy] = useState({});
  const [anomalies, setAnomalies] = useState({ demand_anomalies: [], inventory_anomalies: [], total: 0 });
  const [segments, setSegments] = useState([]);
  const [productForecasts, setProductForecasts] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const load = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [accuracyRes, anomalyRes, segmentRes, forecastRes] = await Promise.all([
        api.get('/api/v1/analytics/forecast/accuracy', { params: { lookback_days: 30 } }),
        api.get('/api/v1/analytics/anomalies/all', { params: { lookback_days: 30 } }),
        api.post('/api/v1/analytics/segmentation/products', { num_clusters: 4 }),
        api.get('/api/v1/analytics/forecast/all-products', { params: { horizon_days: 30 } }),
      ]);
      setAccuracy(accuracyRes.data || {});
      setAnomalies(anomalyRes.data || { demand_anomalies: [], inventory_anomalies: [], total: 0 });
      setSegments(extractList(segmentRes.data, ['members']));
      const forecasts = extractList(forecastRes.data);
      setProductForecasts(forecasts.map((item) => ({
        product_id: item.product_id,
        product_name: item.product_name || `Product ${item.product_id}`,
        forecast: item.forecasts?.[0]?.forecast ?? item.mean_demand,
        predicted_quantity: item.mean_demand,
        horizon_days: item.horizon_days,
      })));
    } catch (err) {
      setError(errorMessage(err, 'Unable to load analytics'));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { load(); }, [load]);

  const demandRows = extractList(anomalies.demand_anomalies);
  const inventoryRows = extractList(anomalies.inventory_anomalies);

  return (
    <Container maxWidth="lg" sx={{ py: 4 }}>
      <Box display="flex" justifyContent="space-between" alignItems="center" mb={3}>
        <Box>
          <Typography variant="h4" fontWeight={700}>Advanced Analytics</Typography>
          <Typography variant="body2" color="text.secondary">
            Anomaly detection, product segmentation, and statistical demand forecasts.
          </Typography>
        </Box>
        <IconButton onClick={load} disabled={loading}><RefreshIcon /></IconButton>
      </Box>

      {error && <Alert severity="error" sx={{ mb: 2 }} onClose={() => setError('')}>{error}</Alert>}

      <Grid container spacing={2} mb={3}>
        <Grid item xs={12} sm={6} md={3}>
          <KPICard title="Accuracy" value={`${Number(accuracy.accuracy_pct || accuracy.accuracy_percent || accuracy.accuracy || 0).toFixed(1)}%`} icon="🎯" />
        </Grid>
        <Grid item xs={12} sm={6} md={3}>
          <KPICard title="MAPE" value={`${Number(accuracy.mape || 0).toFixed(2)}`} icon="📉" />
        </Grid>
        <Grid item xs={12} sm={6} md={3}>
          <KPICard title="Anomalies" value={anomalies.total || demandRows.length + inventoryRows.length} icon="⚠" />
        </Grid>
        <Grid item xs={12} sm={6} md={3}>
          <KPICard title="Product forecasts" value={productForecasts.length} icon="🌾" />
        </Grid>
      </Grid>

      <Paper sx={{ p: 2, mb: 3 }}>
        <Typography variant="h6" gutterBottom>Demand anomalies</Typography>
        <DataTable
          columns={[
            { id: 'date', label: 'Date', minWidth: 120 },
            { id: 'actual_value', label: 'Actual', minWidth: 100, align: 'right' },
            { id: 'expected_value', label: 'Expected', minWidth: 100, align: 'right' },
            { id: 'z_score', label: 'Z-score', minWidth: 100, align: 'right' },
            { id: 'anomaly_type', label: 'Type', minWidth: 120 },
          ]}
          rows={demandRows}
          loading={loading}
        />
      </Paper>

      <Paper sx={{ p: 2, mb: 3 }}>
        <Typography variant="h6" gutterBottom>Inventory anomalies</Typography>
        <DataTable
          columns={[
            { id: 'product_id', label: 'Product', minWidth: 90 },
            { id: 'warehouse_id', label: 'Warehouse', minWidth: 110 },
            { id: 'actual_qty', label: 'Quantity', minWidth: 100, align: 'right' },
            { id: 'anomaly_type', label: 'Type', minWidth: 120 },
          ]}
          rows={inventoryRows}
          loading={loading}
        />
      </Paper>

      <Paper sx={{ p: 2, mb: 3 }}>
        <Typography variant="h6" gutterBottom>Product segments</Typography>
        <DataTable
          columns={[
            { id: 'cluster_id', label: 'Cluster', minWidth: 90 },
            { id: 'entity_id', label: 'Product ID', minWidth: 110 },
            { id: 'entity_type', label: 'Type', minWidth: 110 },
            { id: 'distance', label: 'Distance', minWidth: 90, align: 'right' },
          ]}
          rows={segments}
          loading={loading}
        />
      </Paper>

      <Paper sx={{ p: 2 }}>
        <Box display="flex" justifyContent="space-between" alignItems="center" mb={1}>
          <Typography variant="h6">30-day product demand forecast</Typography>
          <Button onClick={load}>Recalculate</Button>
        </Box>
        <DataTable
          columns={[
            { id: 'product_name', label: 'Product', minWidth: 160 },
            { id: 'product_id', label: 'ID', minWidth: 70 },
            { id: 'forecast', label: 'Forecast', minWidth: 110, align: 'right' },
            { id: 'predicted_quantity', label: 'Predicted', minWidth: 110, align: 'right' },
            { id: 'horizon_days', label: 'Horizon', minWidth: 90 },
          ]}
          rows={productForecasts}
          loading={loading}
        />
      </Paper>
    </Container>
  );
};

export default AnalyticsPage;
