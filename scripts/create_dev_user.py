"""Create or update dev owner user in local Supabase Auth.

Idempotent — safe to run after db reset or anytime.
Restores role and settings from backup if available.

Usage:
  cd backend && python ../scripts/create_dev_user.py
  cd backend && python ../scripts/create_dev_user.py --backup   # save settings before reset
  cd backend && python ../scripts/create_dev_user.py --restore  # restore settings from backup
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))

from dotenv import load_dotenv
load_dotenv(os.path.join(os.path.dirname(__file__), '..', 'backend', '.env'))

from app.services.supabase import get_supabase_client

EMAIL = "julio.cezar777@gmail.com"
PASSWORD = "dev123456"
NAME = "Julio Cezar"
BACKUP_FILE = os.path.join(os.path.dirname(__file__), '..', 'backend', '.dev-settings-backup.json')

supabase = get_supabase_client()


def backup_settings(uid: str) -> None:
    """Save user settings to backup file."""
    psy = supabase.table("psychologists").select("*").eq("id", uid).maybe_single().execute()
    settings = {}
    if psy.data:
        for key in ("availability", "preferences", "calendar_settings", "notification_prefs"):
            if psy.data.get(key):
                settings[key] = psy.data[key]
        with open(BACKUP_FILE, "w") as f:
            json.dump(settings, f, indent=2, default=str)
        print(f"✓ Settings backed up to {BACKUP_FILE}")
    else:
        print("  No psychologist record to backup")


def restore_settings(uid: str) -> None:
    """Restore user settings from backup file."""
    if not os.path.exists(BACKUP_FILE):
        print(f"  No backup file found at {BACKUP_FILE}")
        return
    with open(BACKUP_FILE) as f:
        settings = json.load(f)
    if settings:
        supabase.table("psychologists").update(settings).eq("id", uid).execute()
        print(f"✓ Settings restored from {BACKUP_FILE}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Create/update dev owner user")
    parser.add_argument("--backup", action="store_true", help="Backup current settings before reset")
    parser.add_argument("--restore", action="store_true", help="Restore settings from backup after reset")
    args = parser.parse_args()

    uid = None

    # 1. Create or find user in Supabase Auth
    try:
        user_resp = supabase.auth.admin.create_user({
            "email": EMAIL,
            "password": PASSWORD,
            "email_confirm": True,
            "user_metadata": {"name": NAME, "phone": None},
            "app_metadata": {"role": "owner", "provider": "email"},
        })
        uid = user_resp.user.id
        print(f"✓ User created: {uid}")
    except Exception as e:
        err_msg = str(e)
        if "already been registered" in err_msg or "already exists" in err_msg.lower():
            print("  User already exists, updating app_metadata...")
        else:
            print(f"✗ create_user failed: {e}")

        # Find existing user
        try:
            users = supabase.auth.admin.list_users()
            for u in users:
                if u.email == EMAIL:
                    uid = u.id
                    print(f"  Found existing user: {uid}")
                    break
            if not uid:
                print("  User not found. Aborting.")
                sys.exit(1)
        except Exception as e2:
            print(f"  list_users also failed: {e2}")
            sys.exit(1)

        # Update app_metadata to ensure role=owner
        try:
            supabase.auth.admin.update_user_by_id(uid, {
                "app_metadata": {"role": "owner", "provider": "email"},
                "user_metadata": {"name": NAME, "phone": None},
            })
            print("✓ app_metadata updated (role=owner)")
        except Exception as e3:
            print(f"  update_user_by_id failed (non-fatal): {e3}")

    # 2. Handle backup/restore
    if args.backup and uid:
        backup_settings(uid)
        return

    if args.restore and uid:
        restore_settings(uid)
        return

    # 3. Verify psychologist record exists and has role='owner'
    psy_result = supabase.table("psychologists").select("id, role, email, name").eq("id", uid).maybe_single().execute()
    if psy_result.data:
        print(f"✓ Psychologist record exists")
        current_role = psy_result.data.get("role")
        if current_role != "owner":
            supabase.table("psychologists").update({"role": "owner"}).eq("id", uid).execute()
            print(f"  Role updated: {current_role} -> owner")
        else:
            print(f"  Role: {current_role}")
    else:
        print("  Trigger didn't create psychologist record — inserting manually")
        supabase.table("psychologists").insert({
            "id": uid,
            "email": EMAIL,
            "name": NAME,
            "role": "owner",
        }).execute()
        print("✓ Psychologist record created with role=owner")

    # 4. Auto-restore settings from backup if available
    if os.path.exists(BACKUP_FILE) and not args.restore:
        restore_settings(uid)

    # 5. Verify role resolution
    from app.services.auth import _resolve_user_role
    token = {"uid": uid, "email": EMAIL}
    role = _resolve_user_role(token)
    print(f"✓ Resolved role: {role}")

    print(f"\nLogin: {EMAIL}")
    print(f"Password: {PASSWORD}")
    print(f"Supabase Studio: http://localhost:54323")


if __name__ == "__main__":
    main()
