/**
 * Dashboard Service
 *
 * All dashboard data-fetching functions.
 * Each function returns the `data` field of the Axios response.
 */

import api from './api';

const dashboardService = {
  // ── Executive ────────────────────────────────────────────────────────────

  async getExecutiveSummary() {
    const res = await api.get('/api/v1/dashboard/executive-summary');
    return res.data;
  },

  /**
   * @param {{days?: number, interval?: string}} params
   */
  async getSalesTrend(params = {}) {
    const res = await api.get('/api/v1/dashboard/sales-trend', { params });
    return res.data;
  },

  async getRegionalPerformance() {
    const res = await api.get('/api/v1/dashboard/regional-performance');
    return res.data;
  },

  /**
   * @param {{limit?: number, period_days?: number}} params
   */
  async getTopProducts(params = {}) {
    const res = await api.get('/api/v1/dashboard/top-products', { params });
    return res.data;
  },

  // ── Forecasting ───────────────────────────────────────────────────────────

  /**
   * @param {{days?: number}} params
   */
  async getForecastingAccuracy(params = {}) {
    const res = await api.get('/api/v1/dashboard/forecasting-accuracy', { params });
    return res.data;
  },

  /**
   * @param {{days?: number, product_id?: number}} params
   */
  async getForecastVsActual(params = {}) {
    const res = await api.get('/api/v1/dashboard/forecast-vs-actual', { params });
    return res.data;
  },

  /**
   * @param {{product_ids?: number[], period_days?: number}} params
   */
  async getForecastByProduct(params = {}) {
    const res = await api.get('/api/v1/dashboard/forecast-by-product', { params });
    return res.data;
  },

  async getForecastAccuracyDetail(params = {}) {
    const res = await api.get('/api/v1/forecasts/accuracy-detail/', { params });
    return res.data;
  },

  async getForecastBacktest(params = {}) {
    const res = await api.get('/api/v1/forecasts/backtest/', { params });
    return res.data;
  },

  async getAvailableMLModels() {
    const res = await api.get('/api/v1/ml-forecast/models/available');
    return res.data;
  },

  async backtestMLForecast(params = {}) {
    const res = await api.post('/api/v1/ml-forecast/backtest', {
      product_ids: params.product_id ? [params.product_id] : null,
      district_ids: params.district_id ? [params.district_id] : null,
      random_state: 42,
      interval_z: 1.96,
      persist: false,
    });
    return res.data;
  },

  // ── Inventory ─────────────────────────────────────────────────────────────

  async getInventoryHealth() {
    const res = await api.get('/api/v1/dashboard/inventory-health');
    return res.data;
  },

  async getAbcAnalysis() {
    const res = await api.get('/api/v1/dashboard/abc-analysis');
    return res.data;
  },

  /**
   * @param {{warehouse_id?: number, category_id?: number}} params
   */
  async getStockLevels(params = {}) {
    const res = await api.get('/api/v1/dashboard/stock-levels', { params });
    return res.data;
  },

  // ── Purchasing ────────────────────────────────────────────────────────────

  /**
   * @param {{period_days?: number}} params
   */
  async getPurchasingSummary(params = {}) {
    const res = await api.get('/api/v1/dashboard/purchasing-summary', { params });
    return res.data;
  },

  /**
   * @param {{period_days?: number}} params
   */
  async getSupplierPerformance(params = {}) {
    const res = await api.get('/api/v1/dashboard/supplier-performance', { params });
    return res.data;
  },

  // ── Financial ─────────────────────────────────────────────────────────────

  /**
   * @param {{period?: string}} params  period: 'MONTHLY' | 'QUARTERLY' | 'YEARLY'
   */
  async getFinancialSummary(params = {}) {
    const res = await api.get('/api/v1/dashboard/financial-summary', { params });
    return res.data;
  },

  // ── Geographic ────────────────────────────────────────────────────────────

  async getGeographicSummary() {
    const res = await api.get('/api/v1/dashboard/geographic-summary');
    return res.data;
  },

  async getRegionalHeatMap() {
    const res = await api.get('/api/v1/dashboard/regional-heatmap');
    return res.data;
  },

  /**
   * @param {{region_id?: number}} params
   */
  async getDistrictBreakdown(params = {}) {
    const res = await api.get('/api/v1/dashboard/district-breakdown', { params });
    return res.data;
  },

  async getRegions(params = {}) {
    const res = await api.get('/api/v1/geographic/regions/', { params });
    return res.data;
  },

  async getZones(regionId, params = {}) {
    const res = await api.get(`/api/v1/geographic/regions/${regionId}/zones/`, { params });
    return res.data;
  },

  async getDistricts(regionId, params = {}) {
    const res = await api.get(`/api/v1/geographic/regions/${regionId}/districts/`, { params });
    return res.data;
  },

  async getKebeles(districtId, params = {}) {
    const res = await api.get(`/api/v1/geographic/districts/${districtId}/kebeles/`, { params });
    return res.data;
  },

  async createKebele(payload) {
    const res = await api.post('/api/v1/geographic/kebeles/', payload);
    return res.data;
  },

  async updateKebele(kebeleId, payload) {
    const res = await api.put(`/api/v1/geographic/kebeles/${kebeleId}/`, payload);
    return res.data;
  },

  async deleteKebele(kebeleId) {
    const res = await api.delete(`/api/v1/geographic/kebeles/${kebeleId}/`);
    return res.data;
  },
};

export default dashboardService;
