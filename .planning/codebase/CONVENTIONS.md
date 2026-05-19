# Coding Conventions

**Analysis Date:** 2026-05-19

## Naming Patterns

**Backend (Python):**
- **Files:** snake_case -- `app/main.py`, `app/services/firebase.py`, `app/models/schemas.py`, `tests/test_usage_tracker.py`
- **Classes:** PascalCase -- `FirebaseService`, `Appointment`, `Patient`, `PsicoSecretaryError`, `CalendarLinksTest`
- **Functions/Methods:** snake_case -- `create_appointment`, `firebase_service.list`, `get_current_user`, `resolve_model_for_task`
- **Private helpers:** `_` prefix -- `_get_owned_patient()`, `_hash_text()`, `_create_in_transaction()`, `_compute_text_diff_stats()`
- **Constants:** UPPER_SNAKE_CASE
- **Router objects:** Always named `router` -- `router = APIRouter(prefix="/patients", tags=["patients"])`
- **Type variables:** Single uppercase letter -- `T = TypeVar('T', bound=BaseModel)`

**Frontend (TypeScript/Vue):**
- **Component files:** PascalCase -- `Button.vue`, `AccordionContent.vue`, `Navbar.vue`, `ChatWidget.vue`
- **Service and utility files:** camelCase -- `api.ts`, `firebase.ts`, `clientStorage.ts`, `inkblotRenderer.ts`
- **Composables:** camelCase with `use` prefix -- `useAuth.ts`, `useUIPreferences.ts`, `usePerspective.ts`, `useAssistant.ts`
- **Test files:** PascalCase -- `Login.spec.ts`, `router.spec.ts`
- **Functions:** camelCase -- `getToken()`, `devLogin()`, `logout()`, `setOrbStyle()`
- **Components (in imports):** PascalCase -- `import { Button } from '@/components/ui/button'`
- **Constants:** UPPER_CASE for config values, camelCase for module-level refs

## TypeScript Conventions

**Strict mode is enabled** in `frontend/tsconfig.app.json`:
```json
{
  "extends": "@vue/tsconfig/tsconfig.dom.json",
  "compilerOptions": {
    "strict": true,
    "noUnusedLocals": true,
    "noUnusedParameters": true,
    "erasableSyntaxOnly": true,
    "noFallthroughCasesInSwitch": true,
    "noUncheckedSideEffectImports": true,
    "baseUrl": ".",
    "paths": { "@/*": ["./src/*"] }
  }
}
```
- `noUnusedLocals` and `noUnusedParameters` are enforced. Dead parameters must be removed.
- Path alias `@/` maps to `./src/` and is used consistently for all project imports.
- Explicit typing is preferred; `any` is used sparingly (e.g., `as any` casts for dev-user shims, error objects).

## Code Style

**Formatting:**
- No ESLint or Prettier config found at root, frontend, or backend levels. No `.prettierrc`, `.eslintrc*`, `eslint.config.*`, or `biome.json` detected.
- The project relies on editor defaults and convention enforcement during code review.
- Python follows PEP 8 implicitly (snake_case, indentation, spacing).

**Linting:**
- Frontend: TypeScript strict mode serves as the primary static analysis tool. `vue-tsc` is used for type-checking.
- Backend: No explicit linter config (`ruff.toml`, `.flake8`, `.pylintrc`) detected.
- The `.agent/skills/lint-and-validate` directory exists but no runtime config was found.

## Import Organization

**Backend (Python) -- observed order:**
1. Standard library: `from typing import List, Optional`, `from datetime import datetime, timezone`, `import os`, `import uuid`
2. Third-party: `from fastapi import APIRouter, HTTPException, Depends`, `from pydantic import BaseModel, Field`
3. Local: `from app.services.firebase import firebase_service`, `from app.models.schemas import Patient, Appointment`

Deferred imports are used at the bottom of router files to break circular dependencies:
```python
router = APIRouter(prefix="/appointments", tags=["appointments"])
# ... route definitions ...
from app.models.schemas import Appointment, AppointmentCreate, Patient, Psychologist, AppointmentStatus
```

**Frontend (TypeScript) -- observed order:**
1. Vue/Framework: `import { ref, computed, onMounted } from 'vue'`, `import { useRoute } from 'vue-router'`
2. Firebase: `import { auth } from '../services/firebase'`, `import { onAuthStateChanged } from 'firebase/auth'`
3. Project composables: `import { useAuth } from '@/composables/useAuth'`
4. Project components: `import { Button } from '@/components/ui/button'`
5. Project services/utilities: `import { api } from '../services/api'`, `import { cn } from '@/lib/utils'`
6. UI icons: `import { Mail, Lock, User } from 'lucide-vue-next'`

## Path Aliases

**Frontend `@/` alias:**
- `@/components/...` -- Vue components
- `@/composables/...` -- Composition functions
- `@/services/...` -- API and infrastructure services
- `@/lib/...` -- Utility functions
- `@/config/...` -- Configuration modules
- `@/views/...` -- Page-level components

Relative imports (`../services/firebase`) are also used, particularly in views and components.

## Vue Component Patterns

**Composition API with `<script setup>` -- Used universally:**
```vue
<script setup lang="ts">
import type { PrimitiveProps } from "reka-ui"
import type { HTMLAttributes } from "vue"
import type { ButtonVariants } from "."
import { Primitive } from "reka-ui"
import { cn } from "@/lib/utils"
import { buttonVariants } from "."

interface Props extends PrimitiveProps {
  variant?: ButtonVariants["variant"]
  size?: ButtonVariants["size"]
  class?: HTMLAttributes["class"]
}

const props = withDefaults(defineProps<Props>(), {
  as: "button",
})
</script>
```

**Key patterns:**
- `defineProps` with TypeScript interface for prop typing.
- `withDefaults()` for default prop values.
- Slots (`<slot />`) for content projection.
- Computed properties via `computed()` for derived state.
- `v-if`, `v-for`, `v-slot` directives in templates.
- Transition wrappers: `<transition name="fade" mode="out-in">`.

**Component organization (UI library pattern):**
```
ui/button/
  ├── Button.vue       # Component implementation
  └── index.ts         # Barrel export
```
Barrel files re-export with PascalCase names:
```typescript
export { default as Accordion } from "./Accordion.vue"
export { default as AccordionContent } from "./AccordionContent.vue"
export { default as AccordionItem } from "./AccordionItem.vue"
export { default as AccordionTrigger } from "./AccordionTrigger.vue"
```

## Composable Pattern

All composables follow the naming convention `use<Feature>.ts` and return an object:
```typescript
export const useUIPreferences = () => {
  const setOrbStyle = (val: 'liquid' | 'rorschach') => { ... }
  const setOrbPosition = (val: 'navbar' | 'bottom-right') => { ... }
  return { state, isFetching, setOrbStyle, setOrbPosition, ... }
}
```

Module-level reactive state is shared across consumers:
```typescript
export const user = ref<User | null>(null)
export const isAuthLoading = ref(true)
```

## Error Handling

**Backend -- Custom exception hierarchy in `backend/app/errors/__init__.py`:**
```python
class PsicoSecretaryError(Exception):
    def __init__(self, message: str, code: str, status_code: int = 500,
                 context: Optional[Dict[str, Any]] = None):
        self.message = message
        self.code = code
        self.status_code = status_code
        self.context = context or {}
        self.timestamp = datetime.now(timezone.utc)
        super().__init__(self.message)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "error": {
                "code": self.code,
                "message": self.message,
                "status_code": self.status_code,
                "context": self.context,
                "timestamp": self.timestamp.isoformat(),
            }
        }
```

Error subcategories: `AgentError`, `NotFoundError`, `ValidationError`, `ExternalServiceError`, `ExternalServiceTimeoutError`, `AuthError`, `AIModelUnavailableError`, `AIModelTimeoutError`, `AIModelResponseError`.

Utility functions: `handle_error()`, `is_client_error()`, `is_server_error()`, `is_retryable_error()`, `get_error_summary()`.

**Route-level error pattern -- FastAPI `HTTPException`:**
```python
raise HTTPException(status_code=400, detail="Horario indisponivel para agendamento.")
raise HTTPException(status_code=404, detail="Patient not found or access denied")
```

**Frontend -- Error handling in `api.ts`:**
```typescript
async function throwApiError(response: Response) {
  // Extracts and throws a descriptive error.message from the response body
}
```
Errors are thrown as `Error` objects with a `.response` property. Functions consistently wrap HTTP calls in `try/catch` with `console.warn` or `console.error` logging.

## API Service Pattern

**Frontend -- `frontend/src/services/api.ts`:**
```typescript
export const api = {
    async get(endpoint: string, config?: { params?: Record<string, any> }) { ... },
    async post(endpoint: string, data: any, config?: { signal?: AbortSignal }) { ... },
    async put(endpoint: string, data: any) { ... },
    async delete(endpoint: string) { ... },
    async patch(endpoint: string, data: any, config?: { params?: Record<string, any> }) { ... },
}
```
- Uses native `fetch()` (no axios).
- JWT tokens obtained from Firebase auth.
- Base URL configured via `VITE_API_URL` env var.
- All methods return parsed JSON or null.

## Backend Router Pattern

**Consistent structure across all `backend/app/api/*.py` files:**
```python
from fastapi import APIRouter, HTTPException, Depends
from app.services.firebase import firebase_service
from app.services.auth import get_psychologist_id
# ... other imports ...

router = APIRouter(prefix="/resource", tags=["resource"])

# Deferred imports at bottom to avoid circular deps:
from app.models.schemas import ResourceModel, ResourceCreateModel

@router.get("", response_model=List[ResourceModel])
async def list_resources(psychologist_id: str = Depends(get_psychologist_id)):
    ...
    return results

@router.post("", response_model=str)
async def create_resource(payload: ResourceCreateModel,
                          psychologist_id: str = Depends(get_psychologist_id)):
    ...
    return doc_id
```

Key patterns:
- `get_psychologist_id` dependency extracts the authenticated user from Firebase token.
- Both `/resource` and `/resource/` paths are served for list endpoints.
- `response_model` is declared for serialization.
- Internal helpers prefixed with `_` for ownership checks.

## Backend Service Pattern

Services use a class-based singleton pattern:
```python
class FirebaseService:
    def __init__(self): ...
    def create(self, collection, data, user_id="system") -> str: ...
    def get(self, collection, doc_id, model_class) -> Optional[T]: ...
    def list(self, collection, model_class, filters=None, limit=None) -> List[T]: ...
    def update(self, collection, doc_id, data, user_id="system"): ...
    def delete(self, collection, doc_id, user_id="system"): ...

# Singleton instance
firebase_service = FirebaseService()
```

## Pydantic Model Patterns

```python
from pydantic import BaseModel, Field, field_validator
from typing import Optional
from datetime import datetime, timezone
import uuid

class AppointmentCreate(BaseModel):
    patient_id: str
    start_time: datetime
    duration_minutes: int = Field(default=50, ge=30, le=120)
    notes: Optional[str] = None

class Appointment(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    patient_id: str
    psychologist_id: str = ""
    start_time: datetime
    end_time: datetime
    status: str = "confirmed"
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class Patient(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    email: Optional[str] = None
    phone: Optional[str] = None
    # ... with field_validator for CPF, payment_timing, etc.
```

## Logging

**Backend:** Uses Python `logging` module with structured messages:
```python
import logging
logger = logging.getLogger(__name__)
logger.info("Background scheduler started.")
```
No structured logging library (e.g., structlog) detected.

**Frontend:** Uses `console.log`, `console.warn`, `console.error` throughout:
```typescript
console.log('[useUIPreferences] Orb style set to:', val)
console.warn('[useUIPreferences] Failed to fetch settings from backend:', error)
console.error('[API] VITE_API_URL is missing in production.')
```

## Comments

**Python:** Docstrings on classes and methods. Line comments (`#`) for section headers and logic explanation within functions.
```python
class FirebaseService:
    """Service for interacting with Firebase Firestore."""
    
    def create(self, collection: str, data: Any, user_id: str = "system") -> str:
        """Create a document in Firestore."""
```

**Frontend:** Minimal comments. Brief line comments for workarounds. JSDoc/TSDoc is not used.

## Module Design

**Backend:**
- Each module file exports specific symbols (router, class, factory functions).
- `__init__.py` files are minimal, often empty or importing key symbols.
- Router modules keep dependencies at the top but defer model/schema imports to avoid circular imports.

**Frontend:**
- Components use named exports via barrel (`index.ts`) files.
- Composables export a single function with the `use` prefix.
- Services export an object or class instance.
- Views and pages are lazy-loaded in the router.

---

*Convention analysis: 2026-05-19*
