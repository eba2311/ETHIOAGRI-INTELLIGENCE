/**
 * useWebSocket — Hook for subscribing to live WebSocket updates
 *
 * Returns:
 *  connected   {boolean}  true when the socket is OPEN
 *  metrics     {object}   latest combined metrics from executive + inventory
 *  lastAlert   {object|null}  the most recent alert/notification payload
 */

import { useState, useEffect, useRef } from 'react';
import { useSelector } from 'react-redux';
import { sendMessage } from '../services/websocketService';

const WS_ENABLED = import.meta.env.VITE_ENABLE_WS === 'true';
const WS_BASE_URL =
  import.meta.env.VITE_WS_URL ||
  `${window.location.protocol === 'https:' ? 'wss' : 'ws'}://${window.location.host}/ws`;
const MAX_BACKOFF_MS = 30000;
const MAX_RECONNECT_ATTEMPTS_BEFORE_QUIET = 3;

export function useWebSocket() {
  const token = useSelector((state) => state.auth.token);
  const [connected, setConnected] = useState(false);
  const [metrics, setMetrics] = useState({});
  const [lastAlert, setLastAlert] = useState(null);

  const wsRef = useRef(null);
  const reconnectTimerRef = useRef(null);
  const attemptsRef = useRef(0);
  const unmountedRef = useRef(false);

  function getBackoff() {
    return Math.min(1000 * 2 ** attemptsRef.current, MAX_BACKOFF_MS);
  }

  function connect() {
    if (!token || unmountedRef.current) return;

    const url = `${WS_BASE_URL}?token=${encodeURIComponent(token)}`;
    let socket;
    try {
      socket = new WebSocket(url);
    } catch {
      scheduleReconnect();
      return;
    }
    wsRef.current = socket;

    socket.onopen = () => {
      if (unmountedRef.current) return;
      setConnected(true);
      attemptsRef.current = 0;
    };

    socket.onmessage = (event) => {
      if (unmountedRef.current) return;
      try {
        const { type, data } = JSON.parse(event.data);
        switch (type) {
          case 'executive_metrics_update':
          case 'inventory_update':
          case 'po_status_update':
            setMetrics((prev) => ({ ...prev, ...data }));
            break;
          case 'alert':
          case 'notification':
            setLastAlert({ type, data, receivedAt: Date.now() });
            break;
          default:
            break;
        }
      } catch {
        // non-JSON frame — ignore
      }
    };

    socket.onerror = () => {
      // onclose handles reconnect; avoid noisy errors when backend WS is unavailable
    };

    socket.onclose = () => {
      if (unmountedRef.current) return;
      setConnected(false);
      scheduleReconnect();
    };
  }

  function scheduleReconnect() {
    if (unmountedRef.current || !token) return;
    const delay = getBackoff();
    attemptsRef.current += 1;
    reconnectTimerRef.current = setTimeout(connect, delay);
  }

  useEffect(() => {
    unmountedRef.current = false;
    if (!WS_ENABLED || !token) return undefined;

    connect();

    return () => {
      unmountedRef.current = true;
      if (reconnectTimerRef.current) clearTimeout(reconnectTimerRef.current);
      if (wsRef.current) {
        wsRef.current.onclose = null; // prevent reconnect on intentional close
        wsRef.current.close();
      }
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [token]);

  return { connected, metrics, lastAlert, sendMessage };
}

export default useWebSocket;
