# Testing Patterns

**Analysis Date:** 2026-05-19

## Test Framework

**Backend (Python):**
- **Runner:** pytest 8.x
- **Config:** `backend/pytest.ini`
- **Assertion:** pytest native assertions (no additional library)
- **Async support:** `pytest-asyncio` with `asyncio_mode = auto`
- **Coverage:** `pytest-cov` with coverage target `app/`

```ini
# backend/pytest.ini
[pytest]
testpaths = tests
python_files = test_*.py
python_classes = Test*
python_functions = test_*
asyncio_mode = auto
addopts =
    -v
    --tb=short
    --strict-markers
    -ra
    --cov=app
    --cov-report=term-missing
    --cov-report=html
markers =
    unit: Unit tests
    integration: Integration tests
    e2e: End-to-end tests
    slow: Slow tests
```

Coverage excludes (`backend/.coveragerc`):
- `*/tests/*`, `*/__pycache__/*`, `*/venv/*`, `*/.venv/*`, `*/site-packages/*`

**Frontend (TypeScript/Vue):**
- **Runner:** Vitest with `@vue/test-utils`
- **Config:** `frontend/vitest.config.ts`
- **Environment:** jsdom (browser-like DOM without actual browser)
- **Coverage provider:** istanbul
- **Global mocks:** `frontend/src/tests/setup.ts`

```typescript
// frontend/vitest.config.ts
import { defineConfig } from 'vitest/config'
import vue from '@vitejs/plugin-vue'

export default defineConfig({
  plugins: [vue()],
  test: {
    globals: true,
    environment: 'jsdom',
    setupFiles: './src/tests/setup.ts',
    coverage: {
      provider: 'istanbul',
      reports: ['text', 'html'],
    },
    alias: {
      '@': '/src',
    },
  },
})
```

## Run Commands

```bash
# -- Backend --
cd backend && python -m pytest              # Run all tests
cd backend && pytest -v                     # Verbose
cd backend && pytest --cov                  # With coverage
cd backend && pytest tests/test_file.py     # Specific file
cd backend && pytest -k "test_name"         # Specific test by name
cd backend && pytest -m unit                # By marker

# -- Frontend --
cd frontend && npx vitest run               # Run all tests (once)
cd frontend && npx vitest                    # Watch mode
cd frontend && npx vitest --coverage        # With coverage

# -- Coverage HTML report (backend) --
cd backend && python -m pytest --cov-report=html
open htmlcov/index.html
```

## Test File Organization

**Backend -- Located in `backend/tests/`:**

Tests discovered by the `test_*.py` glob pattern:
```
backend/tests/
  test_calendar_links.py          # Unit test (unittest.TestCase)
  test_supervision_privacy_guard.py
  test_usage_tracker.py
  test_whatsapp_utils.py
```

Root-level tests (`test_*.py` in `backend/`):
```
backend/
  test_ai_endpoint.py
  test_firebase.py
```

**Desired structure** (from `TESTING_GUIDE.md`, not fully realized):
```
backend/tests/
  ├── conftest.py              # Global fixtures
  ├── unit/                    # Unit tests
  │   ├── models/
  │   ├── services/
  │   └── agents/
  ├── integration/             # Integration tests
  │   └── api/
  ├── e2e/                     # End-to-end tests
  └── fixtures/                # Test data
```

**Frontend -- All tests co-located in `frontend/src/tests/`:**
```
frontend/src/tests/
  ├── setup.ts                  # Global mocks
  ├── Login.spec.ts            # Login view tests
  └── router.spec.ts           # Router tests
```

## Test Naming

**Backend:**
- Files: `test_<feature>.py` (e.g., `test_calendar_links.py`, `test_whatsapp_utils.py`)
- Classes: `<Feature>Test` inheriting `unittest.TestCase` (e.g., `CalendarLinksTest`)
- Functions: `test_<behavior>` (e.g., `test_build_google_calendar_link_has_required_params`)

**Frontend:**
- Files: `<Component>.spec.ts` (e.g., `Login.spec.ts`, `router.spec.ts`)
- Suites: `describe('<Component>', () => { ... })`
- Tests: `it('<behavior>', () => { ... })`

## Test Structure

### Backend -- unittest pattern (pytest-compatible):
```python
# backend/tests/test_calendar_links.py
import unittest
from datetime import datetime
from app.services.calendar_links import build_google_calendar_link

class CalendarLinksTest(unittest.TestCase):
    def test_build_google_calendar_link_has_required_params(self):
        start = datetime(2026, 2, 20, 15, 0, 0)
        end = datetime(2026, 2, 20, 15, 50, 0)

        link = build_google_calendar_link(
            title="Supervisao Clinica",
            start_time=start,
            end_time=end,
            details="Solicitacao abc123",
            location="https://meet.example.com/room",
        )

        self.assertIn("calendar.google.com", link)
        self.assertIn("action=TEMPLATE", link)
        self.assertIn("dates=20260220T150000Z%2F20260220T155000Z", link)

if __name__ == "__main__":
    unittest.main()
```

### Backend -- pytest pattern (async):
```python
# backend/tests/test_usage_tracker.py -- pytest style with pytest-asyncio
```

### Frontend -- Vitest pattern:
```typescript
// frontend/src/tests/Login.spec.ts
import { mount } from '@vue/test-utils'
import Login from '../views/Login.vue'
import { vi } from 'vitest'
import { auth } from '../services/firebase'
import { signInWithPopup, signInWithRedirect, getRedirectResult } from 'firebase/auth'

describe('Login.vue', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    // reset to default safe values
    setEnv('VITE_FIREBASE_AUTH_DOMAIN', 'example.firebaseapp.com')
    setEnv('VITE_FIREBASE_PROJECT_ID', 'prod-123')
  })

  it('shows google button when enabled', () => {
    const wrapper = mount(Login)
    expect(wrapper.text()).toContain('Continuar com Google')
  })

  it('hides google button when emulator project', () => {
    setEnv('VITE_FIREBASE_PROJECT_ID', 'demo-abc')
    const wrapper = mount(Login)
    expect(wrapper.text()).not.toContain('Continuar com Google')
    expect(wrapper.text()).toContain('Google login desativado')
  })

  it('calls signInWithPopup when clicking google and not mobile', async () => {
    const wrapper = mount(Login)
    await wrapper.find('button').trigger('click')
    expect(signInWithPopup).toHaveBeenCalled()
  })

  it('pushes dashboard on successful popup', async () => {
    const router = { push: vi.fn() }
    vi.mocked(signInWithPopup).mockResolvedValue({ user: { uid: 'abc' } })
    vi.mock('vue-router', async () => ({ useRouter: () => router, useRoute: () => ({ query: {} }) }))
    const wrapper = mount(Login)
    await wrapper.find('button').trigger('click')
    expect(router.push).toHaveBeenCalledWith('/dashboard')
  })
})
```

## Global Mocks (Frontend)

**`frontend/src/tests/setup.ts`:**
```typescript
import { vi } from 'vitest'

// stub vue-router push
vi.mock('vue-router', async () => {
  const actual = await vi.importActual<any>('vue-router')
  return {
    ...actual,
    useRouter: () => ({push: vi.fn()}),
    useRoute: () => ({query: {}}),
  }
})

// mock firebase/auth functions used in login
vi.mock('firebase/auth', () => {
  const original = vi.importActual<any>('firebase/auth')
  return {
    ...original,
    GoogleAuthProvider: vi.fn().mockImplementation(() => ({ })),
    signInWithPopup: vi.fn(),
    signInWithRedirect: vi.fn(),
    getRedirectResult: vi.fn().mockResolvedValue({}),
  }
})
```

## Mocking

**Frontend Patterns:**
- `vi.mock()` for module-level mocking (firebase/auth, vue-router).
- `vi.mocked(func).mockResolvedValue(value)` for return values.
- `vi.fn()` for creating spy functions.
- `vi.clearAllMocks()` in `beforeEach` for isolation.
- Environment variables are overridden via `Object.defineProperty` on `import.meta.env`.

**Backend (from TESTING_GUIDE.md -- planned fixtures):**
- `mock_firebase_service` -- mocked Firestore client (fixture)
- `mock_firestore_client` -- direct Firestore client mock
- `mock_secretary` -- mocked RorschSecretary agent
- `mock_llm` -- mocked LLM client

No conftest.py was found in `backend/tests/`, so these fixtures are not yet implemented in the codebase.

## What to Mock (from TESTING_GUIDE.md conventions)

- External services (Firebase, OpenAI, WhatsApp API, Evolution API)
- Authentication tokens
- Time-dependent functions

## What NOT to Mock

- Application logic/business rules
- Pydantic model validation

## Fixtures and Factories

No fixture/factory directories exist in the current codebase. The `TESTING_GUIDE.md` describes planned fixtures under `backend/tests/fixtures/`.

## Coverage

**Backend:**
- Coverage runs automatically with `addopts = --cov=app --cov-report=term-missing --cov-report=html`
- Source is `app/` directory only.
- No minimum coverage threshold enforced.
- Coverage reports available in HTML format.

**Frontend:**
- Coverage provider: istanbul
- Reports: text and HTML
- No minimum coverage threshold enforced.

## Test Types

**Unit Tests:**
- Backend uses `unittest.TestCase` and pytest-style functions.
- Frontend uses Vitest with `@vue/test-utils`.
- Patterns: pure function testing, component rendering, state verification.

**Integration Tests:**
- The `integration` pytest marker is defined but unused in current codebase.
- No integration test files found.

**E2E Tests:**
- The `e2e` pytest marker is defined but unused in current codebase.
- No E2E test files found.

**Current Test Coverage (files found):**
| Test File | Framework | Type |
|-----------|-----------|------|
| `backend/tests/test_calendar_links.py` | unittest | Unit |
| `backend/tests/test_supervision_privacy_guard.py` | pytest | Unit |
| `backend/tests/test_usage_tracker.py` | pytest | Unit |
| `backend/tests/test_whatsapp_utils.py` | pytest | Unit |
| `backend/test_ai_endpoint.py` | pytest | Integration |
| `backend/test_firebase.py` | pytest | Integration |
| `frontend/src/tests/Login.spec.ts` | Vitest | Component |
| `frontend/src/tests/router.spec.ts` | Vitest | Integration |

## Common Patterns

**Async Testing (Backend):**
```python
# pytest-asyncio with asyncio_mode = auto
async def test_async_feature():
    result = await some_async_function()
    assert result == expected
```

**Component Testing (Frontend):**
```typescript
// Mount with mount() from @vue/test-utils
// Query with wrapper.text(), wrapper.find(), wrapper.findAll()
// Trigger events with wrapper.trigger('click')
// Mock router push with vi.fn()
// Override env vars with Object.defineProperty on import.meta.env
```

**Error Testing (Frontend):**
```typescript
// Test that an error path does not call success handler
expect(signInWithPopup).not.toHaveBeenCalled()

// Test conditional rendering
expect(wrapper.text()).toContain('Continuar com Google')
expect(wrapper.text()).not.toContain('Google login desativado')
```

---

*Testing analysis: 2026-05-19*
