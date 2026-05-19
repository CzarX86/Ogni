"""
Supabase client singleton for backend database operations.

Uses service_role key for backend-originated queries (bypasses RLS).
All queries must include explicit psychologist_id filter for tenant isolation.
"""

import os
from supabase import create_client, Client

_supabase: Client | None = None


def get_supabase_client() -> Client:
    """
    Returns the shared Supabase client instance with service_role key.

    The service_role key bypasses RLS, so all queries MUST include
    explicit psychologist_id filter for tenant isolation (Pitfall 3).
    """
    global _supabase
    if _supabase is None:
        url = os.environ["SUPABASE_URL"]
        key = os.environ["SUPABASE_SERVICE_ROLE_KEY"]
        _supabase = create_client(url, key)
    return _supabase
