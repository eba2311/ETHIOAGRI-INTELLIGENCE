/**
 * Application-wide constants
 */

export const API_BASE_URL = 'http://localhost:8000';
export const WS_URL = 'ws://localhost:8000/ws';

// ── Dashboard types ───────────────────────────────────────────────────────────

export const DASHBOARD_TYPES = [
  'executive',
  'forecasting',
  'inventory',
  'purchasing',
  'financial',
  'geographic',
];

// ── Chart colours (10 accessible hex values) ─────────────────────────────────

export const CHART_COLORS = [
  '#1976d2', // primary blue
  '#388e3c', // agriculture green
  '#f57c00', // orange
  '#7b1fa2', // purple
  '#d32f2f', // red
  '#0097a7', // cyan
  '#fbc02d', // yellow
  '#5d4037', // brown
  '#455a64', // blue-grey
  '#00796b', // teal
];

// ── Date formats ──────────────────────────────────────────────────────────────

export const DATE_FORMATS = {
  SHORT: 'short',
  MEDIUM: 'medium',
  LONG: 'long',
  ISO: 'iso',
};

// ── Report categories ─────────────────────────────────────────────────────────

export const REPORT_CATEGORIES = {
  SALES: 'sales',
  INVENTORY: 'inventory',
  PURCHASING: 'purchasing',
  FINANCIAL: 'financial',
  GEOGRAPHIC: 'geographic',
  FORECASTING: 'forecasting',
};

// ── Report types ──────────────────────────────────────────────────────────────

export const REPORT_TYPES = {
  SUMMARY: 'summary',
  DETAILED: 'detailed',
  TREND: 'trend',
  COMPARISON: 'comparison',
};

// ── Export formats ────────────────────────────────────────────────────────────

export const EXPORT_FORMATS = {
  CSV: 'csv',
  EXCEL: 'excel',
  PDF: 'pdf',
  JSON: 'json',
};

// ── Pagination ────────────────────────────────────────────────────────────────

export const PAGE_SIZES = [10, 25, 50, 100];
