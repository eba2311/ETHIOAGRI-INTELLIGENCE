/**
 * ForecastingDashboard Component
 *
 * KPIs: Accuracy %, MAPE, RMSE, # Products Forecasted
 * Charts:
 *  - Forecast vs Actual line chart (blue / orange)
 *  - Accuracy trend over time
 *  - Forecast accuracy by product (bar)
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
  Alert,
  CircularProgress,
} from '@mui/material';
import RefreshIcon from '@mui/icons-material/Refresh';

import {
  fetchForecastingAccuracy,
} from '../../store/slices/dashboardSlice';
import { createAsyncThunk } from '@reduxjs/toolkit';
import dashboardService from '../../services/dashboardService';

import KPICard from '../Widgets/KPICard';
import LineChart from '../Charts/LineChart';
import BarChart from '../Charts/BarChart';
import ErrorAlert from '../Common/ErrorAlert';
import DataTable from '../Tables/DataTable';
import api from '../../services/api';
import {
  FormControl,
  InputLabel,
  MenuItem,
  Select,
} from '@mui/material';

// Local thunks (supplement dashboardSlice without changing it)
export const fetchForecastVsActual = createAsyncThunk(
  'dashboard/fetchForecastVsActual',
  async (params = {}, { rejectWithValue }) => {
    try {
      return await dashboardService.getForecastVsActual(params);
    } catch (e) {
      return rejectWithValue(e.message);
    }
  }
);

export const fetchForecastByProduct = createAsyncThunk(
  'dashboard/fetchForecastByProduct',
  async (params = {}, { rejectWithValue }) => {
    try {
      return await dashboardService.getForecastByProduct(params);
    } catch (e) {
      return rejectWithValue(e.message);
    }
  }
);

const ForecastingDashboard = () => {
  const dispatch = useDispatch();
  const forecasting = useSelector((s) => s.dashboard.forecasting);
  const settings = useSelector((s) => s.settings);

  // Local state for the two supplementary fetches
  const [vsActual, setVsActual] = React.useState([]);
  const [byProduct, setByProduct] = React.useState([]);
  const [accuracyDetail, setAccuracyDetail] = React.useState({});
  const [backtest, setBacktest] = React.useState(null);
  const [products, setProducts] = React.useState([]);
  const [districts, setDistricts] = React.useState([]);
  const [selectedProduct, setSelectedProduct] = React.useState('');
  const [selectedDistrict, setSelectedDistrict] = React.useState('');
  const [mlBacktest, setMlBacktest] = React.useState(null);
  const [availableMLModels, setAvailableMLModels] = React.useState([]);
  const [extraLoading, setExtraLoading] = React.useState(false);

  const loadAll = useCallback(async () => {
    setExtraLoading(true);
    try {
      const [va, bp, detail] = await Promise.all([
        dashboardService.getForecastVsActual({ days: 30 }),
        dashboardService.getForecastByProduct({ period_days: 30 }),
        dashboardService.getForecastAccuracyDetail({}),
      ]);
      setVsActual(Array.isArray(va) ? va : []);
      setByProduct(Array.isArray(bp) ? bp : []);
      setAccuracyDetail(detail || {});

      const [productResponse, districtResponse] = await Promise.all([
        api.get('/api/v1/products/?skip=0&limit=100'),
        api.get('/api/v1/geographic/districts/?page=1&page_size=100'),
      ]);
      const productRows = productResponse.data?.items || [];
      const districtRows = districtResponse.data?.items || districtResponse.data?.districts || [];
      setProducts(productRows);
      setDistricts(districtRows);
      if (!selectedProduct && productRows.length) setSelectedProduct(productRows[0].id);
      if (!selectedDistrict && districtRows.length) setSelectedDistrict(districtRows[0].id);
      const mlModels = await dashboardService.getAvailableMLModels();
      setAvailableMLModels(Array.isArray(mlModels.items) ? mlModels.items : []);
    } catch {
      // non-critical — charts will show empty state
    } finally {
      setExtraLoading(false);
    }
    dispatch(fetchForecastingAccuracy({ days: 30 }));
  }, [dispatch]);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  useEffect(() => {
    if (!selectedProduct || !selectedDistrict) return;
    Promise.all([
      dashboardService.getForecastBacktest({
        product_id: selectedProduct,
        district_id: selectedDistrict,
      }),
      dashboardService.backtestMLForecast({
        product_id: selectedProduct,
        district_id: selectedDistrict,
      }),
    ])
      .then(([statistical, ml]) => {
        setBacktest(statistical);
        setMlBacktest(ml);
      })
      .catch(() => {
        setBacktest(null);
        setMlBacktest(null);
      });
  }, [selectedProduct, selectedDistrict]);

  // Auto-refresh
  useEffect(() => {
    if (!settings.autoRefresh) return;
    const timer = setInterval(loadAll, settings.refreshInterval);
    return () => clearInterval(timer);
  }, [loadAll, settings.autoRefresh, settings.refreshInterval]);

  const accuracy = forecasting.accuracy || {};
  const loading = forecasting.loading || extraLoading;
  const accuracyPct = Number(accuracy.accuracy_percent ?? accuracy.overall_accuracy ?? 0);
  const mape = Number(accuracy.mape ?? 0);
  const rmse = Number(accuracy.rmse ?? 0);
  const numProducts = Number(accuracy.num_products ?? 0);

  if (loading && !forecasting.accuracy && vsActual.length === 0) {
    return (
      <Box display="flex" justifyContent="center" alignItems="center" minHeight={400}>
        <CircularProgress />
      </Box>
    );
  }

  return (
    <Container maxWidth="lg" sx={{ py: 4 }}>
      {/* Header */}
      <Box display="flex" justifyContent="space-between" alignItems="center" mb={4}>
        <Box>
          <Typography variant="h4" fontWeight={700}>
            Forecasting Dashboard
          </Typography>
          <Typography variant="body2" color="text.secondary">
            Demand forecasting accuracy and variance analysis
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
            title="Forecast Accuracy"
            value={`${accuracyPct.toFixed(1)}%`}
            change={accuracyPct >= 80 ? 'On target' : 'Below target'}
            changeType={accuracyPct >= 80 ? 'positive' : 'negative'}
            icon="🎯"
          />
        </Grid>
        <Grid item xs={12} sm={6} md={3}>
          <KPICard
            title="MAPE"
            value={`${mape.toFixed(2)}%`}
            change="Mean Abs % Error"
            changeType={mape <= 10 ? 'positive' : mape <= 20 ? 'neutral' : 'negative'}
            icon="📐"
          />
        </Grid>
        <Grid item xs={12} sm={6} md={3}>
          <KPICard
            title="RMSE"
            value={rmse.toFixed(2)}
            change="Root Mean Sq Error"
            changeType="neutral"
            icon="📉"
          />
        </Grid>
        <Grid item xs={12} sm={6} md={3}>
          <KPICard
            title="Products Forecasted"
            value={numProducts.toLocaleString()}
            change="Active SKUs"
            changeType="neutral"
            icon="📦"
          />
        </Grid>
      </Grid>

      {/* Forecast vs Actual */}
      <Grid container spacing={3} mb={4}>
        <Grid item xs={12} md={8}>
          <Paper sx={{ p: 3 }}>
            <Typography variant="h6" gutterBottom>
              Forecast vs Actual (30 Days)
            </Typography>
            <LineChart
              data={vsActual}
              multiple
              dataKeys={['forecast', 'actual']}
              colors={['#1976d2', '#f57c00']}
              xAxisKey="date"
              height={300}
              loading={extraLoading}
            />
          </Paper>
        </Grid>

        <Grid item xs={12} md={4}>
          <Paper sx={{ p: 3 }}>
            <Typography variant="h6" gutterBottom>
              Accuracy Summary
            </Typography>
            <Box sx={{ mt: 2 }}>
              {[
                { label: 'Overall Accuracy', value: `${accuracyPct.toFixed(1)}%` },
                { label: 'MAPE', value: `${mape.toFixed(2)}%` },
                { label: 'RMSE', value: rmse.toFixed(2) },
                { label: 'Products', value: numProducts },
                { label: 'Backtested Forecasts', value: Number(accuracyDetail.forecast_count ?? 0).toLocaleString() },
                { label: 'MAE', value: Number(accuracyDetail.mae ?? 0).toFixed(2) },
                { label: 'R-squared', value: Number(accuracyDetail.r_squared ?? 0).toFixed(4) },
              ].map(({ label, value }) => (
                <Box
                  key={label}
                  display="flex"
                  justifyContent="space-between"
                  mb={1.5}
                >
                  <Typography variant="body2" color="text.secondary">
                    {label}
                  </Typography>
                  <Typography variant="body2" fontWeight={700}>
                    {value}
                  </Typography>
                </Box>
              ))}
            </Box>
          </Paper>
        </Grid>
      </Grid>

      {/* By-product accuracy bar */}
      <Grid container spacing={3}>
        <Grid item xs={12}>
          <Paper sx={{ p: 3 }}>
            <Typography variant="h6" gutterBottom>
              Accuracy by Product
            </Typography>
            <BarChart
              data={byProduct}
              dataKey="accuracy_percent"
              xAxisKey="product_name"
              height={280}
              color="#388e3c"
              loading={extraLoading}
            />
          </Paper>
        </Grid>
      </Grid>

      <Grid container spacing={3} sx={{ mt: 1 }}>
        <Grid item xs={12} md={6}>
          <FormControl fullWidth>
            <InputLabel>Product</InputLabel>
            <Select
              value={selectedProduct}
              label="Product"
              onChange={(event) => setSelectedProduct(event.target.value)}
            >
              {products.map((product) => (
                <MenuItem key={product.id} value={product.id}>
                  {product.name}
                </MenuItem>
              ))}
            </Select>
          </FormControl>
        </Grid>
        <Grid item xs={12} md={6}>
          <FormControl fullWidth>
            <InputLabel>District</InputLabel>
            <Select
              value={selectedDistrict}
              label="District"
              onChange={(event) => setSelectedDistrict(event.target.value)}
            >
              {districts.map((district) => (
                <MenuItem key={district.id} value={district.id}>
                  {district.name}
                </MenuItem>
              ))}
            </Select>
          </FormControl>
        </Grid>
      </Grid>

      {backtest && (
        <Grid container spacing={3} sx={{ mt: 1 }}>
          <Grid item xs={12} md={4}>
            <Paper sx={{ p: 3 }}>
              <Typography variant="h6" gutterBottom>
                Selected Forecast
              </Typography>
              <Typography variant="h4" fontWeight={700}>
                {Number(backtest.forecast ?? 0).toLocaleString()}
              </Typography>
              <Typography variant="body2" color="text.secondary">
                95% interval: {Number(backtest.lower_bound ?? 0).toLocaleString()}–
                {Number(backtest.upper_bound ?? 0).toLocaleString()}
              </Typography>
              <Typography variant="body2" sx={{ mt: 1 }}>
                Best model: {backtest.best_model || 'Insufficient data'}
              </Typography>
            </Paper>
          </Grid>
          <Grid item xs={12} md={8}>
            <Paper sx={{ p: 3 }}>
              <Typography variant="h6" gutterBottom>
                Model Comparison Backtest
              </Typography>
              <DataTable
                columns={[
                  { id: 'method', label: 'Model', minWidth: 140 },
                  { id: 'forecast', label: 'Forecast', minWidth: 100, align: 'right' },
                  { id: 'mae', label: 'MAE', minWidth: 100, align: 'right' },
                  { id: 'mape', label: 'MAPE %', minWidth: 100, align: 'right' },
                  { id: 'accuracy_percent', label: 'Accuracy %', minWidth: 110, align: 'right' },
                ]}
                rows={backtest.models || []}
              />
            </Paper>
          </Grid>
        </Grid>
      )}

      {(mlBacktest || availableMLModels.length > 0) && (
        <Grid container spacing={3} sx={{ mt: 1 }}>
          <Grid item xs={12} md={5}>
            <Paper sx={{ p: 3 }}>
              <Typography variant="h6" gutterBottom>
                Available ML Engines
              </Typography>
              {availableMLModels.map((model) => (
                <Box
                  key={model.code}
                  display="flex"
                  justifyContent="space-between"
                  mb={1}
                >
                  <Typography variant="body2">{model.label}</Typography>
                  <Typography
                    variant="body2"
                    color={model.available ? 'success.main' : 'text.secondary'}
                    fontWeight={700}
                  >
                    {model.available ? 'Available' : 'Fallback only'}
                  </Typography>
                </Box>
              ))}
            </Paper>
          </Grid>
          <Grid item xs={12} md={7}>
            <Paper sx={{ p: 3 }}>
              <Typography variant="h6" gutterBottom>
                ML Backtest Results
              </Typography>
              {mlBacktest ? (
                <>
                  <Typography variant="body2">
                    Best model: <strong>{mlBacktest.best_model?.label || '—'}</strong>
                  </Typography>
                  <Typography variant="body2" sx={{ mt: 1 }}>
                    MAPE: {Number(mlBacktest.metrics?.validation?.mape ?? 0).toFixed(2)}% ·
                    MAE: {Number(mlBacktest.metrics?.validation?.mae ?? 0).toFixed(2)} ·
                    RMSE: {Number(mlBacktest.metrics?.validation?.rmse ?? 0).toFixed(2)} ·
                    R-squared: {Number(mlBacktest.metrics?.validation?.r2 ?? 0).toFixed(4)}
                  </Typography>
                  <Typography variant="body2" sx={{ mt: 1 }} color="text.secondary">
                    Training rows: {mlBacktest.counts?.train_rows ?? 0} ·
                    Holdout rows: {mlBacktest.counts?.validation_rows ?? 0} ·
                    Predictions: {mlBacktest.counts?.prediction_rows ?? 0}
                  </Typography>
                  <DataTable
                    columns={[
                      { id: 'label', label: 'Model', minWidth: 150 },
                      { id: 'status', label: 'Status', minWidth: 110 },
                      { id: 'mape', label: 'MAPE %', minWidth: 100, align: 'right' },
                      { id: 'mae', label: 'MAE', minWidth: 100, align: 'right' },
                      { id: 'rmse', label: 'RMSE', minWidth: 100, align: 'right' },
                    ]}
                    rows={(mlBacktest.candidate_models || []).map((model) => ({
                      label: model.label,
                      status: model.status,
                      mape: Number(model.metrics?.mape ?? 0).toFixed(2),
                      mae: Number(model.metrics?.mae ?? 0).toFixed(2),
                      rmse: Number(model.metrics?.rmse ?? 0).toFixed(2),
                    }))}
                    loading={extraLoading}
                  />
                </>
              ) : (
                <Typography variant="body2" color="text.secondary">
                  Run the selected product/district backtest to compare ML candidates.
                </Typography>
              )}
            </Paper>
          </Grid>
        </Grid>
      )}
    </Container>
  );
};

export default ForecastingDashboard;
