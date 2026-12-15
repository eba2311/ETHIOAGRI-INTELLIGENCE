# ETHIOAGRI INTELLIGENCE - Quick Start Guide

**Get the system running in 5 minutes**

---

## Prerequisites

- Docker & Docker Compose installed
- 8GB RAM available
- 10GB disk space

---

## Start Everything

```bash
cd "ETHIOAGRI INTELLIGENCE"
docker-compose up -d
```

**Wait 30 seconds for all services to start**

---

## Access the System

| Service | URL | Login |
|---------|-----|-------|
| **Backend API** | http://localhost:8000 | N/A |
| **API Docs** | http://localhost:8000/docs | N/A |
| **Frontend** | http://localhost:3000 | (Phase 2) |
| **Database GUI** | http://localhost:5050 | admin@ethioagri.org / admin_password |
| **ML Dashboard** | http://localhost:5000 | N/A |

---

## Check Everything is Running

```bash
# Check all services
docker-compose ps

# Should show 7 services: postgres, redis, backend, frontend, mlflow, pgadmin, (network)
```

---

## First Test

```bash
# Test backend is running
curl http://localhost:8000/health

# Should return: {"status":"healthy","version":"1.0.0","environment":"development"}
```

---

## Stop Everything

```bash
docker-compose down
```

---

## Common Commands

```bash
# View logs
docker-compose logs backend
docker-compose logs frontend

# Restart a service
docker-compose restart backend

# Clean everything and start fresh
docker-compose down -v
docker-compose up -d

# Run command in backend container
docker-compose exec backend python -m alembic upgrade head

# Access PostgreSQL
docker-compose exec postgres psql -U ethioagri -d ethioagri_db
```

---

## Database Connection (from local machine)

```
Host: localhost
Port: 5432
User: ethioagri
Password: ethioagri_password
Database: ethioagri_db
```

---

## Next Steps

1. **Phase 2 Development:** See `IMPLEMENTATION_GUIDE.md`
2. **Database Schema:** View models in `backend/app/models/`
3. **API Documentation:** Open http://localhost:8000/docs
4. **System Architecture:** Review `README.md` and `PHASE_1_SUMMARY.md`

---

## Troubleshooting

### Services won't start
```bash
# Try rebuilding
docker-compose up --build -d

# Check Docker memory
docker info | grep Memory
```

### Port already in use
```bash
# Find what's using port 8000
lsof -i :8000

# Kill the process or change port in docker-compose.yml
```

### Database connection error
```bash
# Check PostgreSQL is running
docker-compose ps postgres

# View PostgreSQL logs
docker-compose logs postgres
```

---

## Project Structure

```
ETHIOAGRI INTELLIGENCE/
├── backend/              # Python FastAPI app
├── frontend/             # React TypeScript app  
├── ml/                   # ML models (Phase 8)
├── documentation/        # Project docs
├── docker-compose.yml    # Services
└── README.md            # Full guide
```

---

## Key Files

- **Configuration:** `backend/app/config.py`
- **Database Models:** `backend/app/models/*.py`
- **API Entry:** `backend/app/main.py`
- **Frontend Config:** `frontend/package.json`
- **Environment:** `backend/.env.example` and `frontend/.env.example`

---

## Support

- 📖 Read `IMPLEMENTATION_GUIDE.md` for detailed setup
- 📋 Check `PHASE_1_SUMMARY.md` for what's been completed
- 🏗️ Review `architecture.md` in documentation/
- 🐛 Check Docker logs: `docker-compose logs`

---

**Status:** ✅ Phase 1 Complete - Ready for Phase 2  
**Version:** 1.0.0  
**Last Updated:** December 2026
