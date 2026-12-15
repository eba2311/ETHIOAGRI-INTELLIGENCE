/**
 * Formatting utility functions
 *
 * All functions are pure and return strings.
 * Functions accept an optional BCP-47 locale; when omitted they use the
 * currently selected UI language (Phase 15 i18n).
 */

const LOCALE_MAP = {
  en: 'en-ET',
  am: 'am-ET',
  om: 'om-ET',
  ti: 'ti-ET',
  ar: 'ar-SA',
};

/**
 * Resolve the active BCP-47 locale from localStorage (set by I18nProvider).
 * @returns {string}
 */
export function getActiveLocale() {
  try {
    const code = localStorage.getItem('language') || 'en';
    return LOCALE_MAP[code] || 'en-ET';
  } catch {
    return 'en-ET';
  }
}

/**
 * Format a numeric value as currency.
 * @param {number} value
 * @param {string} [currency='ETB']
 * @param {string} [locale]
 * @returns {string}  e.g. "ETB 1,234,567"
 */
export function formatCurrency(value, currency = 'ETB', locale = getActiveLocale()) {
  if (value == null || isNaN(value)) return `${currency} 0`;
  const formatted = new Intl.NumberFormat(locale, {
    minimumFractionDigits: 0,
    maximumFractionDigits: 0,
  }).format(value);
  return `${currency} ${formatted}`;
}

/**
 * Format a number with the given decimal places.
 * @param {number} value
 * @param {number} [decimals=0]
 * @param {string} [locale]
 * @returns {string}
 */
export function formatNumber(value, decimals = 0, locale = getActiveLocale()) {
  if (value == null || isNaN(value)) return '0';
  return new Intl.NumberFormat(locale, {
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  }).format(value);
}

/**
 * Format a ratio or percentage value.
 * @param {number} value  decimal (0–1) or percentage (0–100)
 * @param {number} [decimals=1]
 * @returns {string}  e.g. "12.3%"
 */
export function formatPercent(value, decimals = 1) {
  if (value == null || isNaN(value)) return '0.0%';
  // Auto-detect: treat values > 1 as already a percentage
  const pct = Math.abs(value) <= 1 ? value * 100 : value;
  return `${pct.toFixed(decimals)}%`;
}

/**
 * Format a date value.
 * @param {string|Date|number} date
 * @param {'short'|'medium'|'long'|'iso'} [format='short']
 * @param {string} [locale]
 * @returns {string}
 */
export function formatDate(date, format = 'short', locale = getActiveLocale()) {
  if (!date) return '';
  const d = date instanceof Date ? date : new Date(date);
  if (isNaN(d.getTime())) return String(date);

  if (format === 'iso') {
    return d.toISOString().split('T')[0];
  }

  const optionMap = {
    short: { year: 'numeric', month: 'short', day: 'numeric' },
    medium: { year: 'numeric', month: 'long', day: 'numeric' },
    long: { weekday: 'long', year: 'numeric', month: 'long', day: 'numeric' },
  };

  return new Intl.DateTimeFormat(locale, optionMap[format] || optionMap.short).format(d);
}

/**
 * Format a date range as a readable string.
 * @param {string|Date} start
 * @param {string|Date} end
 * @returns {string}  e.g. "Jan 1, 2024 – Jan 31, 2024"
 */
export function formatDateRange(start, end) {
  if (!start && !end) return '';
  if (!end) return formatDate(start);
  if (!start) return formatDate(end);
  return `${formatDate(start)} – ${formatDate(end)}`;
}

/**
 * Format a duration in seconds into a human-readable string.
 * @param {number} seconds
 * @returns {string}  e.g. "2h 30m" or "45s"
 */
export function formatDuration(seconds) {
  if (seconds == null || isNaN(seconds)) return '0s';
  const totalSeconds = Math.round(Math.abs(seconds));
  const h = Math.floor(totalSeconds / 3600);
  const m = Math.floor((totalSeconds % 3600) / 60);
  const s = totalSeconds % 60;

  if (h > 0 && m > 0) return `${h}h ${m}m`;
  if (h > 0) return `${h}h`;
  if (m > 0 && s > 0) return `${m}m ${s}s`;
  if (m > 0) return `${m}m`;
  return `${s}s`;
}

/**
 * Truncate a string to a maximum length, appending "…".
 * @param {string} str
 * @param {number} [maxLen=50]
 * @returns {string}
 */
export function truncate(str, maxLen = 50) {
  if (!str) return '';
  if (str.length <= maxLen) return str;
  return `${str.slice(0, maxLen - 1)}…`;
}

/**
 * Capitalize the first letter of each word.
 * @param {string} str
 * @returns {string}
 */
export function capitalize(str) {
  if (!str) return '';
  return str
    .toLowerCase()
    .replace(/(?:^|\s)\S/g, (char) => char.toUpperCase());
}
