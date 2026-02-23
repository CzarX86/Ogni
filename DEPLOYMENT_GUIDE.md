# 🚀 PsicoSecretary Deployment Guide

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                        PRODUCTION                                │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  ┌──────────────────┐         ┌────────────────────────────┐   │
│  │   Firebase       │         │   Google Cloud Run         │   │
│  │   Hosting        │◄───────►│   (Backend API)            │   │
│  │                  │  HTTPS  │                            │   │
│  │  psicosecretary  │         │  gcr.io/gestio-digital/    │   │
│  │  .web.app        │         │  psicosecretary-backend    │   │
│  └──────────────────┘         └────────────┬───────────────┘   │
│                                            │                    │
│                                            │ API Calls           │
│                                            ▼                    │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │              Firebase Firestore (Database)               │   │
│  └─────────────────────────────────────────────────────────┘   │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│                        VPS (External)                            │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │              Docker Com Stack                            │   │
│  │  ┌─────────────────┐  ┌────────────┐  ┌──────────────┐  │   │
│  │  │ Evolution API   │  │ PostgreSQL │  │    Redis     │  │   │
│  │  │ (WhatsApp)      │  │  (Database)│  │   (Cache)    │  │   │
│  │  │ Port: 8080      │  │  Port: 5432│  │  Port: 6379  │  │   │
│  │  └─────────────────┘  └────────────┘  └──────────────┘  │   │
│  └──────────────────────────────────────────────────────────┘   │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

---

## 📦 Deployment Options

### Option 1: Firebase + Google Cloud Run (Recommended)

**Frontend**: Firebase Hosting  
**Backend**: Google Cloud Run (Serverless)  
**Database**: Firebase Firestore

#### Prerequisites
```bash
# Install Firebase CLI
npm install -g firebase-tools

# Install Google Cloud SDK
# https://cloud.google.com/sdk/docs/install

# Login to both services
firebase login
gcloud auth login
gcloud config set project gestio-digital
```

#### Deploy Everything
```bash
# From project root
npm run deploy
# OR
./deploy-production.sh
```

#### Deploy Frontend Only
```bash
npm run deploy:frontend
```

#### Deploy Backend Only
```bash
npm run deploy:backend
```

#### What Gets Deployed

**Frontend (Firebase Hosting):**
- Built Vue.js app from `frontend/dist`
- Static assets, HTML, CSS, JS
- Global CDN via Firebase
- URL: `https://psicosecretary.web.app`

**Backend (Cloud Run):**
- Docker container from `backend/Dockerfile`
- FastAPI application
- Auto-scales 0-10 instances
- URL: `https://psicosecretary-backend-xxx.run.app`

---

### Option 2: VPS with Docker (Self-Hosted)

**All Services**: Single VPS server  
**Management**: Docker Compose  
**Use Case**: Cost optimization, full control

#### VPS Requirements
- Ubuntu 22.04+ or similar
- Minimum 4GB RAM (8GB recommended)
- Docker + Docker Compose
- Public IP address
- Domain configured (optional)

#### Services to Deploy on VPS

1. **Evolution API** (WhatsApp integration)
2. **PostgreSQL** (Evolution database)
3. **Redis** (Evolution cache)
4. **Backend** (Optional - can use Cloud Run instead)

#### Docker Compose Files

**Production Stack** (`docker-compose.evolution.yml`):
```yaml
services:
  evolution-api:
    image: evoapicloud/evolution-api:v2.3.7
    ports:
      - "8080:8080"
    environment:
      - AUTHENTICATION_API_KEY=<your-production-key>
      - DATABASE_CONNECTION_URI=postgresql://...
      - CACHE_REDIS_URI=redis://...
  
  postgres:
    image: postgres:15-alpine
    volumes:
      - evolution_postgres_data:/var/lib/postgresql/data
  
  redis:
    image: redis:7-alpine
    volumes:
      - evolution_redis_data:/data
```

**Local Testing** (`docker-compose.local.yml`):
```yaml
# Same as above but with test credentials
# Use for local development before VPS deploy
```

#### VPS Deployment Steps

```bash
# 1. Copy files to VPS
scp -P 22 docker-compose.evolution.yml julio@YOUR_VPS_IP:/home/julio/
scp -P 22 .env.evolution julio@YOUR_VPS_IP:/home/julio/.env

# 2. SSH to VPS
ssh -p 22 julio@YOUR_VPS_IP

# 3. Start services
cd /home/julio
docker-compose -f docker-compose.evolution.yml up -d

# 4. Verify health
docker-compose -f docker-compose.evolution.yml ps
docker logs evolution_api

# 5. Test API
curl http://localhost:8080/
```

#### Health Monitoring

The VPS includes automated health checks:
- Monitors Evolution API, PostgreSQL, Redis
- CPU/Memory/Disk usage alerts
- WhatsApp notifications on failures
- Auto-restart on failure

```bash
# Configure cron job (runs every 30 min)
crontab -e
# Add: */30 * * * * /home/julio/health_check_production.sh
```

---

## 🔧 Backend Docker Image

### Current Dockerfile Status

**Location**: `backend/Dockerfile`

**Current Configuration**:
```dockerfile
FROM python:3.12-slim
PORT: 8080
Health Check: /health endpoint
User: non-root (app)
```

### ⚠️ IMPORTANT: VPS Docker Changes

**Do you need to pull changes to VPS?**

**YES** if:
- ✅ You've modified `backend/Dockerfile`
- ✅ You've updated `backend/requirements.txt`
- ✅ You've changed backend code
- ✅ You want to deploy backend to VPS instead of Cloud Run

**NO** if:
- ✅ Backend is running on Google Cloud Run
- ✅ Only Evolution API stack is on VPS
- ✅ No backend code changes since last deploy

### How to Update VPS Docker (if needed)

```bash
# On VPS, navigate to backend directory
cd /path/to/backend

# Pull latest code (if using git)
git pull origin main

# Rebuild Docker image
docker-compose build --no-cache

# Restart services
docker-compose down
docker-compose up -d

# Verify
docker ps
docker logs backend
```

### Backend Environment Variables (.env)

**Required for VPS Deploy**:
```bash
# Core
OPENAI_API_KEY=sk-...
FIREBASE_SERVICE_ACCOUNT_PATH=/app/serviceAccountKey.json

# Evolution API (VPS local)
EVOLUTION_API_URL=http://evolution-api:8080
EVOLUTION_API_KEY=your-production-key

# CORS
CORS_ALLOW_ORIGINS=https://psicosecretary.web.app

# Security
AUTH_OTP_SALT=random-salt-here
AUTH_OTP_TTL_MINUTES=10
```

---

## 📊 Deployment Comparison

| Aspect | Firebase + Cloud Run | VPS Docker |
|--------|---------------------|------------|
| **Frontend** | Firebase Hosting | Self-hosted (Nginx) |
| **Backend** | Cloud Run (serverless) | Docker container |
| **Database** | Firestore | PostgreSQL (self-managed) |
| **WhatsApp** | Evolution API on VPS | Evolution API on VPS |
| **Cost** | Pay-per-use (~$10-50/mo) | Fixed VPS (~$20-40/mo) |
| **Scaling** | Automatic | Manual |
| **Maintenance** | Minimal | Full responsibility |
| **Best For** | Production, reliability | Cost control, customization |

---

## 🔄 Hybrid Approach (Recommended)

**Current Setup**:
- ✅ **Frontend**: Firebase Hosting (CDN, fast)
- ✅ **Backend**: Google Cloud Run (auto-scale)
- ✅ **Database**: Firebase Firestore (managed)
- ✅ **WhatsApp**: Evolution API on VPS (cost-effective)

**Why This Works**:
1. Firebase handles static assets globally
2. Cloud Run scales backend automatically
3. Firestore is serverless and fast
4. Evolution API on VPS saves money (expensive on Cloud Run)

---

## 🚨 Common Issues

### Backend Deploy Fails

```bash
# Check Docker build
cd backend
docker build -t gcr.io/gestio-digital/psicosecretary-backend:latest .

# Check authentication
gcloud auth configure-docker

# Check project
gcloud config set project gestio-digital
```

### Evolution API Not Connecting

```bash
# On VPS
docker-compose -f docker-compose.evolution.yml logs evolution-api

# Check network
docker network ls
docker inspect evolution-api

# Verify API key
curl -H "apikey: your-key" http://localhost:8080/
```

### CORS Errors

Update `backend/.env`:
```bash
CORS_ALLOW_ORIGINS=https://psicosecretary.web.app,https://gestio-digital.firebaseapp.com
```

Rebuild and redeploy:
```bash
npm run deploy:backend
```

---

## 📝 Deployment Checklist

### Pre-Deploy
- [ ] Backend `.env` configured
- [ ] Firebase service account key available
- [ ] OpenAI API key set
- [ ] Evolution API credentials configured
- [ ] All tests passing locally

### Deploy
- [ ] Frontend builds without errors
- [ ] Backend Docker builds successfully
- [ ] Cloud Run deployment succeeds
- [ ] Firebase hosting deploy completes
- [ ] Evolution API running on VPS

### Post-Deploy
- [ ] Test login flow
- [ ] Test WhatsApp integration
- [ ] Verify Firestore connections
- [ ] Check error logging
- [ ] Monitor Cloud Run metrics
- [ ] Verify VPS health checks

---

## 🔗 Useful Commands

### Firebase
```bash
firebase login
firebase use gestio-digital
firebase deploy --only hosting
firebase hosting:channel deploy preview
```

### Google Cloud
```bash
gcloud config set project gestio-digital
gcloud run deploy psicosecretary-backend
gcloud run services describe psicosecretary-backend --region us-central1
gcloud logs read 'resource.type=cloud_run_revision' --limit 50
```

### Docker (VPS)
```bash
docker-compose -f docker-compose.evolution.yml up -d
docker-compose -f docker-compose.evolution.yml logs -f
docker ps --filter "health=healthy"
docker stats
```

### Health Check
```bash
# Frontend
curl https://psicosecretary.web.app

# Backend
curl https://psicosecretary-backend-xxx.run.app/health

# Evolution API (VPS)
curl http://YOUR_VPS_IP:8080/
```

---

## 📞 Support

**Deployment Issues**:
1. Check logs: `gcloud logs read` or `docker logs`
2. Verify environment variables
3. Test locally first: `npm run dev`
4. Check Firebase/Google Cloud status pages

**VPS Monitoring**:
- WhatsApp alerts configured
- Health check logs: `/home/julio/health_check_*.log`
- Backup locations: `/home/julio/backup_*`

---

**Last Updated**: February 2026  
**Version**: 2.0
