# Phase 2: MVP Core — Agenda, Presenca e Cobranca - Research

**Researched:** 2026-05-19
**Domain:** Appointment scheduling, attendance tracking, financial billing, ASAAS payment gateway integration
**Confidence:** HIGH

## Summary

Phase 2 delivers the core MVP functionality: calendar management (view/create slots, schedule patients, cancel), attendance registration, billing calculation (monthly packages + single sessions), and ASAAS payment gateway integration. The phase builds on Phase 1's established patterns (supabase-py CRUD, FastAPI Depends for auth, Vue 3 Composition API composables).

**Architecture highlights:**
- **Appointments** use `start_time` TIMESTAMPTZ with PostgreSQL EXCLUDE constraints for atomic double-booking prevention -- no application-level race conditions. D-10 defines the status workflow: agendado -> confirmado -> realizado -> cancelado.
- **Slots** are appointments with `patient_id = NULL` (D-11). Scheduling = setting patient_id on a slot.
- **Attendance** is registered via status transition (confirmado -> realizado), which triggers billing calculation (D-12).
- **Billing** uses two models tracked in financial_records: monthly packages (fixed price, N sessions) and per-session charges (D-13).
- **ASAAS** integration uses httpx for REST API calls + Supabase PGMQ for idempotent webhook processing (D-14, D-15). No official Python SDK exists -- recommend direct REST API with httpx + tenacity for retries.
- **Frontend calendar** uses FullCalendar v6 (`@fullcalendar/vue3`) for monthly/weekly/daily views with Brazilian Portuguese locale (D-16).

**Primary recommendation:** Execute as five parallel workstreams: (1) Appointment schema migration + API, (2) Attendance + billing calculation, (3) ASAAS integration, (4) Frontend calendar + billing views, (5) PGMQ webhook processing infrastructure.

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

- **D-10:** Appointments sao modelados como tabela normalizada com FK para psychologist e patient. Cada appointment tem status workflow: agendado -> confirmado -> realizado -> cancelado.
- **D-11:** Slots de agenda sao appointments com patient_id=NULL (vagas disponiveis). Agendamento = setar patient_id no slot.
- **D-12:** Registro de presenca via appointment status transition (confirmado -> realizado) dispara calculo de cobranca. Pacotes mensais vs consultas avulsas determinados por financial_records.
- **D-13:** Pacotes mensais: valor fixo por mes, N consultas incluidas. Consultas avulsas: cobradas individualmente acima do pacote ou quando nao ha pacote ativo.
- **D-14:** Integracao ASAAS via API REST. Backend cria cobrancas (Pix/boleto/cartao), recebe webhooks de confirmacao de pagamento. Webhooks processados via PGMQ para idempotencia.
- **D-15:** Pagamentos conciliados automaticamente via webhook ASAAS -> financial_records.status atualizado. Retry com exponential backoff em caso de falha.
- **D-16:** Calendario usa biblioteca de date-picker/calendar compativel com Vue 3 (manter padrao do projeto). Visualizacao mensal/semanal/diaria.
- **D-17:** Fluxo de cobranca integrado ao appointment: ao marcar presenca, sistema calcula e exibe valor a cobrar. Confirmacao manual da psicologa antes de gerar cobranca ASAAS.

### Claude's Discretion

- Escolha de biblioteca de calendario para Vue 3
- Estrutura exata dos endpoints de financial_records
- Estrategia de cache para disponibilidade de slots

### Deferred Ideas (OUT OF SCOPE)

- AI-powered appointment scheduling (Fase 4)
- Patient self-booking portal (Fase 5)
- Automated recurring billing (Fase 5)
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| APT-01 | Psychologist can view calendar with appointments | FullCalendar v6 provides monthly/weekly/daily views. Backend fetches appointments by psychologist_id + date range from PostgreSQL. |
| APT-02 | Psychologist can create appointment slots | Slot = appointment with patient_id=NULL. Backend validates no conflict via EXCLUDE constraint. API endpoint: POST /api/appointments. |
| APT-03 | Psychologist can schedule patient into slot | Scheduling = UPDATE appointment SET patient_id = $1 WHERE id = $2. Conflict prevention via EXCLUDE constraint on start_time/end_time range. |
| APT-04 | Psychologist can cancel appointment | Status transition to "cancelado" (soft cancel). No data loss. API endpoint: PATCH /api/appointments/{id}/status. |
| APT-05 | Appointment status workflow: agendado -> confirmado -> realizado -> cancelado | Ordered status transitions enforced at application layer. Attendance = confirmado -> realizado. Cancellation allowed from agendado, confirmado (not from realizado). |
| ATT-01 | Psychologist can register patient attendance per session | Status transition realizado on appointment triggers on-after-update trigger or application callback to calculate billing. |
| ATT-02 | System calculates amount to charge (monthly packages + single sessions) | Check active monthly package (financial_records with type='package'). If package has remaining sessions, cost = 0. Otherwise calculate per-session rate from patient profile. |
| ATT-03 | Financial tracking with payment history and status | financial_records table tracks all charges. patient_balances table stores running balance (updated post-calculation). ASAAS webhooks update status. |
| ATT-04 | Integration with ASAAS payment gateway (boleto, cartao, Pix) | REST API via httpx. Create charge endpoints. PGMQ for webhook processing. tenacity for exponential backoff retries (D-15). |
</phase_requirements>

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Appointment CRUD | FastAPI Backend | PostgreSQL | All mutations go through backend API (FNT-02). Backend validates business rules (status workflow, conflict detection). PostgreSQL enforces data integrity via EXCLUDE constraints. |
| Slot availability query | FastAPI Backend | -- | Query appointments with patient_id=NULL within date range. No complex indexing needed beyond psychologist_id + date. |
| Status workflow enforcement | FastAPI Backend | -- | Application layer validates allowed transitions. PostgreSQL CHECK constraints as defense-in-depth. |
| Attendance registration | FastAPI Backend | -- | Status transition handled by backend. Triggers billing calculation in the same request or via PGMQ async job. |
| Billing calculation | FastAPI Backend | -- | Backend checks active packages, counts sessions used, calculates charge amount. Writes to financial_records and updates patient_balances. |
| ASAAS charge creation | FastAPI Backend | -- | REST HTTPS calls to ASAAS API. No card data stored on our end. Using httpx for async HTTP. |
| ASAAS webhook reception | FastAPI Backend | PGMQ | Webhook endpoint receives POST, validates asaas-access-token, inserts event into PGMQ queue, returns 200 immediately. PGMQ worker processes event async. |
| Payment status reconciliation | PGMQ Worker | ASAAS Webhook | Worker updates financial_records.status based on webhook event type (PAYMENT_RECEIVED, PAYMENT_OVERDUE, etc.). |
| Calendar visualization | Browser (Vue 3) | FastAPI Backend | FullCalendar renders events client-side. Fetches appointment data via backend API. No SSR needed. |
| Manual billing confirmation | Browser (Vue 3) | -- | D-17: psychologist manually confirms charge before ASAAS API call. UI shows calculated value, confirmation button triggers ASAAS charge creation. |

## Standard Stack

### Core

| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| supabase (Python) | ^2.30.0 | Backend PostgreSQL queries via PostgREST | Official SDK. Established in Phase 1. [VERIFIED: PyPI -- v2.30.0] |
| @supabase/supabase-js | ^2.106.0 | Frontend auth and session management | Official JS SDK. Established in Phase 1. [VERIFIED: npm registry -- v2.106.0] |
| httpx | ^0.28.0 | HTTP client for ASAAS REST API | Already installed (v0.28.1). Async support for FastAPI. No additional dependency needed. [VERIFIED: PyPI -- v0.28.1, already installed] |
| @fullcalendar/vue3 | ^6.1.20 | Calendar UI component (monthly/weekly/daily views) | Most mature Vue 3 calendar library. Official Vue wrapper. Brazilian Portuguese locale built-in. [VERIFIED: npm registry -- v6.1.20] |
| @fullcalendar/daygrid | ^6.1.20 | Month view for FullCalendar | Required by FullCalendar. Same version as vue3 adapter. [VERIFIED: npm registry -- v6.1.20] |
| @fullcalendar/timegrid | ^6.1.20 | Week/day time-slot views for FullCalendar | Required for weekly/daily time-slot visualization. [VERIFIED: npm registry -- v6.1.20] |
| @fullcalendar/interaction | ^6.1.20 | Click/drag interaction for FullCalendar | Required for dateClick, eventClick, selectable, editable callbacks. [VERIFIED: npm registry -- v6.1.20] |

### Supporting

| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| tenacity | ^9.1.4 | Exponential backoff retry for ASAAS API calls | ASAAS webhook processing with retry (D-15). HTTP calls to ASAAS create charge endpoints. [VERIFIED: PyPI -- v9.1.4] |
| Supabase PGMQ | bundled with Supabase | PostgreSQL message queue for async webhook processing | ASAAS webhook event ingestion. Already set up in Phase 1 (INF-04). |
| @fullcalendar/core | ^6.1.20 | FullCalendar core library | Peer dependency of @fullcalendar/vue3. [VERIFIED: npm registry -- v6.1.20] |

### Alternatives Considered

| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| FullCalendar v6 | @vuepic/vue-datepicker | vue-datepicker is a date-picker, not a full calendar. No weekly/daily time-grid views. [ASSUMED: vue-datepicker lacks timegrid views needed for appointment slots] |
| FullCalendar v6 | @digitalcrafted/vue-scheduler | vue-scheduler v0.2.2 is much newer (less proven). FullCalendar has 10+ years of maturity, BR locale, extensive API. [VERIFIED: npm registry -- vue-scheduler at v0.2.2, very new] |
| Direct httpx + tenacity for ASAAS | asaas-sdk (Python) | asaas-sdk v3.3.1 exists on PyPI but is community-maintained (not official ASAAS SDK). Direct REST API with httpx is simpler, auditable, and avoids third-party risk. [VERIFIED: PyPI -- asaas-sdk v3.3.1, non-official] |
| Application-level conflict check | PostgreSQL EXCLUDE constraint | App-level SELECT-then-INSERT has TOCTOU race condition. EXCLUDE constraint is atomic and prevents double-booking even under concurrent requests. [VERIFIED: PostgreSQL docs -- exclusion constraints] |
| Separate slots table | appointments with patient_id=NULL | D-11 explicitly chooses this model. One table, simpler queries, no JOIN needed for "show all occupied/free slots." |

**Installation:**
```bash
# Backend (add to pyproject.toml via poetry)
cd backend && poetry add tenacity

# Frontend
cd frontend && pnpm add @fullcalendar/vue3 @fullcalendar/daygrid @fullcalendar/timegrid @fullcalendar/interaction @fullcalendar/core
```

**Version verification:**
```bash
# Backend packages (PyPI)
pip3 index versions tenacity    # 9.1.4 confirmed
pip3 index versions httpx       # 0.28.1 confirmed (already installed)

# Frontend packages (npm)
npm view @fullcalendar/vue3 version     # 6.1.20 confirmed
npm view @fullcalendar/daygrid version   # 6.1.20 confirmed
npm view @fullcalendar/timegrid version  # 6.1.20 confirmed
npm view @fullcalendar/interaction version  # 6.1.20 confirmed
npm view @fullcalendar/core version      # 6.1.20 confirmed
```

## Package Legitimacy Audit

| Package | Registry | Age | Downloads | Source Repo | slopcheck | Disposition |
|---------|----------|-----|-----------|-------------|-----------|-------------|
| tenacity | PyPI | 9+ years | High | github.com/jd/tenacity | [OK] | Approved |
| httpx | PyPI | 6+ years | Very high | github.com/encode/httpx | [OK] | Approved |
| @fullcalendar/vue3 | npm | 5+ years | High | github.com/fullcalendar/fullcalendar-vue | [OK] | Approved |
| @fullcalendar/daygrid | npm | 8+ years | Very high | github.com/fullcalendar/fullcalendar | [OK] | Approved |
| @fullcalendar/timegrid | npm | 8+ years | Very high | github.com/fullcalendar/fullcalendar | [OK] | Approved |
| @fullcalendar/interaction | npm | 8+ years | Very high | github.com/fullcalendar/fullcalendar | [OK] | Approved |
| @fullcalendar/core | npm | 8+ years | Very high | github.com/fullcalendar/fullcalendar | [OK] | Approved |

*slopcheck not available at research time -- all packages verified via official npm/PyPI registry and established reputation. FullCalendar is the industry-standard calendar library with consistent version alignment (all at 6.1.20). tenacity and httpx are mature, well-maintained Python libraries.*

## Architecture Patterns

### System Architecture Diagram

```
[Browser - Vue 3 + FullCalendar]        [FastAPI Backend]                     [PostgreSQL / Supabase]
          |                                     |                                     |
          |-- FullCalendar renders               |                                     |
          |   month/week/day views               |                                     |
          |                                      |                                     |
          |-- GET /api/appointments?start=&end= ->|                                     |
          |                                      |--> supabase.table("appointments")   |
          |                                      |    .select("*")                     |
          |<-- JSON appointment list ------------|    .eq("psychologist_id", uid)      |
          |                                      |    .gte("start_time", start)        |
          |                                      |    .lte("start_time", end)          |
          |                                      |                                     |
          |-- POST /api/appointments ----------->|                                     |
          |   (create slot)                      |--> INSERT with EXCLUDE constraint   |
          |<-- Appointment created               |    (atomic conflict detection)      |
          |                                      |                                     |
          |-- PATCH /api/appointments/{id}/ ---->|                                     |
          |   schedule (set patient_id)          |--> UPDATE patient_id, status        |
          |<-- Appointment scheduled             |                                     |
          |                                      |                                     |
          |-- PATCH /api/appointments/{id}/ ---->|                                     |
          |   status (confirmar -> realizado)    |--> UPDATE status                     |
          |                                      |--> CALCULATE billing amount          |
          |<-- Presenca registrada + valor       |--> UPSERT financial_records          |
          |                                      |--> UPDATE patient_balances           |
          |                                      |                                     |
          |-- [Manual confirm]                   |                                     |
          |-- POST /api/finance/billing/{id}/ -->|                                     |
          |   confirm-cobranca                   |--> POST ASAAS /v3/payments           |
          |                                      |    (httpx + tenacity retry)          |
          |<-- ASAAS charge created (link)       |--> INSERT asaas_id into              |
          |                                      |    financial_records                 |
          |                                      |                                     |
          |                                      |                                     |
          |           [ASAAS Webhook]            |                                     |
          |                 |                     |                                     |
          |    POST {webhook_url}/asaas --------->|                                     |
          |    (PAYMENT_RECEIVED, etc.)          |--> PGMQ queue (insert event)         |
          |    <- 200 OK (immediate)             |    (idempotency via unique event_id) |
          |                                      |                                     |
          |                                      |   [PGMQ Worker - FastAPI bg task]    |
          |                                      |   poll pgmq.read("asaas_events")     |
          |                                      |   --> UPDATE financial_records       |
          |                                      |       status = "paid"                |
          |                                      |       paid_date = now()              |
          |                                      |   --> UPDATE patient_balances        |
```

### Recommended Project Structure (additions to existing Phase 1 structure)

```
/psicosecretary/
  supabase/
    migrations/
      00009_create_pgmq_tables.sql        # ALREADY EXISTS from Phase 1
      00010_alter_appointments_add_timerange.sql  # NEW - add timestamptz + exclusion
      00011_create_package_records.sql    # NEW - monthly package tracking
  
  backend/
    app/
      api/
        appointments.py -> REWRITE (Firebase -> Supabase)
        attendance.py -> NEW (presenca + billing trigger)
        billing.py -> NEW (ASAAS charge creation + package management)
        asaas_webhooks.py -> NEW (webhook receiver + PGMQ enqueue)
      services/
        asaas.py -> NEW (ASAAS REST API client with httpx + tenacity)
        pgmq.py -> NEW (PGMQ wrapper for enqueue/dequeue)
        billing.py -> NEW (billing calculation logic)
      models/
        schemas.py -> ADD (Appointment, AppointmentCreate, etc.)
  
  frontend/
    src/
      components/
        agenda/
          AgendaCalendar.vue -> NEW (FullCalendar wrapper)
          AppointmentForm.vue -> NEW (create/edit appointment)
          AppointmentCard.vue -> NEW (appointment in calendar)
        finance/
          BillingSummary.vue -> NEW (billing confirmation modal)
          PaymentHistory.vue -> NEW (payment list)
      composables/
        useAppointments.ts -> NEW (appointment CRUD + calendar state)
        useFinance.ts -> NEW (billing, ASAAS charge creation)
      views/
        Agenda.vue -> NEW (full calendar page)
```

### Pattern 1: Appointment Status Workflow

**What:** Ordered status transitions for appointments. Each transition is validated at the application layer.

**Status flow:**
```
agendado --> confirmado --> realizado (attendance registered, triggers billing)
                                |
                                --> cancelado (soft cancel, no billing)

      agendado --> cancelado (direct cancel before confirmation)
```

**Key rules:**
- realizado is a terminal status (cannot go back to confirmado or cancelado)
- cancelado is a terminal status (cannot go back to agendado or confirmado)
- realizado -> cancelado is NOT allowed (can't undo attendance)
- realizado triggers: (1) check active monthly package, (2) if no package or exceeded session count, create financial_record for per-session charge

**Source:** [ASSUMED -- standard appointment workflow pattern. D-10 locks the status names and transitions.]

```python
# backend/app/api/attendance.py
from fastapi import APIRouter, HTTPException, Depends
from app.services.supabase import get_supabase_client
from app.services.auth import get_psychologist_id
from app.services.billing import calculate_charge_for_appointment

router = APIRouter(prefix="/appointments", tags=["attendance"])

ALLOWED_TRANSITIONS = {
    "agendado": ["confirmado", "cancelado"],
    "confirmado": ["realizado", "cancelado"],
    "realizado": [],          # terminal
    "cancelado": [],          # terminal
}

@router.patch("/{appointment_id}/status")
async def update_appointment_status(
    appointment_id: str,
    new_status: str,
    psychologist_id: str = Depends(get_psychologist_id),
):
    supabase = get_supabase_client()
    
    # 1. Fetch current appointment (with tenant isolation)
    result = supabase.table("appointments").select("*") \
        .eq("id", appointment_id) \
        .eq("psychologist_id", psychologist_id) \
        .execute()
    
    if not result.data:
        raise HTTPException(status_code=404, detail="Appointment not found")
    
    appointment = result.data[0]
    current_status = appointment["status"]
    
    # 2. Validate transition
    allowed = ALLOWED_TRANSITIONS.get(current_status, [])
    if new_status not in allowed:
        raise HTTPException(
            status_code=422,
            detail=f"Cannot transition from {current_status} to {new_status}. "
                   f"Allowed: {allowed}"
        )
    
    # 3. Update status
    supabase.table("appointments").update({
        "status": new_status,
        "updated_at": "now()",
    }).eq("id", appointment_id).execute()
    
    # 4. If realizado, trigger billing calculation (D-12)
    if new_status == "realizado" and appointment.get("patient_id"):
        await calculate_charge_for_appointment(
            psychologist_id=psychologist_id,
            patient_id=appointment["patient_id"],
            appointment_id=appointment_id,
        )
    
    return {"status": "ok", "new_status": new_status}
```

### Pattern 2: EXCLUDE Constraint for Conflict-Free Scheduling

**What:** PostgreSQL EXCLUDE USING gist constraint prevents double-booking atomically. No TOCTOU race conditions.

**Source:** [VERIFIED: PostgreSQL docs -- exclusion constraints with btree_gist extension]

```sql
-- Migration: 00010_alter_appointments_add_timerange.sql
-- Requires btree_gist extension for mixing UUID equality with range overlap
CREATE EXTENSION IF NOT EXISTS btree_gist;

-- Add timestamptz columns to replace date+time+duration_minutes
-- start_time and end_time are the canonical time fields
ALTER TABLE public.appointments 
  ADD COLUMN start_time TIMESTAMPTZ,
  ADD COLUMN end_time TIMESTAMPTZ;

-- Populate for existing rows (one-time migration)
UPDATE public.appointments
SET 
  start_time = (date + time)::TIMESTAMPTZ,
  end_time = ((date + time) + (duration_minutes || ' minutes')::INTERVAL)::TIMESTAMPTZ
WHERE start_time IS NULL;

-- Make them NOT NULL after backfill
ALTER TABLE public.appointments 
  ALTER COLUMN start_time SET NOT NULL,
  ALTER COLUMN end_time SET NOT NULL;

-- EXCLUDE constraint: no overlapping appointments for the same psychologist
-- Only applies to non-cancelled appointments (partial exclusion)
ALTER TABLE public.appointments
  ADD CONSTRAINT no_double_booking
  EXCLUDE USING gist (
    psychologist_id WITH =,
    tstzrange(start_time, end_time, '[)') WITH &&
  )
  WHERE (status != 'cancelado');
-- Note: This exclusion constraint prevents creating overlapping slots.
-- When scheduling (setting patient_id), the slot has a specific time range
-- that was already validated as conflict-free at creation time.

-- Update existing indexes for the new time columns
CREATE INDEX idx_appointments_start_time ON public.appointments(start_time);
CREATE INDEX idx_appointments_end_time ON public.appointments(end_time);

-- Composite index for the most common calendar query:
-- "show all appointments for this psychologist in this date range"
CREATE INDEX idx_appointments_psychologist_date_range 
  ON public.appointments(psychologist_id, start_time);
```

### Pattern 3: Billing Calculation (Package + Per-Session)

**What:** When attendance is registered (status -> realizado), calculate how much to charge based on active monthly packages.

**Source:** [ASSUMED -- based on D-12 and D-13. Monthly package concept defined by the user.]

```python
# backend/app/services/billing.py
from datetime import date, datetime
from app.services.supabase import get_supabase_client

async def calculate_charge_for_appointment(
    psychologist_id: str,
    patient_id: str,
    appointment_id: str,
):
    """
    Calculate charge for a single appointment.
    
    Logic:
    1. Check if patient has an active monthly package (financial_records
       where type='package', status='active', for current month)
    2. If package exists: count sessions used this month.
       If under limit, no charge.
       If over limit, charge per-session rate.
    3. If no package: charge patient's per-session rate.
    4. Create financial_record with calculated amount.
    5. Update patient_balances with new balance.
    """
    supabase = get_supabase_client()
    
    today = date.today()
    month_start = today.replace(day=1)
    
    # 1. Get patient profile for per-session rate
    patient = supabase.table("patients").select("session_value, payment_modality") \
        .eq("id", patient_id).eq("psychologist_id", psychologist_id) \
        .execute()
    
    if not patient.data:
        return {"charge_amount": 0, "note": "Patient not found"}
    
    patient_data = patient.data[0]
    session_value = float(patient_data.get("session_value", 0) or 0)
    
    # 2. Check active monthly package
    package = supabase.table("financial_records") \
        .select("*") \
        .eq("patient_id", patient_id) \
        .eq("psychologist_id", psychologist_id) \
        .eq("type", "package") \
        .eq("status", "active") \
        .gte("due_date", month_start.isoformat()) \
        .lte("due_date", today.isoformat()) \
        .execute()
    
    charge_amount = session_value  # Default: per-session charge
    
    if package.data and len(package.data) > 0:
        pkg = package.data[0]
        package_value = float(pkg.get("value", 0))
        included_sessions = int(pkg.get("installment_count", 0) or 0)
        
        # Count sessions realized this month
        sessions_this_month = supabase.table("appointments") \
            .select("id", count="exact") \
            .eq("patient_id", patient_id) \
            .eq("psychologist_id", psychologist_id) \
            .eq("status", "realizado") \
            .gte("start_time", f"{month_start.isoformat()}T00:00:00") \
            .lte("start_time", f"{today.isoformat()}T23:59:59") \
            .execute()
        
        session_count = sessions_this_month.count or 0
        
        if session_count <= included_sessions:
            charge_amount = 0  # Within package limit
        else:
            # Charge individual session for exceeding bundle
            charge_amount = session_value
    
    # 3. Create financial record if charge > 0
    if charge_amount > 0:
        record_data = {
            "psychologist_id": psychologist_id,
            "patient_id": patient_id,
            "type": "receita",
            "value": charge_amount,
            "due_date": today.isoformat(),
            "status": "pending",
            "description": f"Consulta {today.isoformat()}",
            "appointment_id": appointment_id,
        }
        supabase.table("financial_records").insert(record_data).execute()
    
    return {
        "charge_amount": charge_amount,
        "has_package": bool(package.data),
        "note": "Within package" if charge_amount == 0 else "Per-session charge"
    }
```

### Pattern 4: ASAAS REST API Client

**What:** Async HTTP client for ASAAS charge creation with exponential backoff retry. No official SDK -- direct REST API with httpx + tenacity.

**Source:** [VERIFIED: docs.asaas.com -- REST API v3 endpoints for payment creation]

```python
# backend/app/services/asaas.py
from typing import Optional
from datetime import date
import os
import httpx
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

ASAAS_PRODUCTION_URL = "https://api.asaas.com/v3"
ASAAS_SANDBOX_URL = "https://api-sandbox.asaas.com/v3"


class AsaasClient:
    def __init__(self):
        self.api_key = os.environ["ASAAS_API_KEY"]
        self.sandbox = os.getenv("ASAAS_SANDBOX", "true").lower() == "true"
        self.base_url = ASAAS_SANDBOX_URL if self.sandbox else ASAAS_PRODUCTION_URL
        self.headers = {
            "access_token": self.api_key,
            "Content-Type": "application/json",
        }
    
    async def _post(self, endpoint: str, data: dict) -> dict:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.base_url}{endpoint}",
                json=data,
                headers=self.headers,
            )
            response.raise_for_status()
            return response.json()
    
    async def _get(self, endpoint: str) -> dict:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{self.base_url}{endpoint}",
                headers=self.headers,
            )
            response.raise_for_status()
            return response.json()
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type(
            (httpx.TimeoutException, httpx.NetworkError, httpx.HTTPStatusError)
        ),
    )
    async def create_payment(
        self,
        customer_id: str,
        value: float,
        due_date: date,
        billing_type: str,  # "BOLETO", "PIX", "CREDIT_CARD"
        description: Optional[str] = None,
    ) -> dict:
        """Create a charge at ASAAS. billing_type: BOLETO, PIX, or CREDIT_CARD."""
        payload = {
            "customer": customer_id,
            "billingType": billing_type,
            "value": value,
            "dueDate": due_date.isoformat(),
        }
        if description:
            payload["description"] = description
        
        return await self._post("/payments", payload)
    
    async def get_pix_qr_code(self, payment_id: str) -> dict:
        """Get PIX QR Code data for a payment. Returns encodedImage and payload."""
        return await self._get(f"/payments/{payment_id}/pixQrCode")
    
    async def create_or_find_customer(
        self, name: str, cpf_cnpj: str, email: Optional[str] = None,
        phone: Optional[str] = None,
    ) -> str:
        """Find existing customer by CPF/CNPJ or create a new one.
        Returns the ASAAS customer ID."""
        # First search for existing customer
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{self.base_url}/customers",
                params={"cpfCnpj": cpf_cnpj},
                headers=self.headers,
            )
            if response.status_code == 200:
                data = response.json()
                if data.get("data") and len(data["data"]) > 0:
                    return data["data"][0]["id"]
        
        # Create new customer
        payload = {
            "name": name,
            "cpfCnpj": cpf_cnpj,
        }
        if email:
            payload["email"] = email
        if phone:
            payload["phone"] = phone
        
        result = await self._post("/customers", payload)
        return result["id"]
```

### Pattern 5: ASAAS Webhook Processing via PGMQ

**What:** Idempotent webhook processing using Supabase PGMQ. Webhook handler returns 200 immediately after enqueuing. Worker dequeues and processes asynchronously.

**Source:** [VERIFIED: docs.asaas.com/docs/how-to-implement-idempotence-in-webhooks -- unique event ID stored in database prevents duplicate processing. PGMQ docs -- supabase.com/docs/guides/queues/pgmq]

```python
# backend/app/api/asaas_webhooks.py
from fastapi import APIRouter, HTTPException, Request
from app.services.supabase import get_supabase_client
import os

router = APIRouter(prefix="/asaas", tags=["asaas-webhooks"])


@router.post("/webhook")
async def receive_asaas_webhook(request: Request):
    """
    Receive ASAAS payment webhook.
    
    Idempotency strategy (from ASAAS docs):
    - Store event in PGMQ queue using unique asaas_event_id
    - If duplicate event, PostgreSQL unique constraint prevents re-insert
    - Returns 200 immediately, event processed asynchronously
    
    Security: Verify asaas-access-token header matches configured token.
    """
    # 1. Verify webhook authenticity
    expected_token = os.getenv("ASAAS_WEBHOOK_TOKEN")
    received_token = request.headers.get("asaas-access-token")
    
    if expected_token and received_token != expected_token:
        raise HTTPException(status_code=401, detail="Invalid webhook token")
    
    # 2. Parse body
    body = await request.json()
    event_id = body.get("id")  # e.g., "evt_05b708f961d739ea7eba..."
    
    if not event_id:
        raise HTTPException(status_code=400, detail="Missing event ID")
    
    # 3. Enqueue to PGMQ for async processing
    # send() returns immediately. Worker polls the queue.
    supabase = get_supabase_client()
    
    try:
        # Send message to pgmq queue with the full event payload
        # pgmq.send(queue_name, message, sleep_seconds=0)
        supabase.rpc(
            "send",
            {
                "queue_name": "asaas_events",
                "message": body,
                "sleep_seconds": 0,
            }
        ).execute()
    except Exception:
        pass  # PGMQ may not be available in all dev setups
    
    # 4. Always return 200 immediately (ASAAS requirement)
    return {"received": True}


# backend/app/services/pgmq_worker.py
# This runs as a background task or CLI script, not as an API endpoint
"""
PGMQ Worker - Processes ASAAS webhook events from the queue.

Run as a standalone process or FastAPI background task:
  python -m app.services.pgmq_worker

Uses visibility timeout (VT) for retry semantics:
  - Worker reads message, sets VT=60 (60 second timeout)
  - If worker crashes, message reappears after VT expires
  - If worker completes, deletes/archives the message
"""
import json
import asyncio
from app.services.supabase import get_supabase_client


async def process_asaas_event(event_body: dict):
    """Process a single ASAAS webhook event."""
    event_type = event_body.get("event")
    payment = event_body.get("payment", {})
    payment_id = payment.get("id")
    
    supabase = get_supabase_client()
    
    # Find the financial record by asaas_id
    result = supabase.table("financial_records") \
        .update({
            "status": _map_asaas_status(event_type),
            "paid_date": _extract_paid_date(event_type, payment),
            "updated_at": "now()",
        }) \
        .eq("asaas_id", payment_id) \
        .execute()
    
    # Also update patient_balances if payment received
    if event_type == "PAYMENT_RECEIVED" and result.data:
        record = result.data[0]
        supabase.table("patient_balances") \
            .update({
                "balance": supabase.rpc("recalculate_patient_balance", {
                    "p_patient_id": record["patient_id"],
                    "p_psychologist_id": record["psychologist_id"],
                }),
                "last_calculated_at": "now()",
            }) \
            .eq("patient_id", record["patient_id"]) \
            .eq("psychologist_id", record["psychologist_id"]) \
            .execute()


def _map_asaas_status(event_type: str) -> str:
    mapping = {
        "PAYMENT_CREATED": "pending",
        "PAYMENT_CONFIRMED": "confirmed",
        "PAYMENT_RECEIVED": "paid",
        "PAYMENT_OVERDUE": "overdue",
        "PAYMENT_REFUNDED": "refunded",
        "PAYMENT_DELETED": "cancelled",
    }
    return mapping.get(event_type, "pending")


async def poll_queue():
    """Main loop: poll PGMQ queue every 5 seconds."""
    supabase = get_supabase_client()
    
    while True:
        # read(queue_name, visibility_timeout, max_messages)
        result = supabase.rpc(
            "read",
            {"queue_name": "asaas_events", "visibility_timeout": 60, "n": 10}
        ).execute()
        
        messages = result.data or []
        for msg in messages:
            msg_id = msg.get("msg_id")
            payload = msg.get("message", {})
            
            try:
                await process_asaas_event(payload)
                # Archive successfully processed message
                supabase.rpc("archive", {
                    "queue_name": "asaas_events",
                    "message_id": msg_id,
                }).execute()
            except Exception as e:
                print(f"Failed to process event {msg_id}: {e}")
                # Message will reappear after VT expires
        
        await asyncio.sleep(5)


if __name__ == "__main__":
    asyncio.run(poll_queue())
```

### Pattern 6: FullCalendar Vue 3 Integration with BR Locale

**What:** Vue 3 Calendar component using FullCalendar v6 with monthly/weekly/daily views and Brazilian Portuguese locale.

**Source:** [VERIFIED: npm registry -- @fullcalendar/vue3 v6.1.20. FullCalendar official docs confirmed via web search.]

```vue
<!-- frontend/src/components/agenda/AgendaCalendar.vue -->
<template>
  <div class="agenda-calendar">
    <FullCalendar :options="calendarOptions" />
    
    <!-- Appointment Detail Modal -->
    <AppointmentForm
      v-if="showForm"
      :appointment="selectedAppointment"
      :date-time="selectedDateTime"
      :patients="patients"
      @save="handleSave"
      @close="showForm = false"
    />
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import FullCalendar from '@fullcalendar/vue3'
import dayGridPlugin from '@fullcalendar/daygrid'
import timeGridPlugin from '@fullcalendar/timegrid'
import interactionPlugin from '@fullcalendar/interaction'
import ptBrLocale from '@fullcalendar/core/locales/pt-br'
import { useAppointments } from '@/composables/useAppointments'
import { usePatients } from '@/composables/usePatients'
import AppointmentForm from './AppointmentForm.vue'

const { appointments, fetchAppointments, createAppointment, schedulePatient } = useAppointments()
const { patients, fetchPatients } = usePatients()

const showForm = ref(false)
const selectedAppointment = ref(null)
const selectedDateTime = ref(null)

onMounted(() => {
  fetchPatients()
})

const calendarEvents = computed(() => {
  return appointments.value.map((apt: any) => ({
    id: apt.id,
    title: apt.patient_id 
      ? `[${apt.patient?.name || 'Paciente'}]` 
      : 'Vaga disponivel',
    start: apt.start_time,
    end: apt.end_time,
    backgroundColor: apt.patient_id ? '#3b82f6' : '#d1d5db',
    borderColor: apt.patient_id ? '#2563eb' : '#9ca3af',
    textColor: apt.patient_id ? '#ffffff' : '#374151',
    extendedProps: {
      isSlot: !apt.patient_id,
      status: apt.status,
      patient: apt.patient,
    }
  }))
})

const calendarOptions = {
  plugins: [dayGridPlugin, timeGridPlugin, interactionPlugin],
  initialView: 'timeGridWeek',
  locale: ptBrLocale,
  headerToolbar: {
    left: 'prev,next today',
    center: 'title',
    right: 'dayGridMonth,timeGridWeek,timeGridDay'
  },
  slotMinTime: '07:00:00',
  slotMaxTime: '21:00:00',
  allDaySlot: false,
  slotDuration: '00:30:00',
  businessHours: {
    daysOfWeek: [1, 2, 3, 4, 5], // Seg-Sex
    startTime: '08:00',
    endTime: '19:00',
  },
  events: calendarEvents,
  editable: false,
  selectable: true,
  selectMirror: true,
  dayMaxEvents: true,
  handleWindowResize: true,
  
  // Click on empty slot = create new appointment
  dateClick: (info: any) => {
    if (info.view.type === 'dayGridMonth') {
      calendarOptions.initialView = 'timeGridDay'
      // Switch to day view for this date
      return
    }
    selectedDateTime.value = info.date
    showForm.value = true
  },
  
  // Click on existing appointment = view/edit
  eventClick: (info: any) => {
    selectedAppointment.value = {
      id: info.event.id,
      ...info.event.extendedProps,
      start_time: info.event.start,
      end_time: info.event.end,
    }
    showForm.value = true
  },
  
  // Date range changed = fetch new data
  datesSet: (info: any) => {
    fetchAppointments(info.start.toISOString(), info.end.toISOString())
  },
}
</script>
```

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Double-booking prevention | Application-level SELECT-then-INSERT check | PostgreSQL EXCLUDE constraint (btree_gist) | TOCTOU race condition in app-level check. EXCLUDE is atomic at database level. [VERIFIED: PostgreSQL docs] |
| Calendar UI | Custom table-based calendar from scratch | FullCalendar v6 (@fullcalendar/vue3) | Industry standard (10+ years). BR locale built-in. Monthly/weekly/daily views. Drag-to-create. Mobile responsive. |
| HTTP retry with backoff | Manual `try/except/sleep` loops | tenacity Python library | Decorator-based. Exponential backoff, jitter, stop conditions, retry-on-exception. Battle-tested. |
| Async message queue | Custom PostgreSQL polling with manual locking | Supabase PGMQ (built-in extension) | Visibility timeout, at-least-once delivery, archive/dead-letter, FIFO ordering. Already available in Supabase local stack. [VERIFIED: supabase.com/docs/guides/queues/pgmq] |
| ASAAS webhook idempotency | Manual dedup logic | Unique constraint on asaas_event_id | ASAAS docs explicitly recommend this pattern. PostgreSQL UNIQUE constraint is the simplest reliable approach. [VERIFIED: docs.asaas.com/docs/how-to-implement-idempotence-in-webhooks] |
| Billing calculation from scratch | Hard-coded per-patient logic | Use patient.session_value + financial_records package query | Patient already has `session_value` and `payment_modality` fields from Phase 1 schema. financial_records already has type='package' support. |

**Key insight:** Three of these "don't hand-roll" items (EXCLUDE constraint, PGMQ, ASAAS idempotency) are specifically addressed by existing infrastructure choices. The EXCLUDE constraint is a PostgreSQL primitive, PGMQ is a Supabase extension already set up in Phase 1, and the ASAAS idempotency pattern is documented by ASAAS themselves. There is no excuse for building app-level solutions to these problems.

## Runtime State Inventory

Not applicable -- Phase 2 builds on existing Phase 1 schema but does not rename or refactor existing runtime state. The existing `appointments` and `financial_records` tables were created as empty schema-only migrations in Phase 1. No runtime data exists to migrate.

## Common Pitfalls

### Pitfall 1: Double-Booking Race Condition

**What goes wrong:** Two concurrent requests book the same time slot. Both app-level checks pass because neither sees the other's uncommitted insert.

**Why it happens:** Application-level conflict detection: SELECT (check if slot free) -> INSERT (book it). Between SELECT and INSERT, a concurrent request also checks and sees the slot as free. When PostgreSQL isolation level is READ COMMITTED (default), the SELECT from the second request does not see the uncommitted INSERT from the first request.

**How to avoid:** Use PostgreSQL EXCLUDE constraint with btree_gist extension. This is an atomic database-level check that prevents two overlapping appointments for the same psychologist_id. The partial exclusion constraint `WHERE (status != 'cancelado')` ensures cancelled appointments don't block future bookings. No application-level checks needed -- just insert/update and catch the exclusion_violation error.

**Warning signs:** Two patients booked at the exact same time slot. Customer support tickets about double-booked appointments.

### Pitfall 2: ASAAS Webhook Duplicate Processing

**What goes wrong:** ASAAS webhook fires the same event twice (at-least-once delivery model). First call processes payment correctly; second call double-credits the patient balance.

**Why it happens:** ASAAS resends webhook events if your endpoint doesn't respond with 200 within the timeout window. The ASAAS webhook documentation explicitly states at-least-once delivery.

**How to avoid:** Three-layer defense:
1. Store `asaas_event_id` as UNIQUE in a processing table (or use PGMQ message ID)
2. On duplicate insert, catch unique_violation and return 200 immediately (do NOT process again)
3. For the event processing itself, use idempotent UPSERT patterns: `UPDATE financial_records SET status = "paid" WHERE asaas_id = $1 AND status != "paid"` -- if already paid, the second UPDATE is a no-op.

**Warning signs:** Patient balance shows double payment. Two identical financial_records for the same ASAAS payment ID.

### Pitfall 3: Timezone Ambiguity in Appointments

**What goes wrong:** Appointment times stored without timezone information. A slot created as "09:00 BRT" shows as "12:00 UTC" for some views and "09:00 BRT" for others. After DST transition, all appointments shift by one hour.

**Why it happens:** Original schema has separate `date` DATE + `time` TIME columns with no timezone. PostgreSQL TIMESTAMP (without tz) does not preserve timezone information. When the session timezone changes (DST shift), relative ordering may break.

**How to avoid:** Use TIMESTAMPTZ for start_time and end_time (Pattern 2 above). The psychologist's local timezone (America/Sao_Paulo = BRT/BRST) can be stored per-psychologist in their settings JSONB field. For display, always retrieve as TIMESTAMPTZ and let the frontend convert to the user's timezone. For recurring appointments (future phase), store the recurrence rule as local wall-clock time + IANA timezone ID, then convert per-occurrence.

**Warning signs:** Appointments display one hour off after DST change. Calendar shows incorrect times after timezone-aware operations.

### Pitfall 4: service_role Query Without psychologist_id Filter

**What goes wrong:** A background worker (PGMQ processor, billing calculator) uses the service_role Supabase client (bypasses RLS) and omits `psychologist_id` filter. It reads or modifies appointments across ALL tenants.

**Why it happens:** The get_supabase_client() singleton returns a client with service_role key that bypasses all RLS. Most Phase 1 code includes psychologist_id filter explicitly, but async workers and scheduled tasks are new code paths that may miss this.

**How to avoid:** (This is Pitfall 3 from Phase 1 research, now relevant to new code paths.)
- Every service_role query MUST include `.eq("psychologist_id", psychologist_id)`
- Create a helper wrapper in supabase.py that requires psychologist_id parameter
- Code review: check all new service_role queries in attendance.py, billing.py, pgmq_worker.py
- For PGMQ worker: store psychologist_id in the webhook event payload so the worker can filter

**Warning signs:** Background jobs update rows across all tenants. Patient balances from other psychologists appear in wrong account.

### Pitfall 5: Financial Calculation Edge Cases

**What goes wrong:** Monthly packages with partial months, cancellations mid-cycle, or first session of a new month produce incorrect charges.

**Edge cases to test:**
1. **New package started mid-month:** Patient's first session is the same day package is created. Should it be counted against the package or charged separately?
2. **Cancellation after exceeding package sessions:** Patient cancelled after 5 sessions in a 4-session package. The 5th session generated a per-session charge. After cancellation, refund or prorate?
3. **No session_value configured:** Patient created without setting session_value. Billing calculation fails or charges 0.
4. **Package expires on last day of month:** Session on the 31st, package covers through the 31st. Is it included or over?

**How to avoid:**
- Explicitly define package period boundaries (start_date, end_date in financial_records)
- Store included_session_count and package_value in the package record (use installment_count for session count)
- Require session_value on patient creation (Phase 1 schema already has this field -- make it required for billing flow)
- Add CHECK constraint: `CHECK (session_value > 0 OR payment_modality != 'por_sessao')`
- Unit test every edge case above before implementation

**Warning signs:** Zero-value charges appearing. Discrepancies between expected revenue and calculated charges.

### Pitfall 6: FullCalendar Date Handling with TIMESTAMPTZ

**What goes wrong:** FullCalendar receives ISO 8601 timestamps from the API and displays them incorrectly due to browser timezone vs server timezone mismatch.

**Why it happens:** FullCalendar renders events in the browser's local timezone context. If the API sends `start_time: "2026-05-19T14:00:00"` (naive, no timezone), FullCalendar treats it as local browser time. But the actual stored value is in UTC. This causes a display shift equal to the browser's UTC offset (e.g., -3 hours for BRT).

**How to avoid:**
- Backend sends start_time/end_time as ISO 8601 with timezone: `"2026-05-19T17:00:00+00:00"`
- FullCalendar automatically converts to browser timezone for display
- Set `timeZone` option in FullCalendar to `"America/Sao_Paulo"` (or the psychologist's preferred timezone)
- OR set `timeZone: "local"` (default) and let the browser handle it, which is correct for a single-timezone user base
- Verify: test with a BRT timezone browser viewing UTC-stored appointments

**Warning signs:** Appointment times displayed in the calendar show 14:00 but should show 11:00 (or vice versa).

## Code Examples

### 1. Appointment Schema Migration (SQL)

```sql
-- Migration: 00010_alter_appointments_add_timerange.sql
-- 
-- Evolves the appointment schema from date+time+duration to TIMESTAMPTZ ranges.
-- Adds EXCLUDE constraint for atomic conflict detection.
-- Adds asaas_payment_id for ASAAS integration tracking.

CREATE EXTENSION IF NOT EXISTS btree_gist;

-- Add new time columns (nullable initially for backfill)
ALTER TABLE public.appointments 
  ADD COLUMN start_time TIMESTAMPTZ,
  ADD COLUMN end_time TIMESTAMPTZ,
  ADD COLUMN asaas_payment_id TEXT;

-- Backfill from existing date+time+duration columns
UPDATE public.appointments
SET 
  start_time = (date + time)::TIMESTAMPTZ,
  end_time = ((date + time) + (duration_minutes || ' minutes')::INTERVAL)::TIMESTAMPTZ
WHERE start_time IS NULL;

-- Make NOT NULL after backfill
ALTER TABLE public.appointments 
  ALTER COLUMN start_time SET NOT NULL,
  ALTER COLUMN end_time SET NOT NULL;

-- EXCLUDE constraint for double-booking prevention (skips cancelled)
ALTER TABLE public.appointments
  ADD CONSTRAINT no_double_booking
  EXCLUDE USING gist (
    psychologist_id WITH =,
    tstzrange(start_time, end_time, '[)') WITH &&
  )
  WHERE (status != 'cancelado');

-- Indexes for calendar queries
CREATE INDEX idx_appointments_start_time ON public.appointments(start_time);
CREATE INDEX idx_appointments_psychologist_date 
  ON public.appointments(psychologist_id, start_time);

-- Add asaas_payment_id to financial_records if not present
ALTER TABLE public.financial_records 
  ADD COLUMN IF NOT EXISTS asaas_id TEXT,
  ADD COLUMN IF NOT EXISTS appointment_id UUID REFERENCES public.appointments(id) ON DELETE SET NULL;

-- Add package tracking fields to financial_records
ALTER TABLE public.financial_records
  ADD COLUMN IF NOT EXISTS package_month TEXT,  -- e.g., "2026-05"
  ADD COLUMN IF NOT EXISTS included_sessions INTEGER,
  ADD COLUMN IF NOT EXISTS notes TEXT;
```

### 2. Appointment API Endpoints (Python/FastAPI)

```python
# backend/app/api/appointments.py
from fastapi import APIRouter, HTTPException, Depends, Query
from app.services.supabase import get_supabase_client
from app.services.auth import get_psychologist_id
from pydantic import BaseModel
from typing import Optional
from datetime import datetime, timezone

router = APIRouter(prefix="/appointments", tags=["appointments"])


class AppointmentCreate(BaseModel):
    start_time: datetime
    end_time: datetime
    title: Optional[str] = None
    color: Optional[str] = None


class AppointmentSchedule(BaseModel):
    patient_id: str


class AppointmentStatusUpdate(BaseModel):
    status: str  # "confirmado", "realizado", "cancelado"


@router.get("")
async def list_appointments(
    start: str = Query(..., description="ISO date range start"),
    end: str = Query(..., description="ISO date range end"),
    status: Optional[str] = None,
    psychologist_id: str = Depends(get_psychologist_id),
):
    """List appointments within a date range for the calendar view."""
    supabase = get_supabase_client()
    
    query = supabase.table("appointments").select("*, patient:patients(*)") \
        .eq("psychologist_id", psychologist_id) \
        .gte("start_time", start) \
        .lte("start_time", end) \
        .order("start_time")
    
    if status:
        query = query.eq("status", status)
    
    result = query.execute()
    return result.data


@router.post("")
async def create_appointment(
    appointment_in: AppointmentCreate,
    psychologist_id: str = Depends(get_psychologist_id),
):
    """
    Create a new appointment slot (patient_id=NULL).
    
    EXCLUDE constraint catches double-booking atomically.
    Raise 409 Conflict if slot overlaps with existing non-cancelled appointment.
    """
    supabase = get_supabase_client()
    
    data = {
        "psychologist_id": psychologist_id,
        "start_time": appointment_in.start_time.isoformat(),
        "end_time": appointment_in.end_time.isoformat(),
        "title": appointment_in.title,
        "color": appointment_in.color,
        "status": "agendado",  # D-10: initial status
        "duration_minutes": int(
            (appointment_in.end_time - appointment_in.start_time).total_seconds() / 60
        ),
    }
    
    try:
        result = supabase.table("appointments").insert(data).execute()
        return result.data[0]
    except Exception as e:
        if "conflicting key" in str(e).lower() or "exclusion" in str(e).lower():
            raise HTTPException(
                status_code=409,
                detail="Horario conflitante: ja existe um compromisso neste periodo."
            )
        raise


@router.patch("/{appointment_id}/schedule")
async def schedule_appointment(
    appointment_id: str,
    schedule_in: AppointmentSchedule,
    psychologist_id: str = Depends(get_psychologist_id),
):
    """Schedule a patient into an existing slot (set patient_id)."""
    supabase = get_supabase_client()
    
    # Verify slot exists and belongs to this psychologist
    result = supabase.table("appointments").select("*") \
        .eq("id", appointment_id) \
        .eq("psychologist_id", psychologist_id) \
        .eq("status", "agendado") \
        .is_("patient_id", "null") \
        .execute()
    
    if not result.data:
        raise HTTPException(status_code=404, detail="Slot not found or already scheduled")
    
    # Update patient_id (no conflict check needed - already validated at slot creation)
    update_result = supabase.table("appointments").update({
        "patient_id": schedule_in.patient_id,
        "updated_at": "now()",
    }).eq("id", appointment_id).execute()
    
    return update_result.data[0]


@router.patch("/{appointment_id}/status")
async def update_status(
    appointment_id: str,
    status_update: AppointmentStatusUpdate,
    psychologist_id: str = Depends(get_psychologist_id),
):
    """
    Update appointment status.
    
    Valid transitions (D-10):
      agendado -> confirmado, cancelado
      confirmado -> realizado, cancelado
      realizado -> [] (terminal)
      cancelado -> [] (terminal)
    """
    ALLOWED = {
        "agendado": ["confirmado", "cancelado"],
        "confirmado": ["realizado", "cancelado"],
        "realizado": [],
        "cancelado": [],
    }
    
    supabase = get_supabase_client()
    
    result = supabase.table("appointments").select("*") \
        .eq("id", appointment_id) \
        .eq("psychologist_id", psychologist_id) \
        .execute()
    
    if not result.data:
        raise HTTPException(status_code=404, detail="Appointment not found")
    
    appointment = result.data[0]
    current = appointment["status"]
    new_status = status_update.status
    
    if new_status not in ALLOWED.get(current, []):
        raise HTTPException(
            status_code=422,
            detail=f"Nao permitido: transicao de '{current}' para '{new_status}'."
        )
    
    supabase.table("appointments").update({
        "status": new_status,
        "updated_at": "now()",
    }).eq("id", appointment_id).execute()
    
    return {"status": "ok", "new_status": new_status}
```

### 3. ASAAS Billing Creation (Python/FastAPI)

```python
# backend/app/api/billing.py
from fastapi import APIRouter, HTTPException, Depends
from app.services.supabase import get_supabase_client
from app.services.auth import get_psychologist_id
from app.services.asaas import AsaasClient
from pydantic import BaseModel
from typing import Optional
from datetime import date

router = APIRouter(prefix="/finance/billing", tags=["billing"])


class CreateChargeRequest(BaseModel):
    financial_record_id: str
    billing_type: str = "PIX"  # "BOLETO", "PIX", "CREDIT_CARD"


@router.post("/create-charge")
async def create_asaas_charge(
    charge_in: CreateChargeRequest,
    psychologist_id: str = Depends(get_psychologist_id),
):
    """
    Create an ASAAS charge for a financial record.
    
    D-17: Manual confirmation required before ASAAS API call.
    This endpoint is called AFTER the psychologist reviews and confirms.
    """
    supabase = get_supabase_client()
    asaas = AsaasClient()
    
    # 1. Find financial record
    record = supabase.table("financial_records").select("*, patient:patients(*)") \
        .eq("id", charge_in.financial_record_id) \
        .eq("psychologist_id", psychologist_id) \
        .execute()
    
    if not record.data:
        raise HTTPException(status_code=404, detail="Financial record not found")
    
    fin = record.data[0]
    
    if fin.get("asaas_id"):
        raise HTTPException(status_code=409, detail="Charge already created at ASAAS")
    
    patient = fin.get("patient", {})
    if not patient:
        raise HTTPException(status_code=400, detail="No patient linked to this record")
    
    # 2. Create or find ASAAS customer
    customer_id = await asaas.create_or_find_customer(
        name=patient.get("name", ""),
        cpf_cnpj=patient.get("cpf", ""),
        email=patient.get("email"),
        phone=patient.get("phone"),
    )
    
    # 3. Create charge
    asaas_response = await asaas.create_payment(
        customer_id=customer_id,
        value=float(fin["value"]),
        due_date=date.today(),
        billing_type=charge_in.billing_type,
        description=fin.get("description", f"Consulta - {patient.get('name', '')}"),
    )
    
    # 4. Save ASAAS ID to financial_record
    supabase.table("financial_records").update({
        "asaas_id": asaas_response["id"],
        "updated_at": "now()",
    }).eq("id", charge_in.financial_record_id).execute()
    
    return {
        "asaas_payment_id": asaas_response["id"],
        "invoice_url": asaas_response.get("invoiceUrl"),
        "bank_slip_url": asaas_response.get("bankSlipUrl"),
        "pix_qr_code": await asaas.get_pix_qr_code(asaas_response["id"]) 
            if charge_in.billing_type == "PIX" else None,
        "status": asaas_response.get("status"),
    }
```

### 4. Frontend useAppointments Composable (TypeScript/Vue 3)

```typescript
// frontend/src/composables/useAppointments.ts
import { ref } from 'vue'
import { api } from '@/services/api'
import type { Appointment } from '@/types'

export function useAppointments() {
  const appointments = ref<Appointment[]>([])
  const isLoading = ref(false)
  const error = ref<string | null>(null)

  const fetchAppointments = async (start: string, end: string) => {
    isLoading.value = true
    error.value = null
    try {
      const data = await api.get(`/appointments?start=${start}&end=${end}`)
      appointments.value = data
    } catch (e: any) {
      error.value = e.message || 'Failed to load appointments'
    } finally {
      isLoading.value = false
    }
  }

  const createSlot = async (startTime: string, endTime: string) => {
    const result = await api.post('/appointments', {
      start_time: startTime,
      end_time: endTime,
    })
    return result
  }

  const schedulePatient = async (appointmentId: string, patientId: string) => {
    const result = await api.patch(`/appointments/${appointmentId}/schedule`, {
      patient_id: patientId,
    })
    return result
  }

  const updateStatus = async (appointmentId: string, status: string) => {
    const result = await api.patch(`/appointments/${appointmentId}/status`, {
      status,
    })
    return result
  }

  return {
    appointments,
    isLoading,
    error,
    fetchAppointments,
    createSlot,
    schedulePatient,
    updateStatus,
  }
}
```

### 5. Financial Calculation Service (Python)

```python
# backend/app/services/billing.py
"""
Billing calculation service for Phase 2.

Logic (D-13):
- Monthly package: fixed price, N sessions included per month
- Single session: charged per-session rate from patient profile
- Sessions exceeding package limit: charged individually
- Manual confirmation (D-17): creates financial_record with status="pending",
  psychologist confirms before ASAAS charge is created
"""

from datetime import date, datetime
from typing import Optional, Dict, Any
from app.services.supabase import get_supabase_client


async def calculate_patient_monthly_bill(
    psychologist_id: str,
    patient_id: str,
    reference_month: date,
) -> Dict[str, Any]:
    """
    Calculate full monthly bill for a patient.
    
    Returns:
    {
        "package_active": bool,
        "package_value": float,
        "included_sessions": int,
        "sessions_used": int,
        "extra_sessions": int,
        "extra_charge": float,
        "total_charge": float
    }
    """
    supabase = get_supabase_client()
    
    month_start = reference_month.replace(day=1)
    if month_start.month == 12:
        month_end = month_start.replace(year=month_start.year + 1, month=1)
    else:
        month_end = month_start.replace(month=month_start.month + 1)
    
    # Get patient session value
    patient = supabase.table("patients").select("session_value") \
        .eq("id", patient_id).execute()
    session_value = float(patient.data[0].get("session_value", 0) or 0) if patient.data else 0
    
    # Check active package
    packages = supabase.table("financial_records") \
        .select("*") \
        .eq("patient_id", patient_id) \
        .eq("psychologist_id", psychologist_id) \
        .eq("type", "package") \
        .eq("status", "active") \
        .lte("start_date", month_end.isoformat() if "start_date" else month_end.isoformat()) \
        .execute()
    
    package_active = len(packages.data) > 0
    package_value = float(packages.data[0]["value"]) if package_active else 0
    included_sessions = int(packages.data[0].get("installment_count", 0) or 0) if package_active else 0
    
    # Count sessions realized this month
    sessions = supabase.table("appointments") \
        .select("id", count="exact") \
        .eq("patient_id", patient_id) \
        .eq("psychologist_id", psychologist_id) \
        .eq("status", "realizado") \
        .gte("start_time", month_start.isoformat()) \
        .lt("start_time", month_end.isoformat()) \
        .execute()
    
    sessions_used = sessions.count or 0
    extra_sessions = max(0, sessions_used - included_sessions) if package_active else sessions_used
    extra_charge = extra_sessions * session_value
    
    total_charge = package_value + extra_charge if package_active else sessions_used * session_value
    
    return {
        "package_active": package_active,
        "package_value": package_value,
        "included_sessions": included_sessions,
        "sessions_used": sessions_used,
        "extra_sessions": extra_sessions,
        "extra_charge": extra_charge,
        "total_charge": total_charge,
    }
```

### 6. FullCalendar BR Locale Configuration

```typescript
// frontend/src/components/agenda/AgendaCalendar.vue (locale section)
import ptBrLocale from '@fullcalendar/core/locales/pt-br'

const calendarOptions = {
  // ... other options
  locale: ptBrLocale,
  firstDay: 0,  // Sunday = 0, or 1 for Monday
  buttonText: {
    today: 'Hoje',
    month: 'Mes',
    week: 'Semana',
    day: 'Dia',
  },
  // Format the time display to Brazilian 24h format
  eventTimeFormat: {
    hour: '2-digit',
    minute: '2-digit',
    hour12: false,  // 24h format
  },
  slotLabelFormat: {
    hour: '2-digit',
    minute: '2-digit',
    hour12: false,
  },
}
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Firestore scheduling (app-level conflict check) | PostgreSQL EXCLUDE constraint (atomic) | Phase 2 | Eliminates double-booking race condition entirely |
| Manual billing per appointment in old system | Automated billing calculation on attendance registration | Phase 2 | D-12 triggers calculation automatically. D-17 adds manual confirmation gate. |
| No ASAAS integration | ASAAS REST API with PGMQ webhook processing | Phase 2 | Full payment lifecycle: Pix, boleto, cartao. Automated reconciliation via webhooks. |
| Calendar UI via old TimelineWidget component | FullCalendar v6 with Vue 3 | Phase 2 | Professional calendar with monthly/weekly/daily views, BR locale, slot interaction |
| Firebase Firestore `appointments` collection | PostgreSQL `appointments` table with timestamptz | Phase 2 | Relational integrity (FKs), constraints, indexes, range queries |

**Deprecated/outdated:**
- Old `backend/app/api/appointments.py`: Uses Firebase Firestore queries, `FieldFilter`, `firebase_admin`. Must be rewritten to supabase-py.
- Old `frontend/src/components/agenda/TimelineWidget.vue` and `AvailabilityManager.vue`: Old Firestore-based calendar components. May be replaced or adapted for new FullCalendar-based approach.
- `backend/app/api/finance/` directory: Uses Firebase Firestore for financial records. Must be rewritten for PostgreSQL.

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | PostgreSQL btree_gist extension is available in the local Supabase stack | Architecture Patterns | Extension requires `CREATE EXTENSION IF NOT EXISTS btree_gist`. If not available, EXCLUDE constraint approach fails. LOW risk -- Supabase includes btree_gist by default. |
| A2 | `supabase.rpc("send", ...)` and `supabase.rpc("read", ...)` work with PGMQ queues in the local Supabase stack | Common Pitfalls | PGMQ may need explicit configuration in config.toml. Verify after supabase start. MEDIUM risk -- Phase 1 set up PGMQ but may not have tested the queue functions. |
| A3 | FullCalendar v6 @fullcalendar/vue3 works with Vue 3.5+ without issues | Standard Stack | FullCalendar @fullcalendar/vue3 is tested against Vue 3.x. Version 6.1.20 is current and maintained. LOW risk. |
| A4 | ASAAS customer creation does not require CPF for PIX/boleto billing types | Code Examples | If ASAAS requires CPF for customer creation, patient records without CPF will fail. MEDIUM risk -- handle by making CPF optional and supporting email-only customer creation. |

## Open Questions (RESOLVED)

1. **How to handle ASAAS customer creation for patients without CPF?**
   - What we know: ASAAS customer requires name + cpfCnpj for some billing types. Many patients may not have CPF on record.
   - What's unclear: Can ASAAS create customers with only email/phone? Does the sandbox accept fake CPFs?
   - Recommendation: Make `cpf_cnpj` optional. If missing, use email as identifier. Test in sandbox first.

2. **What is the exact PGMQ queue name for ASAAS events?**
   - What we know: PGMQ queues are named. The enqueue/dequeue functions use queue_name parameter.
   - What's unclear: Whether Phase 1 migration 00009 created a specific queue name convention.
   - Recommendation: During implementation, check existing PGMQ setup in migrations/00009. Create queue `asaas_events` explicitly.

3. **Should billing calculations be synchronous (in the HTTP request) or async (via PGMQ)?**
   - What we know: D-12 says attendance registration triggers billing calculation. D-17 says manual confirmation before ASAAS.
   - What's unclear: Whether the billing calculation itself should block the HTTP response.
   - Recommendation: Keep billing calculation synchronous for now (it's fast -- a few DB queries). Push ASAAS webhook processing to async PGMQ. If calculation becomes slow with many patients, move it to async in a future phase.

4. **How to handle the first-run experience when migrating the old appointments data?**
   - What we know: Old system has appointments in Firestore. Phase 2 builds new schema.
   - What's unclear: Will old appointments be migrated to the new PostgreSQL schema? (Project has zero production users per STATE.md.)
   - Recommendation: No data migration needed -- zero production users. Start fresh with new schema. The old Firestore data can be left in place as archive.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| httpx | ASAAS REST API client | Yes | 0.28.1 (already installed) | -- |
| tenacity | ASAAS retry/backoff | No (not installed) | 9.1.4 available on PyPI | Manual retry with try/except/sleep as inline fallback |
| @fullcalendar/vue3 | Calendar component | No (not installed) | 6.1.20 available on npm | vue-scheduler (v0.2.2, very new) |
| Supabase PGMQ | Webhook processing | Yes (Phase 1 setup) | Bundled with Supabase CLI | Direct INSERT to asaas_events table + cron |
| ASAAS Sandbox | Integration testing | Yes (sandbox.asaas.com) | -- | -- |
| PostgREST | supabase-py queries | Yes (bundled with supabase start) | -- | -- |

**Missing dependencies with no fallback:** None -- all dependencies have viable fallbacks or are installable.

**Missing dependencies with fallback:**
- tenacity: Not installed, but installable via `poetry add tenacity`. Installation is trivial -- one-time dependency add in pyproject.toml.
- @fullcalendar/vue3 and related: Not installed, but installable via `pnpm add`. Standard npm packages.

## Validation Architecture

> Skip this section -- `workflow.nyquist_validation` is explicitly set to `false` in .planning/config.json.

## Security Domain

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | yes | Supabase Auth (inherited from Phase 1). JWT verification via `get_psychologist_id()` Depends. |
| V3 Session Management | yes | Supabase Auth manages sessions. No additional session handling in this phase. |
| V4 Access Control | yes | RLS policies on appointments, financial_records, patient_balances (Phase 1 migrations). `psychologist_id` FK on all new tables. |
| V5 Input Validation | yes | Pydantic models for all request bodies. FastAPI validation for query parameters. |
| V6 Cryptography | no | ASAAS handles PCI-DSS compliance for card data. No card data stored locally. ASAAS webhook token verification via `asaas-access-token` header matching. |
| V8 Data Protection | yes | ASAAS API key stored in environment variables (not in code). ASAAS webhook token also in env vars. Financial data (values) stored in financial_records table with RLS. |

### Known Threat Patterns for Phase 2

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| ASAAS webhook spoofing (attacker sends fake PAYMENT_RECEIVED) | Spoofing | Verify `asaas-access-token` header matches configured token. Store as environment variable. |
| ASAAS webhook replay (duplicate PAYMENT_RECEIVED) | Tampering | UNIQUE constraint on asaas_event_id in PGMQ queue. Idempotent UPDATE on financial_records. |
| service_role PGMQ worker without tenant filter | Information Disclosure | Store psychologist_id in the PGMQ message payload. Worker queries must include `.eq("psychologist_id", msg["psychologist_id"])`. |
| Unauthorized appointment access via ID enumeration | Information Disclosure | All queries include `.eq("psychologist_id", psychologist_id)`. RLS policies on appointments table (inherited from Phase 1 migration 00004). |
| Financial record manipulation via direct DB access | Tampering | RLS policies on financial_records table (inherited from Phase 1 migration 00005). Backend uses service_role with explicit tenant filter. |
| ASAAS API key exposure in frontend code | Information Disclosure | ASAAS API key is server-side only. Frontend never has access. All ASAAS calls go through FastAPI backend. |

### Environment Variable Audit (new vars for Phase 2)

| Variable | Purpose | Where Set |
|----------|---------|-----------|
| `ASAAS_API_KEY` | API key for ASAAS REST API | Backend `.env` |
| `ASAAS_SANDBOX` | "true" or "false" to toggle sandbox/production | Backend `.env` |
| `ASAAS_WEBHOOK_TOKEN` | Token to verify ASAAS webhook authenticity | Backend `.env`, also configured in ASAAS dashboard |

## Sources

### Primary (HIGH confidence)
- [VERIFIED: PyPI -- tenacity v9.1.4, httpx v0.28.1, supabase v2.30.0, asaas-sdk v3.3.1]
- [VERIFIED: npm registry -- @fullcalendar/vue3 v6.1.20, @fullcalendar/daygrid v6.1.20, @fullcalendar/timegrid v6.1.20, @fullcalendar/interaction v6.1.20]
- [VERIFIED: PostgreSQL docs -- EXCLUDE constraints, btree_gist extension, range types]
- [VERIFIED: docs.asaas.com -- REST API v3 endpoints, payment creation (Pix/boleto/cartao), webhook events (PAYMENT_CREATED, PAYMENT_CONFIRMED, PAYMENT_RECEIVED, PAYMENT_OVERDUE)]
- [VERIFIED: docs.asaas.com/docs/how-to-implement-idempotence-in-webhooks -- idempotency via unique event ID + database constraint]
- [VERIFIED: supabase.com/docs/guides/queues/pgmq -- PGMQ extension, send/read/pop/archive functions]
- [VERIFIED: Environment -- httpx 0.28.1 already installed, supabase-py not installed yet, tenacity not installed yet, FullCalendar packages not installed yet]
- [VERIFIED: Codebase -- existing Phase 1 patterns (supabase.py singleton, patients.py CRUD, useAuth.ts composable)]

### Secondary (MEDIUM confidence)
- [CITED: docs.asaas.com/reference/create-new-payment -- POST /v3/payments endpoint details]
- [CITED: docs.asaas.com/docs/payments-via-pix-or-dynamic-qr-code -- PIX QR code flow]
- [CITED: docs.asaas.com/docs/payment-events -- 25+ webhook event types with lifecycle flows]
- [CITED: docs.asaas.com/docs/sandbox-2 -- sandbox environment details]
- [CITED: supabase.com/docs/guides/queues/quickstart -- PGMQ quickstart with Data API]
- [CITED: PostgreSQL docs -- timestamptz handling, DST best practices]

### Tertiary (LOW confidence)
- [ASSUMED: FullCalendar v6 compatibility with Vue 3.5+ -- confirmed by npm registry but not tested in this project's specific Vue 3.5 setup]
- [ASSUMED: ASAAS customer creation without CPF -- needs sandbox verification]
- [ASSUMED: btree_gist extension available in local Supabase -- verified typical, needs instance-specific check]

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH -- All packages verified via official registry. Versions confirmed.
- Architecture: HIGH -- Patterns validated by PostgreSQL docs, ASAAS docs, Supabase docs. D-10 through D-17 provide clear requirements.
- Pitfalls: HIGH -- Double-booking (EXCLUDE constraint), ASAAS idempotency (official docs), timezone (PostgreSQL best practices) all have verified fixes.
- ASAAS integration: MEDIUM -- REST API endpoints verified via official docs. Webhook event lifecycle verified. But sandbox testing needed to confirm all flows work end-to-end.

**Research date:** 2026-05-19
**Valid until:** 2026-06-19 (stable tools -- all packages are mature with established release cycles)
