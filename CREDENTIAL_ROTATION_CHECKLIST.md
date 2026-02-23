# 🔑 Credential Rotation Checklist

**URGENT:** These credentials were exposed in git history and MUST be rotated immediately.

**Date Created:** February 22, 2026  
**Priority:** 🔴 CRITICAL

---

## Overview

The following credentials were found in git history and are considered **compromised**. They must be rotated before the next production deployment.

---

## 1. Firebase Admin SDK Keys

### 🔴 CRITICAL

**Files Exposed:**
- `backend/gestio-digital-firebase-adminsdk-fbsvc-ec83f9f87b.json`
- `gestio-digital-firebase-adminsdk-fbsvc-4428de4bc5.json` (root)

**Risk:** Full admin access to Firebase project, including Firestore database, Authentication, and all services.

### Rotation Steps:

1. **Generate New Service Account Key:**
   - Go to [Firebase Console](https://console.firebase.google.com/)
   - Select your project: `gestio-digital` (or `psicosecretary`)
   - Go to **Project Settings** ⚙️ → **Service Accounts** tab
   - Click **Generate New Private Key**
   - Save the new JSON file securely

2. **Revoke Old Keys:**
   - In the same **Service Accounts** section
   - Find the old service account
   - Click the three dots menu → **Delete** or **Revoke**
   - Confirm revocation

3. **Update Local Configuration:**
   ```bash
   # Save new key to backend directory
   cp /path/to/new-key.json backend/gestio-digital-firebase-adminsdk-fbsvc-NEW.json
   
   # Update .env file
   echo "FIREBASE_SERVICE_ACCOUNT_PATH=/path/to/backend/gestio-digital-firebase-adminsdk-fbsvc-NEW.json" >> backend/.env
   ```

4. **Update Production:**
   - Upload new key to your hosting platform (Firebase Hosting, Cloud Run, etc.)
   - Update environment variable `FIREBASE_SERVICE_ACCOUNT_PATH`
   - Restart the application

5. **Verify:**
   - Test authentication flow
   - Verify Firestore read/write operations
   - Check Firebase Authentication integration

---

## 2. OpenAI API Key

### 🔴 CRITICAL

**Exposed Value:** `sk-proj-OTtCP7facKvGQVPiS6eHus7CPp9OIWdRJZmYEkUSurT6AETxMnq_qi32mbmh_II5...`

**Risk:** Unauthorized API usage, financial liability, potential data leakage through AI models.

### Rotation Steps:

1. **Revoke Old Key:**
   - Go to [OpenAI Platform](https://platform.openai.com/api-keys)
   - Find the exposed key
   - Click the trash icon to delete it
   - Confirm deletion

2. **Generate New Key:**
   - Click **Create new secret key**
   - Give it a descriptive name (e.g., "PsicoSecretary Production")
   - Select appropriate permissions (minimal required)
   - Copy the new key immediately (won't be shown again)

3. **Update Local Configuration:**
   ```bash
   # Update backend/.env
   echo "OPENAI_API_KEY=sk-proj-NEW_KEY_HERE" >> backend/.env
   ```

4. **Update Production:**
   - Update environment variable in hosting platform
   - For Cloud Run: `gcloud run services update psicosecretary-backend --set-env-vars OPENAI_API_KEY=new_key`
   - For Firebase Functions: `firebase functions:secrets:set OPENAI_API_KEY`

5. **Verify:**
   - Test AI features in the application
   - Check usage dashboard for any unauthorized usage
   - Review billing for unexpected charges

---

## 3. DeepSeek API Key

### 🔴 CRITICAL

**Exposed Value:** `sk-08f1b67e57514863983070f18863e687`

**Risk:** Unauthorized API usage, financial liability.

### Rotation Steps:

1. **Revoke Old Key:**
   - Go to [DeepSeek Platform](https://platform.deepseek.com/)
   - Navigate to API Keys section
   - Delete the exposed key

2. **Generate New Key:**
   - Create a new API key
   - Copy and save securely

3. **Update Local Configuration:**
   ```bash
   # Update backend/.env
   echo "DEEPSEEK_API_KEY=sk-NEW_KEY_HERE" >> backend/.env
   ```

4. **Update Production:**
   - Update environment variable in hosting platform
   - Restart services

5. **Verify:**
   - Test DeepSeek integration
   - Monitor usage for anomalies

---

## 4. Evolution API Key

### 🔴 CRITICAL

**Exposed Values:**
- `backend/.env`: `EVOLUTION_API_KEY=psico_admin_key_2026_x7y9`
- `docker/evolution/.env.evolution`: `AUTHENTICATION_API_KEY=psico_admin_key_2026_x7y9`

**Risk:** Unauthorized WhatsApp integration, message interception, spam sending.

### Rotation Steps:

1. **Update Evolution API Configuration:**
   - Access your Evolution API instance
   - Go to API Key settings
   - Generate a new secure API key

   **Recommended: Use a cryptographically secure key:**
   ```bash
   # Generate a secure random key (64 characters)
   openssl rand -hex 32
   # Example output: a1b2c3d4e5f6... (use this)
   ```

2. **Update Local Configuration:**
   ```bash
   # Update backend/.env
   echo "EVOLUTION_API_KEY=NEW_SECURE_KEY_HERE" >> backend/.env
   
   # Update docker/evolution/.env.evolution
   echo "AUTHENTICATION_API_KEY=NEW_SECURE_KEY_HERE" >> docker/evolution/.env.evolution
   ```

3. **Update Production:**
   - Update Evolution API instance configuration
   - Update backend environment variables
   - Restart both services

4. **Verify:**
   - Test WhatsApp integration
   - Verify message sending/receiving
   - Check instance connection status

---

## 5. Database Passwords (Recommended)

### 🟡 HIGH

**Current:** `evolution_password` (weak, predictable)

**Risk:** If Docker ports are exposed, database compromise.

### Rotation Steps:

1. **Generate Secure Password:**
   ```bash
   # Generate a secure random password (32 characters)
   openssl rand -base64 24
   ```

2. **Update Docker Compose:**
   ```yaml
   # docker-compose.local.yml
   environment:
     POSTGRES_PASSWORD: NEW_SECURE_PASSWORD_HERE
   ```

3. **Migrate Data (if needed):**
   - Export existing data
   - Update password
   - Import data

4. **Verify:**
   - Test database connection
   - Verify application functionality

---

## 6. Additional Secrets to Consider

### 🟡 MEDIUM Priority

| Secret | Current Status | Action |
|--------|----------------|--------|
| `AUTH_OTP_SALT` | Not set / empty | Generate secure random value |
| `INVITATION_OTP_SALT` | Not set / empty | Generate secure random value |
| `EVOLUTION_WEBHOOK_SECRET` | Optional | Generate if using webhooks |
| `WEBPUSH_VAPID_PRIVATE_KEY` | Not set | Generate if using push notifications |
| `RESEND_API_KEY` | Not set | Generate if using email |

### Generate Secure Random Values:

```bash
# For salts and secrets (32+ characters recommended)
openssl rand -hex 32

# For passwords (alphanumeric + symbols)
openssl rand -base64 32

# URL-safe tokens
python3 -c "import secrets; print(secrets.token_urlsafe(32))"
```

---

## Post-Rotation Verification

After rotating all credentials:

### 1. Local Development
```bash
cd backend
source venv/bin/activate
uvicorn app.main:app --reload

# Test:
# - Login flow
# - AI features
# - WhatsApp integration
# - Database operations
```

### 2. Production Deployment
```bash
# Verify environment variables
gcloud run services describe psicosecretary-backend --region us-central1 --format="value(spec.template.spec.containers[0].env)"

# Check logs for errors
gcloud run logs read psicosecretary-backend --region us-central1 --limit 50
```

### 3. Security Verification
- [ ] Run `git log --all -- '*firebase-adminsdk*' '*.env*'` - should return empty
- [ ] Run `git status` - no sensitive files should be tracked
- [ ] Check `.gitignore` files include all sensitive patterns
- [ ] Verify `MOCK_AUTH` is not set in production

---

## Emergency Contacts

If you encounter issues during rotation:

| Service | Support |
|---------|---------|
| Firebase | [Firebase Support](https://firebase.google.com/support) |
| OpenAI | [OpenAI Help](https://help.openai.com/) |
| DeepSeek | [DeepSeek Support](https://platform.deepseek.com/) |
| Evolution API | [Evolution Docs](https://docs.evolution-api.com/) |

---

## Checklist Summary

- [ ] Firebase Admin SDK keys rotated
- [ ] OpenAI API key rotated
- [ ] DeepSeek API key rotated
- [ ] Evolution API key rotated
- [ ] Database passwords updated (recommended)
- [ ] Additional salts/secrets generated
- [ ] Local configuration updated
- [ ] Production environment updated
- [ ] All features tested and working
- [ ] Git history verified clean
- [ ] Monitoring enabled for unauthorized usage

---

**⚠️ IMPORTANT:** After completing rotation, delete any backup copies of the old credentials from:
- Local downloads folder
- Browser downloads
- Email attachments
- Chat history
- Password managers (if they synced the exposed values)
