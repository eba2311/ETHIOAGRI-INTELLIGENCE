# ETHIOAGRI INTELLIGENCE — Mobile App (Phase 14)

Cross-platform mobile client (iOS / Android / web) built with **Expo + React
Native**, consuming the existing backend mobile API
(`/api/v1/mobile/*`) and authentication (`/api/v1/auth/*`).

## Features

- Email/password sign-in against `/auth/login` with persisted JWT
- Dashboard home: today's revenue, orders, low-stock count, latest alerts
- Forecasts: latest demand forecasts with product, district and confidence
- Alert centre: low-stock and overdue purchase-order notifications
- Profile: roles, push-notification device registration, sign out
- Token stored in AsyncStorage; `GET /auth/me` revalidates on launch

## Requirements

- Node.js 18+
- Expo CLI (`npx expo`)
- A running backend (`docker compose up` from the repo root)

## Configure the API URL

`app.json` → `expo.extra.apiUrl` defaults to `http://10.0.2.2:8000/api/v1`
(Android emulator loopback). On other targets override it:

```bash
# iOS simulator
EXPO_PUBLIC_API_URL=http://localhost:8000/api/v1 npx expo start

# Physical device (same Wi-Fi as your machine)
EXPO_PUBLIC_API_URL=http://192.168.1.50:8000/api/v1 npx expo start
```

## Run

```bash
cd mobile
npm install
npx expo start          # then press "a" for Android or "i" for iOS
```

Default development credentials (created by the backend on first start):

```
admin@ethioagri.local / AdminPass123!
```

## Project layout

```
mobile/
├── App.js                     # providers + navigator
├── index.js                   # Expo entry point
├── app.json                   # Expo config (API URL in extra)
└── src/
    ├── api/client.js          # axios instance + auth/mobile API calls
    ├── config.js              # runtime API URL resolution
    ├── context/AuthContext.jsx
    ├── navigation/AppNavigator.jsx
    ├── notifications.js       # Expo push token registration
    ├── screens/               # Login, Home, Forecasts, Alerts, Profile
    └── theme.js               # shared colors/spacing
```

## Notes

- Push notifications require a physical device and an EAS project ID. The
  "Register this device" action fails gracefully when unavailable.
- The client is intentionally read-only for the pilot; mutations (orders,
  stock adjustments) remain in the web dashboard.
