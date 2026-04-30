# Monitoring & Observability Guide

## Overview

This guide shows you how to monitor PsicoSecretary using the built-in observability features.

---

## 1. Logging Architecture

### Log Levels

```python
import logging

logger = logging.getLogger(__name__)

# Debug - Detailed technical information
logger.debug(f"Processing request: {request_id}")

# Info - Normal operational messages
logger.info(f"User {user_id} logged in")

# Warning - Something unexpected but handled
logger.warning(f"Rate limit approaching for user {user_id}")

# Error - Something failed but system continues
logger.error(f"Failed to process payment: {error}")

# Critical - System instability
logger.critical(f"Database connection lost")
```

### Structured Logging

All logs are JSON-formatted for easy parsing:

```json
{
  "level": "INFO",
  "message": "TOOL_CALL_START",
  "agent": "SchedulingSpecialist",
  "tool": "list_appointments",
  "timestamp": "2024-01-15T14:30:00Z"
}
```

---

## 2. Agent Observability

### Agent Hooks

The system automatically logs:

**Agent Execution:**
```
AGENT_RUN_START | agent=RorschSecretary | message_preview=Schedule... | timestamp=...
AGENT_RUN_END | agent=RorschSecretary | timestamp=... | response_preview=I found...
```

**Tool Calls:**
```
TOOL_CALL_START | agent=SchedulingSpecialist | tool=list_appointments | timestamp=...
TOOL_CALL_END | agent=SchedulingSpecialist | tool=list_appointments | success=True | duration_ms=45.23
```

**Errors:**
```
TOOL_ERROR | agent=SchedulingSpecialist | tool=list_appointments | error_type=TimeoutError | error=...
AGENT_ERROR | agent=RorschSecretary | error_type=AgentExecutionError | error=...
```

### Monitoring Agent Performance

```python
# Check agent status
from app.agents.orchestrator import SecretaryOrchestrator

orchestrator = SecretaryOrchestrator(tenant_id="psy-123")
status = orchestrator.get_team_status()

print(status)
# {
#   "team_name": "SecretaryTeam",
#   "mode": "routing",
#   "agents": [
#     {"name": "SchedulingSpecialist", "role": "Appointment management"},
#     {"name": "PatientCareSpecialist", "role": "Patient records"},
#     ...
#   ]
# }
```

---

## 3. Error Monitoring

### Error Framework

All errors are standardized:

```python
from app.errors import (
    PsicoSecretaryError,
    AgentExecutionError,
    DataNotFoundError,
    AuthenticationError,
)

# Raise error
raise DataNotFoundError("Patient", patient_id)

# Handle error
try:
    # Operation
except PsicoSecretaryError as e:
    logger.error(f"Error: {e.code} - {e.message}")
    return e.to_dict()
```

### Error Categories

| Category | Status Code | Examples |
|----------|-------------|----------|
| **Client Errors** | 4xx | Validation, Not Found, Auth |
| **Server Errors** | 5xx | Agent failure, DB error |
| **Retryable** | 503, 504 | Timeout, Unavailable |

### Error Dashboard Query

```sql
-- Count errors by type (last 24h)
SELECT 
  error_code,
  COUNT(*) as count
FROM logs
WHERE severity >= ERROR
  AND timestamp > NOW() - INTERVAL 24 HOUR
GROUP BY error_code
ORDER BY count DESC
```

---

## 4. Performance Monitoring

### Key Metrics

**Response Time:**
- API p50: < 200ms
- API p95: < 500ms
- API p99: < 1000ms
- Agent execution: < 30s

**Throughput:**
- Requests per second
- Concurrent users
- Tool calls per minute

**Resource Usage:**
- Memory utilization
- CPU utilization
- Database connections

### Monitoring Queries

**Slow API Calls:**
```sql
SELECT 
  path,
  AVG(duration_ms) as avg_duration,
  MAX(duration_ms) as max_duration,
  COUNT(*) as count
FROM logs
WHERE duration_ms > 1000
GROUP BY path
ORDER BY avg_duration DESC
```

**Agent Performance:**
```sql
SELECT 
  agent_name,
  AVG(duration_ms) as avg_duration,
  COUNT(*) as executions,
  SUM(CASE WHEN success = false THEN 1 ELSE 0 END) as failures
FROM agent_executions
WHERE timestamp > NOW() - INTERVAL 24 HOUR
GROUP BY agent_name
```

---

## 5. AgentOS Monitoring

### Access AgentOS Dashboard

1. **Get Access Token:**
```bash
curl -X POST https://your-cloud-run-url/admin/agentos/token \
  -H "Authorization: Bearer YOUR_FIREBASE_TOKEN"
```

2. **Access Dashboard:**
```
https://your-cloud-run-url/agentos?token=YOUR_TOKEN
```

### AgentOS Metrics

The dashboard shows:
- Active agents
- Session history
- Tool executions
- Trace logs
- Agent conversations

### Usage Statistics

```bash
# Get usage stats
curl https://your-cloud-run-url/admin/agentos/usage?days=30 \
  -H "Authorization: Bearer YOUR_TOKEN"

# Response:
{
  "period_days": 30,
  "tool_calls": {
    "total": 150,
    "successful": 145,
    "failed": 5
  },
  "usage": {
    "total_tokens": 250000,
    "estimated_cost_usd": 0.35
  }
}
```

---

## 6. Cloud Run Monitoring

### Google Cloud Console

**Navigate to:**
```
Cloud Run → psicosecretary-backend → Metrics
```

**Key Metrics:**
- Request count
- Request latency
- CPU utilization
- Memory utilization
- Instance count

### Set Up Alerts

**High Memory Alert:**
```yaml
# Alert when memory > 80%
condition: memory_utilization > 0.8
duration: 5m
notification: email, slack
```

**High Latency Alert:**
```yaml
# Alert when p95 latency > 1s
condition: request_latency_p95 > 1000
duration: 5m
notification: email, slack
```

**Error Rate Alert:**
```yaml
# Alert when error rate > 5%
condition: error_rate > 0.05
duration: 5m
notification: email, slack
```

---

## 7. Firestore Monitoring

### Query Performance

**Slow Queries:**
```sql
SELECT 
  collection,
  AVG(read_time_ms) as avg_read_time,
  COUNT(*) as count
FROM firestore_logs
WHERE read_time_ms > 100
GROUP BY collection
```

**Hot Collections:**
```sql
SELECT 
  collection,
  COUNT(*) as operations
FROM firestore_logs
WHERE timestamp > NOW() - INTERVAL 1 HOUR
GROUP BY collection
ORDER BY operations DESC
```

### Quota Monitoring

**Daily Quota Usage:**
```bash
# Check Firestore quota usage
gcloud firestore quotas describe
```

---

## 8. Custom Monitoring

### Add Custom Metrics

```python
# backend/app/services/metrics.py
from prometheus_client import Counter, Histogram, Gauge

# Define metrics
REQUEST_COUNT = Counter(
    'app_request_total',
    'Total requests',
    ['method', 'endpoint', 'status']
)

REQUEST_DURATION = Histogram(
    'app_request_duration_seconds',
    'Request duration',
    ['method', 'endpoint']
)

ACTIVE_AGENTS = Gauge(
    'app_active_agents',
    'Number of active agents'
)

# Use in code
@REQUEST_DURATION.time()
def process_request():
    REQUEST_COUNT.labels(method='POST', endpoint='/chat', status=200).inc()
```

### Custom Logging

```python
# Add custom structured logging
import logging
import json

logger = logging.getLogger(__name__)

def log_business_event(event_type: str, data: dict):
    """Log business event for analytics."""
    logger.info(json.dumps({
        "event_type": event_type,
        "data": data,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }))

# Usage
log_business_event("appointment_booked", {
    "patient_id": patient_id,
    "date": appointment_date,
    "value": 200.00,
})
```

---

## 9. Health Checks

### Endpoint Health

```bash
# Check API health
curl https://your-cloud-run-url/health

# Response:
{"status": "healthy"}
```

### Service Health

```python
# backend/app/services/health.py
from app.services.firebase import firebase_service
from app.services.agentos import AgentOSConfig

def check_system_health() -> dict:
    """Check overall system health."""
    checks = {}
    
    # Check Firestore
    try:
        firebase_service.db.collection("_health_check").limit(1).get()
        checks["firestore"] = "healthy"
    except Exception as e:
        checks["firestore"] = f"unhealthy: {e}"
    
    # Check AgentOS
    config = AgentOSConfig()
    checks["agentos"] = "enabled" if config.enable else "disabled"
    
    return {
        "status": "healthy" if all(v == "healthy" or v == "enabled" for v in checks.values()) else "degraded",
        "checks": checks,
    }
```

---

## 10. Alerting Setup

### Email Alerts

**Configure in Cloud Console:**
```
Monitoring → Alerting → Create Policy

1. Select metric (e.g., CPU utilization)
2. Set threshold (e.g., > 80%)
3. Set duration (e.g., 5 minutes)
4. Add notification channel (email)
5. Create alert
```

### Slack Integration

**Create Slack Webhook:**
1. Go to Slack Apps
2. Create incoming webhook
3. Copy webhook URL
4. Add to Cloud Console notifications

**Alert Format:**
```json
{
  "text": "🚨 PsicoSecretary Alert",
  "attachments": [
    {
      "color": "danger",
      "title": "High Memory Usage",
      "text": "Memory utilization is 85% for 5 minutes",
      "fields": [
        {"title": "Service", "value": "psicosecretary-backend", "short": true},
        {"title": "Region", "value": "us-central1", "short": true}
      ]
    }
  ]
}
```

---

## 11. Log Analysis

### Common Queries

**Find All Errors:**
```bash
gcloud logging read "resource.type=cloud_run_revision severity>=ERROR" --limit 50
```

**Find Agent Errors:**
```bash
gcloud logging read "textPayload:'AGENT_ERROR'" --limit 20
```

**Find Slow Requests:**
```bash
gcloud logging read "jsonPayload.duration_ms>1000" --limit 20
```

### Log Export

**Export to BigQuery:**
```bash
gcloud logging sinks create psicosecretary-logs \
  bigquery.googleapis.com/projects/YOUR_PROJECT/datasets/logs \
  --log-filter="resource.type=cloud_run_revision"
```

**Export to Cloud Storage:**
```bash
gcloud logging sinks create psicosecretary-archive \
  storage.googleapis.com/psicosecretary-logs \
  --log-filter="timestamp>\"2024-01-01T00:00:00Z\""
```

---

## 12. Dashboard Examples

### Cloud Run Dashboard

```
Metrics:
├── Request Count (last 24h)
├── Request Latency (p50, p95, p99)
├── CPU Utilization
├── Memory Utilization
├── Instance Count
└── Error Rate

Logs:
├── Recent Errors
├── Slow Requests
└── Agent Executions
```

### AgentOS Dashboard

```
Agents:
├── Active Agents
├── Total Executions (24h)
├── Success Rate
└── Average Duration

Tools:
├── Most Used Tools
├── Tool Failures
└── Average Tool Duration

Sessions:
├── Active Sessions
├── Session History
└── Conversation Traces
```

---

## 13. Best Practices

### Logging Best Practices

1. **Log at appropriate level**
   - DEBUG: Development details
   - INFO: Normal operations
   - WARNING: Unexpected but handled
   - ERROR: Failures
   - CRITICAL: System instability

2. **Include context**
   ```python
   logger.info(f"User action", extra={
       "user_id": user_id,
       "action": "create_appointment",
       "patient_id": patient_id,
   })
   ```

3. **Don't log sensitive data**
   ```python
   # Bad
   logger.info(f"User password: {password}")
   
   # Good
   logger.info(f"User login attempt", extra={"user_id": user_id})
   ```

### Monitoring Best Practices

1. **Set meaningful alerts**
   - Alert on symptoms, not causes
   - Use multi-window alerts
   - Avoid alert fatigue

2. **Create runbooks**
   - Document common issues
   - Include troubleshooting steps
   - Link to relevant dashboards

3. **Review regularly**
   - Weekly error review
   - Monthly performance review
   - Quarterly capacity planning

---

## 14. Quick Reference

### Common Commands

```bash
# View recent logs
gcloud logging read "resource.type=cloud_run_revision" --limit 50

# View errors only
gcloud logging read "severity>=ERROR" --limit 20

# View agent logs
gcloud logging read "textPayload:'AGENT_'" --limit 20

# Check service status
curl https://your-cloud-run-url/health

# Get usage stats
curl https://your-cloud-run-url/admin/agentos/usage?days=30
```

### Important URLs

- **Cloud Console:** https://console.cloud.google.com
- **Cloud Run:** https://console.cloud.google.com/run
- **Logging:** https://console.cloud.google.com/logs
- **Monitoring:** https://console.cloud.google.com/monitoring
- **AgentOS:** https://your-cloud-run-url/agentos

---

**Happy Monitoring! 📊**
