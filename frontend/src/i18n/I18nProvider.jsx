/**
 * I18nProvider — Phase 15
 *
 * Dependency-free internationalization context for the React dashboard.
 * Provides `t(key)` translation lookup with English fallback, locale state,
 * text direction (RTL for Arabic) and synchronization to <html dir/lang>.
 */

import React, { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';
import { DEFAULT_LOCALE, SUPPORTED_LOCALES, translations } from './translations';

const STORAGE_KEY = 'language';
const SUPPORTED_CODES = SUPPORTED_LOCALES.map((l) => l.code);

const I18nContext = createContext(null);

function detectInitialLocale() {
  try {
    const stored = localStorage.getItem(STORAGE_KEY);
    if (stored && SUPPORTED_CODES.includes(stored)) return stored;
    const browser = (navigator.language || navigator.languages?.[0] || '').split('-')[0];
    if (SUPPORTED_CODES.includes(browser)) return browser;
  } catch {
    /* ignore storage/SSR errors */
  }
  return DEFAULT_LOCALE;
}

export function I18nProvider({ children }) {
  const [locale, setLocaleState] = useState(detectInitialLocale);

  const direction = useMemo(
    () => SUPPORTED_LOCALES.find((l) => l.code === locale)?.direction || 'ltr',
    [locale]
  );

  useEffect(() => {
    try {
      document.documentElement.lang = locale;
      document.documentElement.dir = direction;
    } catch {
      /* ignore */
    }
  }, [locale, direction]);

  const setLocale = useCallback((next) => {
    if (!SUPPORTED_CODES.includes(next)) return;
    setLocaleState(next);
    try {
      localStorage.setItem(STORAGE_KEY, next);
    } catch {
      /* ignore */
    }
  }, []);

  const t = useCallback(
    (key, fallback = '') => {
      const dict = translations[locale] || {};
      const fallbackDict = translations[DEFAULT_LOCALE] || {};
      return dict[key] ?? fallbackDict[key] ?? fallback ?? key;
    },
    [locale]
  );

  const value = useMemo(
    () => ({
      locale,
      direction,
      isRTL: direction === 'rtl',
      setLocale,
      t,
      languages: SUPPORTED_LOCALES,
    }),
    [locale, direction, setLocale, t]
  );

  return <I18nContext.Provider value={value}>{children}</I18nContext.Provider>;
}

export function useTranslation() {
  const ctx = useContext(I18nContext);
  if (!ctx) {
    // Safe fallback when used outside the provider (e.g. isolated tests)
    return {
      locale: DEFAULT_LOCALE,
      direction: 'ltr',
      isRTL: false,
      setLocale: () => {},
      t: (key, fallback = '') =>
        translations[DEFAULT_LOCALE]?.[key] ?? fallback ?? key,
      languages: SUPPORTED_LOCALES,
    };
  }
  return ctx;
}

export default I18nProvider;
