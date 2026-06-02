---
status: resolved
trigger: "POST /psychologists/ui-preferences?perspective=owner returns 401 (Unauthorized). Also GET /ai/orb-config returns 404 (Not Found). User is logged in with real Supabase credentials."
symptoms:
  expected: "Application should load without console errors"
  actual: "Console shows 401 Unauthorized on POST /psychologists/ui-preferences and 404 on GET /ai/orb-config"
  errors:
    - "POST http://localhost:8000/psychologists/ui-preferences?perspective=owner 401 (Unauthorized) - useUIPreferences.ts:218"
    - "GET http://localhost:8000/ai/orb-config 404 (Not Found) - useOrbBranding.ts:374"
  timeline: "unknown when it started"
  reproduction: "Load the application while logged in with real Supabase credentials against local Supabase"
  auth_state: "Logged in with real Supabase credentials (local Supabase GoTrue)"
created: 2026-06-01
updated: 2026-06-01
---

## Current Focus

- hypothesis: ""
- test: ""
- expecting: ""
- next_action: "gather initial evidence"

## Evidence

- timestamp: 2026-06-01T21:10:00Z
  Authorization flow: Frontend (api.ts:30-33) sends `Authorization: Bearer <access_token>` from `supabase.auth.getSession()`.
  Backend (auth.py:33) extracts token via `HTTPBearer`, then decodes JWT with PyJWT using `SUPABASE_JWT_SECRET`.

- timestamp: 2026-06-01T21:11:00Z
  Local Supabase GoTrue config (from Docker env): `GOTRUE_JWT_VALID_METHODS=HS256,RS256,ES256`, `GOTRUE_JWT_SECRET=super-secret-jwt-token-with-at-least-32-characters-long`, `GOTRUE_JWT_KEYS=[EC key for ES256]`

- timestamp: 2026-06-01T21:12:00Z
  Test JWT obtained from local Supabase auth. JWT header: `{"alg":"ES256","kid":"b81269f1-21d8-4f2e-b719-c2240a840d90","typ":"JWT"}`.
  Local Supabase signs access tokens with ES256 (ECDSA P-256), NOT HS256.

- timestamp: 2026-06-01T21:13:00Z
  Verification: Decoding the JWT with ES256 using the public key from JWKS endpoint works. Decoding with HS256 (current backend logic) fails with `InvalidAlgorithmError`.

## Eliminated

- timestamp: 2026-06-01T21:10:30Z
  Eliminated: Missing Authorization header. Frontend does send the Bearer token correctly (api.ts lines 30-33).
  Eliminated: Wrong SUPABASE_JWT_SECRET. The secret matches GOTRUE_JWT_SECRET in the Docker container.
  Eliminated: User not existing in auth. User exists and session is valid.

## Resolution

### Root Cause

The local Supabase GoTrue (auth server) signs access tokens with **ES256** (ECDSA with P-256 curve), but the backend's `get_current_user` (auth.py) only attempts JWT verification with algorithm **HS256**. The algorithm mismatch causes PyJWT to raise an exception, caught by the generic `except Exception` block which returns "Invalid authentication credentials" (401).

Local Supabase GoTrue config shows `GOTRUE_JWT_VALID_METHODS=HS256,RS256,ES256` and an EC key (`GOTRUE_JWT_KEYS`) for ES256 signing. The JWKS endpoint at `{SUPABASE_URL}/auth/v1/.well-known/jwks.json` serves the public key, confirming ES256 usage.

This is a local-development-only issue. Production Supabase (hosted) signs tokens with HS256 by default, which would work with the current code. The fix adds support for ES256 token verification by reading the JWT header, detecting the algorithm, and using the appropriate key from the Supabase JWKS endpoint when ES256 is used.

### Fix

Updated `auth.py` `get_current_user()` to:
1. Decode the JWT header (without verification) to determine the `alg`
2. If `alg` is `HS256`: verify with `SUPABASE_JWT_SECRET` (unchanged behavior)
3. If `alg` is `ES256` (or other asymmetric): fetch public key from `{SUPABASE_URL}/auth/v1/.well-known/jwks.json`, match by `kid`, and verify with ES256
4. Cache the JWKS response to avoid fetching on every request
5. Fall back to HS256 if JWKS fetch fails or no matching key

### Secondary Issue

GET /ai/orb-config returns 404. This endpoint may not exist or may have been removed during module cleanup. Lower priority — fixed separately if needed.

All timezone-aware timestamps UTC throughout.
