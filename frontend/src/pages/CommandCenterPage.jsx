import React, { useCallback, useEffect, useMemo, useState } from 'react';
import {
  Alert,
  Box,
  Chip,
  Container,
  IconButton,
  LinearProgress,
  Paper,
  Skeleton,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Tooltip,
  Typography,
} from '@mui/material';
import RefreshIcon from '@mui/icons-material/Refresh';
import Inventory2OutlinedIcon from '@mui/icons-material/Inventory2Outlined';
import ShoppingCartOutlinedIcon from '@mui/icons-material/ShoppingCartOutlined';
import TrendingUpOutlinedIcon from '@mui/icons-material/TrendingUpOutlined';
import FactCheckOutlinedIcon from '@mui/icons-material/FactCheckOutlined';
import EastOutlinedIcon from '@mui/icons-material/EastOutlined';
import AgricultureOutlinedIcon from '@mui/icons-material/AgricultureOutlined';
import { useNavigate } from 'react-router-dom';

import api from '../services/api';
import './CommandCenterPage.css';

const number = (value) => new Intl.NumberFormat().format(Number(value || 0));

const MetricCard = ({ label, value, icon, tone, actionLabel, onAction }) => (
  <button className={`metric-card metric-card--${tone}`} type="button" onClick={onAction}>
    <span className="metric-card__top">
      <span className="metric-card__icon" aria-hidden="true">{icon}</span>
      {actionLabel && (
        <span className="metric-card__action">
          {actionLabel}<EastOutlinedIcon fontSize="inherit" />
        </span>
      )}
    </span>
    <span className="metric-card__value">{number(value)}</span>
    <span className="metric-card__label">{label}</span>
  </button>
);

const StatusChip = ({ value }) => {
  const normalized = String(value || '').toUpperCase();
  const tone = ['DRAFT', 'PENDING'].includes(normalized)
    ? 'amber'
    : ['SUBMITTED', 'APPROVED', 'CONFIRMED'].includes(normalized)
      ? 'green'
      : 'neutral';
  return <Chip className={`status-chip status-chip--${tone}`} label={normalized || 'UNKNOWN'} size="small" />;
};

const SimpleTable = ({ title, subtitle, headers, rows, emptyText, actionLabel, onAction }) => (
  <Paper className="ops-panel" elevation={0}>
    <Box className="ops-panel__header">
      <Box>
        <Typography className="ops-panel__title">{title}</Typography>
        {subtitle && <Typography className="ops-panel__subtitle">{subtitle}</Typography>}
      </Box>
      {actionLabel && (
        <button className="panel-link" type="button" onClick={onAction}>
          {actionLabel}<EastOutlinedIcon />
        </button>
      )}
    </Box>
    <TableContainer sx={{ overflowX: 'auto' }}>
      <Table className="ops-table" size="small">
        <TableHead>
          <TableRow>{headers.map((header) => <TableCell key={header}>{header}</TableCell>)}</TableRow>
        </TableHead>
        <TableBody>
          {rows.length === 0 ? (
            <TableRow><TableCell className="ops-table__empty" colSpan={headers.length}>{emptyText}</TableCell></TableRow>
          ) : rows.map((row, index) => (
            <TableRow className="ops-table__row" key={row.id || index}>
              {row.cells.map((cell, cellIndex) => <TableCell key={cellIndex}>{cell}</TableCell>)}
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </TableContainer>
  </Paper>
);

const CommandCenterPage = () => {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const navigate = useNavigate();

  const load = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const response = await api.get('/api/v1/dashboard/command-center');
      setData(response.data);
    } catch (err) {
      const status = err.response?.status;
      if (status >= 500) {
        try {
          await new Promise((resolve) => window.setTimeout(resolve, 500));
          const retry = await api.get('/api/v1/dashboard/command-center');
          setData(retry.data);
          setLoading(false);
          return;
        } catch (retryError) {
          setError(
            retryError.response?.data?.detail ||
            'The command center service is temporarily unavailable. Please retry in a moment.'
          );
        }
      } else {
        setError(err.response?.data?.detail || err.message || 'Unable to load command center');
      }
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { load(); }, [load]);

  const summary = data?.summary || {};
  const refreshedAt = data?.generated_at
    ? new Date(data.generated_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
    : null;

  const lowStockRows = (data?.low_stock || []).map((item) => ({
    id: item.stock_id,
    cells: [
      <Box key="product" className="product-cell">
        <span className="product-cell__mark"><Inventory2OutlinedIcon /></span>
        <span><strong>{item.product_name}</strong><small>Warehouse #{item.warehouse_id}</small></span>
      </Box>,
      <span key="qty" className="quantity-value quantity-value--danger">{number(item.quantity)}</span>,
      number(item.reorder_point),
      <strong key="suggested" className="suggested-value">{number(item.suggested_reorder)}</strong>,
    ],
  }));
  const purchaseRows = (data?.purchase_queue || []).map((item) => ({
    id: item.order_id,
    cells: [
      <strong key="order">{item.order_number}</strong>,
      item.supplier_name,
      <StatusChip key="status" value={item.status} />,
      <strong key="amount" className="amount-value">ETB {number(item.total_amount)}</strong>,
    ],
  }));
  const forecastRows = (data?.forecast_queue || []).map((item) => ({
    id: item.forecast_id,
    cells: [
      <strong key="product">{item.product_name}</strong>,
      <StatusChip key="status" value={item.status} />,
      number(item.predicted_quantity),
      <Box key="confidence" className="confidence-cell">
        <span>{number(item.confidence_level * 100)}%</span>
        <LinearProgress
          variant="determinate"
          value={Math.min(100, Number(item.confidence_level || 0) * 100)}
          className="confidence-bar"
        />
      </Box>,
    ],
  }));

  const priorityScore = useMemo(() => {
    const issues = Number(summary.low_stock_count || 0)
      + Number(summary.pending_purchase_orders || 0)
      + Number(summary.pending_forecasts || 0);
    return issues === 0 ? 100 : Math.max(18, 100 - issues * 2);
  }, [summary]);

  return (
    <Container className="command-center" maxWidth={false} disableGutters>
      {loading && <LinearProgress className="command-center__progress" />}

      <Box className="command-center__hero">
        <Box className="command-center__heading">
          <span className="command-center__eyebrow">
            <AgricultureOutlinedIcon /> ETHIOAGRI Operations
          </span>
          <Typography component="h1" variant="h4">
            Command Center
          </Typography>
          <Typography className="command-center__subtitle">
            Live priorities across inventory, purchasing, and forecasting
          </Typography>
        </Box>
        <Box className="command-center__controls">
          {refreshedAt && <span className="refresh-status">Updated {refreshedAt}</span>}
          <Tooltip title="Refresh live data">
            <span>
              <IconButton
                className="refresh-button"
                onClick={load}
                disabled={loading}
                aria-label="Refresh command center"
              >
                <RefreshIcon />
              </IconButton>
            </span>
          </Tooltip>
        </Box>
      </Box>

      {error && <Alert className="command-center__alert" severity="error">{error}</Alert>}

      {!data && loading ? (
        <Box className="command-center__loading">
          {[1, 2, 3, 4].map((item) => <Skeleton key={item} variant="rounded" height={150} />)}
        </Box>
      ) : (
        <>
          <Box className="metric-grid">
            <MetricCard
              label="Low-stock items"
              value={summary.low_stock_count}
              icon={<Inventory2OutlinedIcon />}
              tone="amber"
              actionLabel="Review"
              onAction={() => navigate('/dashboard/inventory')}
            />
            <MetricCard
              label="Purchase approvals"
              value={summary.pending_purchase_orders}
              icon={<ShoppingCartOutlinedIcon />}
              tone="blue"
              actionLabel="Review"
              onAction={() => navigate('/dashboard/purchasing')}
            />
            <MetricCard
              label="Forecast reviews"
              value={summary.pending_forecasts}
              icon={<TrendingUpOutlinedIcon />}
              tone="green"
              actionLabel="Review"
              onAction={() => navigate('/dashboard/forecasting')}
            />
            <MetricCard
              label="Audit events"
              value={summary.recent_audit_events}
              icon={<FactCheckOutlinedIcon />}
              tone="violet"
              actionLabel="View"
              onAction={() => navigate('/settings')}
            />
          </Box>

          <Box className="operations-grid">
            <SimpleTable
              title="Low-stock reorder queue"
              subtitle={`${lowStockRows.length} priority item${lowStockRows.length === 1 ? '' : 's'}`}
              headers={['Product', 'On hand', 'Reorder point', 'Suggested']}
              rows={lowStockRows}
              emptyText="No low-stock items"
              actionLabel="Inventory"
              onAction={() => navigate('/dashboard/inventory')}
            />
            <SimpleTable
              title="Purchase approval queue"
              subtitle="Orders awaiting operational action"
              headers={['Order', 'Supplier', 'Status', 'Amount']}
              rows={purchaseRows}
              emptyText="No pending purchase orders"
              actionLabel="Purchasing"
              onAction={() => navigate('/dashboard/purchasing')}
            />
            <Box className="operations-grid__forecast">
              <SimpleTable
                title="Forecast review queue"
                subtitle="Latest demand forecasts requiring review"
                headers={['Product', 'Status', 'Predicted', 'Confidence']}
                rows={forecastRows}
                emptyText="No pending forecasts"
                actionLabel="Forecasting"
                onAction={() => navigate('/dashboard/forecasting')}
              />
            </Box>
          </Box>

          <Paper className="health-strip" elevation={0}>
            <span className="health-strip__status"><span /> Operational health</span>
            <strong>{priorityScore}%</strong>
            <Box className="health-strip__progress">
              <LinearProgress variant="determinate" value={priorityScore} />
            </Box>
          </Paper>
        </>
      )}
    </Container>
  );
};

export default CommandCenterPage;
