"""
Tests for patient CRUD migration from firebase_service to supabase-py.

These tests verify that patient CRUD endpoints use supabase-py operations
instead of Firebase Firestore, while non-migrated endpoints (evolution_notes,
trackers, AI) still use firebase_service.
"""

import pytest
import sys
import os
import types
from unittest.mock import MagicMock, AsyncMock, patch, PropertyMock
from fastapi import FastAPI
from fastapi.testclient import TestClient

# ======================================================================
# Mock ALL global/third-party modules BEFORE any app code is loaded
# This prevents the deep import cascade from triggering real imports
# ======================================================================

# Third-party module mocks
sys.modules["supabase"] = MagicMock()
sys.modules["firebase_admin"] = MagicMock()
sys.modules["firebase_admin.credentials"] = MagicMock()
sys.modules["firebase_admin.auth"] = MagicMock()
sys.modules["google.cloud.firestore_v1"] = MagicMock()
sys.modules["google.cloud.firestore_v1.base_query"] = MagicMock()
sys.modules["google.cloud.firestore_v1.base_query"].FieldFilter = MagicMock()
sys.modules["google.cloud.firestore"] = MagicMock()

# Mock ALL app.services submodules (except auth, which we need)
_svc_mocks = {}
for mod_name in [
    "app.services.agent_manager",
    "app.services.usage_tracker",
    "app.services.prompt_registry",
    "app.services.ai_execution",
    "app.services.ai_model_factory",
    "app.services.model_router",
    "app.services.clinical_ai",
    "app.services.evolution_ai",
    "app.services.pre_consultation_pipeline",
    "app.services.bio_generator",
    "app.services.agentos",
    "app.services.agent_action_executor",
    "app.services.whatsapp_service",
    "app.services.whatsapp_dispatcher",
    "app.services.email_service",
    "app.services.webpush_service",
    "app.services.billing_catalog",
    "app.services.feature_access",
    "app.services.approval_manager",
    "app.services.context_cache",
    "app.services.parallel_tool_executor",
    "app.services.orb_branding",
    "app.services.health_check",
    "app.services.rate_limiter",
    "app.services.calendar_links",
    "app.services.supervision_privacy_guard",
    "app.services.supervision_profile_prefill",
    "app.services.firebase",
]:
    m = MagicMock()
    _svc_mocks[mod_name] = m
    sys.modules[mod_name] = m

# Special handling: avatar_resolver needs async build_patient_avatar_fields
avatar_mod = MagicMock()
avatar_mod.build_patient_avatar_fields = AsyncMock(return_value={})
avatar_mod.resolve_avatar_url = AsyncMock(return_value=None)
sys.modules["app.services.avatar_resolver"] = avatar_mod

# Set up firebase_service mock
sys.modules["app.services.firebase"].firebase_service = MagicMock()
sys.modules["app.services.firebase"].FirebaseService = MagicMock()
sys.modules["app.services.firebase"].get_firestore_client = MagicMock()

# Mock ALL app.api submodules
for mod_name in [
    "app.api.chat", "app.api.chat.main", "app.api.chat.schemas", "app.api.chat.utils",
    "app.api.admin", "app.api.clinical_ai", "app.api.ai",
    "app.api.finance", "app.api.finance.records", "app.api.finance._shared",
    "app.api.finance.summary", "app.api.finance.invoices", "app.api.finance.reports",
    "app.api.appointments", "app.api.psychologists",
    "app.api.invitations", "app.api.feedback", "app.api.whatsapp",
    "app.api.webhooks", "app.api.usage", "app.api.auth_public",
    "app.api.accountants_public", "app.api.patient",
]:
    sys.modules[mod_name] = MagicMock()

# Mock ALL app.agents submodules
for mod_name in [
    "app.agents", "app.agents.models", "app.agents.secretary",
    "app.agents.tools", "app.agents.tools.base", "app.agents.tools.scheduler",
    "app.agents.tools.memory", "app.agents.tools.agent_actions",
    "app.agents.tools.supervision", "app.agents.tools.rate_limiter",
    "app.agents.tools.prompt_registry",
]:
    sys.modules[mod_name] = MagicMock()

# ======================================================================
# Now we need to import the patients module WITHOUT triggering app.api.__init__
# Strategy: create a minimal app.api package module in sys.modules first
# ======================================================================

# First import app (top-level package, its __init__ should be harmless)
import app

# Get the actual directory of app/api/
_api_dir = os.path.join(os.path.dirname(app.__file__), "api")

# Create a minimal module for app.api
api_module = types.ModuleType("app.api")
api_module.__path__ = [_api_dir]
api_module.__file__ = os.path.join(_api_dir, "__init__.py")
api_module.__package__ = "app.api"
api_module.__loader__ = None
api_module.__spec__ = None
sys.modules["app.api"] = api_module

# Also create a minimal app.services module (initial __init__ is already run,
# but since we pre-mocked submodules it should have used mocks instead of real imports)
svc_module = types.ModuleType("app.services")
svc_dir = os.path.join(os.path.dirname(app.__file__), "services")
svc_module.__path__ = [svc_dir]
svc_module.__file__ = os.path.join(svc_dir, "__init__.py")
svc_module.__package__ = "app.services"
sys.modules["app.services"] = svc_module

# Now import auth module - this needs to be loaded from disk but the services
# __init__ won't re-run since app.services is already in sys.modules
from app.services.auth import get_psychologist_id

# Now import the patients module - since app.api is in sys.modules as a minimal
# module, Python won't run __init__.py, and since all submodules are pre-mocked,
# it won't cascade
import importlib
patients_module = importlib.import_module("app.api.patients")
from app.api.patients import router

# ======================================================================
# Test setup
# ======================================================================

TEST_PSYCHOLOGIST_ID = "test-psychologist-uuid"

# Create minimal test app with only the patients router
test_app = FastAPI()
test_app.include_router(router)

# Override auth dependency
test_app.dependency_overrides[get_psychologist_id] = lambda: TEST_PSYCHOLOGIST_ID

client = TestClient(test_app)


class MockSupabaseResponse:
    """Mimics the supabase-py execute() return value."""
    def __init__(self, data):
        self.data = data


class MockSupabaseQueryBuilder:
    """
    Chainable mock for supabase-py query builder.
    Supports: .select(), .insert(), .update(), .eq(), .order(), .execute()
    """

    def __init__(self, return_data=None):
        self._return_data = return_data or []
        self._method_calls = []

    def select(self, *args, **kwargs):
        self._method_calls.append(("select", args, kwargs))
        return self

    def insert(self, data):
        self._method_calls.append(("insert", data))
        return self

    def update(self, data):
        self._method_calls.append(("update", data))
        return self

    def eq(self, field, value):
        self._method_calls.append(("eq", field, value))
        return self

    def order(self, field, **kwargs):
        self._method_calls.append(("order", field, kwargs))
        return self

    def or_(self, filters):
        self._method_calls.append(("or_", filters))
        return self

    def range(self, start, end):
        self._method_calls.append(("range", start, end))
        return self

    def ilike(self, field, pattern):
        self._method_calls.append(("ilike", field, pattern))
        return self

    def execute(self):
        self._method_calls.append(("execute",))
        return MockSupabaseResponse(data=self._return_data)


class TestPatientCRUDMigration:
    """Tests for Task 1: Patient CRUD migrated to supabase-py."""

    @patch("app.api.patients.get_supabase_client")
    def test_create_patient_uses_supabase_insert(self, mock_get_client):
        """create_patient should call supabase.table('patients').insert()"""
        mock_supabase = MagicMock()
        mock_get_client.return_value = mock_supabase
        mock_table = MagicMock()
        mock_supabase.table.return_value = mock_table
        mock_result = MagicMock()
        mock_result.data = [{"id": "new-patient-uuid"}]
        mock_table.insert.return_value.execute.return_value = mock_result

        response = client.post(
            "/patients",
            json={"name": "Test Patient", "phone": "11999999999"},
            headers={"Authorization": "Bearer test-token"},
        )

        assert response.status_code == 200
        mock_supabase.table.assert_called_once_with("patients")
        mock_table.insert.assert_called_once()
        inserted = mock_table.insert.call_args[0][0]
        assert inserted["name"] == "Test Patient"
        assert inserted["psychologist_id"] == TEST_PSYCHOLOGIST_ID

    @patch("app.api.patients.get_supabase_client")
    def test_list_patients_filters_by_psychologist_id(self, mock_get_client):
        """list_patients should call select with psychologist_id filter"""
        mock_supabase = MagicMock()
        mock_get_client.return_value = mock_supabase
        mock_query = MockSupabaseQueryBuilder(return_data=[
            {"id": "p1", "name": "Alice", "psychologist_id": TEST_PSYCHOLOGIST_ID, "active": True},
            {"id": "p2", "name": "Bob", "psychologist_id": TEST_PSYCHOLOGIST_ID, "active": True},
        ])
        mock_supabase.table.return_value = mock_query

        response = client.get(
            "/patients",
            headers={"Authorization": "Bearer test-token"},
        )

        assert response.status_code == 200
        mock_supabase.table.assert_called_once_with("patients")

    @patch("app.api.patients.get_supabase_client")
    def test_get_patient_filters_by_id_and_psychologist(self, mock_get_client):
        """get_patient should filter by both id and psychologist_id"""
        mock_supabase = MagicMock()
        mock_get_client.return_value = mock_supabase
        patient_id = "patient-uuid-123"
        mock_query = MockSupabaseQueryBuilder(return_data=[
            {"id": patient_id, "name": "Alice", "psychologist_id": TEST_PSYCHOLOGIST_ID, "active": True},
        ])
        mock_supabase.table.return_value = mock_query

        response = client.get(
            f"/patients/{patient_id}",
            headers={"Authorization": "Bearer test-token"},
        )

        assert response.status_code == 200
        mock_supabase.table.assert_called_once_with("patients")
        calls = [m for m in mock_query._method_calls if m[0] == "eq"]
        eq_fields = [c[1] for c in calls]
        assert "psychologist_id" in eq_fields

    @patch("app.api.patients.get_supabase_client")
    def test_get_patient_returns_404_for_unowned(self, mock_get_client):
        """get_patient should return 404 when patient not found"""
        mock_supabase = MagicMock()
        mock_get_client.return_value = mock_supabase
        mock_query = MockSupabaseQueryBuilder(return_data=[])
        mock_supabase.table.return_value = mock_query

        response = client.get(
            "/patients/nonexistent-uuid",
            headers={"Authorization": "Bearer test-token"},
        )
        assert response.status_code == 404

    @patch("app.api.patients.get_supabase_client")
    def test_update_patient_checks_ownership_and_updates(self, mock_get_client):
        """update_patient should verify ownership then update with tenant filter"""
        mock_supabase = MagicMock()
        mock_get_client.return_value = mock_supabase
        patient_id = "patient-uuid-123"
        mock_get_query = MockSupabaseQueryBuilder(return_data=[
            {"id": patient_id, "name": "Alice", "psychologist_id": TEST_PSYCHOLOGIST_ID, "active": True},
        ])
        mock_update_query = MockSupabaseQueryBuilder(return_data=[
            {"id": patient_id, "name": "Alice Updated", "psychologist_id": TEST_PSYCHOLOGIST_ID, "active": True},
        ])
        mock_supabase.table.side_effect = [mock_get_query, mock_update_query]

        response = client.put(
            f"/patients/{patient_id}",
            json={"name": "Alice Updated"},
            headers={"Authorization": "Bearer test-token"},
        )
        assert response.status_code == 200

        get_eq = [m for m in mock_get_query._method_calls if m[0] == "eq"]
        get_fields = [c[1] for c in get_eq]
        assert "psychologist_id" in get_fields

        upd_eq = [m for m in mock_update_query._method_calls if m[0] == "eq"]
        assert len(upd_eq) >= 2

    @patch("app.api.patients.get_supabase_client")
    def test_delete_patient_does_soft_delete(self, mock_get_client):
        """delete_patient should do soft-delete (active=False), not hard delete"""
        mock_supabase = MagicMock()
        mock_get_client.return_value = mock_supabase
        patient_id = "patient-uuid-123"
        mock_get_query = MockSupabaseQueryBuilder(return_data=[
            {"id": patient_id, "name": "Alice", "psychologist_id": TEST_PSYCHOLOGIST_ID, "active": True},
        ])
        mock_delete_query = MockSupabaseQueryBuilder(return_data=[
            {"id": patient_id, "name": "Alice", "psychologist_id": TEST_PSYCHOLOGIST_ID, "active": False},
        ])
        mock_supabase.table.side_effect = [mock_get_query, mock_delete_query]

        response = client.delete(
            f"/patients/{patient_id}",
            headers={"Authorization": "Bearer test-token"},
        )

        assert response.status_code == 200
        assert response.json()["message"] == "Patient deactivated successfully"

        update_calls = [m for m in mock_delete_query._method_calls if m[0] == "update"]
        assert len(update_calls) == 1
        assert update_calls[0][1] == {"active": False}

        eq_calls = [m for m in mock_delete_query._method_calls if m[0] == "eq"]
        eq_fields = [c[1] for c in eq_calls]
        assert "psychologist_id" in eq_fields

    @patch("app.api.patients.get_supabase_client")
    def test_refresh_avatar_uses_supabase(self, mock_get_client):
        """refresh_patient_avatar should read and write via supabase-py"""
        mock_supabase = MagicMock()
        mock_get_client.return_value = mock_supabase
        patient_id = "patient-uuid-123"
        mock_get_query = MockSupabaseQueryBuilder(return_data=[
            {"id": patient_id, "name": "Alice", "psychologist_id": TEST_PSYCHOLOGIST_ID, "active": True},
        ])
        mock_update_query = MockSupabaseQueryBuilder(return_data=[
            {"id": patient_id, "name": "Alice", "psychologist_id": TEST_PSYCHOLOGIST_ID, "avatar_url": "https://example.com/avatar.jpg", "active": True},
        ])
        mock_readback_query = MockSupabaseQueryBuilder(return_data=[
            {"id": patient_id, "name": "Alice", "psychologist_id": TEST_PSYCHOLOGIST_ID, "avatar_url": "https://example.com/avatar.jpg", "active": True},
        ])
        mock_supabase.table.side_effect = [mock_get_query, mock_update_query, mock_readback_query]

        response = client.post(
            f"/patients/{patient_id}/avatar/refresh",
            headers={"Authorization": "Bearer test-token"},
        )
        assert response.status_code == 200


class TestPatientSearchFilter:
    """Tests for Task 2: Search/filter params and reactivate endpoint."""

    @patch("app.api.patients.get_supabase_client")
    def test_list_patients_defaults_active_true(self, mock_get_client):
        """list_patients should default to filtering by active=True"""
        mock_supabase = MagicMock()
        mock_get_client.return_value = mock_supabase
        mock_query = MockSupabaseQueryBuilder(return_data=[
            {"id": "p1", "name": "Alice", "psychologist_id": TEST_PSYCHOLOGIST_ID, "active": True},
        ])
        mock_supabase.table.return_value = mock_query

        response = client.get(
            "/patients",
            headers={"Authorization": "Bearer test-token"},
        )

        assert response.status_code == 200
        calls = [m for m in mock_query._method_calls if m[0] == "eq"]
        eq_fields = [c[1] for c in calls]
        assert "active" in eq_fields, f"Expected active filter, got: {eq_fields}"

    @patch("app.api.patients.get_supabase_client")
    def test_list_patients_supports_active_param(self, mock_get_client):
        """list_patients should accept active=False to show archived"""
        mock_supabase = MagicMock()
        mock_get_client.return_value = mock_supabase
        mock_query = MockSupabaseQueryBuilder(return_data=[])
        mock_supabase.table.return_value = mock_query

        response = client.get(
            "/patients?active=false",
            headers={"Authorization": "Bearer test-token"},
        )

        assert response.status_code == 200
        calls = [m for m in mock_query._method_calls if m[0] == "eq"]
        eq_fields = [c[1] for c in calls]
        assert "active" in eq_fields

    @patch("app.api.patients.get_supabase_client")
    def test_list_patients_supports_search_param(self, mock_get_client):
        """list_patients should accept search param and use ilike via or_"""
        mock_supabase = MagicMock()
        mock_get_client.return_value = mock_supabase
        mock_query = MockSupabaseQueryBuilder(return_data=[
            {"id": "p1", "name": "Alice Silva", "psychologist_id": TEST_PSYCHOLOGIST_ID, "active": True},
        ])
        mock_supabase.table.return_value = mock_query

        response = client.get(
            "/patients?search=Alice",
            headers={"Authorization": "Bearer test-token"},
        )

        assert response.status_code == 200
        # Should contain or_() or ilike() calls
        has_or = any(m[0] == "or_" for m in mock_query._method_calls)
        has_ilike = any(m[0] == "ilike" for m in mock_query._method_calls)
        assert has_or or has_ilike, f"Expected or_ or ilike in query, got: {mock_query._method_calls}"

    @patch("app.api.patients.get_supabase_client")
    def test_list_patients_supports_sort_params(self, mock_get_client):
        """list_patients should accept sort_by and sort_order params"""
        mock_supabase = MagicMock()
        mock_get_client.return_value = mock_supabase
        mock_query = MockSupabaseQueryBuilder(return_data=[])
        mock_supabase.table.return_value = mock_query

        response = client.get(
            "/patients?sort_by=created_at&sort_order=desc",
            headers={"Authorization": "Bearer test-token"},
        )

        assert response.status_code == 200
        order_calls = [m for m in mock_query._method_calls if m[0] == "order"]
        assert len(order_calls) >= 1, f"Expected order() call, got: {mock_query._method_calls}"

    @patch("app.api.patients.get_supabase_client")
    def test_list_patients_supports_pagination(self, mock_get_client):
        """list_patients should accept limit and offset params"""
        mock_supabase = MagicMock()
        mock_get_client.return_value = mock_supabase
        mock_query = MockSupabaseQueryBuilder(return_data=[])
        mock_supabase.table.return_value = mock_query

        response = client.get(
            "/patients?limit=10&offset=20",
            headers={"Authorization": "Bearer test-token"},
        )

        assert response.status_code == 200
        range_calls = [m for m in mock_query._method_calls if m[0] == "range"]
        assert len(range_calls) >= 1, f"Expected range() call, got: {mock_query._method_calls}"

    @patch("app.api.patients.get_supabase_client")
    def test_reactivate_patient_endpoint(self, mock_get_client):
        """reactivate_patient should set active=True on a deactivated patient"""
        mock_supabase = MagicMock()
        mock_get_client.return_value = mock_supabase

        patient_id = "archived-patient-uuid"

        # Ownership check returns archived patient
        mock_get_query = MockSupabaseQueryBuilder(return_data=[
            {"id": patient_id, "name": "Alice", "psychologist_id": TEST_PSYCHOLOGIST_ID, "active": False},
        ])

        # Reactivate operation
        mock_reactivate_query = MockSupabaseQueryBuilder(return_data=[
            {"id": patient_id, "name": "Alice", "psychologist_id": TEST_PSYCHOLOGIST_ID, "active": True},
        ])

        mock_supabase.table.side_effect = [mock_get_query, mock_reactivate_query]

        response = client.post(
            f"/patients/{patient_id}/reactivate",
            headers={"Authorization": "Bearer test-token"},
        )

        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        assert response.json()["message"] == "Patient reactivated successfully"

        # Verify reactivate used update with active=True
        update_calls = [m for m in mock_reactivate_query._method_calls if m[0] == "update"]
        assert len(update_calls) == 1
        assert update_calls[0][1] == {"active": True}, f"Expected active=True, got: {update_calls[0][1]}"
