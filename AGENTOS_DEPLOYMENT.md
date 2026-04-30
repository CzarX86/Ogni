# AgentOS Deployment Guide

## Architecture Overview

**Recommended Approach: Hybrid (API in Backend + UI in Frontend)**

```
┌──────────────────────────────────────┐
│   Firebase Hosting (Vue.js)          │
│   psicosecretary.web.app             │
│                                      │
│   ┌──────────────────────────────┐   │
│   │  AdminAgentOps.vue           │   │
│   │  ┌────────────────────────┐  │   │
│   │  │  AgentOS UI (iframe)   │  │   │
│   │  └────────────────────────┘  │   │
│   └──────────────────────────────┘   │
└──────────────┬───────────────────────┘
               │
               │ API calls with JWT
               ▼
┌──────────────────────────────────────┐
│   Google Cloud Run                   │
│   Backend API (FastAPI)              │
│                                      │
│   ┌──────────────────────────────┐   │
│   │  AgentOS (mounted /agentos)  │   │
│   │  - JWT Auth                   │   │
│   │  - 50+ endpoints              │   │
│   │  - SSE streaming              │   │
│   └──────────────────────────────┘   │
└──────────────┬───────────────────────┘
               │
               ▼
┌──────────────────────────────────────┐
│   Firebase Firestore                 │
│   - Sessions                         │
│   - Memory                           │
│   - Knowledge                        │
│   - Traces                           │
└──────────────────────────────────────┘
```

## Environment Variables

### Backend (Cloud Run)

```bash
# AgentOS Configuration
AGENTOS_BASE_URL=https://psicosecretary-backend-xxx.run.app/agentos
AGENTOS_API_URL=                          # Optional, if different from base
AGENTOS_TOKEN_SECRET=<secure-random-secret>
AGENTOS_TOKEN_EXPIRY_HOURS=24
```

### Frontend (Firebase Hosting)

```bash
VITE_AGENTOS_BASE_URL=https://psicosecretary-backend-xxx.run.app/agentos
```

## Setup Steps

### 1. Generate Secure Token Secret

```bash
python3 -c "import secrets; print(secrets.token_urlsafe(32))"
# Copy the output - this is your secret
```

### 2. Update Cloud Run Environment

```bash
# Set token secret (replace with your generated secret)
gcloud run services update psicosecretary-backend \
  --region us-central1 \
  --set-env-vars="AGENTOS_TOKEN_SECRET=your-secret-from-step-1"

# Set base URL (replace with your actual Cloud Run URL)
gcloud run services update psicosecretary-backend \
  --region us-central1 \
  --set-env-vars="AGENTOS_BASE_URL=https://psicosecretary-backend-1051986726305.us-central1.run.app/agentos"

# Increase resources for AgentOS
gcloud run services update psicosecretary-backend \
  --region us-central1 \
  --memory 2Gi \
  --cpu 2
```

### 3. Enable AgentOS in Backend

Edit `backend/app/main.py`:

```python
# Add after all router includes (around line 70, before scheduler setup)

# ... existing router includes ...
app.include_router(auth_public_router)
app.include_router(accountants_public_router)

# === ADD THIS SECTION ===
# Enable AgentOS integration
from app.services.agentos import attach_agentos
attach_agentos(app)
# ========================

# Configurar jobs periódicos
jobs_registered = False
# ... rest of file ...
```

### 4. Update Frontend Environment

Create/edit `frontend/.env.production`:

```bash
VITE_AGENTOS_BASE_URL=https://psicosecretary-backend-1051986726305.us-central1.run.app/agentos
```

### 5. Deploy

```bash
# Deploy backend
npm run deploy:backend

# Deploy frontend
npm run deploy:frontend
```

### 6. Verify Deployment

```bash
# Test AgentOS is mounted
curl https://your-cloud-run-url/agentos/status

# Expected response:
# {"detail":"Not Found"} or similar (endpoint may not exist yet, but should not 404 on path)

# Test token endpoint (requires auth)
curl -H "Authorization: Bearer YOUR_FIREBASE_TOKEN" \
  https://your-cloud-run-url/admin/agentos/token
```

### 7. Access in Application

1. Navigate to: `https://psicosecretary.web.app/admin/agent-ops`
2. Token is automatically generated
3. AgentOS UI loads in embedded iframe

## Resource Requirements

### Minimum (Development/Testing)
- Memory: 1Gi
- CPU: 1
- Concurrency: 40

### Recommended (Production)
- Memory: 2Gi
- CPU: 2
- Concurrency: 80

### High Traffic
- Memory: 4Gi
- CPU: 4
- Concurrency: 100

## Monitoring

### Key Metrics

Watch these in Google Cloud Console:

1. **Memory Utilization** - Alert if >80%
2. **CPU Utilization** - Alert if >70%
3. **Request Latency** - p95 should be <2s
4. **Cold Start Time** - Should be <15 seconds

### Log Queries

```bash
# AgentOS mount status
gcloud logging read "resource.type=cloud_run_revision AND textPayload:'AgentOS'" --limit 20

# Errors in AgentOS
gcloud logging read "resource.type=cloud_run_revision severity>=ERROR textPayload:'agentos'" --limit 50

# Token generation
gcloud logging read "resource.type=cloud_run_revision textPayload:'agentos/token'" --limit 20
```

## Troubleshooting

### AgentOS Not Mounting

**Check logs:**
```bash
gcloud logging read "resource.type=cloud_run_revision" --limit 50
```

**Verify environment variables:**
```bash
gcloud run services describe psicosecretary-backend --region us-central1 --format="value(spec.template.spec.containers[0].env)"
```

### Iframe Not Loading

**Check browser console for:**
- CORS errors
- Token expiration
- Network errors

**Verify frontend env:**
```bash
# In browser console
console.log(import.meta.env.VITE_AGENTOS_BASE_URL)
```

### Token Generation Fails

**Verify Firebase Auth:**
- User must be authenticated
- User must have owner role

**Check endpoint:**
```bash
curl -v -H "Authorization: Bearer YOUR_TOKEN" \
  https://your-cloud-run-url/admin/agentos/token
```

## Security Considerations

### Token Secret

- Use strong random secret (32+ characters)
- Rotate every 90 days
- Never commit to version control
- Store in Secret Manager for production

### CORS Configuration

AgentOS is configured to accept requests from:
- Firebase Hosting domains
- localhost (development)

### Iframe Security

Sandbox attributes in AdminAgentOps.vue:
```html
sandbox="allow-scripts allow-same-origin allow-forms allow-popups"
```

## Future: Microservice Migration (Option B)

If AgentOS usage grows, migrate to separate service:

### 1. Create Standalone Entry Point

Create `backend/app/agentos_main.py`:

```python
from fastapi import FastAPI
from app.services.agentos import attach_agentos

app = FastAPI(title="AgentOS")
attach_agentos(app)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8080)
```

### 2. Create Separate Dockerfile

```dockerfile
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
EXPOSE 8080
CMD ["python", "-m", "uvicorn", "app.agentos_main:app", "--host", "0.0.0.0", "--port", "8080"]
```

### 3. Deploy as Separate Service

```bash
# Build and push
docker build -t gcr.io/gestio-digital/psicosecretary-agentos:latest -f backend/Dockerfile.agentos .
docker push gcr.io/gestio-digital/psicosecretary-agentos:latest

# Deploy
gcloud run deploy psicosecretary-agentos \
  --image gcr.io/gestio-digital/psicosecretary-agentos:latest \
  --platform managed \
  --region us-central1 \
  --memory 1Gi \
  --cpu 1
```

### 4. Update Frontend

Update `VITE_AGENTOS_BASE_URL` to point to new service URL.

## Cost Estimation

### Current (Mounted in Backend)

- **Cloud Run**: Included in existing service
- **Additional cost**: ~$0-10/month (increased memory/CPU)

### If Migrated to Microservice

- **Cloud Run**: Separate service
- **Estimated cost**: $20-50/month (depending on usage)
- **Benefits**: Independent scaling, better isolation

## Support

For issues or questions:
1. Check logs in Cloud Console
2. Review AgentOS documentation: https://docs.agno.com/os
3. Check AdminAgentOps.vue for frontend implementation details
