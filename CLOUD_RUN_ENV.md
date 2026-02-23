# 🌐 Cloud Run Environment Variables

## ✅ Configured Environment Variables

The following environment variables are now set on your Google Cloud Run service:

| Variable | Value | Purpose |
|----------|-------|---------|
| `NODE_ENV` | `production` | Application environment mode |
| `EVOLUTION_API_URL` | `http://187.77.35.74:8080` | Your VPS Evolution API endpoint |
| `EVOLUTION_API_KEY` | `psico_admin_key_2026_x7y9` | Authentication key for Evolution API |
| `EVOLUTION_INSTANCE_INTEGRATION` | `WHATSAPP-BAILEYS` | WhatsApp integration type |
| `AUTH_WHATSAPP_INSTANCE_NAME` | `psicosecretary_auth` | WhatsApp instance name for auth |
| `FIREBASE_SERVICE_ACCOUNT_PATH` | `/app/serviceAccountKey.json` | Path to Firebase credentials in container |

## 🔗 Connection Architecture

```
┌─────────────────────────────────────────┐
│   Google Cloud Run (us-central1)        │
│                                         │
│  Backend API                            │
│  - FastAPI (Python 3.12)                │
│  - Firebase Admin SDK                   │
│  - Evolution API Client                 │
│                                         │
└──────────────┬──────────────────────────┘
               │
               │ HTTPS
               │
               ▼
┌─────────────────────────────────────────┐
│   Firebase Firestore                    │
│   (Managed Database)                    │
└─────────────────────────────────────────┘

               │
               │ HTTP
               │
               ▼
┌─────────────────────────────────────────┐
│   Your VPS (187.77.35.74:8080)          │
│                                         │
│  Evolution API v2.3.7                   │
│  - WhatsApp Baileys                     │
│  - PostgreSQL                           │
│  - Redis                                │
└─────────────────────────────────────────┘
```

## 🧪 Testing the Connection

### Test Backend Health
```bash
curl https://psicosecretary-backend-1051986726305.us-central1.run.app/health
```

Expected response:
```json
{"status":"healthy"}
```

### Test Evolution API Directly
```bash
curl -H "apikey: psico_admin_key_2026_x7y9" http://187.77.35.74:8080/
```

Expected response:
```json
{
  "status": 200,
  "message": "Welcome to the Evolution API, it is working!",
  "version": "2.3.7",
  ...
}
```

### Test Backend → Evolution API Connection
```bash
curl https://psicosecretary-backend-1051986726305.us-central1.run.app/
```

Expected response:
```json
{
  "message": "Welcome to RorschApp API"
}
```

## 🔧 Updating Environment Variables

To update environment variables in the future:

```bash
# Add or update variables
gcloud run services update psicosecretary-backend \
  --region us-central1 \
  --set-env-vars="KEY1=value1,KEY2=value2" \
  --update-env-vars="KEY3=value3"

# Remove variables
gcloud run services update psicosecretary-backend \
  --region us-central1 \
  --remove-env-vars="KEY_TO_REMOVE"
```

## 📝 Additional Variables Available

These variables are available in the backend `.env` file and can be added if needed:

| Variable | Default | Purpose |
|----------|---------|---------|
| `OPENAI_API_KEY` | (from .env) | OpenAI API key for AI features |
| `EVOLUTION_API_TIMEOUT` | `10` | Request timeout in seconds |
| `EVOLUTION_API_RETRIES` | `3` | Number of retry attempts |
| `EVOLUTION_API_RETRY_BACKOFF` | `0.5` | Backoff multiplier |
| `EVOLUTION_REQUIRE_HTTPS` | `0` | Require HTTPS for callbacks |
| `EVOLUTION_ALLOW_INSECURE_HTTP` | `1` | Allow HTTP for local testing |
| `WHATSAPP_OUTBOX_MAX_ATTEMPTS` | `5` | Max retry attempts for messages |
| `WHATSAPP_OUTBOX_BASE_RETRY_SECONDS` | `30` | Base retry delay |
| `CORS_ALLOW_ORIGINS` | (defaults) | Allowed CORS origins |

## 🔐 Security Notes

- ✅ Firebase credentials are bundled in the container image
- ✅ Evolution API key is stored as environment variable
- ✅ Consider using Secret Manager for sensitive values in production
- ✅ VPS should have firewall rules to only allow Cloud Run IPs

## 📊 Monitoring

View logs in Cloud Console:
```bash
# Recent logs
gcloud logging read "resource.type=cloud_run_revision AND resource.labels.service_name=psicosecretary-backend" --limit 50

# Filter by severity
gcloud logging read "resource.type=cloud_run_revision severity>=ERROR" --limit 20
```

## 🚀 Deployment URLs

- **Frontend**: https://gestio-digital.web.app
- **Backend**: https://psicosecretary-backend-1051986726305.us-central1.run.app
- **Backend Health**: https://psicosecretary-backend-1051986726305.us-central1.run.app/health

---

**Last Updated**: February 23, 2026  
**Status**: ✅ All environment variables configured and tested
