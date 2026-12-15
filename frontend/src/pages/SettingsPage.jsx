/**
 * SettingsPage Component
 *
 * Tabs:
 *  1. Profile    — display name, email (read-only)
 *  2. Preferences — theme, refresh interval, language, compact view
 *  3. Notifications — toggle email alerts, alert type checkboxes
 */

import React, { useState } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import {
  Box,
  Container,
  Typography,
  Tabs,
  Tab,
  Paper,
  Grid,
  TextField,
  FormControlLabel,
  Switch,
  Slider,
  Select,
  MenuItem,
  FormControl,
  InputLabel,
  Button,
  Divider,
  Checkbox,
  FormGroup,
  Alert,
  Snackbar,
  Avatar,
} from '@mui/material';
import SaveIcon from '@mui/icons-material/Save';
import PersonIcon from '@mui/icons-material/Person';
import TuneIcon from '@mui/icons-material/Tune';
import NotificationsIcon from '@mui/icons-material/Notifications';

import {
  setTheme,
  setLanguage,
  setRefreshInterval,
  toggleAutoRefresh,
  toggleNotifications,
  toggleCompactView,
} from '../store/slices/settingsSlice';
import { useTranslation } from '../i18n/I18nProvider';

const LANGUAGES = [
  { code: 'en', label: 'English' },
  { code: 'am', label: 'Amharic (አማርኛ)' },
  { code: 'om', label: 'Oromo (Afaan Oromoo)' },
  { code: 'ti', label: 'Tigrinya (ትግርኛ)' },
  { code: 'ar', label: 'Arabic (العربية)' },
];

const ALERT_TYPES = [
  { key: 'low_stock',    labelKey: 'alerts.lowStock' },
  { key: 'forecast',     labelKey: 'alerts.forecast' },
  { key: 'purchase',     labelKey: 'alerts.purchase' },
  { key: 'system',       labelKey: 'alerts.system' },
  { key: 'performance',  labelKey: 'alerts.performance' },
];

function TabPanel({ children, value, index }) {
  if (value !== index) return null;
  return <Box sx={{ pt: 3 }}>{children}</Box>;
}

const SettingsPage = () => {
  const dispatch = useDispatch();
  const settings = useSelector((s) => s.settings);
  const user = useSelector((s) => s.auth.user) ||
    JSON.parse(localStorage.getItem('user') || '{}');
  const { t, locale, setLocale } = useTranslation();

  const [tab, setTab] = useState(0);
  const [snackOpen, setSnackOpen] = useState(false);
  const [alertTypes, setAlertTypes] = useState({
    low_stock: true,
    forecast: true,
    purchase: true,
    system: true,
    performance: false,
  });

  // Local profile state (display only — not persisted to backend in this form)
  const [displayName, setDisplayName] = useState(user.full_name || user.username || '');

  const handleSave = () => {
    localStorage.setItem('ethioagri.settings', JSON.stringify({
      displayName,
      alertTypes,
      refreshInterval: settings.refreshInterval,
      compactView: settings.compactView,
      theme: settings.theme,
      language: locale,
    }));
    setSnackOpen(true);
  };

  const handleAlertTypeChange = (key) => {
    setAlertTypes((prev) => ({ ...prev, [key]: !prev[key] }));
  };

  const refreshSeconds = Math.round(settings.refreshInterval / 1000);

  return (
    <Container maxWidth="md" sx={{ py: 4 }}>
      <Box mb={3}>
        <Typography variant="h4" fontWeight={700}>
          {t('settings.title')}
        </Typography>
        <Typography variant="body2" color="text.secondary">
          {t('settings.subtitle')}
        </Typography>
      </Box>

      <Paper sx={{ p: 0 }}>
        <Tabs
          value={tab}
          onChange={(_, v) => setTab(v)}
          sx={{ px: 2, borderBottom: 1, borderColor: 'divider' }}
        >
          <Tab icon={<PersonIcon />} iconPosition="start" label={t('settings.profile')} />
          <Tab icon={<TuneIcon />} iconPosition="start" label={t('settings.preferences')} />
          <Tab icon={<NotificationsIcon />} iconPosition="start" label={t('settings.notifications')} />
        </Tabs>

        <Box sx={{ p: 3 }}>
          {/* ── Profile ── */}
          <TabPanel value={tab} index={0}>
            <Box display="flex" alignItems="center" gap={3} mb={4}>
              <Avatar sx={{ width: 72, height: 72, fontSize: 28, bgcolor: 'primary.main' }}>
                {(user.username || 'U').charAt(0).toUpperCase()}
              </Avatar>
              <Box>
                <Typography variant="h6" fontWeight={600}>
                  {user.full_name || user.username || 'Unknown User'}
                </Typography>
                <Typography variant="body2" color="text.secondary">
                  {user.role || 'User'}
                </Typography>
              </Box>
            </Box>

            <Grid container spacing={3}>
              <Grid item xs={12} sm={6}>
                <TextField
                  label="Display Name"
                  value={displayName}
                  onChange={(e) => setDisplayName(e.target.value)}
                  fullWidth
                />
              </Grid>
              <Grid item xs={12} sm={6}>
                <TextField
                  label="Email Address"
                  value={user.email || ''}
                  fullWidth
                  disabled
                  helperText="Contact admin to change email"
                />
              </Grid>
              <Grid item xs={12} sm={6}>
                <TextField
                  label="Username"
                  value={user.username || ''}
                  fullWidth
                  disabled
                />
              </Grid>
              <Grid item xs={12} sm={6}>
                <TextField
                  label="Role"
                  value={user.role || ''}
                  fullWidth
                  disabled
                />
              </Grid>
            </Grid>

            <Box mt={3}>
              <Button variant="contained" startIcon={<SaveIcon />} onClick={handleSave}>
                Save Profile
              </Button>
            </Box>
          </TabPanel>

          {/* ── Preferences ── */}
          <TabPanel value={tab} index={1}>
            <Grid container spacing={4}>
              {/* Theme */}
              <Grid item xs={12}>
                <Typography variant="subtitle1" fontWeight={600} gutterBottom>
                  {t('settings.appearance')}
                </Typography>
                <FormControlLabel
                  control={
                    <Switch
                      checked={settings.theme === 'dark'}
                      onChange={() =>
                        dispatch(setTheme(settings.theme === 'dark' ? 'light' : 'dark'))
                      }
                    />
                  }
                  label={t('settings.darkMode')}
                />
                <FormControlLabel
                  control={
                    <Switch
                      checked={settings.compactView}
                      onChange={() => dispatch(toggleCompactView())}
                    />
                  }
                  label={t('settings.compactView')}
                />
              </Grid>

              <Grid item xs={12}>
                <Divider />
              </Grid>

              {/* Language */}
              <Grid item xs={12} sm={6}>
                <Typography variant="subtitle1" fontWeight={600} gutterBottom>
                  {t('settings.language')}
                </Typography>
                <FormControl fullWidth>
                  <InputLabel>{t('settings.language')}</InputLabel>
                  <Select
                    value={locale}
                    label={t('settings.language')}
                    onChange={(e) => {
                      dispatch(setLanguage(e.target.value));
                      setLocale(e.target.value);
                    }}
                  >
                    {LANGUAGES.map((l) => (
                      <MenuItem key={l.code} value={l.code}>
                        {l.label}
                      </MenuItem>
                    ))}
                  </Select>
                </FormControl>
              </Grid>

              {/* Auto-refresh */}
              <Grid item xs={12}>
                <Divider />
              </Grid>

              <Grid item xs={12}>
                <Typography variant="subtitle1" fontWeight={600} gutterBottom>
                  {t('settings.dataRefresh')}
                </Typography>
                <FormControlLabel
                  control={
                    <Switch
                      checked={settings.autoRefresh}
                      onChange={() => dispatch(toggleAutoRefresh())}
                    />
                  }
                  label={t('settings.autoRefresh')}
                />
                {settings.autoRefresh && (
                  <Box mt={2} px={1}>
                    <Typography variant="body2" gutterBottom>
                      Refresh interval: <strong>{refreshSeconds}s</strong>
                    </Typography>
                    <Slider
                      value={refreshSeconds}
                      min={5}
                      max={300}
                      step={5}
                      marks={[
                        { value: 5, label: '5s' },
                        { value: 60, label: '60s' },
                        { value: 150, label: '2.5m' },
                        { value: 300, label: '5m' },
                      ]}
                      onChange={(_, v) => dispatch(setRefreshInterval(v * 1000))}
                      sx={{ maxWidth: 480 }}
                    />
                  </Box>
                )}
              </Grid>
            </Grid>

            <Box mt={4}>
              <Button variant="contained" startIcon={<SaveIcon />} onClick={handleSave}>
                Save Preferences
              </Button>
            </Box>
          </TabPanel>

          {/* ── Notifications ── */}
          <TabPanel value={tab} index={2}>
            <Grid container spacing={3}>
              <Grid item xs={12}>
                <Typography variant="subtitle1" fontWeight={600} gutterBottom>
                  In-App Notifications
                </Typography>
                <FormControlLabel
                  control={
                    <Switch
                      checked={settings.notifications}
                      onChange={() => dispatch(toggleNotifications())}
                    />
                  }
                  label="Enable in-app notifications"
                />
              </Grid>

              <Grid item xs={12}>
                <Divider />
              </Grid>

              <Grid item xs={12}>
                <Typography variant="subtitle1" fontWeight={600} gutterBottom>
                  {t('settings.alertTypes')}
                </Typography>
                <Typography variant="body2" color="text.secondary" mb={2}>
                  Choose which events trigger notifications.
                </Typography>
                <FormGroup>
                  {ALERT_TYPES.map(({ key, labelKey }) => (
                    <FormControlLabel
                      key={key}
                      control={
                        <Checkbox
                          checked={alertTypes[key]}
                          onChange={() => handleAlertTypeChange(key)}
                          disabled={!settings.notifications}
                        />
                      }
                      label={t(labelKey)}
                    />
                  ))}
                </FormGroup>
              </Grid>
            </Grid>

            <Box mt={4}>
              <Button variant="contained" startIcon={<SaveIcon />} onClick={handleSave}>
                Save Notification Settings
              </Button>
            </Box>
          </TabPanel>
        </Box>
      </Paper>

      {/* Saved snackbar */}
      <Snackbar
        open={snackOpen}
        autoHideDuration={3000}
        onClose={() => setSnackOpen(false)}
        anchorOrigin={{ vertical: 'bottom', horizontal: 'center' }}
      >
        <Alert onClose={() => setSnackOpen(false)} severity="success" sx={{ width: '100%' }}>
          {t('settings.saved')}
        </Alert>
      </Snackbar>
    </Container>
  );
};

export default SettingsPage;
