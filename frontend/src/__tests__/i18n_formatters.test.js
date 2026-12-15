import { DEFAULT_LOCALE, SUPPORTED_LOCALES, translations } from '../i18n/translations';
import {
  formatCurrency,
  formatDate,
  formatNumber,
  formatPercent,
  truncate,
} from '../utils/formatters';

describe('translation dictionaries', () => {
  it('exposes five supported locales', () => {
    expect(SUPPORTED_LOCALES).toHaveLength(5);
    expect(SUPPORTED_LOCALES.map((l) => l.code)).toEqual(
      expect.arrayContaining(['en', 'am', 'om', 'ti', 'ar'])
    );
  });

  it('has a default locale dictionary', () => {
    expect(translations[DEFAULT_LOCALE]).toBeDefined();
    expect(translations[DEFAULT_LOCALE]['app.name']).toBeTruthy();
  });

  it('provides core navigation keys for every locale', () => {
    SUPPORTED_LOCALES.forEach(({ code }) => {
      expect(translations[code]).toBeDefined();
      expect(translations[code]['nav.reports']).toBeTruthy();
      expect(translations[code]['nav.settings']).toBeTruthy();
    });
  });

  it('marks Arabic as right-to-left', () => {
    const arabic = SUPPORTED_LOCALES.find((l) => l.code === 'ar');
    expect(arabic.direction).toBe('rtl');
  });
});

describe('formatters', () => {
  it('formats numbers with grouping', () => {
    expect(formatNumber(1234, 0, 'en-ET')).toBe('1,234');
  });

  it('formats currency with the ETB prefix', () => {
    expect(formatCurrency(1000, 'ETB', 'en-ET')).toBe('ETB 1,000');
    expect(formatCurrency(null)).toBe('ETB 0');
  });

  it('formats percentages from ratios', () => {
    expect(formatPercent(0.125)).toBe('12.5%');
  });

  it('formats ISO dates', () => {
    expect(formatDate('2024-01-15T00:00:00Z', 'iso', 'en-ET')).toBe('2024-01-15');
  });

  it('truncates long strings', () => {
    expect(truncate('abcdef', 4)).toBe('abc…');
    expect(truncate('abc', 10)).toBe('abc');
  });
});
