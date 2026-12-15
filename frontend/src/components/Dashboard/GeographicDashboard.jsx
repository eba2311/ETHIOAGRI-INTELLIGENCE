/**
 * GeographicDashboard Component
 *
 * KPIs: Total Regions, Total Districts, Coverage %, Top Region
 * Charts:
 *  - Regional performance heat map
 *  - District breakdown table
 *  - Sales distribution pie chart
 */

import React, { useEffect, useCallback, useState } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import {
  Box,
  Grid,
  Paper,
  Typography,
  Container,
  IconButton,
  CircularProgress,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  Button,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  TextField,
} from '@mui/material';
import RefreshIcon from '@mui/icons-material/Refresh';

import {
  fetchGeographicSummary,
  fetchRegionalPerformance,
} from '../../store/slices/dashboardSlice';
import dashboardService from '../../services/dashboardService';

import KPICard from '../Widgets/KPICard';
import HeatMap from '../Charts/HeatMap';
import PieChart from '../Charts/PieChart';
import DataTable from '../Tables/DataTable';
import ErrorAlert from '../Common/ErrorAlert';
import { formatCurrency, formatPercent } from '../../utils/formatters';
import { CHART_COLORS } from '../../utils/constants';

const DISTRICT_COLUMNS = [
  { id: 'district_name', label: 'District', minWidth: 160 },
  { id: 'region_name', label: 'Region', minWidth: 130 },
  {
    id: 'total_revenue',
    label: 'Revenue',
    minWidth: 130,
    align: 'right',
    format: (v) => formatCurrency(v),
  },
  {
    id: 'num_orders',
    label: 'Orders',
    minWidth: 90,
    align: 'right',
    format: (v) => v?.toLocaleString() ?? '—',
  },
  {
    id: 'growth_percent',
    label: 'Growth',
    minWidth: 90,
    align: 'right',
    format: (v) => formatPercent(v),
  },
];

const KEBELE_COLUMNS = [
  { id: 'name', label: 'Ganda / Kebele', minWidth: 180 },
  { id: 'code', label: 'Code', minWidth: 100 },
  { id: 'name_om', label: 'Afaan Oromo', minWidth: 180 },
  {
    id: 'population_estimate',
    label: 'Population',
    minWidth: 120,
    align: 'right',
    format: (v) => v?.toLocaleString() ?? '—',
  },
];

const GeographicDashboard = () => {
  const dispatch = useDispatch();
  const geographic = useSelector((s) => s.dashboard.geographic);
  const executive = useSelector((s) => s.dashboard.executive);
  const settings = useSelector((s) => s.settings);

  const [districts, setDistricts] = useState([]);
  const [salesDist, setSalesDist] = useState([]);
  const [extraLoading, setExtraLoading] = useState(false);
  const [regions, setRegions] = useState([]);
  const [zones, setZones] = useState([]);
  const [kebeleDistricts, setKebeleDistricts] = useState([]);
  const [kebeles, setKebeles] = useState([]);
  const [selectedRegion, setSelectedRegion] = useState('');
  const [selectedZone, setSelectedZone] = useState('');
  const [selectedDistrict, setSelectedDistrict] = useState('');
  const [kebeleDialogOpen, setKebeleDialogOpen] = useState(false);
  const [kebeleSaving, setKebeleSaving] = useState(false);
  const [kebeleSaveError, setKebeleSaveError] = useState('');
  const [kebeleForm, setKebeleForm] = useState({
    name: '',
    code: '',
    name_om: '',
    name_am: '',
    population_estimate: '',
  });

  const loadAll = useCallback(async () => {
    setExtraLoading(true);
    dispatch(fetchGeographicSummary());
    dispatch(fetchRegionalPerformance());
    try {
      const dist = await dashboardService.getDistrictBreakdown({});
      setDistricts(Array.isArray(dist) ? dist : []);
      const regionData = await dashboardService.getRegions({ page_size: 100, is_active: true });
      setRegions(regionData?.items ?? []);
    } catch {
      // empty state
    } finally {
      setExtraLoading(false);
    }
  }, [dispatch]);

  // Build sales distribution pie from regional performance
  useEffect(() => {
    const regions = executive.regionalPerformance;
    if (!regions || !regions.length) return;
    setSalesDist(
      regions.map((r) => ({
        name: r.region_name,
        value: Number(r.total_revenue ?? 0),
      }))
    );
  }, [executive.regionalPerformance]);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  useEffect(() => {
    if (!settings.autoRefresh) return;
    const timer = setInterval(loadAll, settings.refreshInterval);
    return () => clearInterval(timer);
  }, [loadAll, settings.autoRefresh, settings.refreshInterval]);

  const handleRegionChange = async (event) => {
    const regionId = event.target.value;
    setSelectedRegion(regionId);
    setSelectedZone('');
    setSelectedDistrict('');
    setZones([]);
    setKebeleDistricts([]);
    setKebeles([]);
    if (!regionId) return;
    try {
      const zoneData = await dashboardService.getZones(regionId, {
        page_size: 100,
        is_active: true,
      });
      setZones(zoneData?.items ?? []);
    } catch {
      setZones([]);
    }
  };

  const handleZoneChange = async (event) => {
    const zoneId = event.target.value;
    setSelectedZone(zoneId);
    setSelectedDistrict('');
    setKebeles([]);
    if (!zoneId) {
      setKebeleDistricts([]);
      return;
    }
    try {
      const districtData = await dashboardService.getDistricts(selectedRegion, {
        page_size: 100,
        is_active: true,
      });
      const available = (districtData?.items ?? []).filter(
        (district) => String(district.zone_id) === String(zoneId)
      );
      setKebeleDistricts(available);
    } catch {
      setKebeleDistricts([]);
    }
  };

  const handleDistrictChange = async (event) => {
    const districtId = event.target.value;
    setSelectedDistrict(districtId);
    setKebeles([]);
    if (!districtId) return;
    try {
      const kebeleData = await dashboardService.getKebeles(districtId, {
        page_size: 100,
        is_active: true,
      });
      setKebeles(kebeleData?.items ?? []);
    } catch {
      setKebeles([]);
    }
  };

  const openKebeleDialog = () => {
    setKebeleForm({
      name: '',
      code: '',
      name_om: '',
      name_am: '',
      population_estimate: '',
    });
    setKebeleDialogOpen(true);
  };

  const saveKebele = async () => {
    if (!selectedDistrict || !kebeleForm.name.trim() || !kebeleForm.code.trim()) return;
    setKebeleSaving(true);
    setKebeleSaveError('');
    try {
      await dashboardService.createKebele({
        district_id: Number(selectedDistrict),
        name: kebeleForm.name.trim(),
        code: kebeleForm.code.trim(),
        name_om: kebeleForm.name_om.trim() || null,
        name_am: kebeleForm.name_am.trim() || null,
        population_estimate: kebeleForm.population_estimate
          ? Number(kebeleForm.population_estimate)
          : null,
      });
      const kebeleData = await dashboardService.getKebeles(selectedDistrict, {
        page_size: 100,
        is_active: true,
      });
      setKebeles(kebeleData?.items ?? []);
      setKebeleDialogOpen(false);
    } catch (error) {
      setKebeleSaveError(
        error?.response?.data?.detail ||
        error?.message ||
        'Could not save the ganda/kebele record.'
      );
    } finally {
      setKebeleSaving(false);
    }
  };

  const summary = geographic.summary || {};
  const regionalData = executive.regionalPerformance || [];
  const loading = geographic.loading || executive.loading || extraLoading;

  if (loading && !geographic.summary) {
    return (
      <Box display="flex" justifyContent="center" alignItems="center" minHeight={400}>
        <CircularProgress />
      </Box>
    );
  }

  const topRegion =
    regionalData.length > 0
      ? [...regionalData].sort(
          (a, b) => Number(b.total_revenue ?? 0) - Number(a.total_revenue ?? 0)
        )[0]?.region_name ?? '—'
      : '—';

  return (
    <Container maxWidth="lg" sx={{ py: 4 }}>
      <Box display="flex" justifyContent="space-between" alignItems="center" mb={4}>
        <Box>
          <Typography variant="h4" fontWeight={700}>
            Geographic Dashboard
          </Typography>
          <Typography variant="body2" color="text.secondary">
            Regional and district-level performance across Ethiopia
          </Typography>
        </Box>
        <IconButton onClick={loadAll} disabled={loading} title="Refresh">
          <RefreshIcon />
        </IconButton>
      </Box>

      {/* Administrative hierarchy: Region -> Aanaa/Zone -> Woreda/District -> Ganda/Kebele */}
      <Paper sx={{ p: 3, mb: 4 }}>
        <Typography variant="h6" gutterBottom>
          Administrative Location
        </Typography>
        <Grid container spacing={2}>
          <Grid item xs={12} sm={6} md={3}>
            <FormControl fullWidth size="small">
              <InputLabel>Region</InputLabel>
              <Select value={selectedRegion} label="Region" onChange={handleRegionChange}>
                {regions.map((region) => (
                  <MenuItem key={region.id} value={region.id}>{region.name}</MenuItem>
                ))}
              </Select>
            </FormControl>
          </Grid>
          <Grid item xs={12} sm={6} md={3}>
            <FormControl fullWidth size="small" disabled={!selectedRegion}>
              <InputLabel>Aanaa / Zone</InputLabel>
              <Select value={selectedZone} label="Aanaa / Zone" onChange={handleZoneChange}>
                {zones.map((zone) => (
                  <MenuItem key={zone.id} value={zone.id}>{zone.name}</MenuItem>
                ))}
              </Select>
            </FormControl>
          </Grid>
          <Grid item xs={12} sm={6} md={3}>
            <FormControl fullWidth size="small" disabled={!selectedZone}>
              <InputLabel>Woreda / District</InputLabel>
              <Select value={selectedDistrict} label="Woreda / District" onChange={handleDistrictChange}>
                {kebeleDistricts.map((district) => (
                  <MenuItem key={district.id} value={district.id}>{district.name}</MenuItem>
                ))}
              </Select>
            </FormControl>
          </Grid>
          <Grid item xs={12} sm={6} md={3}>
            <Box sx={{ height: '40px', display: 'flex', alignItems: 'center' }}>
              <Typography variant="body2" color="text.secondary">
                {selectedDistrict
                  ? `${kebeles.length} ganda/kebele record${kebeles.length === 1 ? '' : 's'}`
                  : 'Select a woreda to view ganda/kebeles'}
              </Typography>
            </Box>
          </Grid>
        </Grid>
      </Paper>

      {/* KPIs */}
      <Grid container spacing={3} mb={4}>
        <Grid item xs={12} sm={6} md={3}>
          <KPICard
            title="Total Regions"
            value={(summary.total_regions ?? regionalData.length).toLocaleString()}
            change="Active regions"
            changeType="neutral"
            icon="🗺️"
          />
        </Grid>
        <Grid item xs={12} sm={6} md={3}>
          <KPICard
            title="Total Districts"
            value={(summary.total_districts ?? districts.length).toLocaleString()}
            change="Coverage zones"
            changeType="neutral"
            icon="📍"
          />
        </Grid>
        <Grid item xs={12} sm={6} md={3}>
          <KPICard
            title="Coverage"
            value={formatPercent(summary.coverage_percent ?? 0)}
            change="Of target geography"
            changeType={
              (summary.coverage_percent ?? 0) >= 80 ? 'positive' : 'neutral'
            }
            icon="✅"
          />
        </Grid>
        <Grid item xs={12} sm={6} md={3}>
          <KPICard
            title="Top Region"
            value={topRegion}
            change="Highest revenue"
            changeType="positive"
            icon="🏆"
          />
        </Grid>
      </Grid>

      {/* Heat map + pie */}
      <Grid container spacing={3} mb={4}>
        <Grid item xs={12} md={7}>
          <Paper sx={{ p: 3 }}>
            <Typography variant="h6" gutterBottom>
              Regional Performance Heat Map
            </Typography>
            <HeatMap
              data={regionalData}
              nameKey="region_name"
              valueKey="total_revenue"
              height={300}
              colorScale="#388e3c"
              loading={executive.loading}
            />
          </Paper>
        </Grid>
        <Grid item xs={12} md={5}>
          <Paper sx={{ p: 3 }}>
            <Typography variant="h6" gutterBottom>
              Sales Distribution
            </Typography>
            <PieChart
              data={salesDist}
              nameKey="name"
              valueKey="value"
              colors={CHART_COLORS}
              height={300}
              loading={executive.loading}
            />
          </Paper>
        </Grid>
      </Grid>

      {/* District table */}
      <Grid container spacing={3}>
        <Grid item xs={12}>
          <Paper sx={{ p: 3 }}>
            <Typography variant="h6" gutterBottom>
              District Breakdown
            </Typography>
            <DataTable
              columns={DISTRICT_COLUMNS}
              rows={districts}
              loading={extraLoading}
            />
          </Paper>
        </Grid>
        <Grid item xs={12}>
          <Paper sx={{ p: 3 }}>
            <Box display="flex" justifyContent="space-between" alignItems="center" mb={1}>
              <Typography variant="h6">Ganda / Kebele Records</Typography>
              <Button
                variant="contained"
                size="small"
                disabled={!selectedDistrict}
                onClick={openKebeleDialog}
              >
                Add Ganda / Kebele
              </Button>
            </Box>
            <DataTable
              columns={KEBELE_COLUMNS}
              rows={kebeles}
              loading={extraLoading}
              emptyMessage="Select a woreda/district to load ganda or kebele records."
            />
          </Paper>
        </Grid>
      </Grid>
      <Dialog
        open={kebeleDialogOpen}
        onClose={() => !kebeleSaving && setKebeleDialogOpen(false)}
        fullWidth
        maxWidth="sm"
      >
        <DialogTitle>Add Ganda / Kebele</DialogTitle>
        <DialogContent sx={{ pt: 2 }}>
          {kebeleSaveError && (
            <ErrorAlert message={kebeleSaveError} />
          )}
          <Grid container spacing={2}>
            <Grid item xs={12} sm={6}>
              <TextField
                label="Name"
                fullWidth
                value={kebeleForm.name}
                onChange={(event) =>
                  setKebeleForm((current) => ({ ...current, name: event.target.value }))
                }
              />
            </Grid>
            <Grid item xs={12} sm={6}>
              <TextField
                label="Code"
                fullWidth
                value={kebeleForm.code}
                onChange={(event) =>
                  setKebeleForm((current) => ({ ...current, code: event.target.value }))
                }
              />
            </Grid>
            <Grid item xs={12} sm={6}>
              <TextField
                label="Afaan Oromo name"
                fullWidth
                value={kebeleForm.name_om}
                onChange={(event) =>
                  setKebeleForm((current) => ({ ...current, name_om: event.target.value }))
                }
              />
            </Grid>
            <Grid item xs={12} sm={6}>
              <TextField
                label="Amharic name"
                fullWidth
                value={kebeleForm.name_am}
                onChange={(event) =>
                  setKebeleForm((current) => ({ ...current, name_am: event.target.value }))
                }
              />
            </Grid>
            <Grid item xs={12}>
              <TextField
                label="Population estimate"
                type="number"
                fullWidth
                value={kebeleForm.population_estimate}
                onChange={(event) =>
                  setKebeleForm((current) => ({
                    ...current,
                    population_estimate: event.target.value,
                  }))
                }
              />
            </Grid>
          </Grid>
        </DialogContent>
        <DialogActions>
          <Button
            onClick={() => setKebeleDialogOpen(false)}
            disabled={kebeleSaving}
          >
            Cancel
          </Button>
          <Button
            variant="contained"
            onClick={saveKebele}
            disabled={
              kebeleSaving ||
              !kebeleForm.name.trim() ||
              !kebeleForm.code.trim()
            }
          >
            Save
          </Button>
        </DialogActions>
      </Dialog>
    </Container>
  );
};

export default GeographicDashboard;
