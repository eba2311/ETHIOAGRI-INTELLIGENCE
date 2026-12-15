/**
 * ReportsPage Component
 *
 * Lists saved reports in a DataTable.
 * "Generate Report" button opens a modal with template selector + filter form.
 * "Export" button calls the reporting export endpoint.
 */

import React, { useState, useEffect, useCallback } from 'react';
import {
  Box,
  Container,
  Typography,
  Button,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  TextField,
  MenuItem,
  Select,
  FormControl,
  InputLabel,
  Grid,
  Chip,
  IconButton,
  Tooltip,
  CircularProgress,
  Alert,
} from '@mui/material';
import AddIcon from '@mui/icons-material/Add';
import DownloadIcon from '@mui/icons-material/Download';
import RefreshIcon from '@mui/icons-material/Refresh';

import api from '../services/api';
import DataTable from '../components/Tables/DataTable';
import { formatDate, formatDuration } from '../utils/formatters';
import { REPORT_CATEGORIES, REPORT_TYPES, EXPORT_FORMATS } from '../utils/constants';

const STATUS_COLORS = {
  completed: 'success',
  pending:   'warning',
  failed:    'error',
  running:   'info',
};

const REPORT_COLUMNS = [
  { id: 'name', label: 'Report Name', minWidth: 200 },
  {
    id: 'category',
    label: 'Category',
    minWidth: 120,
    format: (v) => <Chip label={v} size="small" />,
  },
  { id: 'report_type', label: 'Type', minWidth: 110 },
  {
    id: 'status',
    label: 'Status',
    minWidth: 100,
    format: (v) => (
      <Chip label={v} color={STATUS_COLORS[v?.toLowerCase()] || 'default'} size="small" />
    ),
  },
  {
    id: 'generation_time_seconds',
    label: 'Gen Time',
    minWidth: 100,
    align: 'right',
    format: (v) => (v != null ? formatDuration(v) : '—'),
  },
  {
    id: 'created_at',
    label: 'Created',
    minWidth: 130,
    format: (v) => formatDate(v, 'medium'),
  },
];

const DEFAULT_FORM = {
  name: '',
  category: REPORT_CATEGORIES.SALES,
  report_type: REPORT_TYPES.SUMMARY,
  start_date: '',
  end_date: '',
  export_format: EXPORT_FORMATS.CSV,
};

const ReportsPage = () => {
  const [reports, setReports] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [modalOpen, setModalOpen] = useState(false);
  const [form, setForm] = useState(DEFAULT_FORM);
  const [generating, setGenerating] = useState(false);
  const [formError, setFormError] = useState('');
  const [templates, setTemplates] = useState([]);

  const loadReports = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const res = await api.get('/api/v1/reports/');
      setReports(Array.isArray(res.data) ? res.data : res.data?.items ?? []);
      const templatesResponse = await api.get('/api/v1/reports/templates/');
      setTemplates(Array.isArray(templatesResponse.data) ? templatesResponse.data : []);
    } catch (err) {
      setError(err.response?.data?.detail || err.message || 'Failed to load reports');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadReports();
  }, [loadReports]);

  const handleFormChange = (e) => {
    const { name, value } = e.target;
    setForm((prev) => ({ ...prev, [name]: value }));
    setFormError('');
  };

  const handleGenerate = async () => {
    if (!form.name.trim()) {
      setFormError('Report name is required');
      return;
    }
    setGenerating(true);
    setFormError('');
    try {
      const matchingTemplate = templates.find(
        (template) => template.category?.toLowerCase() === form.category
      );
      if (!matchingTemplate) {
        throw new Error('No report template is available for this category');
      }
      await api.post('/api/v1/reports/generate/', {
        template_id: matchingTemplate.id,
        filters: {
          start_date: form.start_date || undefined,
          end_date: form.end_date || undefined,
        },
      });
      setModalOpen(false);
      setForm(DEFAULT_FORM);
      await loadReports();
    } catch (err) {
      setFormError(
        err.response?.data?.detail || err.message || 'Failed to generate report'
      );
    } finally {
      setGenerating(false);
    }
  };

  const handleExport = async (row) => {
    try {
      const res = await api.post(`/api/v1/reports/${row.id}/export/`, {
        report_id: row.id,
        format: row.export_format || EXPORT_FORMATS.CSV,
      }, {
        responseType: 'blob',
      });
      const url = window.URL.createObjectURL(new Blob([res.data]));
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', `${row.name || 'report'}.${row.export_format || 'csv'}`);
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
    } catch (err) {
      alert(err.response?.data?.detail || 'Export failed');
    }
  };

  const columnsWithActions = [
    ...REPORT_COLUMNS,
    {
      id: 'id',
      label: 'Actions',
      minWidth: 80,
      align: 'center',
      format: (_, row) => (
        <Tooltip title="Export">
          <IconButton size="small" onClick={(e) => { e.stopPropagation(); handleExport(row); }}>
            <DownloadIcon fontSize="small" />
          </IconButton>
        </Tooltip>
      ),
    },
  ];

  return (
    <Container maxWidth="lg" sx={{ py: 4 }}>
      {/* Header */}
      <Box display="flex" justifyContent="space-between" alignItems="center" mb={3}>
        <Box>
          <Typography variant="h4" fontWeight={700}>
            Reports
          </Typography>
          <Typography variant="body2" color="text.secondary">
            Generate, view, and export business intelligence reports
          </Typography>
        </Box>
        <Box display="flex" gap={1}>
          <Tooltip title="Refresh">
            <IconButton onClick={loadReports} disabled={loading}>
              <RefreshIcon />
            </IconButton>
          </Tooltip>
          <Button
            variant="contained"
            startIcon={<AddIcon />}
            onClick={() => setModalOpen(true)}
          >
            Generate Report
          </Button>
        </Box>
      </Box>

      {/* Error */}
      {error && (
        <Alert severity="error" sx={{ mb: 2 }} onClose={() => setError('')}>
          {error}
        </Alert>
      )}

      {/* Reports table */}
      <DataTable columns={columnsWithActions} rows={reports} loading={loading} />

      {/* Generate Report Modal */}
      <Dialog
        open={modalOpen}
        onClose={() => { setModalOpen(false); setFormError(''); }}
        maxWidth="sm"
        fullWidth
      >
        <DialogTitle>Generate New Report</DialogTitle>
        <DialogContent dividers>
          {formError && (
            <Alert severity="error" sx={{ mb: 2 }}>
              {formError}
            </Alert>
          )}
          <Grid container spacing={2}>
            <Grid item xs={12}>
              <TextField
                name="name"
                label="Report Name"
                value={form.name}
                onChange={handleFormChange}
                fullWidth
                required
                error={Boolean(formError && !form.name.trim())}
              />
            </Grid>
            <Grid item xs={12} sm={6}>
              <FormControl fullWidth>
                <InputLabel>Category</InputLabel>
                <Select
                  name="category"
                  value={form.category}
                  label="Category"
                  onChange={handleFormChange}
                >
                  {Object.values(REPORT_CATEGORIES).map((c) => (
                    <MenuItem key={c} value={c}>
                      {c.charAt(0).toUpperCase() + c.slice(1)}
                    </MenuItem>
                  ))}
                </Select>
              </FormControl>
            </Grid>
            <Grid item xs={12} sm={6}>
              <FormControl fullWidth>
                <InputLabel>Report Type</InputLabel>
                <Select
                  name="report_type"
                  value={form.report_type}
                  label="Report Type"
                  onChange={handleFormChange}
                >
                  {Object.values(REPORT_TYPES).map((t) => (
                    <MenuItem key={t} value={t}>
                      {t.charAt(0).toUpperCase() + t.slice(1)}
                    </MenuItem>
                  ))}
                </Select>
              </FormControl>
            </Grid>
            <Grid item xs={12} sm={6}>
              <TextField
                name="start_date"
                label="Start Date"
                type="date"
                value={form.start_date}
                onChange={handleFormChange}
                fullWidth
                InputLabelProps={{ shrink: true }}
              />
            </Grid>
            <Grid item xs={12} sm={6}>
              <TextField
                name="end_date"
                label="End Date"
                type="date"
                value={form.end_date}
                onChange={handleFormChange}
                fullWidth
                InputLabelProps={{ shrink: true }}
              />
            </Grid>
            <Grid item xs={12} sm={6}>
              <FormControl fullWidth>
                <InputLabel>Export Format</InputLabel>
                <Select
                  name="export_format"
                  value={form.export_format}
                  label="Export Format"
                  onChange={handleFormChange}
                >
                  {Object.values(EXPORT_FORMATS).map((f) => (
                    <MenuItem key={f} value={f}>
                      {f.toUpperCase()}
                    </MenuItem>
                  ))}
                </Select>
              </FormControl>
            </Grid>
          </Grid>
        </DialogContent>
        <DialogActions sx={{ p: 2 }}>
          <Button
            onClick={() => { setModalOpen(false); setFormError(''); }}
            disabled={generating}
          >
            Cancel
          </Button>
          <Button variant="contained" onClick={handleGenerate} disabled={generating}>
            {generating ? <CircularProgress size={18} color="inherit" /> : 'Generate'}
          </Button>
        </DialogActions>
      </Dialog>
    </Container>
  );
};

export default ReportsPage;
