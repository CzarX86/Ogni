#!/usr/bin/env python3
"""
Script administrativo para aplicar/remover claims de contador no Supabase Auth.

Exemplos:
  python backend/scripts/manage_accountant_claims.py assign --email contador@exemplo.com --psychologist-id psy_123
  python backend/scripts/manage_accountant_claims.py unassign --uid UID_CONTADOR --psychologist-id psy_123
  python backend/scripts/manage_accountant_claims.py show --email contador@exemplo.com
"""

from __future__ import annotations

import argparse
import os
import sys
from typing import Any, Dict, List, Optional


ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT not in sys.path:
    sys.path.append(ROOT)

from app.services.supabase import get_supabase_client  # noqa: E402


def _normalize_string_list(values: List[Any]) -> List[str]:
    cleaned: List[str] = []
    for value in values:
        if not isinstance(value, str):
            continue
        normalized = value.strip()
        if normalized and normalized not in cleaned:
            cleaned.append(normalized)
    return cleaned


def _extract_roles(claims: Dict[str, Any]) -> List[str]:
    values: List[Any] = []
    if isinstance(claims.get("roles"), list):
        values.extend(claims.get("roles") or [])
    if isinstance(claims.get("roles"), str):
        values.append(claims.get("roles"))
    if isinstance(claims.get("role"), str):
        values.append(claims.get("role"))

    normalized = []
    for value in values:
        if not isinstance(value, str):
            continue
        role = value.strip().lower()
        if role and role not in normalized:
            normalized.append(role)
    return normalized


def _extract_psychologist_ids(claims: Dict[str, Any]) -> List[str]:
    values: List[Any] = []
    if isinstance(claims.get("psychologist_ids"), list):
        values.extend(claims.get("psychologist_ids") or [])
    if isinstance(claims.get("psychologist_id"), str):
        values.append(claims.get("psychologist_id"))
    return _normalize_string_list(values)


def _resolve_user(uid: Optional[str], email: Optional[str], supabase):
    """Resolve a user by uid or email using Supabase Auth admin API."""
    normalized_uid = (uid or "").strip()
    normalized_email = (email or "").strip().lower()
    if not normalized_uid and not normalized_email:
        raise ValueError("Informe --uid ou --email.")

    try:
        if normalized_uid:
            user = supabase.auth.admin.get_user_by_id(normalized_uid)
        else:
            # Search by email via list_users - limited to 1000
            users = supabase.auth.admin.list_users()
            matches = [u for u in users if u.email and u.email.lower() == normalized_email]
            if not matches:
                raise ValueError(f"Usuário com email {normalized_email} não encontrado.")
            user = matches[0]
        return user
    except Exception as exc:
        raise ValueError(f"Erro ao buscar usuário: {exc}")


def _extract_claims_from_supabase_user(user) -> Dict[str, Any]:
    """Extract app_metadata (custom claims) from a Supabase user object."""
    return dict(user.app_metadata or {})


def _upsert_accountant_profile(supabase, user_id, email, display_name, phone_number, claims):
    """Upsert accountant profile in the accountant_profiles table."""
    supabase.table("accountant_profiles").upsert(
        {
            "uid": user_id,
            "email": email,
            "display_name": display_name,
            "roles": _extract_roles(claims),
            "psychologist_ids": _extract_psychologist_ids(claims),
        },
        on_conflict="uid",
    ).execute()


def assign_accountant(uid: Optional[str], email: Optional[str], psychologist_id: str):
    if not psychologist_id.strip():
        raise ValueError("--psychologist-id é obrigatório.")

    supabase = get_supabase_client()
    user = _resolve_user(uid, email, supabase)
    claims = _extract_claims_from_supabase_user(user)
    roles = _extract_roles(claims)
    if "accountant" not in roles:
        roles.append("accountant")

    psychologist_ids = _extract_psychologist_ids(claims)
    if psychologist_id not in psychologist_ids:
        psychologist_ids.append(psychologist_id)

    claims["roles"] = roles
    claims.pop("role", None)
    claims["psychologist_ids"] = psychologist_ids
    claims["psychologist_id"] = psychologist_ids[0]

    supabase.auth.admin.update_user_by_id(user.id, {"app_metadata": claims})
    _upsert_accountant_profile(supabase, user.id, user.email, user.user_metadata.get("full_name"), user.phone, claims)
    print(f"[ok] contador vinculado: uid={user.id} email={user.email} psychologists={psychologist_ids}")


def unassign_accountant(uid: Optional[str], email: Optional[str], psychologist_id: str):
    if not psychologist_id.strip():
        raise ValueError("--psychologist-id é obrigatório.")

    supabase = get_supabase_client()
    user = _resolve_user(uid, email, supabase)
    claims = _extract_claims_from_supabase_user(user)
    roles = _extract_roles(claims) or ["accountant"]
    psychologist_ids = [item for item in _extract_psychologist_ids(claims) if item != psychologist_id]

    claims["roles"] = roles
    claims.pop("role", None)
    if psychologist_ids:
        claims["psychologist_ids"] = psychologist_ids
        claims["psychologist_id"] = psychologist_ids[0]
    else:
        claims.pop("psychologist_ids", None)
        claims.pop("psychologist_id", None)

    supabase.auth.admin.update_user_by_id(user.id, {"app_metadata": claims})
    _upsert_accountant_profile(supabase, user.id, user.email, user.user_metadata.get("full_name"), user.phone, claims)
    print(f"[ok] vínculo removido: uid={user.id} email={user.email} psychologists={psychologist_ids}")


def show_claims(uid: Optional[str], email: Optional[str]):
    supabase = get_supabase_client()
    user = _resolve_user(uid, email, supabase)
    claims = _extract_claims_from_supabase_user(user)
    print(f"uid={user.id}")
    print(f"email={user.email}")
    print(f"claims={claims}")


def main():
    parser = argparse.ArgumentParser(description="Gerenciar claims de contador")
    sub = parser.add_subparsers(dest="command", required=True)

    assign_cmd = sub.add_parser("assign", help="Vincula contador a um psicólogo")
    assign_cmd.add_argument("--uid")
    assign_cmd.add_argument("--email")
    assign_cmd.add_argument("--psychologist-id", required=True)

    unassign_cmd = sub.add_parser("unassign", help="Remove vínculo do contador com psicólogo")
    unassign_cmd.add_argument("--uid")
    unassign_cmd.add_argument("--email")
    unassign_cmd.add_argument("--psychologist-id", required=True)

    show_cmd = sub.add_parser("show", help="Exibe claims atuais")
    show_cmd.add_argument("--uid")
    show_cmd.add_argument("--email")

    args = parser.parse_args()

    if args.command == "assign":
        assign_accountant(args.uid, args.email, args.psychologist_id)
    elif args.command == "unassign":
        unassign_accountant(args.uid, args.email, args.psychologist_id)
    elif args.command == "show":
        show_claims(args.uid, args.email)
    else:
        raise ValueError(f"Comando não suportado: {args.command}")


if __name__ == "__main__":
    main()
