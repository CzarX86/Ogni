#!/usr/bin/env python3
"""
Script administrativo para aplicar/remover claims de contador no Firebase Auth.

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

from firebase_admin import auth as firebase_auth


ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT not in sys.path:
    sys.path.append(ROOT)

from app.services.firebase import firebase_service  # noqa: E402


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


def _resolve_user(uid: Optional[str], email: Optional[str]):
    normalized_uid = (uid or "").strip()
    normalized_email = (email or "").strip().lower()
    if not normalized_uid and not normalized_email:
        raise ValueError("Informe --uid ou --email.")

    if normalized_uid:
        return firebase_auth.get_user(normalized_uid)
    return firebase_auth.get_user_by_email(normalized_email)


def _upsert_accountant_profile(user_record):
    claims = user_record.custom_claims or {}
    firebase_service.db.collection("accountant_profiles").document(user_record.uid).set(
        {
            "id": user_record.uid,
            "uid": user_record.uid,
            "email": user_record.email,
            "display_name": user_record.display_name,
            "phone_number": user_record.phone_number,
            "roles": _extract_roles(claims),
            "psychologist_ids": _extract_psychologist_ids(claims),
            "disabled": bool(user_record.disabled),
        },
        merge=True,
    )


def assign_accountant(uid: Optional[str], email: Optional[str], psychologist_id: str):
    if not psychologist_id.strip():
        raise ValueError("--psychologist-id é obrigatório.")

    user_record = _resolve_user(uid, email)
    claims = dict(user_record.custom_claims or {})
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

    firebase_auth.set_custom_user_claims(user_record.uid, claims)
    refreshed = firebase_auth.get_user(user_record.uid)
    _upsert_accountant_profile(refreshed)
    print(f"[ok] contador vinculado: uid={refreshed.uid} email={refreshed.email} psychologists={psychologist_ids}")


def unassign_accountant(uid: Optional[str], email: Optional[str], psychologist_id: str):
    if not psychologist_id.strip():
        raise ValueError("--psychologist-id é obrigatório.")

    user_record = _resolve_user(uid, email)
    claims = dict(user_record.custom_claims or {})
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

    firebase_auth.set_custom_user_claims(user_record.uid, claims)
    refreshed = firebase_auth.get_user(user_record.uid)
    _upsert_accountant_profile(refreshed)
    print(f"[ok] vínculo removido: uid={refreshed.uid} email={refreshed.email} psychologists={psychologist_ids}")


def show_claims(uid: Optional[str], email: Optional[str]):
    user_record = _resolve_user(uid, email)
    claims = user_record.custom_claims or {}
    print(f"uid={user_record.uid}")
    print(f"email={user_record.email}")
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
