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
  Tab,
  Tabs,
  TextField,
  Typography,
} from '@mui/material';
import RefreshIcon from '@mui/icons-material/Refresh';

import api from '../services/api';
import DataTable from '../components/Tables/DataTable';
import { errorMessage, extractList } from '../utils/apiHelpers';

const STOCK_COLUMNS = [
  { id: 'product_name', label: 'Product', minWidth: 180 },
  { id: 'warehouse_id', label: 'Warehouse', minWidth: 110 },
  { id: 'quantity_in_stock', label: 'On hand', minWidth: 100, align: 'right' },
  { id: 'reorder_level', label: 'Reorder', minWidth: 100, align: 'right' },
  { id: 'status', label: 'Status', minWidth: 90 },
];

const WAREHOUSE_COLUMNS = [
  { id: 'name', label: 'Warehouse', minWidth: 180 },
  { id: 'code', label: 'Code', minWidth: 90 },
  { id: 'location', label: 'Location', minWidth: 160 },
  { id: 'capacity_tons', label: 'Capacity', minWidth: 110, align: 'right' },
];

const TX_COLUMNS = [
  { id: 'id', label: 'ID', minWidth: 70 },
  { id: 'product_id', label: 'Product', minWidth: 90 },
  { id: 'warehouse_id', label: 'Warehouse', minWidth: 110 },
  { id: 'transaction_type', label: 'Type', minWidth: 110 },
  { id: 'quantity', label: 'Qty', minWidth: 80, align: 'right' },
  { id: 'created_at', label: 'When', minWidth: 160 },
];

const InventoryOpsPage = () => {
  const [tab, setTab] = useState(0);
  const [stock, setStock] = useState([]);
  const [warehouses, setWarehouses] = useState([]);
  const [transactions, setTransactions] = useState([]);
  const [lowStock, setLowStock] = useState([]);
  const [products, setProducts] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');
  const [adjustOpen, setAdjustOpen] = useState(false);
  const [transferOpen, setTransferOpen] = useState(false);
  const [issueOpen, setIssueOpen] = useState(false);
  const [adjustForm, setAdjustForm] = useState({ stock_id: '', quantity_change: '', reason: 'Manual adjustment' });
  const [transferForm, setTransferForm] = useState({ product_id: '', from_warehouse_id: '', to_warehouse_id: '', quantity: '' });
  const [issueForm, setIssueForm] = useState({ product_id: '', warehouse_id: '', quantity: '', notes: '' });

  const load = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [stockRes, warehouseRes, txRes, reorderRes, productRes] = await Promise.all([
        api.get('/api/v1/dashboard/stock-levels', { params: { skip: 0, limit: 100 } }),
        api.get('/api/v1/inventory/warehouses/', { params: { skip: 0, limit: 100 } }),
        api.get('/api/v1/inventory/transactions/', { params: { skip: 0, limit: 100 } }),
        api.get('/api/v1/inventory/reorder-points/'),
        api.get('/api/v1/products/', { params: { skip: 0, limit: 100 } }),
      ]);
      setStock(extractList(stockRes.data));
      setWarehouses(extractList(warehouseRes.data, ['warehouses']));
      setTransactions(extractList(txRes.data, ['transactions']));
      setLowStock(extractList(reorderRes.data, ['items']));
      setProducts(extractList(productRes.data, ['products']));
    } catch (err) {
      setError(errorMessage(err, 'Unable to load inventory'));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { load(); }, [load]);

  const runAction = async (fn, message, close) => {
    setError('');
    try {
      await fn();
      setSuccess(message);
      if (close) close(false);
      await load();
    } catch (err) {
      setError(errorMessage(err));
    }
  };

  const rows = tab === 0 ? stock : tab === 1 ? warehouses : tab === 2 ? transactions : lowStock;
  const columns = tab === 0 ? STOCK_COLUMNS : tab === 1 ? WAREHOUSE_COLUMNS : tab === 2 ? TX_COLUMNS : STOCK_COLUMNS;

  return (
    <Container maxWidth="lg" sx={{ py: 4 }}>
      <Box display="flex" justifyContent="space-between" alignItems="center" mb={3} gap={2} flexWrap="wrap">
        <Box>
          <Typography variant="h4" fontWeight={700}>Inventory Control</Typography>
          <Typography variant="body2" color="text.secondary">
            Adjust stock, transfer between warehouses, and issue goods.
          </Typography>
        </Box>
        <Stack direction="row" spacing={1}>
          <IconButton onClick={load} disabled={loading}><RefreshIcon /></IconButton>
          <Button onClick={() => setAdjustOpen(true)}>Adjust</Button>
          <Button onClick={() => setTransferOpen(true)}>Transfer</Button>
          <Button variant="contained" onClick={() => setIssueOpen(true)}>Issue</Button>
        </Stack>
      </Box>

      {error && <Alert severity="error" sx={{ mb: 2 }} onClose={() => setError('')}>{error}</Alert>}
      {success && <Alert severity="success" sx={{ mb: 2 }} onClose={() => setSuccess('')}>{success}</Alert>}

      <Tabs value={tab} onChange={(_, value) => setTab(value)} sx={{ mb: 2 }} variant="scrollable">
        <Tab label="Stock" />
        <Tab label="Warehouses" />
        <Tab label="Transactions" />
        <Tab label="Reorder Alerts" />
      </Tabs>

      <DataTable columns={columns} rows={rows} loading={loading} />

      <Dialog open={adjustOpen} onClose={() => setAdjustOpen(false)} maxWidth="sm" fullWidth>
        <DialogTitle>Adjust Stock</DialogTitle>
        <DialogContent>
          <TextField select margin="dense" fullWidth label="Stock record" value={adjustForm.stock_id} onChange={(e) => setAdjustForm((f) => ({ ...f, stock_id: e.target.value }))}>
            {stock.map((s) => <MenuItem key={s.stock_id} value={s.stock_id}>{s.product_name} / WH {s.warehouse_id}</MenuItem>)}
          </TextField>
          <TextField margin="dense" fullWidth type="number" label="Quantity change (+/-)" value={adjustForm.quantity_change} onChange={(e) => setAdjustForm((f) => ({ ...f, quantity_change: e.target.value }))} />
          <TextField margin="dense" fullWidth label="Reason" value={adjustForm.reason} onChange={(e) => setAdjustForm((f) => ({ ...f, reason: e.target.value }))} />
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setAdjustOpen(false)}>Cancel</Button>
          <Button variant="contained" onClick={() => runAction(() => api.put(`/api/v1/inventory/stock/${adjustForm.stock_id}`, { quantity_change: Number(adjustForm.quantity_change), reason: adjustForm.reason }), 'Stock updated', setAdjustOpen)}>Save</Button>
        </DialogActions>
      </Dialog>

      <Dialog open={transferOpen} onClose={() => setTransferOpen(false)} maxWidth="sm" fullWidth>
        <DialogTitle>Transfer Stock</DialogTitle>
        <DialogContent>
          <TextField select margin="dense" fullWidth label="Product" value={transferForm.product_id} onChange={(e) => setTransferForm((f) => ({ ...f, product_id: e.target.value }))}>
            {products.map((p) => <MenuItem key={p.id} value={p.id}>{p.name}</MenuItem>)}
          </TextField>
          <TextField select margin="dense" fullWidth label="From warehouse" value={transferForm.from_warehouse_id} onChange={(e) => setTransferForm((f) => ({ ...f, from_warehouse_id: e.target.value }))}>
            {warehouses.map((w) => <MenuItem key={w.id} value={w.id}>{w.name}</MenuItem>)}
          </TextField>
          <TextField select margin="dense" fullWidth label="To warehouse" value={transferForm.to_warehouse_id} onChange={(e) => setTransferForm((f) => ({ ...f, to_warehouse_id: e.target.value }))}>
            {warehouses.map((w) => <MenuItem key={w.id} value={w.id}>{w.name}</MenuItem>)}
          </TextField>
          <TextField margin="dense" fullWidth type="number" label="Quantity" value={transferForm.quantity} onChange={(e) => setTransferForm((f) => ({ ...f, quantity: e.target.value }))} />
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setTransferOpen(false)}>Cancel</Button>
          <Button variant="contained" onClick={() => runAction(() => api.post('/api/v1/inventory/transfer/', { product_id: Number(transferForm.product_id), from_warehouse_id: Number(transferForm.from_warehouse_id), to_warehouse_id: Number(transferForm.to_warehouse_id), quantity: Number(transferForm.quantity) }), 'Transfer complete', setTransferOpen)}>Transfer</Button>
        </DialogActions>
      </Dialog>

      <Dialog open={issueOpen} onClose={() => setIssueOpen(false)} maxWidth="sm" fullWidth>
        <DialogTitle>Issue Stock</DialogTitle>
        <DialogContent>
          <TextField select margin="dense" fullWidth label="Product" value={issueForm.product_id} onChange={(e) => setIssueForm((f) => ({ ...f, product_id: e.target.value }))}>
            {products.map((p) => <MenuItem key={p.id} value={p.id}>{p.name}</MenuItem>)}
          </TextField>
          <TextField select margin="dense" fullWidth label="Warehouse" value={issueForm.warehouse_id} onChange={(e) => setIssueForm((f) => ({ ...f, warehouse_id: e.target.value }))}>
            {warehouses.map((w) => <MenuItem key={w.id} value={w.id}>{w.name}</MenuItem>)}
          </TextField>
          <TextField margin="dense" fullWidth type="number" label="Quantity" value={issueForm.quantity} onChange={(e) => setIssueForm((f) => ({ ...f, quantity: e.target.value }))} />
          <TextField margin="dense" fullWidth label="Notes" value={issueForm.notes} onChange={(e) => setIssueForm((f) => ({ ...f, notes: e.target.value }))} />
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setIssueOpen(false)}>Cancel</Button>
          <Button variant="contained" onClick={() => runAction(() => api.post('/api/v1/inventory/issue/', { product_id: Number(issueForm.product_id), warehouse_id: Number(issueForm.warehouse_id), transaction_type: 'OUT', quantity: Number(issueForm.quantity), notes: issueForm.notes || undefined }), 'Stock issued', setIssueOpen)}>Issue</Button>
        </DialogActions>
      </Dialog>
    </Container>
  );
};

export default InventoryOpsPage;
