"""
Billing calculation service for Phase 2.

Logic (D-13):
- Monthly package: fixed price, N sessions included per month
- Single session: charged per-session rate from patient profile
- Sessions exceeding package limit: charged individually
- Manual confirmation (D-17): creates financial_record with status="pending",
  psychologist confirms before ASAAS charge is created

Pitfall 4: All queries MUST include psychologist_id filter for tenant isolation
since the service_role supabase client bypasses RLS.
"""

from datetime import date, datetime
from typing import Optional, Dict, Any
from app.services.supabase import get_supabase_client


async def calculate_charge_for_appointment(
    psychologist_id: str,
    patient_id: str,
    appointment_id: str,
) -> Dict[str, Any]:
    """
    Calculate charge for a single appointment.

    Logic (per D-13):
    1. Fetch patient session_value from patients table
    2. Check active monthly package in financial_records
    3. If package active: count sessions 'realizado' this month
       - If session_count <= included_sessions: charge = 0 (within package)
       - If session_count > included_sessions: charge = session_value (excess)
    4. If no active package: charge = session_value
    5. If charge > 0: create financial_record + update patient_balances

    Returns:
        dict: {"charge_amount": float, "has_package": bool, "note": str}
    """
    supabase = get_supabase_client()

    today = date.today()
    month_start = today.replace(day=1)

    # Compute month_end as start of next month for lt comparison
    if month_start.month == 12:
        month_end = month_start.replace(year=month_start.year + 1, month=1)
    else:
        month_end = month_start.replace(month=month_start.month + 1)

    # 1. Fetch patient session_value with tenant isolation
    patient_result = (
        supabase.table("patients")
        .select("session_value")
        .eq("id", patient_id)
        .eq("psychologist_id", psychologist_id)
        .execute()
    )

    if not patient_result.data:
        return {"charge_amount": 0, "has_package": False, "note": "Patient not found"}

    session_value = float(patient_result.data[0].get("session_value", 0) or 0)

    # 2. Check active monthly package in financial_records
    # A package is active for the current month if due_date falls within
    # the current month range
    package_result = (
        supabase.table("financial_records")
        .select("*")
        .eq("patient_id", patient_id)
        .eq("psychologist_id", psychologist_id)
        .eq("type", "package")
        .in_("status", ["active", "pending"])
        .gte("due_date", month_start.isoformat())
        .lt("due_date", month_end.isoformat())
        .execute()
    )

    has_active_package = len(package_result.data) > 0
    charge_amount = session_value  # Default: per-session charge

    if has_active_package:
        pkg = package_result.data[0]
        included_sessions = int(pkg.get("installment_count", 0) or 0)

        # Zero included_sessions means the package effectively offers no
        # sessions -- treat as no benefit for billing purposes
        if included_sessions > 0:
            # 3. Count sessions 'realizado' this month for this patient
            sessions_result = (
                supabase.table("appointments")
                .select("id", count="exact")
                .eq("patient_id", patient_id)
                .eq("psychologist_id", psychologist_id)
                .eq("status", "realizado")
                .gte("start_time", f"{month_start.isoformat()}T00:00:00")
                .lt("start_time", f"{month_end.isoformat()}T00:00:00")
                .execute()
            )

            session_count = sessions_result.count or 0

            if session_count <= included_sessions:
                charge_amount = 0  # Within package limit
            # else: charge_amount remains session_value (excess session)
        # else: included_sessions == 0, treat as no package benefit
        # charge_amount remains session_value

    financial_record_id = None

    # 5. If charge_amount > 0: create financial_record + update patient_balances
    if charge_amount > 0:
        # Create financial record
        record_result = supabase.table("financial_records").insert({
            "psychologist_id": psychologist_id,
            "patient_id": patient_id,
            "type": "receita",
            "value": charge_amount,
            "due_date": today.isoformat(),
            "status": "pending",
            "description": f"Consulta {today.isoformat()}",
            "appointment_id": appointment_id,
        }).execute()

        if record_result.data:
            financial_record_id = record_result.data[0]["id"]

        # UPSERT patient_balances: check if exists, then insert or update
        balance_result = (
            supabase.table("patient_balances")
            .select("*")
            .eq("patient_id", patient_id)
            .eq("psychologist_id", psychologist_id)
            .execute()
        )

        if balance_result.data:
            # Update existing balance
            existing_balance = float(balance_result.data[0].get("balance", 0) or 0)
            new_balance = existing_balance + charge_amount
            supabase.table("patient_balances").update({
                "balance": new_balance,
            }).eq("id", balance_result.data[0]["id"]).execute()
        else:
            # Insert new balance record
            supabase.table("patient_balances").insert({
                "psychologist_id": psychologist_id,
                "patient_id": patient_id,
                "balance": charge_amount,
            }).execute()

    note = "Within package"
    if charge_amount > 0 and has_active_package:
        note = "Per-session charge (exceeded package limit)"
    elif charge_amount > 0 and not has_active_package:
        note = "Per-session charge (no active package)"

    result = {
        "charge_amount": charge_amount,
        "has_package": has_active_package,
        "note": note,
    }
    if financial_record_id:
        result["financial_record_id"] = financial_record_id
    return result
