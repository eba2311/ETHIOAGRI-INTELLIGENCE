/**
 * Dashboard Redux Slice
 * 
 * Manages dashboard state including metrics, charts, and real-time updates
 */

import { createSlice, createAsyncThunk } from '@reduxjs/toolkit';
import dashboardService from '../../services/dashboardService';

// Async thunks for fetching dashboard data
export const fetchExecutiveSummary = createAsyncThunk(
  'dashboard/fetchExecutiveSummary',
  async (_, { rejectWithValue }) => {
    try {
      const response = await dashboardService.getExecutiveSummary();
      return response;
    } catch (error) {
      return rejectWithValue(error.message);
    }
  }
);

export const fetchSalesTrend = createAsyncThunk(
  'dashboard/fetchSalesTrend',
  async (params, { rejectWithValue }) => {
    try {
      const response = await dashboardService.getSalesTrend(params);
      return response;
    } catch (error) {
      return rejectWithValue(error.message);
    }
  }
);

export const fetchRegionalPerformance = createAsyncThunk(
  'dashboard/fetchRegionalPerformance',
  async (_, { rejectWithValue }) => {
    try {
      const response = await dashboardService.getRegionalPerformance();
      return response;
    } catch (error) {
      return rejectWithValue(error.message);
    }
  }
);

export const fetchForecastingAccuracy = createAsyncThunk(
  'dashboard/fetchForecastingAccuracy',
  async (params, { rejectWithValue }) => {
    try {
      const response = await dashboardService.getForecastingAccuracy(params);
      return response;
    } catch (error) {
      return rejectWithValue(error.message);
    }
  }
);

export const fetchInventoryHealth = createAsyncThunk(
  'dashboard/fetchInventoryHealth',
  async (_, { rejectWithValue }) => {
    try {
      const response = await dashboardService.getInventoryHealth();
      return response;
    } catch (error) {
      return rejectWithValue(error.message);
    }
  }
);

export const fetchPurchasingSummary = createAsyncThunk(
  'dashboard/fetchPurchasingSummary',
  async (params, { rejectWithValue }) => {
    try {
      const response = await dashboardService.getPurchasingSummary(params);
      return response;
    } catch (error) {
      return rejectWithValue(error.message);
    }
  }
);

export const fetchFinancialSummary = createAsyncThunk(
  'dashboard/fetchFinancialSummary',
  async (params, { rejectWithValue }) => {
    try {
      const response = await dashboardService.getFinancialSummary(params);
      return response;
    } catch (error) {
      return rejectWithValue(error.message);
    }
  }
);

export const fetchGeographicSummary = createAsyncThunk(
  'dashboard/fetchGeographicSummary',
  async (_, { rejectWithValue }) => {
    try {
      const response = await dashboardService.getGeographicSummary();
      return response;
    } catch (error) {
      return rejectWithValue(error.message);
    }
  }
);

const initialState = {
  // Executive Dashboard
  executive: {
    summary: {},
    salesTrend: [],
    regionalPerformance: [],
    topProducts: [],
    supplierRatings: [],
    financialHealth: null,
    loading: false,
    error: null,
  },

  // Forecasting Dashboard
  forecasting: {
    accuracy: {},
    forecastVsActual: [],
    byProduct: [],
    confidenceIntervals: [],
    accuracyTrend: [],
    loading: false,
    error: null,
  },

  // Inventory Dashboard
  inventory: {
    health: {},
    abcAnalysis: null,
    stockLevels: [],
    expirationRisk: [],
    movementTrend: [],
    warehouseDistribution: [],
    loading: false,
    error: null,
  },

  // Purchasing Dashboard
  purchasing: {
    summary: {},
    spendingByCategory: [],
    supplierPerformance: [],
    poStatus: null,
    spendingTrend: [],
    leadTimeAnalysis: [],
    loading: false,
    error: null,
  },

  // Financial Dashboard
  financial: {
    summary: {},
    revenueVsExpense: [],
    expenseBreakdown: [],
    profitTrend: [],
    budgetVariance: [],
    cashFlowProjection: [],
    loading: false,
    error: null,
  },

  // Geographic Dashboard
  geographic: {
    summary: {},
    regionalHeatMap: [],
    regionalPerformance: [],
    districtBreakdown: [],
    salesDistribution: [],
    regionalTrends: [],
    loading: false,
    error: null,
  },

  // Global state
  refreshInterval: 30000, // 30 seconds
  lastUpdated: null,
  realTimeUpdates: true,
};

const dashboardSlice = createSlice({
  name: 'dashboard',
  initialState,

  reducers: {
    // Update real-time metrics
    updateMetric: (state, action) => {
      const { dashboard, metric, value } = action.payload;
      if (state[dashboard]) {
        state[dashboard][metric] = value;
        state.lastUpdated = new Date().toISOString();
      }
    },

    // Update multiple metrics
    updateMetrics: (state, action) => {
      const { dashboard, metrics } = action.payload;
      if (state[dashboard]) {
        Object.keys(metrics).forEach((key) => {
          state[dashboard][key] = metrics[key];
        });
        state.lastUpdated = new Date().toISOString();
      }
    },

    // Set refresh interval
    setRefreshInterval: (state, action) => {
      state.refreshInterval = action.payload;
    },

    // Toggle real-time updates
    toggleRealTimeUpdates: (state) => {
      state.realTimeUpdates = !state.realTimeUpdates;
    },

    // Reset dashboard state
    resetDashboard: (state, action) => {
      const dashboard = action.payload;
      state[dashboard] = initialState[dashboard];
    },
  },

  extraReducers: (builder) => {
    // Executive Summary
    builder
      .addCase(fetchExecutiveSummary.pending, (state) => {
        state.executive.loading = true;
        state.executive.error = null;
      })
      .addCase(fetchExecutiveSummary.fulfilled, (state, action) => {
        state.executive.loading = false;
        state.executive.summary = action.payload;
      })
      .addCase(fetchExecutiveSummary.rejected, (state, action) => {
        state.executive.loading = false;
        state.executive.error = action.payload;
      });

    // Sales Trend
    builder
      .addCase(fetchSalesTrend.pending, (state) => {
        state.executive.loading = true;
        state.executive.error = null;
      })
      .addCase(fetchSalesTrend.fulfilled, (state, action) => {
        state.executive.loading = false;
        state.executive.salesTrend = action.payload;
      })
      .addCase(fetchSalesTrend.rejected, (state, action) => {
        state.executive.loading = false;
        state.executive.error = action.payload;
      });

    // Regional Performance
    builder
      .addCase(fetchRegionalPerformance.pending, (state) => {
        state.executive.loading = true;
      })
      .addCase(fetchRegionalPerformance.fulfilled, (state, action) => {
        state.executive.loading = false;
        state.executive.regionalPerformance = action.payload;
      })
      .addCase(fetchRegionalPerformance.rejected, (state, action) => {
        state.executive.error = action.payload;
      });

    // Forecasting Accuracy
    builder
      .addCase(fetchForecastingAccuracy.pending, (state) => {
        state.forecasting.loading = true;
        state.forecasting.error = null;
      })
      .addCase(fetchForecastingAccuracy.fulfilled, (state, action) => {
        state.forecasting.loading = false;
        state.forecasting.accuracy = action.payload;
      })
      .addCase(fetchForecastingAccuracy.rejected, (state, action) => {
        state.forecasting.loading = false;
        state.forecasting.error = action.payload;
      });

    // Inventory Health
    builder
      .addCase(fetchInventoryHealth.pending, (state) => {
        state.inventory.loading = true;
      })
      .addCase(fetchInventoryHealth.fulfilled, (state, action) => {
        state.inventory.loading = false;
        state.inventory.health = action.payload;
      })
      .addCase(fetchInventoryHealth.rejected, (state, action) => {
        state.inventory.error = action.payload;
      });

    // Purchasing Summary
    builder
      .addCase(fetchPurchasingSummary.pending, (state) => {
        state.purchasing.loading = true;
      })
      .addCase(fetchPurchasingSummary.fulfilled, (state, action) => {
        state.purchasing.loading = false;
        state.purchasing.summary = action.payload;
      })
      .addCase(fetchPurchasingSummary.rejected, (state, action) => {
        state.purchasing.error = action.payload;
      });

    // Financial Summary
    builder
      .addCase(fetchFinancialSummary.pending, (state) => {
        state.financial.loading = true;
      })
      .addCase(fetchFinancialSummary.fulfilled, (state, action) => {
        state.financial.loading = false;
        state.financial.summary = action.payload;
      })
      .addCase(fetchFinancialSummary.rejected, (state, action) => {
        state.financial.error = action.payload;
      });

    // Geographic Summary
    builder
      .addCase(fetchGeographicSummary.pending, (state) => {
        state.geographic.loading = true;
      })
      .addCase(fetchGeographicSummary.fulfilled, (state, action) => {
        state.geographic.loading = false;
        state.geographic.summary = action.payload;
      })
      .addCase(fetchGeographicSummary.rejected, (state, action) => {
        state.geographic.error = action.payload;
      });
  },
});

export const {
  updateMetric,
  updateMetrics,
  setRefreshInterval,
  toggleRealTimeUpdates,
  resetDashboard,
} = dashboardSlice.actions;

export default dashboardSlice.reducer;
