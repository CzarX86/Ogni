# Codebase Concerns

**Analysis Date:** 2026-05-19

## Tech Debt

### Massive Monolith File: `admin.py`

- **Issue:** `backend/app/api/admin.py` is a 3,532-line file containing 114 functions and 23 classes. This file is a God object that should have been broken into the `admin/` subpackage (which already exists as `backend/app/api/admin/`).
- **Files:** `backend/app/api/admin.py`
- **Impact:** Extremely difficult to navigate, review, or modify safely. Changes risk unintended side effects. The `admin/` subpackage already has separate modules (`billing.py`, `branding.py`, `features.py`, `onboarding.py`, `prompts.py`, `subscriptions.py`, `agentos.py`, `ai_pricing.py`, `accountants.py`) -- so the functions in `admin.py` follow no clear boundary logic vs. what went into the subpackage.
- **Fix approach:** Decompose `admin.py` by domain into the existing `backend/app/api/admin/` subpackage, splitting the 114 functions across domain-specific modules. Each module should own a single responsibility area (e.g., UI settings, subscription status management, prompt overrides, billing matrix).

### Oversized API Files

- **Issue:** Four API files each exceed 1,000 lines, indicating missing decomposition boundaries:
  - `backend/app/api/admin.py` (3,532 lines, 114 functions)
  - `backend/app/api/finance.py` (1,889 lines, 55 functions)
  - `backend/app/api/supervision.py` (1,207 lines, 38 functions)
  - `backend/app/api/chat.py` (637 lines)
- **Files:** `backend/app/api/admin.py`, `backend/app/api/finance.py`, `backend/app/api/supervision.py`, `backend/app/api/chat.py`
- **Impact:** Monolithic API files increase merge conflicts, reduce testability, and make it hard to reason about single endpoints.
- **Fix approach:** Enforce a maximum 500-line-per-file guideline. Extract reusable helper logic into service modules. Decompose route handlers into sub-routers by subdomain.

### Placeholder/Incomplete Prompts

- **Issue:** `backend/app/services/prompt_registry.py` contains 3 TODO comments in Portuguese marking prompts as undefined:
  ```
  "TODO: Defina o conteudo deste prompt na Curadoria de Prompts antes de uso em producao."
  "TODO: Defina o conteudo deste prompt na Curadoria de Prompts antes de uso em producao."
  "default_template": "TODO: Defina este prompt na Curadoria antes de uso em producao."
  ```
- **Files:** `backend/app/services/prompt_registry.py` (lines 619, 776, 911)
- **Impact:** Production AI features may return placeholder text or break when these prompts are invoked.
- **Fix approach:** Define all three missing prompts or add runtime validation that fails fast with a clear error message instead of silently using TODO text.

### Bare `except Exception:` Swallowing Errors

- **Issue:** Widespread use of bare `except Exception:` without logging or re-raising. This silently swallows errors across the backend:
  - `backend/app/api/admin.py`: 12 occurrences
  - `backend/app/api/supervision.py`: 7 occurrences
  - `backend/app/services/prompt_registry.py`: 5 occurrences
  - `backend/app/services/billing_catalog.py`: 5 occurrences
  - `backend/app/services/usage_tracker.py`: 5 occurrences
  - `backend/app/agents/secretary.py`: 6 occurrences
  - `backend/app/services/mock_payments.py`: 3 occurrences
  - `backend/app/api/finance.py`: 3 occurrences
  - `backend/app/services/clinical_ai.py`: 2 occurrences
  - `backend/app/services/auth.py`: 1 occurrence
- **Impact:** Failures are invisible. Operations appear to succeed when they actually failed, leading to data inconsistency, silent data loss, and difficult debugging.
- **Fix approach:** Replace bare excepts with specific exception types. For fallback patterns, always log the error. Where failure is acceptable, use a `log_error` + `return_fallback` pattern.

### Hardcoded Default Signing Key in Mock Payments

- **Issue:** `backend/app/services/mock_payments.py` defines a default HMAC signing key as a constant in source code:
  ```python
  DEFAULT_MOCK_SIGNING_KEY = "psicosecretary_mock_payments_local_only_change_me"
  ```
  The `_get_signing_key()` function falls back to this default if `MOCK_PAYMENT_SIGNING_KEY` env var is empty. While there is a runtime check that raises if the key is not configured in production, the fallback path makes it possible to accidentally run with this known key.
- **Files:** `backend/app/services/mock_payments.py` (lines 23, 97-103)
- **Impact:** If mock payments are ever used in a production-adjacent environment with this default key, signed payloads can be forged. Known key = no security.
- **Fix approach:** Remove the `DEFAULT_MOCK_SIGNING_KEY` constant. Make the environment variable mandatory unconditionally (not just in "strict" mode), or at minimum log a severe warning at startup when the key is unset.

### Requirements File Version Drift

- **Issue:** `backend/requirements.txt` (pinned exact versions) and `backend/pyproject.toml` (Poetry with version ranges) have drifted. Examples:
  - FastAPI: pyproject says `^0.109.0`, requirements.txt has `0.128.0`
  - Starlette: not in pyproject at all, but requirements.txt has `0.50.0`
  - Python version: pyproject says `^3.10`, no `.python-version` or runtime.txt
- **Files:** `backend/requirements.txt`, `backend/pyproject.toml`
- **Impact:** Dependency resolution is inconsistent. Docker builds use `requirements.txt` (pinned pip freeze output), which may differ from what Poetry resolves. Starlette at 0.50.0 may not be compatible with FastAPI 0.128.0.
- **Fix approach:** Delete one of the files. Either use Poetry exclusively (and generate requirements.txt from `poetry export`) or drop Poetry and use pip-tools / plain pip with a single source of truth.

### Google Cloud SDK Bundled in Repo Root

- **Issue:** The Google Cloud SDK install directory (`exec -l /bin/zsh/google-cloud-sdk/`) is inside the project root and contains ~40K files. This is platform-specific tooling that should not be version-controlled or bundled with the project source.
- **Impact:** Massively bloats the repository. Creates confusion about what is project source versus tooling. Will break on non-macOS/non-zsh platforms.
- **Fix approach:** Remove from repo (add to `.gitignore` if not already ignored). Install via `gcloud` CLI or Docker rather than bundling.

## Known Bugs

### No Reproducible Bug Reports Found

- **Issue:** The codebase has zero `FIXME` comments in source code, zero `#bug` markers, and no bug tracker artifacts visible in the repository. This likely indicates bugs are not being tracked in-code rather than an absence of bugs.
- **Impact:** Without in-code markers or a linked issue tracker, known defects are invisible to developers. There is no paper trail for regressions.
- **Workaround:** Implement a consistent convention for marking known bugs: `# BUG: <description> (<tracker-url>)` in code, or use GitHub Issues linked to commits.

## Security Considerations

### No Rate Limiting on API Endpoints

- **Risk:** The FastAPI application has no rate-limiting middleware. The only throttling is at the WhatsApp dispatcher level (`WHATSAPP_SEND_MAX_PER_NUMBER_PER_MIN`, `WHATSAPP_INVITE_MAX_PER_HOUR`). All other API endpoints are unprotected against brute force or abuse.
- **Files:** `backend/app/main.py`, all API modules under `backend/app/api/`
- **Current mitigation:** None at the application layer. Implicitly relies on Cloud Run's built-in request handling.
- **Recommendations:** Add `slowapi` or `fastapi-limiter` middleware. Apply stricter rate limits on auth/public endpoints (`backend/app/api/auth_public.py`).

### OTP Salt Configuration Risk

- **Risk:** The auth OTP system relies on `AUTH_OTP_SALT` environment variable, but `AUTH_OTP_SALT_STRICT=0` is the default in `.env.example`, meaning OTP salting (and therefore OTP security) is disabled by default.
- **Files:** `backend/app/services/auth.py` (via env config)
- **Current mitigation:** The salt mechanism exists (the env var is defined in `.env.example`).
- **Recommendations:** Make `AUTH_OTP_SALT` required in production (remove the ability to disable it). Validate salt length at startup (minimum 32 characters).

### Mock Payment Config in Production-Accessible Path

- **Risk:** Mock payment mode (`MOCK_PAYMENT_MODE = "mock"`) is a code constant, not an environment variable. The entire mock payment system lives alongside production payment code. A misconfiguration could cause real payment processing to use mock signing keys.
- **Files:** `backend/app/services/mock_payments.py`
- **Current mitigation:** Mock payment has `_get_signing_key()` that raises `RuntimeError` in production if the env var is unset (but only if `raw` is empty, which it is by default).
- **Recommendations:** Gate the entire mock payment module behind a feature flag in environment config. Never import or register mock payment routes unless explicitly enabled.

## Performance Bottlenecks

### AI Execution with Synchronous Deadline Wrapper

- **Problem:** AI agent execution uses `run_sync_with_deadline()` from `backend/app/services/ai_execution.py`, which wraps asynchronous AI calls with an asyncio timeout. The default timeout is 30 seconds (`AI_EXECUTION_DEADLINE_SECONDS=30`) and the simple message timeout is 5 seconds. If the AI model (DeepSeek Chat or GPT-3.5) is slow to respond, this blocks the request handler.
- **Files:** `backend/app/services/ai_execution.py`, `backend/app/services/clinical_ai.py`
- **Cause:** Synchronous-wrapped async calls under uvicorn's async event loop. The entire worker is blocked during AI processing.
- **Improvement path:** Move AI execution to a background task queue (e.g., Celery, ARQ, or Cloud Tasks). Return a 202 Accepted immediately and allow the client to poll for results.

### Frontend Memory Pressure

- **Problem:** Dev scripts use `NODE_OPTIONS='--max-old-space-size=2048'` which is double the default Node.js heap. This suggests the frontend build or dev server routinely exceeds 1GB of memory.
- **Files:** Root `package.json` scripts
- **Cause:** Large Vue/Vite project with many components and dependencies.
- **Improvement path:** Investigate the specific memory consumers (large dependencies like `firebase`, `reka-ui`). Consider lazy loading and code splitting to reduce bundle size.

## Fragile Areas

### Agent Orchestration Error Handling

- **Component:** `backend/app/agents/`
- **Files:** `backend/app/agents/secretary.py` (6 bare excepts, 515 lines), `backend/app/agents/orchestrator.py`, `backend/app/agents/base_orchestrator.py`, `backend/app/services/agent_action_executor.py` (516 lines)
- **Why fragile:** The agent system is the core differentiating feature of this application. It uses the `agno` framework which is version-pinned at `2.4.7`. The combination of bare except exception handling, complex prompt chains, and tool execution with timeouts creates many failure modes. A single silent error in the prompt pipeline, model call, or tool execution produces incorrect clinical/administrative responses without alerting.
- **Safe modification:** When changing agent code, always add specific exception handling and logging. Never use bare `except:`. Add explicit failure return types to all agent/tool functions.
- **Test coverage:** No tests exist for agent orchestration, specialized agents, or tool execution.

### Mock Payments System

- **Component:** `backend/app/services/mock_payments.py`
- **Files:** `backend/app/services/mock_payments.py` (342 lines, 21 functions)
- **Why fragile:** This module implements a full payment flow (create, sign, verify, cancel, refund) using mock data with a hardcoded fallback signing key. If this module is accidentally wired into a production flow, financial records could be forged. The mock is complex enough that it could pass for real.
- **Safe modification:** Only modify with clear understanding of which code paths invoke mock vs. real payment processing. Separate mock and real implementations at the dependency injection level.
- **Test coverage:** No tests for mock_payments.py.

## Scaling Limits

### Firestore Document Growth

- **Current capacity:** Firestore is used for all data (patients, appointments, financial records, AI logs, usage tracking). No secondary indexes or query optimizations are visible in the source.
- **Limit:** Firestore has a 1MB per-document limit and 20K document writes per day (Spark plan) or unlimited (paid). The app has usage tracking (`usage_tracker.py`), billing catalog history, and AI session history that will grow unbounded per psychologist.
- **Scaling path:** Implement a data retention/archival strategy for logs and AI sessions. Add pagination aggressively in all list endpoints. Consider a time-series database for usage metrics.

### Single-Process Concurrency

- **Current capacity:** Cloud Run deployment is configured for 1 CPU, 1 GiB memory, 80 concurrent requests. All requests share a single Python process under uvicorn.
- **Limit:** Under the GIL, CPU-bound work (AI model response parsing, JSON serialization of large payloads) blocks all concurrent requests.
- **Scaling path:** Increase CPU allocation and use `uvicorn --workers N`. Move AI processing to background tasks. Use Cloud Run's CPU-throttling-aware startup patterns.

## Dependencies at Risk

### Agno Framework (agno)

- **Risk:** Pinned at `agno==2.4.7`. The agno framework is a relatively new and fast-moving project with frequent breaking changes. If a critical bug is found or the project changes direction, upgrading could be costly.
- **Impact:** Agent orchestration is the core feature. If agno becomes incompatible with Python or OpenAI SDK updates, the entire AI assistant system breaks.
- **Migration plan:** Abstract agno behind an internal interface (`AgentPort` / `AgentAdapter`) in `backend/app/agents/` so the specific AI orchestration library can be swapped without rewriting all agent code.

### OpenAI SDK Version

- **Risk:** Pinned at `openai==2.16.0`. SD knoversion is several months old and may miss critical fixes or feature additions.
- **Impact:** If the application needs to switch to a newer model family (e.g., GPT-4.1, o3) that requires a newer SDK, or if a security patch is released, the override is manual.
- **Migration plan:** Loosen the pin to `>=2.16.0,<3.0.0` and test compatibility.

## Missing Critical Features

### No Error Monitoring / Observability

- **Problem:** There is no Sentry, DataDog, OpenTelemetry, or any structured error reporting integration. The only observability is Python's `print()`/`logging` and HTTP console output. The `.env.example` has an `OPS_ALERT_WEBHOOK_URL` variable, but its integration point is unclear.
- **Blocks:** Debugging production issues requires log spelunking without stack trace aggregation or alerting. Silent `except Exception:` blocks mean errors happen without any notification.
- **Priority:** High

### No Structured Test Suite for Payments or Finance

- **Problem:** Finance is a core domain (1,889-line API, billing catalog, subscription management, mock payments), yet none of the 8 test files cover financial operations.
- **Files:** `backend/app/api/finance.py`, `backend/app/services/billing_catalog.py`, `backend/app/services/mock_payments.py`
- **Blocks:** Financial calculation errors, double-billing bugs, or subscription status mismatches would go undetected until a user reports an issue. Errors in financial data could have legal/accounting implications.
- **Priority:** High

### No Deployment Healthcheck or Readiness Probe

- **Problem:** The Cloud Run deployment command sets `--timeout 300` but there is no health check endpoint beyond what appears to be a minimal health check service. No readiness/liveness probes are configured.
- **Files:** `backend/app/services/health_check.py` (referenced in `main.py` but not analyzed)
- **Blocks:** Cloud Run may route traffic to a warming instance, causing 502/504 errors during cold starts.

## Test Coverage Gaps

### Critically Low Test Coverage

- **What's not tested:** The backend has 27,162 lines of Python across 50+ modules but only 8 test files (6 backend + 2 frontend). Major areas with zero tests:
  - All API routes (`admin.py`, `finance.py`, `supervision.py`, `chat.py`, `psychologists.py`, `patients.py`, `appointments.py`, `ai.py`)
  - All agent orchestration (`agents/` directory, 4 specialized agents, 8 tool modules)
  - All services except 3 (`usage_tracker`, `whatsapp_utils`, `calendar_links`, `supervision_privacy_guard`)
  - All AI/ML execution (`clinical_ai.py`, `pre_consultation_pipeline.py`, `agent_action_executor.py`)
  - Payment and billing (`billing_catalog.py`, `mock_payments.py`, `subscriptions.py`)
  - All Pydantic schemas (`models/schemas.py`: 53 classes)
- **Files:** All backend modules except the 6 with tests
- **Risk:** Regressions on any change are undetectable without manual end-to-end testing. The 10 most recent git commits show significant feature additions (agents, AI optimization, agentos, billing) with no corresponding test additions.
- **Priority:** Critical

### Frontend Test Gap

- **What's not tested:** The frontend has 37,367 lines across dozens of Vue components, composables, and services. Only 2 test files exist (`Login.spec.ts`, `router.spec.ts`).
- **Files:** All frontend source except `Login.spec.ts` and `router.spec.ts`
- **Risk:** Component refactors, service changes, or composable modifications can break UI behavior without detection.
- **Priority:** High

---

*Concerns audit: 2026-05-19*
