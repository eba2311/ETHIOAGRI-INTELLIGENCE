# ETHIOAGRI INTELLIGENCE

## Enterprise Agricultural Demand Forecasting and Business Intelligence System

**Organization:** Ethiopian Agricultural Business Corporation (EABC)
**Status:** All 17 delivery phases implemented (backend, web, mobile, i18n, production hardening)
**Last Updated:** December 2026

---

## Overview

ETHIOAGRI INTELLIGENCE is an enterprise platform for predicting district-level
agricultural purchasing demand before planting seasons. It centralises historical
purchasing data, runs ML forecasts, exposes business-intelligence dashboards and
reports, and provides full governance (RBAC, audit trails, approval workflows).

### Core capabilities

- Historical purchasing data import, validation and quality scoring
- District/zone/region demand forecasting (statistical + ML models)
- Inventory intelligence, reorder recommendations and expiry tracking
- Executive BI dashboards, geographic visualisation and reporting
- Multi-stage forecast approval workflow
- Audit logging, role-based access control and API keys for integrations
- Multilingual UI (English, Amharic, Afaan Oromoo, Tigrinya, Arabic/RTL)
- Responsive web app, Expo mobile app and a documented REST API
- Background jobs (Celery), Redis caching, Prometheus/Grafana monitoring
- Docker Compose and Kubernetes deployment assets with automated backups

---

## Technology Stack

| Layer          | Technology                                                        |
| -------------- | ----------------------------------------------------------------- |
| Backend        | Python 3.11, FastAPI, SQLAlchemy 2.0, Pydantic v2, Alembic        |
| Frontend       | React 18, Vite, Material UI 5, Redux Toolkit, Recharts            |
| Mobile         | React Native (Expo SDK 50), React Navigation, AsyncStorage        |
| Database       | PostgreSQL 15 (SQLite supported for local development)            |
| Cache / Queue  | Redis 7, Celery 5 (worker + beat), Flower                         |
| ML             | scikit-learn, XGBoost, pandas, NumPy, statsmodels                 |
| Observability  | Prometheus, Grafana, structured JSON logging                      |
| Deployment     | Docker, Docker Compose, Kubernetes, Nginx, GitHub Actions         |
| International. | Custom React i18n provider + backend translation/preference APIs  |

---

## Repository layout

```
ETHIOAGRI INTELLIGENCE/
├── backend/                 # FastAPI application
│   ├── app/
│   │   ├── routers/         # REST endpoints
│   │   ├── services/        # Business logic
│   │   ├── models/          # SQLAlchemy models
│   │   ├── cache/           # Redis cache + in-memory fallback
│   │   ├── workers/         # Celery app and tasks
│   │   ├── monitoring/      # Prometheus metrics
│   │   ├── middleware/      # Auth, locale, rate limit, security headers
│   │   └── database/        # Engine, session, base classes
│   ├── alembic/             # Database migrations
│   └── tests/               # Unit + integration tests
├── frontend/                # React/Vite web client
│   └── src/
│       ├── pages/           # Route-level pages
│       ├── components/      # Shared UI
│       ├── store/           # Redux Toolkit slices
│       ├── i18n/            # Translations + provider
│       └── utils/           # API client and formatters
├── mobile/                  # Expo React Native app
├── deploy/                  # Nginx, monitoring, k8s, backup scripts
├── docker-compose.yml       # Local development stack
├── docker-compose.prod.yml  # Hardened production stack
└── .github/workflows/       # CI and CD pipelines
```

---

## Quick start — local development

### Prerequisites

- Python 3.11+
- Node.js 18+
- Docker + Docker Compose (recommended) or a local PostgreSQL/Redis

### 1. Backend

```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # adjust DATABASE_URL/REDIS_URL if needed
uvicorn app.main:app --reload --port 8000
```

- API: <http://localhost:8000>
- Swagger UI: <http://localhost:8000/docs>
- Health: <http://localhost:8000/health/live> and `/health/ready`
- Default development admin: `admin@ethioagri.local` / `AdminPass123!`
  (change immediately outside local development)

The application runs with SQLite out of the box and automatically falls back to
an in-memory cache when Redis is unavailable.

### 2. Frontend

```bash
cd frontend
npm install
npm run dev
```

The dev server proxies `/api` to `http://localhost:8000`.

### 3. Mobile (Expo)

```bash
cd mobile
npm install
npm start
```

Set `EXPO_PUBLIC_API_URL` (or `extra.apiUrl` in `app.json`) to a reachable
backend URL. Android emulators reach the host via `http://10.0.2.2:8000/api/v1`.

### 4. Full local stack

```bash
docker compose up --build
```

Services: backend (8000), frontend (3000), PostgreSQL (5432), Redis (6379),
Flower (5555) and optional Prometheus/Grafana.

---

## Production deployment

```bash
cp .env.production.example .env.production   # fill in real secrets
docker compose -f docker-compose.prod.yml up -d --build
```

Highlights:

- Nginx terminates HTTP(S) and proxies API/web traffic
- Backend runs under Gunicorn/Uvicorn workers with health checks
- Celery worker + beat, Flower, Prometheus, Grafana included
- Automated PostgreSQL backups via the `db-backup` service (hourly, 7-day
  retention) written to `deploy/scripts/backups/`
- TLS certificates mount at `deploy/nginx/certs/`

Kubernetes manifests live in `deploy/k8s/` (apply the real `Secret`
separately; `secret.example.yaml` is a template only).

---

## Internationalisation

- Backend endpoints: `GET /api/v1/i18n/languages`, `GET /api/v1/i18n/translations/{code}`,
  plus user preference APIs. Strings are seeded on startup.
- Frontend: `src/i18n/I18nProvider.jsx` provides `t()`, `setLocale()` and RTL
  direction; the language switcher is in the app bar and Settings page.
- Supported locales: `en`, `am`, `om`, `ti`, `ar`.

---

## Background jobs and monitoring

| Task                          | Schedule            |
| ----------------------------- | ------------------- |
| Refresh demand forecasts      | Daily 02:00         |
| Health/cache snapshot         | Hourly at :05       |
| Low-stock push notifications  | Daily 07:00         |
| Deliver push notifications    | Every 5 minutes     |
| Cleanup audit logs            | Weekly (Sunday)     |
| Cleanup expired cache records | Daily 04:00         |

- Metrics endpoint: `GET /metrics`
- Prometheus scrape config: `deploy/monitoring/prometheus.yml`
- Grafana dashboards provisioned automatically from `deploy/monitoring/grafana/`

---

## Testing

```bash
cd backend
pytest                         # unit + integration (SQLite, no external services)
pytest --no-cov tests/unit     # faster unit-only run

cd ../frontend
npm run build                  # production build check
npm test                       # Jest smoke tests (i18n + formatters)
```

CI (`.github/workflows/ci.yml`) compiles the backend, runs the test suite and
builds the frontend and Docker images. CD (`.github/workflows/cd.yml`) publishes
images to GHCR on tag pushes and runs the deploy job when configured.

---

## Security notes

- JWT access/refresh tokens with role-based permissions
- API keys for machine-to-machine integrations (SHA-256 hashed, scoped, rate-limited)
- Per-IP rate limiting and defensive security headers on every response
- Audit logging of privileged operations
- Secrets are supplied via environment files/secret stores; never commit `.env`

---

## Documentation

Business, architecture and delivery documentation is organised under
`documentation/` (12 topic areas). `FINAL_COMPLETE_STATUS.md` tracks the
implementation status of every phase.

---

**Contact:** EABC Project Management Office
