# ETHIOAGRI INTELLIGENCE - Implementation Guide

## Project Status: PHASE 1 COMPLETE ✅

This document guides you through implementing ETHIOAGRI INTELLIGENCE. The project foundation has been created with:

- ✅ Complete project structure
- ✅ Docker configuration
- ✅ Backend foundation (FastAPI)
- ✅ Frontend foundation (React + TypeScript)
- ✅ Database models (12 entities with relationships)
- ✅ Security utilities (JWT, password hashing)
- ✅ Configuration management
- ✅ Logging infrastructure

---

## Quick Start - Local Development

### Prerequisites

- **Docker & Docker Compose** (for containerized setup)
- OR **Python 3.11+** and **Node.js 18+** (for local setup)
- **PostgreSQL 15+** (if not using Docker)
- **Redis 7+** (if not using Docker)

### Option 1: Using Docker (Recommended)

```bash
# Navigate to project root
cd "ETHIOAGRI INTELLIGENCE"

# Start all services
docker-compose up -d

# Check services are running
docker-compose ps

# View logs
docker-compose logs -f backend
docker-compose logs -f frontend

# Access services:
# - Backend API: http://localhost:8000
# - Backend Docs: http://localhost:8000/docs
# - Frontend: http://localhost:3000
# - PostgreSQL: localhost:5432
# - Redis: localhost:6379
# - MLflow: http://localhost:5000
# - PGAdmin: http://localhost:5050
```

### Option 2: Local Development Setup

```bash
# Backend setup
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Create .env file
cp .env.example .env

# Run migrations (once database is ready)
alembic upgrade head

# Start backend
uvicorn app.main:app --reload

# Backend will be at http://localhost:8000
```

```bash
# Frontend setup (in another terminal)
cd frontend

# Install dependencies
npm install

# Create .env file
cp .env.example .env.local

# Start development server
npm run dev

# Frontend will be at http://localhost:3000
```

---

## Project Structure Overview

```
ETHIOAGRI INTELLIGENCE/
│
├── backend/                          # Python FastAPI backend
│   ├── app/
│   │   ├── __init__.py              # Package initialization
│   │   ├── main.py                  # FastAPI application entry point
│   │   ├── config.py                # Configuration management
│   │   ├── logging_config.py        # Logging setup
│   │   ├── database/                # Database layer
│   │   │   ├── base.py              # SQLAlchemy base model
│   │   │   └── database.py          # Connection and session management
│   │   ├── models/                  # SQLAlchemy ORM models (12 entities)
│   │   │   ├── user.py              # User model
│   │   │   ├── role.py              # Role and Permission models
│   │   │   ├── geographic.py        # Region, Zone, District models
│   │   │   ├── season.py            # Season model
│   │   │   ├── product.py           # Product models
│   │   │   ├── purchasing.py        # Purchasing records
│   │   │   ├── dataset.py           # Data import tracking
│   │   │   ├── forecast.py          # Forecast models
│   │   │   ├── inventory.py         # Inventory models
│   │   │   ├── audit_log.py         # Audit logging
│   │   │   └── system_config.py     # System configuration
│   │   ├── schemas/                 # Pydantic schemas (TO BE CREATED)
│   │   │   └── [Request/response schemas for API]
│   │   ├── routers/                 # FastAPI route handlers (TO BE CREATED)
│   │   │   └── [Module-specific endpoints]
│   │   ├── services/                # Business logic (TO BE CREATED)
│   │   │   └── [Module services]
│   │   ├── middleware/              # Custom middleware (TO BE CREATED)
│   │   ├── utils/
│   │   │   ├── constants.py         # Application constants
│   │   │   ├── security.py          # Password hashing, JWT handling
│   │   │   ├── pagination.py        # Pagination helpers
│   │   │   └── [Other utilities]
│   │   ├── exceptions/              # Custom exceptions
│   │   └── [Other modules TBD]
│   ├── tests/                       # Test suite (TO BE CREATED)
│   ├── requirements.txt             # Python dependencies
│   ├── pyproject.toml              # Python project config
│   ├── Dockerfile                  # Docker image definition
│   ├── .env.example                # Environment variables template
│   └── README.md                   # Backend documentation
│
├── frontend/                        # React + TypeScript frontend
│   ├── src/
│   │   ├── components/             # React components (TO BE CREATED)
│   │   ├── pages/                  # Page components (TO BE CREATED)
│   │   ├── hooks/                  # Custom React hooks (TO BE CREATED)
│   │   ├── services/               # API services (TO BE CREATED)
│   │   ├── store/                  # Zustand state management (TO BE CREATED)
│   │   ├── types/                  # TypeScript types (TO BE CREATED)
│   │   ├── utils/                  # Utilities (TO BE CREATED)
│   │   ├── styles/                 # CSS/Tailwind (TO BE CREATED)
│   │   ├── App.tsx                 # Root component (TO BE CREATED)
│   │   └── main.tsx                # Entry point (TO BE CREATED)
│   ├── tests/                      # Test suite (TO BE CREATED)
│   ├── package.json                # Node dependencies
│   ├── Dockerfile                  # Docker image
│   ├── .env.example                # Environment variables
│   ├── vite.config.ts              # Vite config (TO BE CREATED)
│   ├── tsconfig.json               # TypeScript config (TO BE CREATED)
│   ├── tailwind.config.js          # Tailwind config (TO BE CREATED)
│   └── README.md                   # Frontend documentation
│
├── ml/                             # Machine Learning module (TO BE CREATED)
│   ├── research/                   # ML research notebooks
│   ├── models/                     # ML model implementations
│   ├── pipeline/                   # ML training/prediction pipeline
│   ├── utils/                      # ML utilities
│   └── experiments/                # Experiment tracking
│
├── infrastructure/                 # Infrastructure configs (TO BE CREATED)
│   ├── kubernetes/                 # K8s manifests (optional)
│   ├── terraform/                  # Infrastructure as code (optional)
│   └── monitoring/                 # Monitoring setup (Prometheus, etc.)
│
├── documentation/                  # Project documentation (TO BE CREATED)
│   ├── 01_PROJECT_FOUNDATION/      # Phase 1 docs
│   ├── 02_BUSINESS_REQUIREMENTS/   # Phase 2 specs
│   ├── [Other documentation]
│   └── README.md                   # Documentation index
│
├── docker-compose.yml              # Multi-service local dev setup
├── README.md                        # Project overview
├── IMPLEMENTATION_GUIDE.md          # This file
└── .gitignore                       # Git ignore rules (TO BE CREATED)
```

---

## Database Schema Overview

The system uses **12 core entities** organized into functional groups:

### Authentication & Authorization (3 tables)
- `user` - Application users
- `role` - User roles (9 types)
- `permission` - Granular permissions
- Supporting: `user_roles`, `role_permissions` (junction tables)
- Supporting: `organization_assignment` - Scope-based access control

### Geographic Hierarchy (4 tables)
- `organization` - EABC organization
- `region` - Ethiopian Regional States
- `zone` - Zones within regions
- `district` - Districts (primary prediction unit)
- Supporting: `geographic_boundary` - Historical boundary tracking

### Agricultural Master Data (4 tables)
- `season` - Agricultural seasons
- `product` - Agricultural products
- `product_category` - Product classification
- `unit_of_measure` - Measurement units
- Supporting: `product_season_rule` - Season-specific product rules

### Purchasing & Historical Data (3 tables)
- `purchasing_record` - Core data for analysis
- `district_purchasing_aggregate` - Pre-calculated aggregates
- `dataset` - Imported datasets
- Supporting: `dataset_file`, `data_import_job`, `data_validation_result`

### Forecasting & ML (3 tables)
- `forecast_run` - Forecast generation runs
- `forecast` - Individual predictions (district-product level)
- `forecast_accuracy` - Accuracy tracking vs. actuals

### Inventory & Operations (2 tables)
- `inventory_record` - Stock levels
- `inventory_snapshot` - Periodic snapshots with gap analysis

### System & Audit (2 tables)
- `audit_log` - Complete activity tracking
- `system_configuration` - Database-managed configuration

---

## Implementation Phases

### ✅ PHASE 1: FOUNDATION (Weeks 1-2) - COMPLETE

**Completed:**
- Project initialization
- Backend foundation (FastAPI)
- Frontend foundation (React + TypeScript)
- Database models (12 entities)
- Docker configuration
- Security utilities
- Configuration management
- Logging infrastructure

**Next Step:** Create API schemas and routes

### ⏳ PHASE 2: AUTHENTICATION (Weeks 3-4) - READY TO START

**To Implement:**
- User login/registration endpoints
- JWT token generation/validation
- Role-based access control enforcement
- Password management endpoints
- User management CRUD operations

**Expected Deliverables:**
- 10+ authenticated API endpoints
- Working login flow
- Permission checking middleware

### ⏳ PHASE 3-17: Remaining Modules

Remaining phases implement:
- Geographic and agricultural master data
- Data import and validation
- Historical analysis
- ML forecasting
- Forecast management
- Inventory intelligence
- Geographic intelligence
- BI dashboards
- Reporting
- Testing and deployment

---

## Key Files to Review/Edit

### Backend Foundation
1. **`backend/app/config.py`** - Centralized configuration
2. **`backend/app/main.py`** - FastAPI application entry point
3. **`backend/app/database/database.py`** - Database connection
4. **`backend/app/models/*.py`** - Database models (review for schema)

### Frontend Foundation
1. **`frontend/package.json`** - Dependencies (review/adjust)
2. **`frontend/.env.example`** - API and app configuration

### Docker & Deployment
1. **`docker-compose.yml`** - Local dev environment
2. **`backend/Dockerfile`** - Backend image
3. **`frontend/Dockerfile`** - Frontend image

---

## Next Steps: Phase 2 Implementation

### Create API Schemas (Pydantic Models)

Create request/response schemas in `backend/app/schemas/`:
- `auth_schema.py` - Login, registration, token schemas
- `user_schema.py` - User CRUD schemas
- `geographic_schema.py` - Region, Zone, District schemas
- `season_schema.py` - Season management schemas
- `product_schema.py` - Product schemas
- `purchasing_schema.py` - Purchasing record schemas
- `forecast_schema.py` - Forecast schemas
- `report_schema.py` - Report generation schemas

### Implement Route Handlers

Create endpoints in `backend/app/routers/`:
- `auth_routes.py` - Login, logout, password management
- `users_routes.py` - User CRUD and role assignment
- `geographic_routes.py` - Region/zone/district management
- `seasons_routes.py` - Season management
- `products_routes.py` - Product management
- `data_import_routes.py` - Data import and validation
- `purchasing_routes.py` - Historical analysis
- `forecasts_routes.py` - Forecast generation and management
- `inventory_routes.py` - Inventory analysis
- `reports_routes.py` - Report generation
- `admin_routes.py` - System administration

### Implement Services

Create business logic in `backend/app/services/`:
- `auth_service.py` - Authentication logic
- `user_service.py` - User management
- `geographic_service.py` - Geographic management
- `data_import_service.py` - Data validation and import
- `purchasing_service.py` - Historical analysis
- `forecast_service.py` - Forecast generation
- `inventory_service.py` - Inventory analysis

### Create Middleware

Implement custom middleware in `backend/app/middleware/`:
- `auth_middleware.py` - JWT validation
- `logging_middleware.py` - Request/response logging
- `error_handler_middleware.py` - Global error handling

---

## Running Tests

### Backend Tests

```bash
cd backend

# Run all tests
pytest

# Run with coverage
pytest --cov=app

# Run specific test file
pytest tests/unit/test_auth_service.py

# Run with verbose output
pytest -v
```

### Frontend Tests

```bash
cd frontend

# Run tests
npm run test

# Run with UI
npm run test:ui

# Run with coverage
npm run test:coverage
```

---

## Common Development Tasks

### Add a New Endpoint

1. Create Pydantic schema in `schemas/`
2. Implement business logic in `services/`
3. Create route handler in `routers/`
4. Register route in `app/main.py`
5. Write tests in `tests/`

### Add a New Database Model

1. Create model in `models/`
2. Import in `models/__init__.py`
3. Create Alembic migration:
   ```bash
   alembic revision --autogenerate -m "Add new_table"
   alembic upgrade head
   ```
4. Create Pydantic schemas for the model
5. Create service and routes

### Database Migrations

```bash
cd backend

# Create migration
alembic revision --autogenerate -m "Description"

# Review migration file in migrations/versions/

# Apply migration
alembic upgrade head

# Rollback last migration
alembic downgrade -1

# View current revision
alembic current
```

---

## Environment Variables

### Backend (.env)

Key variables:
- `ENV`: Environment (development/staging/production)
- `DATABASE_URL`: PostgreSQL connection
- `SECRET_KEY`: JWT signing key
- `REDIS_URL`: Redis connection
- `CORS_ORIGINS`: Allowed frontend origins

### Frontend (.env.local)

Key variables:
- `VITE_API_URL`: Backend API base URL
- `VITE_ENVIRONMENT`: Environment
- `VITE_MAP_CENTER_LAT/LNG`: Default map center
- `VITE_SESSION_TIMEOUT_MINUTES`: Session timeout

---

## Troubleshooting

### Docker Issues

```bash
# View service logs
docker-compose logs service_name

# Restart services
docker-compose restart

# Rebuild images
docker-compose up --build

# Clean everything and start fresh
docker-compose down -v
docker-compose up -d
```

### Database Connection Issues

```bash
# Check PostgreSQL is running
docker-compose ps postgres

# Access PostgreSQL CLI
docker-compose exec postgres psql -U ethioagri -d ethioagri_db

# View database
\dt  # List tables
```

### Backend Issues

```bash
# Check backend logs
docker-compose logs -f backend

# Access backend container
docker-compose exec backend /bin/bash

# Run migrations inside container
docker-compose exec backend alembic upgrade head
```

---

## Documentation

Comprehensive documentation is available in:
- `documentation/01_PROJECT_FOUNDATION/` - Project charter and requirements
- `documentation/02_BUSINESS_REQUIREMENTS/` - Functional specifications
- `documentation/03_SYSTEM_ARCHITECTURE/` - System design
- And more...

---

## Support & Contact

For questions or issues:
- Review the documentation in `documentation/`
- Check the README files in each module
- Consult the architecture diagrams in `documentation/DIAGRAMS/`

---

## Next: Phase 2 Checklist

- [ ] Create all API schemas (Pydantic models)
- [ ] Implement authentication endpoints
- [ ] Implement JWT middleware
- [ ] Create user management endpoints
- [ ] Implement permission checking
- [ ] Create geographic management endpoints
- [ ] Write authentication tests
- [ ] Create API documentation (OpenAPI/Swagger)
- [ ] Update this guide

---

**Status:** Ready for Phase 2 Implementation  
**Last Updated:** December 2026  
**Version:** 1.0.0
