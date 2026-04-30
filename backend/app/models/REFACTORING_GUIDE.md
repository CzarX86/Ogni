# Models Refactoring Guide

The monolithic schemas.py (900 lines) has been split into 8 domain-specific modules.

## New Module Structure

backend/app/models/
  __init__.py - Re-exports all models (backward compatible)
  base.py - BaseIDModel, validators (6 models)
  psychologist.py - Psychologist domain (3 models)
  patient.py - Patient domain (3 models)
  appointments.py - Appointments domain (8 models)
  clinical.py - Clinical domain (7 models)
  finance.py - Finance domain (11 models)
  ai.py - AI domain (4 models)
  supervision.py - Supervision domain (11 models)

## Migration Guide

### Old Import (DEPRECATED)
from app.models.schemas import Patient, Psychologist

### New Imports (RECOMMENDED)
from app.models.patient import Patient
from app.models.psychologist import Psychologist

### Backward Compatible (with warning)
from app.models import Patient, Psychologist  # Shows deprecation warning

## Benefits

1. Better Organization - Models grouped by domain
2. Faster Imports - Only import what you need
3. Easier Maintenance - Smaller, focused files
4. Clear Dependencies - Domain boundaries are explicit
5. Better Testing - Test modules independently

## Next Steps

1. Update imports gradually across the codebase
2. Remove schemas.py after all imports are migrated
3. Add unit tests for each domain module
