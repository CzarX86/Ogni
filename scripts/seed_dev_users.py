"""Create test psychologist users for local development.

Creates users via Supabase Admin API with proper auth.users entries,
psychologists table rows (via handle_new_user trigger), and
app_metadata.role = "psychologist".

Usage:
  cd backend && python ../scripts/seed_dev_users.py
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))

from dotenv import load_dotenv
load_dotenv(os.path.join(os.path.dirname(__file__), '..', 'backend', '.env'))

from app.services.supabase import get_supabase_client

TEST_USERS = [
    {
        "email": "maria.silva@example.com",
        "password": "dev123456",
        "name": "Maria Silva",
        "phone": "+5511999990001",
    },
    {
        "email": "ana.oliveira@example.com",
        "password": "dev123456",
        "name": "Ana Oliveira",
        "phone": "+5511999990002",
    },
]

supabase = get_supabase_client()

for user in TEST_USERS:
    try:
        resp = supabase.auth.admin.create_user({
            "email": user["email"],
            "password": user["password"],
            "email_confirm": True,
            "user_metadata": {"name": user["name"], "phone": user["phone"]},
            "app_metadata": {"role": "psychologist", "provider": "email"},
        })
        uid = resp.user.id
        print(f"✓ {user['name']}: {uid}")

        # Verify psychologist record
        psy = supabase.table("psychologists").select("id, role").eq("id", uid).maybe_single().execute()
        if psy.data:
            print(f"  role: {psy.data.get('role')}")
        else:
            print(f"  WARNING: trigger didn't fire — no psychologist record")

    except Exception as e:
        err_msg = str(e)
        if "already been registered" in err_msg or "already exists" in err_msg.lower():
            print(f"  {user['name']}: already exists, skipping")
        else:
            print(f"✗ {user['name']}: {e}")

print("\nTest users ready:")
for u in TEST_USERS:
    print(f"  {u['email']} / {u['password']}")
