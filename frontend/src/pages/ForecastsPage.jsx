import React, { useCallback, useEffect, useState } from 'react';
import {
  Alert,
  Box,
  Button,
  Container,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  IconButton,
  MenuItem,
  Stack,
  TextField,
  Typography,
} from '@mui/material';
import AddIcon from '@mui/icons-material/Add';
import RefreshIcon from '@mui/icons-material/Refresh';

import api from '../services/api';
import DataTable from '../components/Tables/DataTable';
import { errorMessage, extractList, todayPlus } from '../utils/apiHelpers';

const COLUMNS = [
  { id: 'id', label: 'ID', minWidth: 70 },
  { id: 'product_id', label: 'Product', minWidth: 90 },
  { id: 'district_id', label: 'District', minWidth: 90 },
  { id: 'season_id', label: 'Season', minWidth: 90 },
  { id: 'forecast_method', label: 'Method', minWidth: 120 },
  { id: 'predicted_quantity', label: 'Predicted', minWidth: 110, align: 'right' },
  { id: 'status', label: 'Status', minWidth: 110 },
];

const METHODS = ['AUTO', 'SIMPLE_AVG', 'EXP_SMOOTH', 'WEIGHTED_AVG', 'LINEAR_REG', 'ARIMA'];

const ForecastsPage = () => {
  const [rows, setRows] = useState([]);
  const [products, setProducts] = useState([]);
  const [districts, setDistricts] = useState([]);
  const [seasons, setSeasons] = useState([]);
  const [selected, setSelected] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');
  const [open, setOpen] = useState(false);
  const [form, setForm] = useState({
    product_id: '',
    season_id: '',
    district_id: '',
    forecast_method: 'AUTO',
    predicted_quantity: '',
    confidence_level: 0.8,
    forecast_start_date: todayPlus(0),
    forecast_end_date: todayPlus(90),
    notes: '',
  });

  const load = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [forecastRes, productRes, districtRes, seasonRes] = await Promise.all([
        api.get('/api/v1/forecasts/', { params: { skip: 0, limit: 100 } }),
        api.get('/api/v1/products/', { params: { skip: 0, limit: 100 } }),
        api.get('/api/v1/geographic/districts/', { params: { page: 1, page_size: 100 } }),
        api.get('/api/v1/seasons/', { params: { page: 1, page_size: 100 } }),
      ]);
      setRows(extractList(forecastRes.data, ['forecasts']));
      setProducts(extractList(productRes.data, ['products']));
      setDistricts(extractList(districtRes.data, ['districts']));
      setSeasons(extractList(seasonRes.data, ['seasons']));
    } catch (err) {
      setError(errorMessage(err, 'Unable to load forecasts'));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { load(); }, [load]);

  const createForecast = async () => {
    setError('');
    try {
      await api.post('/api/v1/forecasts/', {
        ...form,
        product_id: Number(form.product_id),
        season_id: Number(form.season_id),
        district_id: Number(form.district_id),
        predicted_quantity: Number(form.predicted_quantity),
        confidence_level: Number(form.confidence_level),
      });
      setSuccess('Forecast created');
      setOpen(false);
      await load();
    } catch (err) {
      setError(errorMessage(err));
    }
  };

  const generateQuantity = async () => {
    if (!form.product_id) return;
    try {
      const res = await api.post('/api/v1/forecasts/methods/calculate/', null, {
        params: { product_id: Number(form.product_id), method: form.forecast_method },
      });
      const quantity = res.data?.predicted_quantity || res.data?.quantity || res.data?.forecast;
      if (quantity) setForm((f) => ({ ...f, predicted_quantity: quantity }));
      setSuccess('Calculated suggested quantity from historical data');
    } catch (err) {
      setError(errorMessage(err, 'Could not auto-calculate forecast'));
    }
  };

  const approve = async () => {
    if (!selected) return;
    try {
      await api.post(`/api/v1/forecasts/${selected.id}/approve/`, { approval_notes: 'Approved from UI' });
      setSuccess('Forecast approved');
      await load();
    } catch (err) {
      setError(errorMessage(err));
    }
  };

  return (
    <Container maxWidth="lg" sx={{ py: 4 }}>
      <Box display="flex" justifyContent="space-between" alignItems="center" mb={3} gap={2} flexWrap="wrap">
        <Box>
          <Typography variant="h4" fontWeight={700}>Demand Forecasts</Typography>
          <Typography variant="body2" color="text.secondary">
            Create, review, and approve district-level agricultural demand forecasts.
          </Typography>
        </Box>
        <Stack direction="row" spacing={1}>
          <IconButton onClick={load} disabled={loading}><RefreshIcon /></IconButton>
          <Button variant="contained" startIcon={<AddIcon />} onClick={() => setOpen(true)}>New Forecast</Button>
        </Stack>
      </Box>

      {error && <Alert severity="error" sx={{ mb: 2 }} onClose={() => setError('')}>{error}</Alert>}
      {success && <Alert severity="success" sx={{ mb: 2 }} onClose={() => setSuccess('')}>{success}</Alert>}

      <DataTable columns={COLUMNS} rows={rows} loading={loading} onRowClick={setSelected} />

      {selected && (
        <Box mt={2}>
          <Button variant="outlined" onClick={approve}>Approve selected forecast #{selected.id}</Button>
        </Box>
      )}

      <Dialog open={open} onClose={() => setOpen(false)} maxWidth="sm" fullWidth>
        <DialogTitle>Create Forecast</DialogTitle>
        <DialogContent>
          <TextField select margin="dense" fullWidth label="Product" value={form.product_id} onChange={(e) => setForm((f) => ({ ...f, product_id: e.target.value }))}>
            {products.map((p) => <MenuItem key={p.id} value={p.id}>{p.name}</MenuItem>)}
          </TextField>
          <TextField select margin="dense" fullWidth label="District" value={form.district_id} onChange={(e) => setForm((f) => ({ ...f, district_id: e.target.value }))}>
            {districts.map((d) => <MenuItem key={d.id} value={d.id}>{d.name}</MenuItem>)}
          </TextField>
          <TextField select margin="dense" fullWidth label="Season" value={form.season_id} onChange={(e) => setForm((f) => ({ ...f, season_id: e.target.value }))}>
            {seasons.map((s) => <MenuItem key={s.id} value={s.id}>{s.name}</MenuItem>)}
          </TextField>
          <TextField select margin="dense" fullWidth label="Method" value={form.forecast_method} onChange={(e) => setForm((f) => ({ ...f, forecast_method: e.target.value }))}>
            {METHODS.map((m) => <MenuItem key={m} value={m}>{m}</MenuItem>)}
          </TextField>
          <Stack direction="row" spacing={1} alignItems="center">
            <TextField margin="dense" fullWidth type="number" label="Predicted quantity" value={form.predicted_quantity} onChange={(e) => setForm((f) => ({ ...f, predicted_quantity: e.target.value }))} />
            <Button onClick={generateQuantity} sx={{ mt: 1 }}>Calculate</Button>
          </Stack>
          <TextField margin="dense" fullWidth type="number" label="Confidence (0-1)" value={form.confidence_level} onChange={(e) => setForm((f) => ({ ...f, confidence_level: e.target.value }))} />
          <TextField margin="dense" fullWidth type="date" label="Start" InputLabelProps={{ shrink: true }} value={form.forecast_start_date} onChange={(e) => setForm((f) => ({ ...f, forecast_start_date: e.target.value }))} />
          <TextField margin="dense" fullWidth type="date" label="End" InputLabelProps={{ shrink: true }} value={form.forecast_end_date} onChange={(e) => setForm((f) => ({ ...f, forecast_end_date: e.target.value }))} />
          <TextField margin="dense" fullWidth label="Notes" value={form.notes} onChange={(e) => setForm((f) => ({ ...f, notes: e.target.value }))} />
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setOpen(false)}>Cancel</Button>
          <Button variant="contained" onClick={createForecast} disabled={!form.product_id || !form.district_id || !form.season_id || !form.predicted_quantity}>Create</Button>
        </DialogActions>
      </Dialog>
    </Container>
  );
};

export default ForecastsPage;
