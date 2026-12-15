/**
 * WebSocket Service
 *
 * Manages a persistent WebSocket connection to the backend.
 * - Connects with JWT token as a query parameter
 * - Exponential back-off reconnection (up to 30 s)
 * - Dispatches Redux actions for real-time data
 */

import store from '../store/store';
import { updateMetrics } from '../store/slices/dashboardSlice';
import { addNotification } from '../store/slices/notificationSlice';

const WS_BASE_URL =
  import.meta.env.VITE_WS_URL ||
  `${window.location.protocol === 'https:' ? 'wss' : 'ws'}://${window.location.host}/ws`;
const MAX_BACKOFF_MS = 30000;
const MAX_RECONNECT_ATTEMPTS_BEFORE_QUIET = 5;

let ws = null;
let reconnectTimer = null;
let reconnectAttempts = 0;
let token = null;
let intentionalClose = false;

// ─── Helpers ────────────────────────────────────────────────────────────────

function getBackoffDelay() {
  const delay = Math.min(1000 * 2 ** reconnectAttempts, MAX_BACKOFF_MS);
  return delay;
}

function handleMessage(event) {
  let payload;
  try {
    payload = JSON.parse(event.data);
  } catch {
    console.warn('[WS] Non-JSON message received:', event.data);
    return;
  }

  const { type, data } = payload;

  switch (type) {
    case 'executive_metrics_update':
      store.dispatch(updateMetrics({ dashboard: 'executive', metrics: data }));
      break;

    case 'inventory_update':
      store.dispatch(updateMetrics({ dashboard: 'inventory', metrics: data }));
      break;

    case 'po_status_update':
      store.dispatch(updateMetrics({ dashboard: 'purchasing', metrics: data }));
      break;

    case 'alert':
    case 'notification':
      store.dispatch(
        addNotification({
          id: data.id || `ws-${Date.now()}`,
          type: data.severity || 'info',
          title: data.title || 'Alert',
          message: data.message || '',
          timestamp: data.timestamp || new Date().toISOString(),
        })
      );
      break;

    default:
      // Unknown message type — ignore silently
      break;
  }
}

function connect() {
  if (!token) return;

  intentionalClose = false;
  const url = `${WS_BASE_URL}?token=${encodeURIComponent(token)}`;

  try {
    ws = new WebSocket(url);
  } catch {
    scheduleReconnect();
    return;
  }

  ws.onopen = () => {
    console.info('[WS] Connected');
    reconnectAttempts = 0;
  };

  ws.onmessage = handleMessage;

  ws.onerror = () => {
    // onclose will handle reconnect; avoid noisy console errors when backend is offline
  };

  ws.onclose = (event) => {
    if (!intentionalClose && reconnectAttempts < MAX_RECONNECT_ATTEMPTS_BEFORE_QUIET) {
      console.info(`[WS] Closed (code ${event.code})`);
    }
    if (!intentionalClose) {
      scheduleReconnect();
    }
  };
}

function scheduleReconnect() {
  if (intentionalClose || !token) return;
  const delay = getBackoffDelay();
  reconnectAttempts += 1;
  if (reconnectAttempts <= MAX_RECONNECT_ATTEMPTS_BEFORE_QUIET) {
    console.info(`[WS] Reconnecting in ${delay}ms (attempt ${reconnectAttempts})`);
  }
  reconnectTimer = setTimeout(connect, delay);
}

// ─── Public API ──────────────────────────────────────────────────────────────

/**
 * Open the WebSocket connection.
 * @param {string} authToken  JWT access token
 */
export function setupWebSocket(authToken) {
  token = authToken;
  if (ws && (ws.readyState === WebSocket.OPEN || ws.readyState === WebSocket.CONNECTING)) {
    return; // Already connected
  }
  connect();
}

/**
 * Cleanly close the WebSocket and cancel any pending reconnect.
 */
export function disconnectWebSocket() {
  intentionalClose = true;
  if (reconnectTimer) {
    clearTimeout(reconnectTimer);
    reconnectTimer = null;
  }
  if (ws) {
    ws.close();
    ws = null;
  }
  reconnectAttempts = 0;
}

/**
 * Send a typed message through the open connection.
 * @param {string} type   Message type identifier
 * @param {object} data   Payload
 */
export function sendMessage(type, data) {
  if (!ws || ws.readyState !== WebSocket.OPEN) {
    console.warn('[WS] Cannot send — socket is not open');
    return;
  }
  ws.send(JSON.stringify({ type, data }));
}
