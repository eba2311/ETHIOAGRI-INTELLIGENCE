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
  Tab,
  Tabs,
  TextField,
  Tooltip,
  Typography,
} from '@mui/material';
import RefreshIcon from '@mui/icons-material/Refresh';
import AddIcon from '@mui/icons-material/Add';

import api from '../services/api';
import DataTable from '../components/Tables/DataTable';

const TABS = [
  { key: 'geography', label: 'Geography' },
  { key: 'products', label: 'Products' },
  { key: 'seasons', label: 'Seasons' },
  { key: 'inventory', label: 'Inventory' },
];

const TABLE_COLUMNS = {
  geography: [
    { id: 'name', label: 'Region', minWidth: 180 },
    { id: 'code', label: 'Code', minWidth: 90 },
    { id: 'name_am', label: 'Amharic Name', minWidth: 160 },
    { id: 'population_estimate', label: 'Population', minWidth: 120, align: 'right' },
  ],
  products: [
    { id: 'name', label: 'Product', minWidth: 200 },
    { id: 'code', label: 'Code', minWidth: 100 },
    { id: 'is_active', label: 'Active', minWidth: 80 },
  ],
  seasons: [
    { id: 'name', label: 'Season', minWidth: 180 },
    { id: 'code', label: 'Code', minWidth: 100 },
    { id: 'year', label: 'Year', minWidth: 80 },
    { id: 'status', label: 'Status', minWidth: 100 },
  ],
  inventory: [
    { id: 'name', label: 'Warehouse', minWidth: 220 },
    { id: 'code', label: 'Code', minWidth: 100 },
    { id: 'location', label: 'Location', minWidth: 180 },
    { id: 'capacity_tons', label: 'Capacity (tons)', minWidth: 140, align: 'right' },
  ],
};

const API_PATHS = {
  geography: '/api/v1/geographic/regions/?page=1&page_size=100',
  products: '/api/v1/products/?skip=0&limit=100',
  seasons: '/api/v1/seasons/?page=1&page_size=100',
  inventory: '/api/v1/inventory/warehouses/?skip=0&limit=100',
};

const extractRows = (key, data) => {
  if (Array.isArray(data)) return data;
  if (key === 'geography') return data?.items || data?.regions || [];
  if (key === 'products') return data?.items || data?.products || [];
  if (key === 'seasons') return data?.items || data?.seasons || [];
  if (key === 'inventory') return data?.items || data?.warehouses || [];
  return [];
};

const OperationsPage = () => {
  const [tab, setTab] = useState('geography');
  const [rows, setRows] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [createOpen, setCreateOpen] = useState(false);
  const [createForm, setCreateForm] = useState({});
  const [saving, setSaving] = useState(false);

  const loadRows = useCallback(async (key = tab) => {
    setLoading(true);
    setError('');
    try {
      const response = await api.get(API_PATHS[key]);
      setRows(extractRows(key, response.data));
    } catch (err) {
      setRows([]);
      setError(err.response?.data?.detail || err.message || 'Unable to load operational data');
    } finally {
      setLoading(false);
    }
  }, [tab]);

  useEffect(() => {
    loadRows(tab);
  }, [tab, loadRows]);

  const handleTabChange = (_, next) => {
    setTab(TABS[next].key);
  };

  const tabIndex = TABS.findIndex((item) => item.key === tab);

  const openCreate = () => {
    if (tab === 'geography') {
      setCreateForm({ name: '', code: '', name_am: '', population_estimate: '' });
    } else if (tab === 'products') {
      setCreateForm({ name: '', code: '', category_id: '', unit_of_measure_id: '', description: '' });
    } else if (tab === 'seasons') {
      setCreateForm({
        name: '',
        code: '',
        year: new Date().getFullYear(),
        season_number: 1,
        start_date: '',
        end_date: '',
        purchasing_period_start: '',
        purchasing_period_end: '',
        forecast_deadline_date: '',
      });
    } else {
      setCreateForm({ name: '', code: '', location: '', capacity_tons: '' });
    }
    setCreateOpen(true);
  };

  const handleCreateField = (event) => {
    setCreateForm((current) => ({
      ...current,
      [event.target.name]: event.target.value,
    }));
  };

  const handleCreate = async () => {
    setSaving(true);
    setError('');
    try {
      let path;
      let payload = { ...createForm };
      if (tab === 'geography') {
        path = '/api/v1/geographic/regions/';
        payload.population_estimate = payload.population_estimate ? Number(payload.population_estimate) : undefined;
      } else if (tab === 'products') {
        const categories = await api.get('/api/v1/products/categories/?skip=0&limit=100');
        const units = await api.get('/api/v1/products/units/?skip=0&limit=100');
        const categoryRows = categories.data?.items || categories.data || [];
        const unitRows = units.data?.items || units.data || [];
        if (!categoryRows.length || !unitRows.length) throw new Error('Create a product category and unit of measure first');
        path = '/api/v1/products/';
        payload.category_id = categoryRows[0].id;
        payload.unit_of_measure_id = unitRows[0].id;
        payload.is_active = true;
      } else if (tab === 'seasons') {
        path = '/api/v1/seasons/';
        payload.year = Number(payload.year);
        payload.season_number = Number(payload.season_number);
      } else {
        path = '/api/v1/inventory/warehouses/';
        payload.capacity_tons = Number(payload.capacity_tons);
        payload.is_active = true;
      }
      await api.post(path, payload);
      setCreateOpen(false);
      await loadRows(tab);
    } catch (err) {
      setError(err.response?.data?.detail || err.message || 'Unable to create record');
    } finally {
      setSaving(false);
    }
  };

  return (
    <Container maxWidth="lg" sx={{ py: 4 }}>
      <Box display="flex" justifyContent="space-between" alignItems="center" mb={3}>
        <Box>
          <Typography variant="h4" fontWeight={700}>
            Operations
          </Typography>
          <Typography variant="body2" color="text.secondary">
            Review and refresh core reference and operational data
          </Typography>
        </Box>
        <Tooltip title="Refresh">
          <IconButton onClick={() => loadRows(tab)} disabled={loading}>
            <RefreshIcon />
          </IconButton>
        </Tooltip>
        <Button
          variant="contained"
          startIcon={<AddIcon />}
          onClick={openCreate}
        >
          Add {TABS[tabIndex]?.label || 'Record'}
        </Button>
      </Box>

      {error && (
        <Alert severity="error" sx={{ mb: 2 }} onClose={() => setError('')}>
          {error}
        </Alert>
      )}

      <Tabs
        value={tabIndex}
        onChange={handleTabChange}
        sx={{ mb: 2 }}
        variant="scrollable"
        allowScrollButtonsMobile
      >
        {TABS.map((item) => (
          <Tab key={item.key} label={item.label} />
        ))}
      </Tabs>

      <DataTable
        columns={TABLE_COLUMNS[tab]}
        rows={rows}
        loading={loading}
      />

      <Dialog open={createOpen} onClose={() => setCreateOpen(false)} maxWidth="sm" fullWidth>
        <DialogTitle>Add {TABS[tabIndex]?.label || 'Record'}</DialogTitle>
        <DialogContent sx={{ pt: 2 }}>
          <TextField
            margin="dense"
            label="Name"
            name="name"
            value={createForm.name || ''}
            onChange={handleCreateField}
            fullWidth
          />
          <TextField
            margin="dense"
            label="Code"
            name="code"
            value={createForm.code || ''}
            onChange={handleCreateField}
            fullWidth
          />
          {tab === 'geography' && (
            <>
              <TextField margin="dense" label="Amharic Name" name="name_am" value={createForm.name_am || ''} onChange={handleCreateField} fullWidth />
              <TextField margin="dense" label="Population Estimate" name="population_estimate" type="number" value={createForm.population_estimate || ''} onChange={handleCreateField} fullWidth />
            </>
          )}
          {tab === 'products' && (
            <TextField margin="dense" label="Description" name="description" value={createForm.description || ''} onChange={handleCreateField} fullWidth multiline rows={3} />
          )}
          {tab === 'seasons' && (
            <>
              <TextField margin="dense" label="Year" name="year" type="number" value={createForm.year || ''} onChange={handleCreateField} fullWidth />
              <TextField margin="dense" label="Season Number" name="season_number" type="number" value={createForm.season_number || ''} onChange={handleCreateField} fullWidth />
              <TextField margin="dense" label="Start Date" name="start_date" type="date" value={createForm.start_date || ''} onChange={handleCreateField} fullWidth InputLabelProps={{ shrink: true }} />
              <TextField margin="dense" label="End Date" name="end_date" type="date" value={createForm.end_date || ''} onChange={handleCreateField} fullWidth InputLabelProps={{ shrink: true }} />
              <TextField margin="dense" label="Purchasing Period Start" name="purchasing_period_start" type="date" value={createForm.purchasing_period_start || ''} onChange={handleCreateField} fullWidth InputLabelProps={{ shrink: true }} />
              <TextField margin="dense" label="Purchasing Period End" name="purchasing_period_end" type="date" value={createForm.purchasing_period_end || ''} onChange={handleCreateField} fullWidth InputLabelProps={{ shrink: true }} />
              <TextField margin="dense" label="Forecast Deadline" name="forecast_deadline_date" type="date" value={createForm.forecast_deadline_date || ''} onChange={handleCreateField} fullWidth InputLabelProps={{ shrink: true }} />
            </>
          )}
          {tab === 'inventory' && (
            <>
              <TextField margin="dense" label="Location" name="location" value={createForm.location || ''} onChange={handleCreateField} fullWidth />
              <TextField margin="dense" label="Capacity (tons)" name="capacity_tons" type="number" value={createForm.capacity_tons || ''} onChange={handleCreateField} fullWidth />
            </>
          )}
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setCreateOpen(false)}>Cancel</Button>
          <Button variant="contained" onClick={handleCreate} disabled={saving || !createForm.name || !createForm.code}>
            {saving ? 'Saving...' : 'Save'}
          </Button>
        </DialogActions>
      </Dialog>
    </Container>
  );
};

export default OperationsPage;
