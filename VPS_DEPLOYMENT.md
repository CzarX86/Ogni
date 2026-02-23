# 🚀 VPS Evolution API Deployment Guide

## Current Status

### Your Local Configuration (`docker-compose.local.yml`)
```yaml
image: evoapicloud/evolution-api:v2.3.7  # Current version
```

### Latest Version Available
**v2.3.7** (December 5, 2025) - ✅ **You're up to date!**

---

## 📋 Do You Need to Pull Changes to VPS?

### ❌ NO - If Your VPS is Already Running v2.3.7

Your local config uses **v2.3.7**, which is the latest stable version.

**Check your VPS version:**
```bash
# SSH to VPS
ssh -p 22 julio@187.77.35.74

# Check running version
docker ps | grep evolution
# OR
docker inspect evolution_api | grep Image
```

If it shows `v2.3.7`, **no update needed**.

---

### ✅ YES - Pull These Changes If:

1. **VPS is running an older version** (e.g., v2.3.5, v2.3.6)
2. **You want to update the docker-compose configuration**
3. **Security patches or bug fixes needed**

---

## 🔄 How to Update VPS

### Option 1: Update Existing Stack

```bash
# 1. SSH to VPS
ssh -p 22 julio@187.77.35.74

# 2. Navigate to deployment directory
cd /home/julio

# 3. Stop current services
docker-compose -f docker-compose.evolution.yml down

# 4. Pull latest images
docker-compose -f docker-compose.evolution.yml pull

# 5. Restart with updated version
docker-compose -f docker-compose.evolution.yml up -d

# 6. Verify
docker ps
docker logs evolution_api
```

### Option 2: Full Redeploy (Recommended for Major Changes)

```bash
# On your local machine

# 1. Copy updated docker-compose file
scp -P 22 docker-compose.local.yml julio@187.77.35.74:/home/julio/docker-compose.evolution.yml

# 2. Copy environment file (if you have one)
scp -P 22 .env.evolution julio@187.77.35.74:/home/julio/.env

# 3. SSH to VPS
ssh -p 22 julio@187.77.35.74

# 4. Deploy
cd /home/julio
docker-compose -f docker-compose.evolution.yml down
docker-compose -f docker-compose.evolution.yml pull
docker-compose -f docker-compose.evolution.yml up -d

# 5. Verify health
docker-compose -f docker-compose.evolution.yml ps
```

---

## 📊 Version Comparison

| Component | Local | VPS (Check) | Latest | Update Needed? |
|-----------|-------|-------------|--------|----------------|
| Evolution API | v2.3.7 | ? | v2.3.7 | Only if VPS < v2.3.7 |
| PostgreSQL | 15-alpine | ? | 15-alpine | No |
| Redis | 7-alpine | ? | 7-alpine | No |

---

## 🔧 Production Docker Compose Template

Create this file on your VPS at `/home/julio/docker-compose.evolution.yml`:

```yaml
version: "3.8"

services:
  evolution-api:
    image: evoapicloud/evolution-api:v2.3.7
    container_name: evolution_api
    restart: always
    ports:
      - "8080:8080"
    environment:
      - SERVER_TYPE=http
      - SERVER_PORT=8080
      - SERVER_URL=http://YOUR_VPS_IP:8080
      - AUTHENTICATION_TYPE=apikey
      - AUTHENTICATION_API_KEY=psico_admin_key_2026_x7y9
      - DATABASE_ENABLED=true
      - DATABASE_PROVIDER=postgresql
      - DATABASE_CONNECTION_URI=postgresql://evolution:evolution_password@postgres:5432/evolution?sslmode=disable
      - DATABASE_CONNECTION_CLIENT_NAME=evolution_api
      - CACHE_REDIS_ENABLED=true
      - CACHE_REDIS_URI=redis://redis:6379
      - CACHE_REDIS_PREFIX_KEY=evolution
      - CACHE_REDIS_SAVE_INSTANCES=true
      - LOG_LEVEL=info
    volumes:
      - evolution_instances:/evolution/instances
    networks:
      - evolution_network
    depends_on:
      postgres:
        condition: service_healthy
      redis:
        condition: service_healthy
    healthcheck:
      test: ["CMD-SHELL", "wget -q --spider http://localhost:8080/ || exit 1"]
      interval: 30s
      timeout: 15s
      retries: 5
      start_period: 90s

  postgres:
    image: postgres:15-alpine
    container_name: evolution_postgres
    restart: always
    environment:
      POSTGRES_DB: evolution
      POSTGRES_USER: evolution
      POSTGRES_PASSWORD: evolution_password
    volumes:
      - evolution_postgres_data:/var/lib/postgresql/data
    networks:
      - evolution_network
    healthcheck:
      test: ["CMD-SHELL", "psql -U evolution -d evolution -c 'SELECT 1' >/dev/null 2>&1"]
      interval: 30s
      timeout: 10s
      retries: 5
      start_period: 30s

  redis:
    image: redis:7-alpine
    container_name: evolution_redis
    restart: always
    volumes:
      - evolution_redis_data:/data
    networks:
      - evolution_network
    healthcheck:
      test: ["CMD", "redis-cli", "--raw", "incr", "ping"]
      interval: 30s
      timeout: 10s
      retries: 3
      start_period: 10s

volumes:
  evolution_postgres_data:
  evolution_redis_data:
  evolution_instances:

networks:
  evolution_network:
    driver: bridge
```

---

## ✅ Post-Deploy Verification

```bash
# 1. Check all containers are running
docker ps --filter "network=evolution_network"

# 2. Verify health status
docker ps --filter "health=healthy"

# 3. Test Evolution API
curl http://localhost:8080/

# 4. Check logs
docker logs evolution_api --tail 50

# 5. Test from backend container (if applicable)
docker exec psicosecretary-backend curl http://evolution-api:8080/
```

---

## 🔗 Backend Integration

After updating Evolution API on VPS, update your backend `.env`:

```bash
# Backend .env (on Cloud Run or VPS)
EVOLUTION_API_URL=http://YOUR_VPS_IP:8080
EVOLUTION_API_KEY=psico_admin_key_2026_x7y9
EVOLUTION_API_TIMEOUT=10
EVOLUTION_API_RETRIES=3
```

**Redeploy backend:**
```bash
npm run deploy:backend
```

---

## 📈 Evolution API v2.3.7 Features

Latest version includes:
- ✅ WhatsApp Baileys stable
- ✅ Message retry mechanism
- ✅ Improved webhook reliability
- ✅ Better memory management
- ✅ Session persistence improvements

---

## 🚨 Troubleshooting

### Evolution API Won't Start
```bash
# Check logs
docker logs evolution_api

# Restart stack
docker-compose down
docker-compose up -d

# Check port conflicts
netstat -tulpn | grep 8080
```

### Database Connection Issues
```bash
# Check PostgreSQL health
docker-compose ps postgres

# Test connection
docker exec evolution_postgres psql -U evolution -d evolution -c "SELECT 1"
```

### Redis Cache Problems
```bash
# Check Redis health
docker-compose ps redis

# Test Redis
docker exec evolution_redis redis-cli ping
```

---

## 📞 Quick Commands Reference

```bash
# View all containers
docker ps -a

# View logs
docker-compose logs -f evolution-api

# Restart service
docker-compose restart evolution-api

# Update image
docker-compose pull && docker-compose up -d

# Clean up old images
docker image prune -f

# Check disk usage
docker system df
```

---

**Last Updated**: February 22, 2026  
**Current Version**: v2.3.7  
**Status**: ✅ Up to date
