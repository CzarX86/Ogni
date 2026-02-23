# 🔒 Security Hardening Checklist

**Project:** PsicoSecretary  
**Last Updated:** February 22, 2026  
**Status:** Active Document

---

## ✅ Completed Actions

### 1. Git Security
- [x] Updated root `.gitignore` to exclude sensitive files
- [x] Updated `backend/.gitignore` with comprehensive exclusions
- [x] Updated `evolution/.gitignore` with comprehensive exclusions
- [x] Removed Firebase service account JSON files from git tracking
- [x] Removed `.env.evolution` from git tracking
- [x] Cleaned git history using `git filter-branch`
- [x] Ran garbage collection to remove orphaned objects

### 2. Authentication Hardening
- [x] Added production environment detection (`_is_production_environment()`)
- [x] Blocked `MOCK_AUTH` bypass in production environments
- [x] Added security violation logging for production bypass attempts
- [x] Changed fallback error message to not expose internal details

---

## 🔴 CRITICAL: Immediate Actions Required

These actions **MUST** be completed before the next deployment:

### 1. Rotate Exposed Credentials

**Status:** ⏳ PENDING - Manual action required

The following credentials were exposed in git history and **MUST** be rotated:

| Credential | Location | Priority | Status |
|------------|----------|----------|--------|
| Firebase Admin SDK Key | `backend/gestio-digital-firebase-adminsdk-fbsvc-ec83f9f87b.json` | 🔴 CRITICAL | ⏳ Pending |
| Firebase Admin SDK Key | `gestio-digital-firebase-adminsdk-fbsvc-4428de4bc5.json` (root) | 🔴 CRITICAL | ⏳ Pending |
| OpenAI API Key | `backend/.env` | 🔴 CRITICAL | ⏳ Pending |
| DeepSeek API Key | `backend/.env` | 🔴 CRITICAL | ⏳ Pending |
| Evolution API Key | `backend/.env` + `docker/evolution/.env.evolution` | 🔴 CRITICAL | ⏳ Pending |

**See:** [`CREDENTIAL_ROTATION_CHECKLIST.md`](./CREDENTIAL_ROTATION_CHECKLIST.md) for detailed instructions.

### 2. Update Production Environment

After rotating credentials:

- [ ] Update production environment variables with new credentials
- [ ] Remove `MOCK_AUTH=1` from any production/staging configurations
- [ ] Verify `ENV=production` is set in production environment
- [ ] Test authentication flow with new credentials

---

## 🟡 HIGH Priority: Short-Term Actions

Complete these within 1 week:

### 3. Environment Configuration
- [ ] Set `ENV=production` in all production environments
- [ ] Set `EVOLUTION_ALLOW_INSECURE_HTTP=0` to enforce HTTPS
- [ ] Set `AUTH_OTP_SALT` with a cryptographically secure random value (min 32 chars)
- [ ] Set `AUTH_OTP_SALT_STRICT=1` to enforce salt configuration
- [ ] Set `EVOLUTION_REQUIRE_HTTPS=1` for Evolution API

### 4. Firebase Security Rules Review
- [ ] Review Firestore rules for `resource == null` conditions
- [ ] Test rules with Firebase Emulator before deploying
- [ ] Enable Firebase App Check for additional protection
- [ ] Review Firebase Authentication settings (session duration, etc.)

### 5. Database Security
- [ ] Change default PostgreSQL password in `docker-compose.local.yml`
- [ ] Add Redis password authentication
- [ ] Enable SSL/TLS for database connections in production
- [ ] Review database user permissions (principle of least privilege)

### 6. CORS Configuration
- [ ] Review CORS origins in `backend/app/main.py`
- [ ] Remove localhost origins from production configuration
- [ ] Consider implementing CSRF protection for sensitive operations

---

## 🟢 MEDIUM Priority: Medium-Term Actions

Complete these within 1 month:

### 7. Secrets Management
- [ ] Migrate secrets to Google Secret Manager or similar
- [ ] Remove all hardcoded secrets from codebase
- [ ] Implement secret rotation automation
- [ ] Set up secret access auditing

### 8. Rate Limiting & DDoS Protection
- [ ] Implement rate limiting on authentication endpoints
- [ ] Add rate limiting on OTP generation/verification
- [ ] Configure Cloudflare/CDN rate limiting
- [ ] Set up abuse detection and automatic blocking

### 9. Monitoring & Alerting
- [ ] Set up security event logging (failed logins, bypass attempts)
- [ ] Configure alerts for security violations
- [ ] Implement audit logging for sensitive operations
- [ ] Set up uptime monitoring with security checks

### 10. Access Control Review
- [ ] Audit `OWNER_EMAILS` list in `backend/app/services/auth.py`
- [ ] Implement role-based access control (RBAC) properly
- [ ] Review and document all admin endpoints
- [ ] Implement principle of least privilege everywhere

---

## 🔵 LOW Priority: Ongoing Improvements

### 11. Code Security
- [ ] Add security headers to API responses
- [ ] Implement input validation on all endpoints
- [ ] Add SQL injection prevention (parameterized queries)
- [ ] Review and fix all TODO/FIXME/HACK comments

### 12. Dependency Security
- [ ] Set up automated dependency scanning (Dependabot, Snyk)
- [ ] Review and update outdated dependencies
- [ ] Pin all dependency versions
- [ ] Remove unused dependencies

### 13. Infrastructure Security
- [ ] Enable firewall rules on cloud infrastructure
- [ ] Implement network segmentation
- [ ] Set up VPC for backend services
- [ ] Enable private networking where possible

### 14. Compliance & Documentation
- [ ] Update `docs/SECURITY_LGPD.md` with current practices
- [ ] Document incident response procedures
- [ ] Create runbook for security incidents
- [ ] Schedule regular security audits

---

## 📋 Pre-Deployment Checklist

Before any production deployment, verify:

- [ ] `ENV=production` is set
- [ ] `MOCK_AUTH` is NOT set or is `0`
- [ ] All credentials are rotated and secure
- [ ] No `.env` files are committed
- [ ] No service account keys are in the repository
- [ ] HTTPS is enforced for all external connections
- [ ] Rate limiting is enabled
- [ ] Monitoring and alerting are active
- [ ] Security headers are configured
- [ ] Backup and recovery procedures are tested

---

## 🚨 Incident Response

If you suspect a security breach:

1. **Immediate Actions:**
   - Rotate ALL credentials immediately
   - Review audit logs for suspicious activity
   - Check for unauthorized data access
   - Enable additional logging

2. **Assessment:**
   - Determine scope of potential exposure
   - Identify affected users/data
   - Document timeline of events

3. **Remediation:**
   - Patch the vulnerability
   - Rotate credentials again if needed
   - Update security measures

4. **Communication:**
   - Notify affected users if required by law
   - Document the incident
   - Update security procedures

---

## 📞 Security Contacts

| Role | Contact |
|------|---------|
| Security Lead | julio.cezar777@gmail.com |
| Backup Contact | admin@psicosecretary.com |

---

## 📚 Related Documents

- [`CREDENTIAL_ROTATION_CHECKLIST.md`](./CREDENTIAL_ROTATION_CHECKLIST.md) - Detailed credential rotation steps
- [`docs/SECURITY_LGPD.md`](./docs/SECURITY_LGPD.md) - LGPD compliance documentation
- [`docs/RUNBOOK.md`](./docs/RUNBOOK.md) - Operational runbook

---

**Note:** This document should be reviewed and updated quarterly or after any security incident.
