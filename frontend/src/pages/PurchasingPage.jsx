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
import AddIcon from '@mui/icons-material/Add';
import RefreshIcon from '@mui/icons-material/Refresh';

import api from '../services/api';
import DataTable from '../components/Tables/DataTable';
import { errorMessage, extractList, todayPlus } from '../utils/apiHelpers';

const ORDER_COLUMNS = [
  { id: 'order_number', label: 'Order', minWidth: 140 },
  { id: 'supplier_id', label: 'Supplier ID', minWidth: 100 },
  { id: 'status', label: 'Status', minWidth: 110 },
  { id: 'payment_status', label: 'Payment', minWidth: 110 },
  { id: 'total_amount', label: 'Amount', minWidth: 110, align: 'right' },
  { id: 'expected_delivery_date', label: 'Expected', minWidth: 120 },
];

const SUPPLIER_COLUMNS = [
  { id: 'name', label: 'Supplier', minWidth: 180 },
  { id: 'code', label: 'Code', minWidth: 90 },
  { id: 'contact_person', label: 'Contact', minWidth: 140 },
  { id: 'phone_number', label: 'Phone', minWidth: 120 },
  { id: 'rating', label: 'Rating', minWidth: 80 },
  { id: 'is_active', label: 'Active', minWidth: 80 },
];

const PurchasingPage = () => {
  const [tab, setTab] = useState(0);
  const [orders, setOrders] = useState([]);
  const [suppliers, setSuppliers] = useState([]);
  const [products, setProducts] = useState([]);
  const [districts, setDistricts] = useState([]);
  const [seasons, setSeasons] = useState([]);
  const [selectedOrder, setSelectedOrder] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');
  const [orderOpen, setOrderOpen] = useState(false);
  const [supplierOpen, setSupplierOpen] = useState(false);
  const [itemOpen, setItemOpen] = useState(false);
  const [orderForm, setOrderForm] = useState({
    supplier_id: '',
    district_id: '',
    season_id: '',
    expected_delivery_date: todayPlus(21),
    notes: '',
  });
  const [supplierForm, setSupplierForm] = useState({
    name: '',
    code: '',
    contact_person: '',
    email: '',
    phone_number: '',
    city: '',
  });
  const [itemForm, setItemForm] = useState({ product_id: '', quantity_ordered: '', unit_price: '' });

  const load = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [orderRes, supplierRes, productRes, districtRes, seasonRes] = await Promise.all([
        api.get('/api/v1/purchasing/orders/', { params: { skip: 0, limit: 100 } }),
        api.get('/api/v1/purchasing/suppliers/', { params: { skip: 0, limit: 100 } }),
        api.get('/api/v1/products/', { params: { skip: 0, limit: 100 } }),
        api.get('/api/v1/geographic/districts/', { params: { page: 1, page_size: 100 } }),
        api.get('/api/v1/seasons/', { params: { page: 1, page_size: 100 } }),
      ]);
      setOrders(extractList(orderRes.data, ['orders']));
      setSuppliers(extractList(supplierRes.data, ['suppliers']));
      setProducts(extractList(productRes.data, ['products']));
      setDistricts(extractList(districtRes.data, ['districts']));
      setSeasons(extractList(seasonRes.data, ['seasons']));
    } catch (err) {
      setError(errorMessage(err, 'Unable to load purchasing data'));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const runAction = async (fn, message) => {
    setError('');
    try {
      await fn();
      setSuccess(message);
      await load();
    } catch (err) {
      setError(errorMessage(err));
    }
  };

  const createSupplier = () =>
    runAction(
      () => api.post('/api/v1/purchasing/suppliers/', { ...supplierForm, is_active: true, rating: 3 }),
      'Supplier created'
    ).then(() => setSupplierOpen(false));

  const createOrder = () =>
    runAction(
      () =>
        api.post('/api/v1/purchasing/orders/', {
          supplier_id: Number(orderForm.supplier_id),
          district_id: Number(orderForm.district_id),
          season_id: Number(orderForm.season_id),
          expected_delivery_date: orderForm.expected_delivery_date,
          notes: orderForm.notes || undefined,
        }),
      'Purchase order created'
    ).then(() => setOrderOpen(false));

  const addItem = () =>
    runAction(
      () =>
        api.post(`/api/v1/purchasing/orders/${selectedOrder.id}/items/`, {
          product_id: Number(itemForm.product_id),
          quantity_ordered: Number(itemForm.quantity_ordered),
          unit_price: Number(itemForm.unit_price),
        }),
      'Item added to order'
    ).then(() => setItemOpen(false));

  return (
    <Container maxWidth="lg" sx={{ py: 4 }}>
      <Box display="flex" justifyContent="space-between" alignItems="center" mb={3} gap={2} flexWrap="wrap">
        <Box>
          <Typography variant="h4" fontWeight={700}>Purchasing</Typography>
          <Typography variant="body2" color="text.secondary">
            Manage suppliers, create orders, and move them through approval and receiving.
          </Typography>
        </Box>
        <Stack direction="row" spacing={1}>
          <IconButton onClick={load} disabled={loading}><RefreshIcon /></IconButton>
          {tab === 0 ? (
            <Button variant="contained" startIcon={<AddIcon />} onClick={() => setOrderOpen(true)}>New Order</Button>
          ) : (
            <Button variant="contained" startIcon={<AddIcon />} onClick={() => setSupplierOpen(true)}>New Supplier</Button>
          )}
        </Stack>
      </Box>

      {error && <Alert severity="error" sx={{ mb: 2 }} onClose={() => setError('')}>{error}</Alert>}
      {success && <Alert severity="success" sx={{ mb: 2 }} onClose={() => setSuccess('')}>{success}</Alert>}

      <Tabs value={tab} onChange={(_, value) => setTab(value)} sx={{ mb: 2 }}>
        <Tab label="Purchase Orders" />
        <Tab label="Suppliers" />
      </Tabs>

      {tab === 0 ? (
        <>
          <DataTable
            columns={ORDER_COLUMNS}
            rows={orders}
            loading={loading}
            onRowClick={setSelectedOrder}
          />
          {selectedOrder && (
            <Box mt={2} display="flex" gap={1} flexWrap="wrap">
              <Typography variant="body2" sx={{ mr: 2, alignSelf: 'center' }}>
                Selected: {selectedOrder.order_number || `#${selectedOrder.id}`} ({selectedOrder.status})
              </Typography>
              <Button size="small" onClick={() => setItemOpen(true)}>Add Item</Button>
              <Button size="small" onClick={() => runAction(() => api.post(`/api/v1/purchasing/orders/${selectedOrder.id}/submit/`), 'Order submitted')}>Submit</Button>
              <Button size="small" onClick={() => runAction(() => api.post(`/api/v1/purchasing/orders/${selectedOrder.id}/confirm/`), 'Order confirmed')}>Confirm</Button>
              <Button size="small" onClick={() => runAction(() => api.post(`/api/v1/purchasing/orders/${selectedOrder.id}/receive/`), 'Order marked received')}>Mark Received</Button>
              <Button size="small" onClick={() => runAction(() => api.post(`/api/v1/inventory/receive-order/${selectedOrder.id}`), 'Stock received into inventory')}>Receive to Inventory</Button>
              <Button size="small" onClick={() => runAction(() => api.post(`/api/v1/purchasing/orders/${selectedOrder.id}/complete/`), 'Order completed')}>Complete</Button>
            </Box>
          )}
        </>
      ) : (
        <DataTable columns={SUPPLIER_COLUMNS} rows={suppliers} loading={loading} />
      )}

      <Dialog open={orderOpen} onClose={() => setOrderOpen(false)} maxWidth="sm" fullWidth>
        <DialogTitle>Create Purchase Order</DialogTitle>
        <DialogContent>
          <TextField select margin="dense" fullWidth label="Supplier" value={orderForm.supplier_id} onChange={(e) => setOrderForm((f) => ({ ...f, supplier_id: e.target.value }))}>
            {suppliers.map((s) => <MenuItem key={s.id} value={s.id}>{s.name}</MenuItem>)}
          </TextField>
          <TextField select margin="dense" fullWidth label="District" value={orderForm.district_id} onChange={(e) => setOrderForm((f) => ({ ...f, district_id: e.target.value }))}>
            {districts.map((d) => <MenuItem key={d.id} value={d.id}>{d.name}</MenuItem>)}
          </TextField>
          <TextField select margin="dense" fullWidth label="Season" value={orderForm.season_id} onChange={(e) => setOrderForm((f) => ({ ...f, season_id: e.target.value }))}>
            {seasons.map((s) => <MenuItem key={s.id} value={s.id}>{s.name}</MenuItem>)}
          </TextField>
          <TextField margin="dense" fullWidth type="date" label="Expected delivery" InputLabelProps={{ shrink: true }} value={orderForm.expected_delivery_date} onChange={(e) => setOrderForm((f) => ({ ...f, expected_delivery_date: e.target.value }))} />
          <TextField margin="dense" fullWidth label="Notes" value={orderForm.notes} onChange={(e) => setOrderForm((f) => ({ ...f, notes: e.target.value }))} />
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setOrderOpen(false)}>Cancel</Button>
          <Button variant="contained" onClick={createOrder} disabled={!orderForm.supplier_id || !orderForm.district_id || !orderForm.season_id}>Create</Button>
        </DialogActions>
      </Dialog>

      <Dialog open={supplierOpen} onClose={() => setSupplierOpen(false)} maxWidth="sm" fullWidth>
        <DialogTitle>Create Supplier</DialogTitle>
        <DialogContent>
          {['name', 'code', 'contact_person', 'email', 'phone_number', 'city'].map((field) => (
            <TextField key={field} margin="dense" fullWidth label={field.replace('_', ' ')} value={supplierForm[field]} onChange={(e) => setSupplierForm((f) => ({ ...f, [field]: e.target.value }))} />
          ))}
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setSupplierOpen(false)}>Cancel</Button>
          <Button variant="contained" onClick={createSupplier} disabled={!supplierForm.name || !supplierForm.code}>Save</Button>
        </DialogActions>
      </Dialog>

      <Dialog open={itemOpen} onClose={() => setItemOpen(false)} maxWidth="sm" fullWidth>
        <DialogTitle>Add Order Item</DialogTitle>
        <DialogContent>
          <TextField select margin="dense" fullWidth label="Product" value={itemForm.product_id} onChange={(e) => setItemForm((f) => ({ ...f, product_id: e.target.value }))}>
            {products.map((p) => <MenuItem key={p.id} value={p.id}>{p.name}</MenuItem>)}
          </TextField>
          <TextField margin="dense" fullWidth type="number" label="Quantity" value={itemForm.quantity_ordered} onChange={(e) => setItemForm((f) => ({ ...f, quantity_ordered: e.target.value }))} />
          <TextField margin="dense" fullWidth type="number" label="Unit price" value={itemForm.unit_price} onChange={(e) => setItemForm((f) => ({ ...f, unit_price: e.target.value }))} />
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setItemOpen(false)}>Cancel</Button>
          <Button variant="contained" onClick={addItem} disabled={!itemForm.product_id || !itemForm.quantity_ordered || !itemForm.unit_price}>Add</Button>
        </DialogActions>
      </Dialog>
    </Container>
  );
};

export default PurchasingPage;
