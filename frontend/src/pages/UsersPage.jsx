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
  TextField,
  Typography,
} from '@mui/material';
import AddIcon from '@mui/icons-material/Add';
import RefreshIcon from '@mui/icons-material/Refresh';

import api from '../services/api';
import DataTable from '../components/Tables/DataTable';
import { errorMessage, extractList } from '../utils/apiHelpers';

const COLUMNS = [
  { id: 'email', label: 'Email', minWidth: 200 },
  { id: 'first_name', label: 'First name', minWidth: 120 },
  { id: 'last_name', label: 'Last name', minWidth: 120 },
  { id: 'is_active', label: 'Active', minWidth: 80 },
  { id: 'is_verified', label: 'Verified', minWidth: 90 },
];

const UsersPage = () => {
  const [rows, setRows] = useState([]);
  const [selected, setSelected] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');
  const [open, setOpen] = useState(false);
  const [form, setForm] = useState({
    email: '',
    first_name: '',
    last_name: '',
    phone_number: '',
    password: '',
  });

  const load = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const res = await api.get('/api/v1/users/', { params: { page: 1, page_size: 50 } });
      setRows(extractList(res.data, ['users']));
    } catch (err) {
      setError(errorMessage(err, 'Admin access is required to manage users'));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { load(); }, [load]);

  const createUser = async () => {
    setError('');
    try {
      await api.post('/api/v1/users/', {
        ...form,
        send_invitation: false,
        is_active: true,
      });
      setSuccess('User created and activated');
      setOpen(false);
      setForm({ email: '', first_name: '', last_name: '', phone_number: '', password: '' });
      await load();
    } catch (err) {
      setError(errorMessage(err));
    }
  };

  const toggleActive = async (active) => {
    if (!selected) return;
    try {
      await api.patch(`/api/v1/users/${selected.id}/status`, {
        is_active: active,
        reason: active ? 'Activated from UI' : 'Deactivated from UI',
      });
      setSuccess(active ? 'User activated' : 'User deactivated');
      await load();
    } catch (err) {
      setError(errorMessage(err));
    }
  };

  return (
    <Container maxWidth="lg" sx={{ py: 4 }}>
      <Box display="flex" justifyContent="space-between" alignItems="center" mb={3} gap={2} flexWrap="wrap">
        <Box>
          <Typography variant="h4" fontWeight={700}>Users & Access</Typography>
          <Typography variant="body2" color="text.secondary">
            Create operators, activate accounts, and keep access under control.
          </Typography>
        </Box>
        <Box>
          <IconButton onClick={load} disabled={loading}><RefreshIcon /></IconButton>
          <Button variant="contained" startIcon={<AddIcon />} onClick={() => setOpen(true)}>New User</Button>
        </Box>
      </Box>

      {error && <Alert severity="error" sx={{ mb: 2 }} onClose={() => setError('')}>{error}</Alert>}
      {success && <Alert severity="success" sx={{ mb: 2 }} onClose={() => setSuccess('')}>{success}</Alert>}

      <DataTable columns={COLUMNS} rows={rows} loading={loading} onRowClick={setSelected} />

      {selected && (
        <Box mt={2} display="flex" gap={1}>
          <Button onClick={() => toggleActive(true)}>Activate {selected.email}</Button>
          <Button color="warning" onClick={() => toggleActive(false)}>Deactivate</Button>
        </Box>
      )}

      <Dialog open={open} onClose={() => setOpen(false)} maxWidth="sm" fullWidth>
        <DialogTitle>Create User</DialogTitle>
        <DialogContent>
          <TextField margin="dense" fullWidth label="Email" value={form.email} onChange={(e) => setForm((f) => ({ ...f, email: e.target.value }))} />
          <TextField margin="dense" fullWidth label="First name" value={form.first_name} onChange={(e) => setForm((f) => ({ ...f, first_name: e.target.value }))} />
          <TextField margin="dense" fullWidth label="Last name" value={form.last_name} onChange={(e) => setForm((f) => ({ ...f, last_name: e.target.value }))} />
          <TextField margin="dense" fullWidth label="Phone" value={form.phone_number} onChange={(e) => setForm((f) => ({ ...f, phone_number: e.target.value }))} />
          <TextField margin="dense" fullWidth type="password" label="Initial password" helperText="Minimum 8 characters. Account is activated immediately." value={form.password} onChange={(e) => setForm((f) => ({ ...f, password: e.target.value }))} />
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setOpen(false)}>Cancel</Button>
          <Button variant="contained" onClick={createUser} disabled={!form.email || !form.first_name || !form.last_name || form.password.length < 8}>Create</Button>
        </DialogActions>
      </Dialog>
    </Container>
  );
};

export default UsersPage;
