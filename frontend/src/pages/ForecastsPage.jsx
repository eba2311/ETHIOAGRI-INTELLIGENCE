import React, { useCallback, useEffect, useMemo, useState } from 'react';
import {
  Alert,
  Box,
  Button,
  Chip,
  Container,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  FormControl,
  IconButton,
  InputLabel,
  LinearProgress,
  MenuItem,
  Paper,
  Select,
  Skeleton,
  Stack,
  Tab,
  Tabs,
  TextField,
  Tooltip,
  Typography,
} from '@mui/material';
import AddIcon from '@mui/icons-material/Add';
import RefreshIcon from '@mui/icons-material/Refresh';
import TrendingUpIcon from '@mui/icons-material/TrendingUp';
import CheckCircleOutlineIcon from '@mui/icons-material/CheckCircleOutline';
import QueryStatsIcon from '@mui/icons-material/QueryStats';
import InventoryOutlinedIcon from '@mui/icons-material/InventoryOutlined';
import DownloadOutlinedIcon from '@mui/icons-material/DownloadOutlined';
import EditOutlinedIcon from '@mui/icons-material/EditOutlined';
import DeleteOutlineIcon from '@mui/icons-material/DeleteOutline';
import OpenInNewIcon from '@mui/icons-material/OpenInNew';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip as ChartTooltip,
  XAxis,
  YAxis,
} from 'recharts';

import api from '../services/api';
import DataTable from '../components/Tables/DataTable';
import { errorMessage, extractList, fetchAllPaginated, todayPlus } from '../utils/apiHelpers';
import './ForecastsPage.css';

const METHODS = ['AUTO', 'SIMPLE_AVG', 'EXP_SMOOTH', 'WEIGHTED_AVG', 'LINEAR_REG', 'ARIMA'];
const STATUS_OPTIONS = ['DRAFT', 'APPROVED', 'ACTIVE', 'ARCHIVED'];

const EMPTY_FORECAST = {
  product_id: '',
  season_id: '',
  district_id: '',
  forecast_method: 'AUTO',
  predicted_quantity: '',
  confidence_level: 0.8,
  forecast_start_date: todayPlus(0),
  forecast_end_date: todayPlus(90),
  notes: '',
  assumption_weather: '',
  assumption_supply: '',
};

const EMPTY_HISTORICAL = {
  product_id: '',
  season_id: '',
  district_id: '',
  quantity_purchased: '',
  quantity_used: '',
  record_date: todayPlus(-30),
  data_source: 'MANUAL',
  is_verified: true,
};

const formatNumber = (value) => new Intl.NumberFormat().format(Number(value || 0));
const formatDate = (value) => value ? new Date(`${value}`.slice(0, 10)).toLocaleDateString() : '—';

const StatusChip = ({ status }) => {
  const tone = String(status || '').toLowerCase();
  return <Chip className={`forecast-status forecast-status--${tone}`} label={status || 'UNKNOWN'} size="small" />;
};

const MetricCard = ({ icon, label, value, tone, detail }) => (
  <Paper className={`forecast-metric forecast-metric--${tone}`} elevation={0}>
    <span className="forecast-metric__icon">{icon}</span>
    <span>
      <Typography className="forecast-metric__label">{label}</Typography>
      <Typography className="forecast-metric__value">{value}</Typography>
      {detail && <Typography className="forecast-metric__detail">{detail}</Typography>}
    </span>
  </Paper>
);

export default function ForecastsPage() {
  const [tab, setTab] = useState(0);
  const [rows, setRows] = useState([]);
  const [products, setProducts] = useState([]);
  const [districts, setDistricts] = useState([]);
  const [seasons, setSeasons] = useState([]);
  const [historical, setHistorical] = useState([]);
  const [selected, setSelected] = useState(null);
  const [detail, setDetail] = useState(null);
  const [backtest, setBacktest] = useState(null);
  const [accuracy, setAccuracy] = useState({});
  const [loading, setLoading] = useState(false);
  const [calculating, setCalculating] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');
  const [createOpen, setCreateOpen] = useState(false);
  const [historyOpen, setHistoryOpen] = useState(false);
  const [detailOpen, setDetailOpen] = useState(false);
  const [editOpen, setEditOpen] = useState(false);
  const [form, setForm] = useState(EMPTY_FORECAST);
  const [historyForm, setHistoryForm] = useState(EMPTY_HISTORICAL);
  const [editForm, setEditForm] = useState({ predicted_quantity: '', confidence_level: 0.8, notes: '' });
  const [filters, setFilters] = useState({ product_id: '', district_id: '', season_id: '', status: '' });

  const load = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const forecastParams = {
        ...(filters.product_id ? { product_id: Number(filters.product_id) } : {}),
        ...(filters.district_id ? { district_id: Number(filters.district_id) } : {}),
        ...(filters.season_id ? { season_id: Number(filters.season_id) } : {}),
        ...(filters.status ? { status: filters.status } : {}),
      };
      const [forecastRes, productRes, districtRes, seasonRes, accuracyRes] = await Promise.all([
        fetchAllPaginated({
          api,
          path: '/api/v1/forecasts/',
          params: forecastParams,
          itemsKeys: ['items', 'forecasts'],
          mode: 'offset',
        }),
        fetchAllPaginated({
          api,
          path: '/api/v1/products/',
          itemsKeys: ['items', 'products'],
          mode: 'offset',
        }),
        fetchAllPaginated({
          api,
          path: '/api/v1/geographic/districts/',
          itemsKeys: ['items', 'districts'],
          mode: 'pages',
        }),
        fetchAllPaginated({
          api,
          path: '/api/v1/seasons/',
          itemsKeys: ['items', 'seasons'],
          mode: 'pages',
        }),
        api.get('/api/v1/forecasts/accuracy-detail/', {
          params: {
            ...(filters.product_id ? { product_id: Number(filters.product_id) } : {}),
            ...(filters.district_id ? { district_id: Number(filters.district_id) } : {}),
          },
        }),
      ]);
      setRows(forecastRes);
      setProducts(productRes);
      setDistricts(districtRes);
      setSeasons(seasonRes);
      setAccuracy(accuracyRes.data || {});
    } catch (err) {
      setError(errorMessage(err, 'Unable to load forecasting data'));
    } finally {
      setLoading(false);
    }
  }, [filters]);

  useEffect(() => { load(); }, [load]);

  useEffect(() => {
    const productId = filters.product_id || form.product_id;
    if (!productId) {
      setHistorical([]);
      return;
    }
    fetchAllPaginated({
      api,
      path: `/api/v1/forecasts/historical/product/${Number(productId)}/`,
      itemsKeys: ['items'],
      mode: 'offset',
    })
      .then((items) => setHistorical(items))
      .catch(() => setHistorical([]));
  }, [filters.product_id, form.product_id]);

  const productMap = useMemo(() => Object.fromEntries(products.map((item) => [item.id, item.name])), [products]);
  const districtMap = useMemo(() => Object.fromEntries(districts.map((item) => [item.id, item.name])), [districts]);
  const seasonMap = useMemo(() => Object.fromEntries(seasons.map((item) => [item.id, item.name])), [seasons]);

  const tableRows = useMemo(() => rows.map((row) => ({
    ...row,
    product_name: productMap[row.product_id] || `Product ${row.product_id}`,
    district_name: districtMap[row.district_id] || `District ${row.district_id}`,
    season_name: seasonMap[row.season_id] || `Season ${row.season_id}`,
  })), [rows, productMap, districtMap, seasonMap]);

  const historyChart = useMemo(() => historical.map((item) => ({
    date: formatDate(item.record_date),
    purchased: Number(item.quantity_purchased || 0),
    used: Number(item.quantity_used || 0),
  })).sort((a, b) => a.date.localeCompare(b.date)), [historical]);

  const forecastChart = useMemo(() => tableRows.slice(0, 12).map((item) => ({
    name: productMap[item.product_id] || `P${item.product_id}`,
    quantity: Number(item.predicted_quantity || 0),
  })), [tableRows, productMap]);

  const modelChart = useMemo(() => (backtest?.models || []).map((item) => ({
    name: item.method,
    accuracy: Number(item.accuracy_percent || 0),
  })), [backtest]);

  const calculateForecast = async () => {
    if (!form.product_id) {
      setError('Select a product before calculating.');
      return;
    }
    setCalculating(true);
    setError('');
    try {
      const response = await api.post('/api/v1/forecasts/methods/calculate/', null, {
        params: { product_id: Number(form.product_id), method: form.forecast_method },
      });
      setForm((current) => ({
        ...current,
        forecast_method: response.data?.method || current.forecast_method,
        predicted_quantity: response.data?.forecast_value ?? response.data?.forecast ?? '',
        confidence_level: response.data?.confidence_level ?? current.confidence_level,
      }));
      setSuccess(`Forecast calculated from ${response.data?.data_points || 0} historical points`);
    } catch (err) {
      setError(errorMessage(err, 'Could not calculate forecast'));
    } finally {
      setCalculating(false);
    }
  };

  const runBacktest = async () => {
    const productId = form.product_id || filters.product_id;
    const districtId = form.district_id || filters.district_id;
    if (!productId || !districtId) {
      setError('Select a product and district to compare forecasting models.');
      return;
    }
    setCalculating(true);
    setError('');
    try {
      const response = await api.get('/api/v1/forecasts/backtest/', {
        params: {
          product_id: Number(productId),
          district_id: Number(districtId),
          ...(form.season_id || filters.season_id ? { season_id: Number(form.season_id || filters.season_id) } : {}),
        },
      });
      setBacktest(response.data);
      if (response.data?.forecast) {
        setForm((current) => ({
          ...current,
          forecast_method: response.data.best_model || current.forecast_method,
          predicted_quantity: response.data.forecast,
          confidence_level: response.data.accuracy_percent
            ? Math.min(0.99, response.data.accuracy_percent / 100)
            : current.confidence_level,
        }));
      }
      setSuccess(response.data?.sufficient_data ? 'Model backtest completed' : 'Not enough historical data for backtesting');
    } catch (err) {
      setError(errorMessage(err, 'Unable to run model backtest'));
    } finally {
      setCalculating(false);
    }
  };

  const createForecast = async () => {
    setError('');
    try {
      const assumptions = [];
      if (form.assumption_weather) assumptions.push({ assumption_key: 'weather', assumption_value: form.assumption_weather, description: 'Weather assumption' });
      if (form.assumption_supply) assumptions.push({ assumption_key: 'supply', assumption_value: form.assumption_supply, description: 'Supply assumption' });
      await api.post('/api/v1/forecasts/', {
        product_id: Number(form.product_id),
        season_id: Number(form.season_id),
        district_id: Number(form.district_id),
        forecast_method: form.forecast_method,
        predicted_quantity: Number(form.predicted_quantity),
        confidence_level: Number(form.confidence_level),
        forecast_start_date: form.forecast_start_date,
        forecast_end_date: form.forecast_end_date,
        notes: form.notes || undefined,
        assumptions,
      });
      setSuccess('Forecast created as DRAFT');
      setCreateOpen(false);
      setForm(EMPTY_FORECAST);
      await load();
    } catch (err) {
      setError(errorMessage(err));
    }
  };

  const addHistorical = async () => {
    setError('');
    try {
      const selectedProductId = historyForm.product_id;
      await api.post('/api/v1/forecasts/historical/', {
        product_id: Number(historyForm.product_id),
        season_id: Number(historyForm.season_id),
        district_id: Number(historyForm.district_id),
        quantity_purchased: Number(historyForm.quantity_purchased),
        quantity_used: historyForm.quantity_used ? Number(historyForm.quantity_used) : undefined,
        record_date: historyForm.record_date,
        data_source: historyForm.data_source,
        is_verified: historyForm.is_verified,
      });
      setSuccess('Historical demand record added');
      setHistoryOpen(false);
      setHistoryForm(EMPTY_HISTORICAL);
      await load();
      setFilters((current) => ({ ...current, product_id: String(selectedProductId) }));
    } catch (err) {
      setError(errorMessage(err));
    }
  };

  const openDetail = async (row) => {
    setSelected(row);
    try {
      const response = await api.get(`/api/v1/forecasts/${row.id}/`);
      setDetail(response.data);
      setDetailOpen(true);
    } catch (err) {
      setError(errorMessage(err, 'Unable to load forecast details'));
    }
  };

  const openEdit = (row) => {
    setSelected(row);
    setEditForm({
      predicted_quantity: row.predicted_quantity,
      confidence_level: row.confidence_level,
      notes: row.notes || '',
    });
    setEditOpen(true);
  };

  const saveEdit = async () => {
    if (!selected) return;
    try {
      await api.put(`/api/v1/forecasts/${selected.id}/`, {
        predicted_quantity: Number(editForm.predicted_quantity),
        confidence_level: Number(editForm.confidence_level),
        notes: editForm.notes,
      });
      setSuccess('Forecast updated');
      setEditOpen(false);
      await load();
    } catch (err) {
      setError(errorMessage(err));
    }
  };

  const approve = async (row) => {
    try {
      await api.post(`/api/v1/forecasts/${row.id}/approve/`, { approval_notes: 'Approved from Forecast Management' });
      setSuccess('Forecast approved');
      await load();
    } catch (err) {
      setError(errorMessage(err));
    }
  };

  const deleteForecast = async (row) => {
    if (!window.confirm(`Delete forecast #${row.id}? This action cannot be undone.`)) return;
    try {
      await api.delete(`/api/v1/forecasts/${row.id}/`);
      setSuccess('Forecast deleted');
      setSelected(null);
      await load();
    } catch (err) {
      setError(errorMessage(err));
    }
  };

  const exportCsv = () => {
    const headers = ['ID', 'Product', 'District', 'Season', 'Method', 'Predicted quantity', 'Confidence', 'Status', 'Start', 'End'];
    const lines = tableRows.map((row) => [
      row.id, row.product_name, row.district_name, row.season_name, row.forecast_method,
      row.predicted_quantity, row.confidence_level, row.status, row.forecast_start_date, row.forecast_end_date,
    ].map((value) => `"${String(value ?? '').replace(/"/g, '""')}"`).join(','));
    const csv = [headers.join(','), ...lines].join('\n');
    const url = URL.createObjectURL(new Blob([csv], { type: 'text/csv;charset=utf-8' }));
    const link = document.createElement('a');
    link.href = url;
    link.download = 'ethioagri-demand-forecasts.csv';
    link.click();
    URL.revokeObjectURL(url);
  };

  const clearFilters = () => setFilters({ product_id: '', district_id: '', season_id: '', status: '' });

  const columns = [
    { id: 'id', label: 'ID', minWidth: 65 },
    { id: 'product_name', label: 'Product', minWidth: 150 },
    { id: 'district_name', label: 'District', minWidth: 130 },
    { id: 'forecast_method', label: 'Method', minWidth: 120 },
    { id: 'predicted_quantity', label: 'Predicted', minWidth: 110, align: 'right', format: (v) => formatNumber(v) },
    { id: 'confidence_level', label: 'Confidence', minWidth: 110, align: 'right', format: (v) => `${(Number(v || 0) * 100).toFixed(1)}%` },
    { id: 'status', label: 'Status', minWidth: 110, format: (v) => <StatusChip status={v} /> },
    { id: 'forecast_end_date', label: 'Horizon end', minWidth: 120, format: (v) => formatDate(v) },
  ];

  return (
    <Container className="forecast-page" maxWidth={false} disableGutters>
      {loading && <LinearProgress className="forecast-page__progress" />}

      <Box className="forecast-page__hero">
        <Box>
          <Typography component="h1" variant="h4">Demand Forecasting</Typography>
          <Typography className="forecast-page__subtitle">
            Plan district demand with historical signals, model backtesting, and approval workflows
          </Typography>
        </Box>
        <Stack direction="row" spacing={1} flexWrap="wrap" justifyContent="flex-end">
          <Tooltip title="Refresh forecast data">
            <span>
              <IconButton className="forecast-icon-button" onClick={load} disabled={loading}>
                <RefreshIcon />
              </IconButton>
            </span>
          </Tooltip>
          <Button className="forecast-secondary-button" startIcon={<DownloadOutlinedIcon />} onClick={exportCsv} disabled={!tableRows.length}>
            Export
          </Button>
          <Button className="forecast-secondary-button" startIcon={<InventoryOutlinedIcon />} onClick={() => {
            setHistoryForm((current) => ({
              ...current,
              product_id: filters.product_id || form.product_id,
              season_id: filters.season_id || form.season_id,
              district_id: filters.district_id || form.district_id,
            }));
            setHistoryOpen(true);
          }}>
            Add Historical
          </Button>
          <Button className="forecast-primary-button" startIcon={<AddIcon />} onClick={() => setCreateOpen(true)}>
            New Forecast
          </Button>
        </Stack>
      </Box>

      {error && <Alert className="forecast-alert" severity="error" onClose={() => setError('')}>{error}</Alert>}
      {success && <Alert className="forecast-alert" severity="success" onClose={() => setSuccess('')}>{success}</Alert>}

      <Tabs className="forecast-tabs" value={tab} onChange={(_, value) => setTab(value)}>
        <Tab label="Forecast overview" />
        <Tab label="Historical data" />
      </Tabs>

      {tab === 0 ? (
        <>
          <Box className="forecast-filter-bar">
            <FormControl size="small">
              <InputLabel>Product</InputLabel>
              <Select label="Product" value={filters.product_id} onChange={(event) => setFilters((current) => ({ ...current, product_id: event.target.value }))}>
                <MenuItem value="">All products</MenuItem>
                {products.map((item) => <MenuItem key={item.id} value={String(item.id)}>{item.name}</MenuItem>)}
              </Select>
            </FormControl>
            <FormControl size="small">
              <InputLabel>District</InputLabel>
              <Select label="District" value={filters.district_id} onChange={(event) => setFilters((current) => ({ ...current, district_id: event.target.value }))}>
                <MenuItem value="">All districts</MenuItem>
                {districts.map((item) => <MenuItem key={item.id} value={String(item.id)}>{item.name}</MenuItem>)}
              </Select>
            </FormControl>
            <FormControl size="small">
              <InputLabel>Season</InputLabel>
              <Select label="Season" value={filters.season_id} onChange={(event) => setFilters((current) => ({ ...current, season_id: event.target.value }))}>
                <MenuItem value="">All seasons</MenuItem>
                {seasons.map((item) => <MenuItem key={item.id} value={String(item.id)}>{item.name}</MenuItem>)}
              </Select>
            </FormControl>
            <FormControl size="small">
              <InputLabel>Status</InputLabel>
              <Select label="Status" value={filters.status} onChange={(event) => setFilters((current) => ({ ...current, status: event.target.value }))}>
                <MenuItem value="">All statuses</MenuItem>
                {STATUS_OPTIONS.map((status) => <MenuItem key={status} value={status}>{status}</MenuItem>)}
              </Select>
            </FormControl>
            <Button className="forecast-clear-button" onClick={clearFilters}>Clear</Button>
          </Box>

          <Box className="forecast-metric-grid">
            <MetricCard icon={<TrendingUpIcon />} label="Forecast records" value={formatNumber(rows.length)} tone="green" detail={`${accuracy.forecast_count || 0} with accuracy data`} />
            <MetricCard icon={<CheckCircleOutlineIcon />} label="Approval accuracy" value={`${Number(accuracy.accuracy_percent || 0).toFixed(1)}%`} tone="blue" detail={`MAPE ${Number(accuracy.mape || 0).toFixed(2)}%`} />
            <MetricCard icon={<QueryStatsIcon />} label="Average confidence" value={`${rows.length ? (rows.reduce((sum, row) => sum + Number(row.confidence_level || 0), 0) / rows.length * 100).toFixed(1) : '0.0'}%`} tone="amber" detail={`${historical.length} historical points`} />
            <MetricCard icon={<InventoryOutlinedIcon />} label="Pending drafts" value={formatNumber(rows.filter((row) => row.status === 'DRAFT').length)} tone="violet" detail="Awaiting review" />
          </Box>

          <Box className="forecast-workspace-grid">
            <Paper className="forecast-panel forecast-panel--wide" elevation={0}>
              <Box className="forecast-panel__header">
                <Box>
                  <Typography className="forecast-panel__title">Forecasted demand</Typography>
                  <Typography className="forecast-panel__subtitle">Predicted quantity by product</Typography>
                </Box>
                {filters.product_id && <Chip label={productMap[filters.product_id] || 'Filtered'} size="small" />}
              </Box>
              <Box className="forecast-chart">
                {forecastChart.length ? (
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={forecastChart} margin={{ top: 10, right: 12, left: -12, bottom: 12 }}>
                      <CartesianGrid stroke="#edf1ed" strokeDasharray="3 3" vertical={false} />
                      <XAxis dataKey="name" tick={{ fill: '#7d8a81', fontSize: 11 }} />
                      <YAxis tick={{ fill: '#7d8a81', fontSize: 11 }} />
                      <ChartTooltip />
                      <Bar dataKey="quantity" fill="#4d8a50" radius={[6, 6, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                ) : (
                  <Box className="forecast-chart__empty">No forecast values to chart</Box>
                )}
              </Box>
            </Paper>

            <Paper className="forecast-panel" elevation={0}>
              <Box className="forecast-panel__header">
                <Box>
                  <Typography className="forecast-panel__title">Model comparison</Typography>
                  <Typography className="forecast-panel__subtitle">Backtest accuracy by method</Typography>
                </Box>
              </Box>
              {modelChart.length ? (
                <Box className="forecast-chart">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={modelChart} layout="vertical" margin={{ top: 8, right: 18, left: 15, bottom: 8 }}>
                      <CartesianGrid stroke="#edf1ed" strokeDasharray="3 3" horizontal={false} />
                      <XAxis type="number" domain={[0, 100]} tick={{ fill: '#7d8a81', fontSize: 11 }} />
                      <YAxis type="category" dataKey="name" width={82} tick={{ fill: '#59685e', fontSize: 10 }} />
                      <ChartTooltip />
                      <Bar dataKey="accuracy" fill="#2873a6" radius={[0, 6, 6, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </Box>
              ) : (
                <Box className="forecast-panel__action-empty">
                  <Typography>Choose product and district, then compare model performance.</Typography>
                  <Button onClick={runBacktest} disabled={calculating}>Run backtest</Button>
                </Box>
              )}
            </Paper>
          </Box>

          {backtest?.sufficient_data && (
            <Paper className="forecast-backtest-summary" elevation={0}>
              <Box><Typography>Best model</Typography><strong>{backtest.best_model}</strong></Box>
              <Box><Typography>Accuracy</Typography><strong>{backtest.accuracy_percent}%</strong></Box>
              <Box><Typography>MAPE</Typography><strong>{backtest.mape}%</strong></Box>
              <Box><Typography>Confidence range</Typography><strong>{formatNumber(backtest.lower_bound)} – {formatNumber(backtest.upper_bound)}</strong></Box>
            </Paper>
          )}

          <Paper className="forecast-table-panel" elevation={0}>
            <Box className="forecast-panel__header">
              <Box>
                <Typography className="forecast-panel__title">Forecast register</Typography>
                <Typography className="forecast-panel__subtitle">{tableRows.length} result{tableRows.length === 1 ? '' : 's'} in the current view</Typography>
              </Box>
            </Box>
            <Box className="forecast-table-wrap">
              <DataTable columns={columns} rows={tableRows} loading={loading} onRowClick={openDetail} pageSize={10} />
            </Box>
            {selected && (
              <Box className="forecast-row-actions">
                <Typography>Selected forecast #{selected.id}</Typography>
                <Stack direction="row" spacing={1}>
                  <Tooltip title="Open details"><IconButton onClick={() => openDetail(selected)}><OpenInNewIcon /></IconButton></Tooltip>
                  <Tooltip title="Edit forecast"><IconButton onClick={() => openEdit(selected)}><EditOutlinedIcon /></IconButton></Tooltip>
                  {selected.status === 'DRAFT' && <Button size="small" onClick={() => approve(selected)}>Approve</Button>}
                  <Tooltip title="Delete forecast"><IconButton color="error" onClick={() => deleteForecast(selected)}><DeleteOutlineIcon /></IconButton></Tooltip>
                </Stack>
              </Box>
            )}
          </Paper>
        </>
      ) : (
        <Box className="forecast-workspace-grid">
          <Paper className="forecast-panel forecast-panel--wide" elevation={0}>
            <Box className="forecast-panel__header">
              <Box>
                <Typography className="forecast-panel__title">Historical demand trend</Typography>
                <Typography className="forecast-panel__subtitle">Purchased quantity and usage over time</Typography>
              </Box>
              <Chip label={`${historical.length} records`} size="small" />
            </Box>
            <Box className="forecast-chart forecast-chart--large">
              {historyChart.length ? (
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={historyChart} margin={{ top: 12, right: 18, left: -8, bottom: 12 }}>
                    <CartesianGrid stroke="#edf1ed" strokeDasharray="3 3" />
                    <XAxis dataKey="date" tick={{ fill: '#7d8a81', fontSize: 11 }} />
                    <YAxis tick={{ fill: '#7d8a81', fontSize: 11 }} />
                    <ChartTooltip />
                    <Line type="monotone" dataKey="purchased" name="Purchased" stroke="#2f7d36" strokeWidth={3} dot={{ r: 3 }} />
                    <Line type="monotone" dataKey="used" name="Used" stroke="#2873a6" strokeWidth={2} dot={false} />
                  </LineChart>
                </ResponsiveContainer>
              ) : (
                <Box className="forecast-chart__empty">Select a product or add historical demand data</Box>
              )}
            </Box>
          </Paper>

          <Paper className="forecast-panel" elevation={0}>
            <Box className="forecast-panel__header">
              <Box>
                <Typography className="forecast-panel__title">Historical register</Typography>
                <Typography className="forecast-panel__subtitle">Latest recorded demand observations</Typography>
              </Box>
              <Button size="small" startIcon={<AddIcon />} onClick={() => setHistoryOpen(true)}>Add</Button>
            </Box>
            <DataTable
              columns={[
                { id: 'record_date', label: 'Date', minWidth: 110, format: (v) => formatDate(v) },
                { id: 'quantity_purchased', label: 'Purchased', minWidth: 100, align: 'right', format: (v) => formatNumber(v) },
                { id: 'quantity_used', label: 'Used', minWidth: 100, align: 'right', format: (v) => formatNumber(v) },
              ]}
              rows={historical}
              loading={loading}
              pageSize={10}
            />
          </Paper>
        </Box>
      )}

      <Dialog open={createOpen} onClose={() => setCreateOpen(false)} maxWidth="md" fullWidth>
        <DialogTitle>Create Demand Forecast</DialogTitle>
        <DialogContent>
          <Box className="forecast-form-grid">
            <TextField select label="Product" value={form.product_id} onChange={(event) => setForm((current) => ({ ...current, product_id: event.target.value }))}>
              {products.map((item) => <MenuItem key={item.id} value={String(item.id)}>{item.name}</MenuItem>)}
            </TextField>
            <TextField select label="District" value={form.district_id} onChange={(event) => setForm((current) => ({ ...current, district_id: event.target.value }))}>
              {districts.map((item) => <MenuItem key={item.id} value={String(item.id)}>{item.name}</MenuItem>)}
            </TextField>
            <TextField select label="Season" value={form.season_id} onChange={(event) => setForm((current) => ({ ...current, season_id: event.target.value }))}>
              {seasons.map((item) => <MenuItem key={item.id} value={String(item.id)}>{item.name}</MenuItem>)}
            </TextField>
            <TextField select label="Forecast method" value={form.forecast_method} onChange={(event) => setForm((current) => ({ ...current, forecast_method: event.target.value }))}>
              {METHODS.map((method) => <MenuItem key={method} value={method}>{method}</MenuItem>)}
            </TextField>
            <TextField type="number" label="Predicted quantity" value={form.predicted_quantity} onChange={(event) => setForm((current) => ({ ...current, predicted_quantity: event.target.value }))} />
            <TextField type="number" inputProps={{ min: 0, max: 1, step: 0.05 }} label="Confidence (0–1)" value={form.confidence_level} onChange={(event) => setForm((current) => ({ ...current, confidence_level: event.target.value }))} />
            <TextField type="date" label="Forecast start" InputLabelProps={{ shrink: true }} value={form.forecast_start_date} onChange={(event) => setForm((current) => ({ ...current, forecast_start_date: event.target.value }))} />
            <TextField type="date" label="Forecast end" InputLabelProps={{ shrink: true }} value={form.forecast_end_date} onChange={(event) => setForm((current) => ({ ...current, forecast_end_date: event.target.value }))} />
            <TextField label="Weather assumption" value={form.assumption_weather} onChange={(event) => setForm((current) => ({ ...current, assumption_weather: event.target.value }))} />
            <TextField label="Supply assumption" value={form.assumption_supply} onChange={(event) => setForm((current) => ({ ...current, assumption_supply: event.target.value }))} />
            <TextField className="forecast-form-grid__full" multiline minRows={2} label="Notes" value={form.notes} onChange={(event) => setForm((current) => ({ ...current, notes: event.target.value }))} />
          </Box>
          {calculating && <LinearProgress sx={{ mt: 2 }} />}
        </DialogContent>
        <DialogActions>
          <Button onClick={runBacktest} disabled={calculating}>Compare Models</Button>
          <Button onClick={calculateForecast} disabled={calculating || !form.product_id}>Calculate</Button>
          <Button onClick={() => setCreateOpen(false)}>Cancel</Button>
          <Button
            className="forecast-primary-button"
            variant="contained"
            onClick={createForecast}
            disabled={!form.product_id || !form.district_id || !form.season_id || !form.predicted_quantity}
          >
            Create Draft
          </Button>
        </DialogActions>
      </Dialog>

      <Dialog open={historyOpen} onClose={() => setHistoryOpen(false)} maxWidth="sm" fullWidth>
        <DialogTitle>Add Historical Demand</DialogTitle>
        <DialogContent>
          <Box className="forecast-history-form">
            <TextField select label="Product" value={historyForm.product_id} onChange={(event) => setHistoryForm((current) => ({ ...current, product_id: event.target.value }))}>
              {products.map((item) => <MenuItem key={item.id} value={String(item.id)}>{item.name}</MenuItem>)}
            </TextField>
            <TextField select label="District" value={historyForm.district_id} onChange={(event) => setHistoryForm((current) => ({ ...current, district_id: event.target.value }))}>
              {districts.map((item) => <MenuItem key={item.id} value={String(item.id)}>{item.name}</MenuItem>)}
            </TextField>
            <TextField select label="Season" value={historyForm.season_id} onChange={(event) => setHistoryForm((current) => ({ ...current, season_id: event.target.value }))}>
              {seasons.map((item) => <MenuItem key={item.id} value={String(item.id)}>{item.name}</MenuItem>)}
            </TextField>
            <TextField type="date" label="Record date" InputLabelProps={{ shrink: true }} value={historyForm.record_date} onChange={(event) => setHistoryForm((current) => ({ ...current, record_date: event.target.value }))} />
            <TextField type="number" label="Quantity purchased" value={historyForm.quantity_purchased} onChange={(event) => setHistoryForm((current) => ({ ...current, quantity_purchased: event.target.value }))} />
            <TextField type="number" label="Quantity used" value={historyForm.quantity_used} onChange={(event) => setHistoryForm((current) => ({ ...current, quantity_used: event.target.value }))} />
          </Box>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setHistoryOpen(false)}>Cancel</Button>
          <Button
            variant="contained"
            onClick={addHistorical}
            disabled={!historyForm.product_id || !historyForm.district_id || !historyForm.season_id || !historyForm.quantity_purchased}
          >
            Save Record
          </Button>
        </DialogActions>
      </Dialog>

      <Dialog open={detailOpen} onClose={() => setDetailOpen(false)} maxWidth="sm" fullWidth>
        <DialogTitle>Forecast #{detail?.id || selected?.id}</DialogTitle>
        <DialogContent>
          {detail ? (
            <Box className="forecast-detail">
              <Box><Typography>Product</Typography><strong>{productMap[detail.product_id] || detail.product_id}</strong></Box>
              <Box><Typography>District</Typography><strong>{districtMap[detail.district_id] || detail.district_id}</strong></Box>
              <Box><Typography>Method</Typography><strong>{detail.forecast_method}</strong></Box>
              <Box><Typography>Status</Typography><StatusChip status={detail.status} /></Box>
              <Box><Typography>Predicted quantity</Typography><strong>{formatNumber(detail.predicted_quantity)}</strong></Box>
              <Box><Typography>Confidence</Typography><strong>{(Number(detail.confidence_level || 0) * 100).toFixed(1)}%</strong></Box>
              <Box><Typography>Period</Typography><strong>{formatDate(detail.forecast_start_date)} – {formatDate(detail.forecast_end_date)}</strong></Box>
              <Box className="forecast-detail__full"><Typography>Notes</Typography><strong>{detail.notes || 'No notes'}</strong></Box>
              {detail.assumptions?.length > 0 && (
                <Box className="forecast-detail__full">
                  <Typography>Assumptions</Typography>
                  {detail.assumptions.map((item) => <Chip key={item.id} label={`${item.assumption_key}: ${item.assumption_value}`} sx={{ mr: 0.5, mb: 0.5 }} />)}
                </Box>
              )}
            </Box>
          ) : <Skeleton variant="rectangular" height={220} />}
        </DialogContent>
        <DialogActions>
          {detail?.status === 'DRAFT' && <Button onClick={() => approve(detail)}>Approve</Button>}
          <Button onClick={() => setDetailOpen(false)}>Close</Button>
        </DialogActions>
      </Dialog>

      <Dialog open={editOpen} onClose={() => setEditOpen(false)} maxWidth="sm" fullWidth>
        <DialogTitle>Edit Forecast #{selected?.id}</DialogTitle>
        <DialogContent>
          <Box className="forecast-history-form">
            <TextField type="number" label="Predicted quantity" value={editForm.predicted_quantity} onChange={(event) => setEditForm((current) => ({ ...current, predicted_quantity: event.target.value }))} />
            <TextField type="number" inputProps={{ min: 0, max: 1, step: 0.05 }} label="Confidence (0–1)" value={editForm.confidence_level} onChange={(event) => setEditForm((current) => ({ ...current, confidence_level: event.target.value }))} />
            <TextField multiline minRows={3} label="Notes" value={editForm.notes} onChange={(event) => setEditForm((current) => ({ ...current, notes: event.target.value }))} />
          </Box>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setEditOpen(false)}>Cancel</Button>
          <Button variant="contained" onClick={saveEdit}>Save Changes</Button>
        </DialogActions>
      </Dialog>
    </Container>
  );
}
