/**
 * useDashboard — Generic dashboard data hook
 *
 * @param {string}   dashboardType  Key into the Redux dashboard slice (e.g. 'executive')
 * @param {Function} fetchFn        Async thunk or plain async function that fetches data
 * @param {object}   [params]       Optional parameters forwarded to fetchFn
 * @returns {{ data: any, loading: boolean, error: string|null, refresh: Function }}
 */

import { useState, useEffect, useCallback, useRef } from 'react';
import { useDispatch, useSelector } from 'react-redux';

function useDashboard(dashboardType, fetchFn, params = {}) {
  const dispatch = useDispatch();
  const sliceState = useSelector((state) => state.dashboard[dashboardType]);
  const settings = useSelector((state) => state.settings);

  // Local state for direct (non-thunk) fetch functions
  const [localData, setLocalData] = useState(null);
  const [localLoading, setLocalLoading] = useState(false);
  const [localError, setLocalError] = useState(null);

  const paramsRef = useRef(params);
  paramsRef.current = params;

  const isThunk = typeof fetchFn?.type === 'string' || fetchFn?.typePrefix != null;

  const refresh = useCallback(async () => {
    if (!fetchFn) return;

    // If fetchFn is a Redux async thunk creator, dispatch it
    if (isThunk) {
      dispatch(fetchFn(paramsRef.current));
      return;
    }

    // Otherwise treat it as a plain async function
    setLocalLoading(true);
    setLocalError(null);
    try {
      const result = await fetchFn(paramsRef.current);
      setLocalData(result);
    } catch (err) {
      setLocalError(err.message || 'Failed to load data');
    } finally {
      setLocalLoading(false);
    }
  }, [dispatch, fetchFn, isThunk]);

  // Initial fetch
  useEffect(() => {
    refresh();
  }, [refresh]);

  // Auto-refresh
  useEffect(() => {
    if (!settings.autoRefresh || settings.refreshInterval < 5000) return;

    const timer = setInterval(() => {
      refresh();
    }, settings.refreshInterval);

    return () => clearInterval(timer);
  }, [settings.autoRefresh, settings.refreshInterval, refresh]);

  // Return slice state when using a Redux thunk, local state otherwise
  if (isThunk && sliceState) {
    return {
      data: sliceState,
      loading: sliceState.loading ?? false,
      error: sliceState.error ?? null,
      refresh,
    };
  }

  return {
    data: localData,
    loading: localLoading,
    error: localError,
    refresh,
  };
}

export default useDashboard;
