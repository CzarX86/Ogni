from fastapi import APIRouter, HTTPException, Depends, Security, Query
import logging
from app.services.supabase import get_supabase_client
from app.services.auth import (
    get_psychologist_id,
    get_current_user,
    resolve_finance_scope_for_user,
    get_roles_for_user,
    get_accountant_psychologist_ids,
)
from app.services.mock_payments import (
    MOCK_PAYMENT_NOTICE,
    MockParty,
    create_mock_payment_transaction,
    get_mock_payment_transaction,
    list_mock_payment_transactions,
    verify_mock_payment_transaction,
)
from app.services.billing_catalog import (
    DEFAULT_PLAN_CODE,
    apply_plan_defaults,
    get_ai_feature_price,
    list_billing_catalog,
)
from app.services.feature_access import resolve_feature_access
from app.models.schemas import (
    FinancialRecord, RecurringExpense, Patient, Appointment,
    FinancialRecordType, RecurringExpenseType, AppointmentStatus,
    RecurringExpenseCreate, RecurringExpenseUpdate, FinancialRecordCreate, PatientBalance
)
from typing import List, Dict, Optional
from datetime import datetime, timedelta, timezone, date
from pydantic import BaseModel
import calendar

router = APIRouter(prefix="/finance", tags=["finance"])
logger = logging.getLogger("psicosecretary")
ACCOUNTANT_LINK_COLLECTION = "psychologist_accountant_links"

RECURRING_EXPENSE_DEFAULTS: list[dict] = [
    {"preset_key": "room_rent", "description": "Aluguel da sala", "type": RecurringExpenseType.FIXED},
    {"preset_key": "accountant", "description": "Contador", "type": RecurringExpenseType.FIXED},
    {
        "preset_key": "taxes",
        "description": "Impostos",
        "type": RecurringExpenseType.PERCENTAGE,
        "percentage_base": "faturamento",
    },
    {"preset_key": "internet", "description": "Internet", "type": RecurringExpenseType.FIXED},
    {"preset_key": "software", "description": "Softwares/Plataformas", "type": RecurringExpenseType.FIXED},
    {
        "preset_key": "bank_fees",
        "description": "Taxas bancárias / meios de pagamento",
        "type": RecurringExpenseType.PERCENTAGE,
        "percentage_base": "faturamento",
    },
]

RECURRENCE_MONTHS = {
    "mensal": 1,
    "bimestral": 2,
    "trimestral": 3,
    "semestral": 6,
    "anual": 12,
}


# ── PG-to-Model adaptors ──────────────────────────────────────────
# These map PostgreSQL column names to Pydantic model field names,
# since the PG table schemas differ from the Firestore-based models.

def _pg_financial_record(item: dict) -> FinancialRecord:
    return FinancialRecord(
        id=str(item["id"]),
        psychologist_id=str(item.get("psychologist_id")) if item.get("psychologist_id") else None,
        patient_id=str(item.get("patient_id")) if item.get("patient_id") else None,
        amount=float(item.get("value", 0)),
        description=item.get("description", "") or "",
        date=_coerce_datetime(item.get("due_date") or item.get("created_at")) or datetime.now(timezone.utc),
        type=item.get("type", FinancialRecordType.REVENUE),
    )


def _pg_recurring_expense(item: dict) -> RecurringExpense:
    return RecurringExpense(
        id=str(item["id"]),
        psychologist_id=str(item.get("psychologist_id")),
        description=item.get("description", ""),
        preset_key=item.get("preset_key"),
        enabled=item.get("active", True),
        recurrence=_pg_frequency(item.get("frequency", "monthly")),
        due_day=item.get("day_of_month"),
        amount=float(item.get("value", 0)),
        type=item.get("type", RecurringExpenseType.FIXED),
        percentage=item.get("percentage"),
        percentage_base=item.get("percentage_base", "faturamento"),
        amount_history=item.get("amount_history", []),
        percentage_history=item.get("percentage_history", []),
    )


def _pg_patient_balance(item: dict) -> PatientBalance:
    return PatientBalance(
        id=str(item["id"]),
        patient_id=str(item.get("patient_id")),
        psychologist_id=str(item.get("psychologist_id")),
        sessions_allowed=item.get("sessions_allowed", 0),
        sessions_used=item.get("sessions_used", 0),
        balance_amount=float(item.get("balance", 0)),
        last_updated=_coerce_datetime(item.get("last_calculated_at") or item.get("updated_at")) or datetime.now(timezone.utc),
    )


def _pg_appointment(item: dict) -> Appointment:
    return Appointment(
        id=str(item["id"]),
        psychologist_id=str(item.get("psychologist_id")),
        patient_id=str(item.get("patient_id")),
        patient_name=item.get("title"),
        start_time=_coerce_datetime(item.get("start_time") or item.get("date")) or datetime.now(timezone.utc),
        end_time=_coerce_datetime(item.get("end_time") or item.get("date")) or datetime.now(timezone.utc),
        status=item.get("status", AppointmentStatus.PENDING_CONFIRMATION),
        type=item.get("appointment_type", "Presencial"),
        amount=float(item.get("amount", 0)),
        payment_confirmed=item.get("payment_confirmed", False),
        payment_required=item.get("payment_required", False),
    )


def _pg_frequency(value: str) -> str:
    mapping = {
        "monthly": "mensal", "bimonthly": "bimestral", "bimestral": "bimestral",
        "quarterly": "trimestral", "semiannual": "semestral", "semestral": "semestral",
        "annual": "anual", "yearly": "anual",
    }
    return mapping.get(value.strip().lower(), "mensal")


def _pg_financial_insert(record: FinancialRecord) -> dict:
    """Convert FinancialRecord model to PG financial_records columns."""
    return {
        "psychologist_id": record.psychologist_id,
        "patient_id": record.patient_id,
        "type": record.type,
        "value": float(record.amount),
        "description": record.description,
        "due_date": _to_iso(record.date) if isinstance(record.date, datetime) else record.date,
    }


def _pg_financial_update(record: FinancialRecord) -> dict:
    data = _pg_financial_insert(record)
    return {k: v for k, v in data.items() if v is not None}


def _pg_recurring_expense_insert(expense: RecurringExpense) -> dict:
    return {
        "psychologist_id": expense.psychologist_id,
        "description": expense.description,
        "value": float(expense.amount),
        "active": expense.enabled,
        "frequency": expense.recurrence,
        "day_of_month": expense.due_day,
    }


def _pg_patient_balance_insert(balance: PatientBalance) -> dict:
    return {
        "psychologist_id": balance.psychologist_id,
        "patient_id": balance.patient_id,
        "balance": float(balance.balance_amount),
        "sessions_allowed": balance.sessions_allowed,
        "sessions_used": balance.sessions_used,
        "last_calculated_at": balance.last_updated.isoformat() if isinstance(balance.last_updated, datetime) else balance.last_updated,
    }


def _pg_patient_balance_update(balance: PatientBalance) -> dict:
    return {
        "balance": float(balance.balance_amount),
        "sessions_allowed": balance.sessions_allowed,
        "sessions_used": balance.sessions_used,
        "last_calculated_at": balance.last_updated.isoformat() if isinstance(balance.last_updated, datetime) else balance.last_updated,
    }


# ── Helper functions ──────────────────────────────────────────────

def _effective_from_history(history: list, fallback: float, as_of: datetime) -> float:
    """
    Picks the latest value whose valid_from <= as_of.
    Keeps backward compatibility with legacy records that only have amount/percentage.
    """
    if not history:
        return float(fallback or 0.0)

    as_of_dt = _coerce_datetime(as_of) or as_of
    eligible: list[tuple[datetime, float]] = []

    for p in history:
        if isinstance(p, dict):
            raw_valid_from = p.get("valid_from")
            raw_value = p.get("value")
        else:
            raw_valid_from = getattr(p, "valid_from", None)
            raw_value = getattr(p, "value", None)

        valid_from = _coerce_datetime(raw_valid_from)
        if valid_from is None or raw_value is None:
            continue
        eligible.append((valid_from, float(raw_value)))

    eligible = [p for p in eligible if p[0] <= as_of_dt]
    if not eligible:
        return 0.0

    eligible.sort(key=lambda x: x[0])
    return eligible[-1][1]

def _history_points(history: list) -> list[tuple[datetime, float]]:
    points: list[tuple[datetime, float]] = []
    for p in history or []:
        if isinstance(p, dict):
            raw_valid_from = p.get("valid_from")
            raw_value = p.get("value")
        else:
            raw_valid_from = getattr(p, "valid_from", None)
            raw_value = getattr(p, "value", None)

        valid_from = _coerce_datetime(raw_valid_from)
        if valid_from is None or raw_value is None:
            continue
        points.append((valid_from, float(raw_value)))
    points.sort(key=lambda x: x[0])
    return points


def _latest_history_index(history: list) -> Optional[int]:
    latest_index: Optional[int] = None
    latest_valid_from: Optional[datetime] = None

    for index, point in enumerate(history or []):
        if isinstance(point, dict):
            raw_valid_from = point.get("valid_from")
        else:
            raw_valid_from = getattr(point, "valid_from", None)

        valid_from = _coerce_datetime(raw_valid_from)
        if valid_from is None:
            continue

        if latest_valid_from is None or valid_from >= latest_valid_from:
            latest_valid_from = valid_from
            latest_index = index

    return latest_index


def _set_history_value_from(history: list, valid_from: datetime, value: float) -> list:
    """
    Rewrites the timeline from valid_from onwards:
    - keeps points strictly before valid_from
    - inserts/updates a point for valid_from with the informed value
    This prevents stale future points from overriding the newly configured value.
    """
    kept: list[tuple[datetime, float]] = []
    for point in history or []:
        if isinstance(point, dict):
            raw_valid_from = point.get("valid_from")
            raw_value = point.get("value")
        else:
            raw_valid_from = getattr(point, "valid_from", None)
            raw_value = getattr(point, "value", None)

        point_valid_from = _coerce_datetime(raw_valid_from)
        if point_valid_from is None or raw_value is None:
            continue
        if point_valid_from < valid_from:
            kept.append((point_valid_from, float(raw_value)))

    kept.append((valid_from, float(value)))
    kept.sort(key=lambda x: x[0])
    return [{"valid_from": point_valid_from, "value": point_value} for point_valid_from, point_value in kept]


def _monthly_equivalent_amount(expense: RecurringExpense, as_of: datetime) -> float:
    months = RECURRENCE_MONTHS.get((expense.recurrence or "mensal").lower(), 1)
    if months <= 0:
        months = 1
    amount = _effective_from_history(getattr(expense, "amount_history", []) or [], expense.amount or 0.0, as_of)
    return float(amount) / months


def _effective_percentage(expense: RecurringExpense, as_of: datetime) -> float:
    return float(
        _effective_from_history(
            getattr(expense, "percentage_history", []) or [],
            float(expense.percentage or 0.0),
            as_of,
        )
    )


def _normalize_recurring_expense_for_response(expense: RecurringExpense, as_of: datetime) -> RecurringExpense:
    if expense.type == RecurringExpenseType.FIXED:
        expense.amount = _effective_from_history(getattr(expense, "amount_history", []) or [], expense.amount or 0.0, as_of)
    else:
        expense.percentage = _effective_percentage(expense, as_of)
    return expense


def _estimate_recurring_expense_total(recurring_expenses: list[RecurringExpense], revenue_monthly: float, as_of: datetime) -> float:
    fixed_monthly = 0.0
    pct_on_revenue = 0.0
    pct_on_gross = 0.0
    pct_on_net = 0.0

    for expense in recurring_expenses:
        if expense.type == RecurringExpenseType.FIXED:
            monthly_value = _monthly_equivalent_amount(expense, as_of)
            if monthly_value > 0:
                fixed_monthly += monthly_value
            continue

        if expense.type != RecurringExpenseType.PERCENTAGE:
            continue

        pct = _effective_percentage(expense, as_of) / 100.0
        if pct <= 0:
            continue

        base = (getattr(expense, "percentage_base", None) or "faturamento").lower()
        if base == "lucro_liquido":
            pct_on_net += pct
        elif base == "lucro_bruto":
            pct_on_gross += pct
        else:
            pct_on_revenue += pct

    gross_profit = max(0.0, float(revenue_monthly) - fixed_monthly)

    expense_revenue = float(revenue_monthly) * pct_on_revenue
    expense_gross = gross_profit * pct_on_gross

    denom = 1.0 + pct_on_net
    net_profit = (float(revenue_monthly) - fixed_monthly - expense_revenue - expense_gross) / denom if denom > 0 else 0.0
    net_profit = max(0.0, net_profit)
    expense_net = net_profit * pct_on_net

    return fixed_monthly + expense_revenue + expense_gross + expense_net


def _estimate_recurring_expense_breakdown(recurring_expenses: list[RecurringExpense], revenue_monthly: float, as_of: datetime) -> Dict:
    fixed_monthly = 0.0
    applied_fixed_count = 0
    scheduled_fixed_count = 0

    pct_on_revenue = 0.0
    pct_on_gross = 0.0
    pct_on_net = 0.0
    applied_pct_count = 0
    scheduled_pct_count = 0

    as_of_dt = _coerce_datetime(as_of) or as_of

    for expense in recurring_expenses:
        if expense.type == RecurringExpenseType.FIXED:
            monthly_value = _monthly_equivalent_amount(expense, as_of_dt)
            if monthly_value > 0:
                fixed_monthly += monthly_value
                applied_fixed_count += 1
                continue

            points = _history_points(getattr(expense, "amount_history", []) or [])
            if any((vf > as_of_dt and v > 0) for vf, v in points):
                scheduled_fixed_count += 1
            continue

        if expense.type != RecurringExpenseType.PERCENTAGE:
            continue

        pct = _effective_percentage(expense, as_of_dt) / 100.0
        if pct > 0:
            applied_pct_count += 1
            base = (getattr(expense, "percentage_base", None) or "faturamento").lower()
            if base == "lucro_liquido":
                pct_on_net += pct
            elif base == "lucro_bruto":
                pct_on_gross += pct
            else:
                pct_on_revenue += pct
            continue

        points = _history_points(getattr(expense, "percentage_history", []) or [])
        if any((vf > as_of_dt and v > 0) for vf, v in points):
            scheduled_pct_count += 1

    gross_profit = max(0.0, float(revenue_monthly) - fixed_monthly)

    expense_revenue = float(revenue_monthly) * pct_on_revenue
    expense_gross = gross_profit * pct_on_gross

    denom = 1.0 + pct_on_net
    net_profit = (float(revenue_monthly) - fixed_monthly - expense_revenue - expense_gross) / denom if denom > 0 else 0.0
    net_profit = max(0.0, net_profit)
    expense_net = net_profit * pct_on_net

    total = fixed_monthly + expense_revenue + expense_gross + expense_net

    return {
        "total": total,
        "fixed_monthly": fixed_monthly,
        "pct_on_revenue": pct_on_revenue,
        "pct_on_gross_profit": pct_on_gross,
        "pct_on_net_profit": pct_on_net,
        "counts": {
            "total": len(recurring_expenses),
            "applied_fixed": applied_fixed_count,
            "scheduled_fixed": scheduled_fixed_count,
            "applied_pct": applied_pct_count,
            "scheduled_pct": scheduled_pct_count,
        },
    }

def _validate_period(month: int, year: int):
    if month < 1 or month > 12:
        raise HTTPException(status_code=400, detail="Mês inválido. Use valores entre 1 e 12.")
    if year < 2000 or year > 2100:
        raise HTTPException(status_code=400, detail="Ano inválido.")


def _period_bounds(month: int, year: int) -> tuple[datetime, datetime]:
    _, last_day = calendar.monthrange(year, month)
    start_date = datetime(year, month, 1)
    end_date = datetime(year, month, last_day, 23, 59, 59)
    return start_date, end_date


def _coerce_datetime(value: object) -> Optional[datetime]:
    if isinstance(value, datetime):
        if value.tzinfo is not None:
            return value.astimezone(timezone.utc).replace(tzinfo=None)
        return value
    if isinstance(value, date):
        return datetime(value.year, value.month, value.day)
    if isinstance(value, str):
        try:
            parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
            if parsed.tzinfo is not None:
                return parsed.astimezone(timezone.utc).replace(tzinfo=None)
            return parsed
        except Exception:
            return None
    return None


def _to_iso(value: object) -> object:
    if isinstance(value, datetime):
        return value.isoformat()
    return value


def _sanitize_description(record: FinancialRecord) -> str:
    text = (record.description or "").strip()
    if not text:
        return "Lançamento financeiro"

    if record.type == FinancialRecordType.REVENUE and record.patient_id:
        return "Receita de atendimento"

    # Avoid leaking patient names from free-text descriptions.
    lowered = text.lower()
    if "paciente" in lowered or "sessão" in lowered or "sessao" in lowered:
        return "Lançamento de atendimento"
    return text[:120]


def _resolve_feature_access_with_plan(
    *,
    user_id: str,
    tenant_id: str,
    feature_code: str,
    plan: Dict[str, Any],
    at: Optional[datetime] = None,
) -> Dict[str, Any]:
    resolved_at = _coerce_datetime(at) or datetime.now(timezone.utc)
    grant_result = resolve_feature_access(
        user_id=user_id,
        tenant_id=tenant_id,
        feature_code=feature_code,
        at=resolved_at,
    )
    if grant_result.get("source") == "grant":
        return grant_result

    features_enabled = plan.get("features_enabled") or []
    feature_limits = plan.get("feature_limits") or {}
    allowed = feature_code in features_enabled
    limit_value = feature_limits.get(feature_code)
    if allowed or limit_value is not None:
        return {
            "allowed": True,
            "limit_value": limit_value,
            "source": "plan",
        }
    return {"allowed": False, "limit_value": None, "source": "plan"}


def _build_accountant_entries(records: List[FinancialRecord]) -> List[Dict]:
    alias_map: Dict[str, str] = {}
    entries: List[Dict] = []

    for record in sorted(records, key=lambda r: _coerce_datetime(r.date) or datetime.min, reverse=True):
        record_date = _coerce_datetime(record.date)
        if not record_date:
            continue

        counterparty_ref: Optional[str] = None
        if record.patient_id:
            if record.patient_id not in alias_map:
                alias_map[record.patient_id] = f"PAC-{len(alias_map) + 1:04d}"
            counterparty_ref = alias_map[record.patient_id]

        entries.append({
            "id": record.id,
            "date": record_date.date().isoformat(),
            "type": record.type,
            "amount": float(record.amount or 0.0),
            "description": _sanitize_description(record),
            "counterparty_ref": counterparty_ref,
        })

    return entries


def _list_fiscal_documents(psychologist_id: str, start_date: datetime, end_date: datetime) -> List[Dict]:
    supabase = get_supabase_client()
    try:
        result = supabase.table("fiscal_documents").select("*").eq("psychologist_id", psychologist_id).execute()
        docs_data = result.data
    except Exception:
        docs_data = []

    results: List[Dict] = []
    for data in docs_data:
        issued_at = _coerce_datetime(data.get("issued_at") or data.get("created_at") or data.get("updated_at"))
        if issued_at and not (start_date <= issued_at <= end_date):
            continue

        results.append({
            "id": data.get("id"),
            "type": data.get("type") or "nf",
            "number": data.get("number"),
            "issued_at": issued_at.isoformat() if issued_at else None,
            "status": data.get("status") or "available",
            "amount": float(data.get("amount") or 0.0),
            "url": data.get("url"),
        })

    return sorted(results, key=lambda d: d.get("issued_at") or "", reverse=True)


def _calculate_pending_receivables(psychologist_id: str, start_date: datetime, end_date: datetime) -> Dict:
    supabase = get_supabase_client()
    result = supabase.table("appointments").select("*").eq("psychologist_id", psychologist_id).execute()
    appointments_raw = result.data if result.data else []

    pending = []
    for item in appointments_raw:
        app = _pg_appointment(item)
        status = (app.status or "").lower()
        if status in {AppointmentStatus.PAID, AppointmentStatus.CANCELED}:
            continue
        start_time = _coerce_datetime(item.get("start_time") or item.get("date"))
        if start_time and (start_date <= start_time <= end_date):
            pending.append(app)

    return {
        "count": len(pending),
        "amount": sum(float(app.amount or 0.0) for app in pending),
    }


def _build_accountant_payload(psychologist_id: str, month: int, year: int) -> Dict:
    start_date, end_date = _period_bounds(month, year)
    supabase = get_supabase_client()
    result = supabase.table("financial_records").select("*").eq("psychologist_id", psychologist_id)\
        .gte("due_date", start_date.isoformat())\
        .lte("due_date", end_date.isoformat())\
        .execute()
    records = [_pg_financial_record(item) for item in (result.data or [])]

    entries = _build_accountant_entries(records)
    total_revenue = sum(r.amount for r in records if r.type == FinancialRecordType.REVENUE)
    total_expense = sum(r.amount for r in records if r.type == FinancialRecordType.EXPENSE)
    pending_receivables = _calculate_pending_receivables(psychologist_id, start_date, end_date)
    documents = _list_fiscal_documents(psychologist_id, start_date, end_date)
    counterparties = len({entry["counterparty_ref"] for entry in entries if entry["counterparty_ref"]})

    closure_id = f"{psychologist_id}_{year}_{month:02d}"
    try:
        closure_result = supabase.table("finance_month_closures").select("*").eq("id", closure_id).single().execute()
        closure_data = closure_result.data if closure_result.data else None
    except Exception:
        closure_data = None
    closed_at_value = _coerce_datetime(closure_data.get("closed_at")) if closure_data else None

    return {
        "scope": {
            "psychologist_id": psychologist_id,
            "month": month,
            "year": year,
        },
        "totals": {
            "revenue": float(total_revenue),
            "expense": float(total_expense),
            "balance": float(total_revenue - total_expense),
        },
        "kpis": {
            "entries": len(entries),
            "documents": len(documents),
            "counterparties": counterparties,
        },
        "pending_receivables": pending_receivables,
        "entries": entries,
        "documents": documents,
        "month_close": {
            "is_closed": bool(closure_data),
            "closed_at": closed_at_value.isoformat() if closed_at_value else None,
            "closed_by": closure_data.get("closed_by") if closure_data else None,
        },
    }


class AccountantMonthClosePayload(BaseModel):
    month: int
    year: int
    psychologist_id: Optional[str] = None


class MockSubscriptionPaymentPayload(BaseModel):
    amount: Optional[float] = None
    currency: str = "BRL"
    description: Optional[str] = None


class MockSubscriptionPlanPayload(BaseModel):
    plan_code: str


class MockTokenOveragePayload(BaseModel):
    used_tokens: int
    included_tokens: Optional[int] = None
    unit_price: Optional[float] = None
    description: Optional[str] = None


class MockAIFeaturePayload(BaseModel):
    feature_code: str
    quantity: float = 1.0
    unit_price: Optional[float] = None
    description: Optional[str] = None


class MockAccountantPaymentPayload(BaseModel):
    accountant_id: str
    amount: float
    fee_percent: Optional[float] = None
    description: Optional[str] = None


def _serialize_datetime_values(value: object) -> object:
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, list):
        return [_serialize_datetime_values(item) for item in value]
    if isinstance(value, dict):
        return {key: _serialize_datetime_values(item) for key, item in value.items()}
    return value


def _get_psychologist_raw(psychologist_id: str) -> Dict:
    supabase = get_supabase_client()
    result = supabase.table("psychologists").select("*").eq("id", psychologist_id).execute()
    if not result.data:
        return {}
    return result.data[0] or {}


def _create_mock_expense_record(
    *,
    psychologist_id: str,
    amount: float,
    description: str,
    patient_id: Optional[str] = None,
    appointment_id: Optional[str] = None,
    transaction: Optional[Dict] = None,
) -> Optional[str]:
    safe_amount = _normalize_money(amount, 0.0)
    if safe_amount <= 0:
        return None

    security = transaction.get("security") if isinstance(transaction, dict) and isinstance(transaction.get("security"), dict) else {}
    confirmation_hash = str(security.get("chain_hash") or "").strip() or None
    signature = str(security.get("signature") or "").strip() or None
    confirmed_at = security.get("confirmed_at")

    record = FinancialRecord(
        psychologist_id=psychologist_id,
        patient_id=patient_id,
        appointment_id=appointment_id,
        amount=safe_amount,
        description=description,
        date=datetime.now(timezone.utc),
        type=FinancialRecordType.EXPENSE,
        payment_transaction_id=(transaction or {}).get("id"),
        payment_flow_type=(transaction or {}).get("flow_type"),
        payment_mode=(transaction or {}).get("mode"),
        payment_status=(transaction or {}).get("status"),
        payment_confirmed_at=confirmed_at,
        payment_confirmation_hash=confirmation_hash,
        payment_signature=signature,
        payment_integrity_ok=True if confirmation_hash and signature else None,
    )
    supabase = get_supabase_client()
    pg_data = _pg_financial_insert(record)
    result = supabase.table("financial_records").insert(pg_data).execute()
    if result.data:
        return str(result.data[0]["id"])
    return None


def _normalize_money(value: object, default: float = 0.0) -> float:
    try:
        return float(value)
    except Exception:
        return float(default)


def _normalize_assignment_additional_services(values: object) -> List[Dict]:
    if not isinstance(values, list):
        return []
    services: List[Dict] = []
    for item in values:
        if not isinstance(item, dict):
            continue
        name = str(item.get("name") or item.get("label") or "").strip()
        if not name:
            continue
        billing_type = str(item.get("billing_type") or "monthly").strip().lower()
        if billing_type not in {"monthly", "oneoff", "annual"}:
            billing_type = "monthly"
        amount = _normalize_money(item.get("amount"), 0.0)
        if amount < 0:
            amount = 0.0
        services.append(
            {
                "name": name,
                "amount": amount,
                "billing_type": billing_type,
                "billing_month": item.get("billing_month"),
                "billing_year": item.get("billing_year"),
                "notes": item.get("notes"),
            }
        )
    return services


def _service_applies_to_period(service: Dict, month: int, year: int) -> bool:
    billing_type = str(service.get("billing_type") or "monthly").strip().lower()
    if billing_type == "monthly":
        return True
    if billing_type == "annual":
        service_month = service.get("billing_month")
        if isinstance(service_month, int):
            return service_month == month
        return month == 4  # default: mês mais comum de IR
    if billing_type == "oneoff":
        service_month = service.get("billing_month")
        service_year = service.get("billing_year")
        if isinstance(service_month, int) and isinstance(service_year, int):
            return service_month == month and service_year == year
        if isinstance(service_month, int):
            return service_month == month
        return False
    return False


def _compute_assignment_finance(link: Dict, month: int, year: int) -> Dict:
    payout_amount = _normalize_money(link.get("payout_amount"), 0.0)
    charge_amount = _normalize_money(link.get("psychologist_charge_amount"), payout_amount)
    relationship_cost_amount = _normalize_money(link.get("relationship_cost_amount"), 0.0)
    if charge_amount < 0:
        charge_amount = 0.0
    if relationship_cost_amount < 0:
        relationship_cost_amount = 0.0

    additional_services = _normalize_assignment_additional_services(link.get("additional_services"))
    additional_applied = [
        {
            "name": service["name"],
            "amount": service["amount"],
            "billing_type": service["billing_type"],
        }
        for service in additional_services
        if _service_applies_to_period(service, month, year)
    ]
    additional_total = sum(_normalize_money(item.get("amount"), 0.0) for item in additional_applied)

    gross = payout_amount + additional_total
    net = gross - relationship_cost_amount

    return {
        "payout_amount": payout_amount,
        "psychologist_charge_amount": charge_amount,
        "relationship_cost_amount": relationship_cost_amount,
        "additional_services": additional_applied,
        "additional_total": additional_total,
        "gross": gross,
        "net": net,
    }


def _list_accountant_links_for_scope(user: Dict, explicit_psychologist_id: Optional[str] = None) -> List[Dict]:
    roles = get_roles_for_user(user)
    is_owner = "owner" in roles

    uid = user.get("uid")
    if not uid:
        raise HTTPException(status_code=401, detail="Usuário inválido.")

    allowed_ids: List[str] = []
    if explicit_psychologist_id:
        allowed_ids = [resolve_finance_scope_for_user(user, explicit_psychologist_id)]
    elif is_owner:
        # Owner can inspect all accountant links.
        pass
    else:
        allowed_ids = list(dict.fromkeys(get_accountant_psychologist_ids(user)))

    supabase = get_supabase_client()
    result = supabase.table("accountant_links").select("*").execute()
    raw_links = result.data if result.data else []
    links: List[Dict] = []
    for item in raw_links:
        psychologist_id = item.get("psychologist_id")
        if not isinstance(psychologist_id, str) or not psychologist_id:
            continue

        if is_owner:
            if explicit_psychologist_id and psychologist_id != explicit_psychologist_id:
                continue
            links.append(item)
            continue

        accountant_uid = item.get("accountant_uid")
        if accountant_uid != uid:
            continue
        if allowed_ids and psychologist_id not in allowed_ids:
            continue
        links.append(item)

    if not links and not is_owner:
        # Fallback when link documents are not created yet: expose allowed claim IDs only.
        fallback_ids = list(dict.fromkeys(get_accountant_psychologist_ids(user)))
        if explicit_psychologist_id:
            fallback_ids = [pid for pid in fallback_ids if pid == explicit_psychologist_id]
        for psychologist_id in fallback_ids:
            links.append({"psychologist_id": psychologist_id, "status": "active"})

    return links


def _build_accountant_portfolio_payload(user: Dict, month: int, year: int, psychologist_id: Optional[str] = None) -> Dict:
    links = _list_accountant_links_for_scope(user, psychologist_id)
    if not links:
        return {
            "scope": {"month": month, "year": year},
            "summary": {
                "psychologists_count": 0,
                "active_count": 0,
                "gross": 0.0,
                "cost": 0.0,
                "net": 0.0,
                "payout": 0.0,
                "charge": 0.0,
                "additional_total": 0.0,
            },
            "relationships": [],
        }

    psychologist_map: Dict[str, Dict] = {}
    supabase = get_supabase_client()
    psychologist_ids = [str(item.get("psychologist_id")) for item in links if item.get("psychologist_id")]
    for pid in psychologist_ids:
        if pid in psychologist_map:
            continue
        ps_result = supabase.table("psychologists").select("*").eq("id", pid).execute()
        if ps_result.data:
            psychologist_map[pid] = ps_result.data[0]
        else:
            psychologist_map[pid] = {}

    relationships: List[Dict] = []
    totals = {
        "gross": 0.0,
        "cost": 0.0,
        "net": 0.0,
        "payout": 0.0,
        "charge": 0.0,
        "additional_total": 0.0,
    }
    active_count = 0

    for link in links:
        pid = str(link.get("psychologist_id") or "").strip()
        if not pid:
            continue
        status = str(link.get("status") or "active").strip().lower()
        if status not in {"active", "inactive", "paused"}:
            status = "active"
        if status == "active":
            active_count += 1

        psychologist = psychologist_map.get(pid) or {}
        finance = _compute_assignment_finance(link, month, year)
        totals["gross"] += finance["gross"]
        totals["cost"] += finance["relationship_cost_amount"]
        totals["net"] += finance["net"]
        totals["payout"] += finance["payout_amount"]
        totals["charge"] += finance["psychologist_charge_amount"]
        totals["additional_total"] += finance["additional_total"]

        relationships.append(
            {
                "psychologist_id": pid,
                "psychologist_name": psychologist.get("name") or link.get("psychologist_name") or "Psicólogo",
                "psychologist_email": psychologist.get("email") or None,
                "accountant_uid": link.get("accountant_uid"),
                "billing_model": str(link.get("billing_model") or "mensal"),
                "status": status,
                "assigned_at": _to_iso(link.get("assigned_at")),
                "finance": finance,
            }
        )

    relationships.sort(key=lambda item: (0 if item["status"] == "active" else 1, item["psychologist_name"].lower()))

    return {
        "scope": {"month": month, "year": year},
        "summary": {
            "psychologists_count": len(relationships),
            "active_count": active_count,
            "gross": float(totals["gross"]),
            "cost": float(totals["cost"]),
            "net": float(totals["net"]),
            "payout": float(totals["payout"]),
            "charge": float(totals["charge"]),
            "additional_total": float(totals["additional_total"]),
        },
        "relationships": relationships,
    }

@router.get("/dashboard")
async def get_dashboard(psychologist_id: str = Depends(get_psychologist_id)):
    """
    Calculates financial history and forecast for the current month.
    """
    try:
        now = datetime.now(timezone.utc)
        year = now.year
        month = now.month
        
        # Get last day of month
        _, last_day = calendar.monthrange(year, month)
        start_of_month = datetime(year, month, 1)
        end_of_month = datetime(year, month, last_day, 23, 59, 59)

        # 1. Fetch records for the last 6 months (DB-side date filtering)
        six_months_ago = now.replace(day=1) - timedelta(days=180)
        supabase_fin = get_supabase_client()
        fin_result = supabase_fin.table("financial_records").select("*").eq("psychologist_id", psychologist_id)\
            .gte("due_date", six_months_ago.isoformat())\
            .execute()
        all_raw = fin_result.data if fin_result.data else []
        all_records = [_pg_financial_record(item) for item in all_raw]
        
        # Ensure all records have valid naive UTC datetime objects for sorting/filtering
        valid_records = []
        for r in all_records:
            normalized_date = _coerce_datetime(getattr(r, "date", None))
            if not normalized_date:
                continue
            r.date = normalized_date
            valid_records.append(r)
        
        all_records = valid_records

        # 2. Calculate Realized for current month
        records = [r for r in all_records if start_of_month <= r.date <= end_of_month]
        total_realized_revenue = sum(r.amount for r in records if r.type == FinancialRecordType.REVENUE)
        total_realized_expense = sum(r.amount for r in records if r.type == FinancialRecordType.EXPENSE)

        # 3. Fetch Patients for Forecast
        supabase_pat = get_supabase_client()
        pat_result = supabase_pat.table("patients").select("*").eq("psychologist_id", psychologist_id).execute()
        patients_raw = pat_result.data if pat_result.data else []
        patients = [Patient(**item) for item in patients_raw]
        
        forecasted_revenue = 0.0
        for p in patients:
            # Per user feedback: monthly package is a fixed price
            if p.payment_modality == "pacote_mensal" and p.value_per_month:
                forecasted_revenue += p.value_per_month
            elif p.value_per_month and p.value_per_month > 0:
                forecasted_revenue += p.value_per_month
            elif p.value_per_session and p.value_per_session > 0:
                multiplier = 4 if p.recurrence == "Semanal" else (2 if p.recurrence == "Quinzenal" else 1)
                forecasted_revenue += (p.value_per_session * multiplier)

        # 4. Calculate Forecasted Expenses (month-level projection)
        supabase_re = get_supabase_client()
        re_result = supabase_re.table("recurring_expenses").select("*").eq("psychologist_id", psychologist_id).execute()
        re_raw = re_result.data if re_result.data else []
        recurring_expenses = [_pg_recurring_expense(item) for item in re_raw]
        forecast_breakdown = _estimate_recurring_expense_breakdown(
            recurring_expenses,
            float(forecasted_revenue),
            end_of_month,
        )
        forecasted_expense = float(forecast_breakdown["total"] or 0.0)

        # 5. Trend Data (Last 6 Months)
        trend = []
        for i in range(5, -1, -1):
            target_date = now - timedelta(days=30 * i)
            t_year = target_date.year
            t_month = target_date.month
            _, t_last_day = calendar.monthrange(t_year, t_month)
            
            t_start = datetime(t_year, t_month, 1)
            t_end = datetime(t_year, t_month, t_last_day, 23, 59, 59)
            
            t_records = [r for r in all_records if t_start <= r.date <= t_end]
            
            t_revenue = sum(r.amount for r in t_records if r.type == FinancialRecordType.REVENUE)
            t_expense_records = sum(r.amount for r in t_records if r.type == FinancialRecordType.EXPENSE)
            t_expense_recurring_estimated = _estimate_recurring_expense_total(
                recurring_expenses,
                float(t_revenue),
                t_end,
            )
            t_expense = t_expense_records + t_expense_recurring_estimated
            
            trend.append({
                "month": calendar.month_name[t_month][:3],
                "revenue": t_revenue,
                "expense": t_expense,
                "expense_records": t_expense_records,
                "expense_recurring_estimated": t_expense_recurring_estimated,
            })

        return {
            "realized": {
                "revenue": total_realized_revenue,
                "expense": total_realized_expense,
                "balance": total_realized_revenue - total_realized_expense
            },
            "forecast": {
                "revenue": forecasted_revenue,
                "expense": forecasted_expense,
                "balance": forecasted_revenue - forecasted_expense,
                "recurring_expenses_breakdown": forecast_breakdown,
            },
            "records": sorted(records, key=lambda x: x.date, reverse=True),
            "trend": trend
        }
    except Exception as e:
        print(f"Error in get_dashboard: {str(e)}")
        # Return a safe empty state instead of crashing
        return {
            "realized": {"revenue": 0, "expense": 0, "balance": 0},
            "forecast": {"revenue": 0, "expense": 0, "balance": 0},
            "records": [],
            "trend": []
        }

@router.get("/records")
async def list_records(
    psychologist_id: str = Depends(get_psychologist_id),
    patient_id: Optional[str] = Query(None),
    limit: int = Query(50, le=200),
    offset: int = Query(0, ge=0),
):
    supabase = get_supabase_client()
    query = (
        supabase.table("financial_records")
        .select("*")
        .eq("psychologist_id", psychologist_id)
    )
    if patient_id:
        query = query.eq("patient_id", patient_id)
    query = query.order("due_date", desc=True).range(offset, offset + limit - 1)
    result = query.execute()
    return result.data

@router.post("/records", response_model=str)
async def create_record(record_in: FinancialRecordCreate, psychologist_id: str = Depends(get_psychologist_id)):
    record = FinancialRecord(
        psychologist_id=psychologist_id,
        patient_id=record_in.patient_id,
        appointment_id=record_in.appointment_id,
        amount=record_in.amount,
        description=record_in.description,
        date=record_in.date or datetime.now(timezone.utc),
        type=record_in.type,
        payment_transaction_id=record_in.payment_transaction_id,
        payment_flow_type=record_in.payment_flow_type,
        payment_mode=record_in.payment_mode,
        payment_status=record_in.payment_status,
        payment_confirmation_hash=record_in.payment_confirmation_hash,
        payment_signature=record_in.payment_signature,
        payment_integrity_ok=(
            True if record_in.payment_confirmation_hash and record_in.payment_signature else None
        ),
    )
    supabase = get_supabase_client()
    pg_data = _pg_financial_insert(record)
    create_result = supabase.table("financial_records").insert(pg_data).execute()
    if not create_result.data:
        raise HTTPException(status_code=500, detail="Failed to create financial record")
    record_id = str(create_result.data[0]["id"])

    # If linked to an appointment, mark appointment as paid
    if record_in.appointment_id:
        try:
            appt_result = supabase.table("appointments").select("id").eq("id", record_in.appointment_id).eq("psychologist_id", psychologist_id).execute()
            if appt_result.data:
                supabase.table("appointments").update({
                    "status": AppointmentStatus.PAID,
                    "payment_confirmed": True,
                }).eq("id", record_in.appointment_id).eq("psychologist_id", psychologist_id).execute()
        except Exception as exc:
            logger.error(f"Failed to update appointment payment status: {exc}")

    return record_id


@router.get("/mock/transactions")
async def list_mock_transactions(
    limit: int = 40,
    flow_type: Optional[str] = None,
    patient_id: Optional[str] = None,
    psychologist_id: Optional[str] = None,
    include_integrity: bool = True,
    user: Dict = Security(get_current_user),
):
    scope_psychologist_id = resolve_finance_scope_for_user(user, psychologist_id)
    transactions = list_mock_payment_transactions(
        psychologist_id=scope_psychologist_id,
        limit=limit,
        flow_type=flow_type,
        patient_id=patient_id,
    )
    enriched: List[Dict] = []
    for item in transactions:
        payload = dict(item)
        if include_integrity:
            payload["integrity"] = verify_mock_payment_transaction(payload)
        enriched.append(payload)
    return {
        "notice": MOCK_PAYMENT_NOTICE,
        "psychologist_id": scope_psychologist_id,
        "transactions": [_serialize_datetime_values(item) for item in enriched],
    }


@router.get("/mock/billing-catalog")
async def get_mock_billing_catalog():
    return {
        "notice": MOCK_PAYMENT_NOTICE,
        "default_plan_code": DEFAULT_PLAN_CODE,
        "plans": list_billing_catalog(),
    }


@router.get("/feature-access/resolve")
async def resolve_feature_access_finance(
    feature_code: str = Query(..., max_length=120),
    tenant_id: Optional[str] = None,
    at: Optional[str] = None,
    user: Dict = Security(get_current_user),
):
    scope_psychologist_id = resolve_finance_scope_for_user(user, tenant_id)
    resolved_at = _coerce_datetime(at) or datetime.now(timezone.utc)
    raw_psychologist = _get_psychologist_raw(scope_psychologist_id)
    subscription = raw_psychologist.get("subscription") if isinstance(raw_psychologist.get("subscription"), dict) else {}
    plan = apply_plan_defaults(subscription, as_of=resolved_at)
    result = _resolve_feature_access_with_plan(
        user_id=scope_psychologist_id,
        tenant_id=scope_psychologist_id,
        feature_code=feature_code,
        plan=plan,
        at=resolved_at,
    )
    return {
        "as_of": resolved_at.isoformat(),
        "feature_code": feature_code,
        **result,
    }


@router.get("/mock/transactions/{transaction_id}/verify")
async def verify_mock_transaction(
    transaction_id: str,
    psychologist_id: Optional[str] = None,
    user: Dict = Security(get_current_user),
):
    scope_psychologist_id = resolve_finance_scope_for_user(user, psychologist_id)
    transaction = get_mock_payment_transaction(transaction_id)
    if not transaction:
        raise HTTPException(status_code=404, detail="Transação mock não encontrada.")
    owner_psychologist_id = str(transaction.get("psychologist_id") or "").strip()
    if owner_psychologist_id != scope_psychologist_id:
        raise HTTPException(status_code=403, detail="Sem permissão para acessar esta transação.")
    integrity = verify_mock_payment_transaction(transaction)
    return {
        "notice": MOCK_PAYMENT_NOTICE,
        "transaction_id": transaction_id,
        "psychologist_id": scope_psychologist_id,
        "integrity": integrity,
    }


@router.post("/mock/subscription/set-plan")
async def set_mock_subscription_plan(
    payload: MockSubscriptionPlanPayload,
    psychologist_id: str = Depends(get_psychologist_id),
):
    requested_plan_code = str(payload.plan_code or "").strip().lower()
    catalog = list_billing_catalog()
    if requested_plan_code not in catalog:
        available_codes = ", ".join(sorted(catalog.keys()))
        raise HTTPException(status_code=400, detail=f"Plano inválido. Opções disponíveis: {available_codes}.")

    raw_psychologist = _get_psychologist_raw(psychologist_id)
    current_subscription = raw_psychologist.get("subscription") if isinstance(raw_psychologist.get("subscription"), dict) else {}
    target_plan = catalog[requested_plan_code]
    base = apply_plan_defaults(
        {
            **current_subscription,
            "platform_plan_code": requested_plan_code,
            "plan_name": target_plan.get("plan_name"),
            "amount": target_plan.get("subscription_amount"),
            "billing_cycle": target_plan.get("billing_cycle"),
            "currency": target_plan.get("currency"),
            "payment_mode": target_plan.get("payment_mode"),
            "payment_fee_included": target_plan.get("payment_fee_included"),
            "checkout_fee_percent": target_plan.get("checkout_fee_percent"),
            "included_tokens_monthly": target_plan.get("included_tokens_monthly"),
            "token_overage_unit_price": target_plan.get("token_overage_unit_price"),
            "accountant_payout_fee_percent": target_plan.get("accountant_payout_fee_percent"),
            "ai_feature_prices": target_plan.get("ai_feature_prices"),
        }
    )
    next_status = "trialing" if requested_plan_code == "free" else "active"
    now = datetime.now(timezone.utc)
    next_subscription = {
        **base,
        "platform_plan_code": requested_plan_code,
        "status": next_status,
        "started_at": current_subscription.get("started_at") or now.isoformat(),
        "next_billing_date": (now + timedelta(days=30)).isoformat(),
    }
    supabase = get_supabase_client()
    supabase.table("psychologists").update({"subscription": next_subscription}).eq("id", psychologist_id).execute()

    return {
        "message": "Plano mock atualizado com sucesso.",
        "notice": MOCK_PAYMENT_NOTICE,
        "subscription": _serialize_datetime_values(next_subscription),
    }


@router.post("/mock/subscription/pay")
async def run_mock_subscription_payment(
    payload: MockSubscriptionPaymentPayload,
    psychologist_id: str = Depends(get_psychologist_id),
):
    raw_psychologist = _get_psychologist_raw(psychologist_id)
    subscription = raw_psychologist.get("subscription") if isinstance(raw_psychologist.get("subscription"), dict) else {}
    effective_subscription = apply_plan_defaults(subscription)
    psychologist_name = str(raw_psychologist.get("name") or "Psicólogo").strip() or "Psicólogo"

    current_amount = _normalize_money(effective_subscription.get("amount"), 0.0)
    requested_amount = _normalize_money(payload.amount, current_amount) if payload.amount is not None else current_amount
    amount = requested_amount if requested_amount >= 0 else 0.0
    currency = str(payload.currency or effective_subscription.get("currency") or "BRL").strip().upper() or "BRL"
    plan_name = str(effective_subscription.get("plan_name") or "Plano Professional").strip() or "Plano Professional"
    plan_code = str(effective_subscription.get("platform_plan_code") or "pro").strip().lower() or "pro"
    billing_cycle = str(effective_subscription.get("billing_cycle") or "monthly").strip().lower()
    normalized_cycle = "yearly" if billing_cycle == "yearly" else "monthly"

    transaction = create_mock_payment_transaction(
        psychologist_id=psychologist_id,
        flow_type="psychologist_subscription",
        amount=amount,
        currency=currency,
        payer=MockParty(
            entity_type="psychologist",
            entity_id=psychologist_id,
            display_name=psychologist_name,
        ),
        payee=MockParty(
            entity_type="platform",
            entity_id="psicosecretary",
            display_name="PsicoSecretary Plataforma",
        ),
        description=payload.description or f"Assinatura SaaS ({plan_name}) em modo de teste",
        fee_percent=0.0,
        metadata={
            "plan_name": plan_name,
            "plan_code": plan_code,
            "billing_cycle": normalized_cycle,
            "charge_type": "subscription",
            "test_mode": True,
        },
        reference_key=f"subscription:{psychologist_id}:{datetime.now(timezone.utc).isoformat()}",
        force_status="succeeded" if amount <= 0 else None,
    )

    now = datetime.now(timezone.utc)
    next_cycle_days = 365 if normalized_cycle == "yearly" else 30
    updated_subscription = apply_plan_defaults({
        **effective_subscription,
        "plan_name": plan_name,
        "platform_plan_code": plan_code,
        "status": (
            "trialing"
            if amount <= 0
            else ("active" if transaction.get("status") == "succeeded" else "past_due")
        ),
        "billing_cycle": normalized_cycle,
        "amount": amount,
        "currency": currency,
        "started_at": effective_subscription.get("started_at") or now.isoformat(),
        "next_billing_date": (now + timedelta(days=next_cycle_days)).isoformat(),
        "cancel_at_period_end": False,
        "customer_portal_url": None,
    })
    supabase = get_supabase_client()
    supabase.table("psychologists").update({"subscription": updated_subscription}).eq("id", psychologist_id).execute()

    _create_mock_expense_record(
        psychologist_id=psychologist_id,
        amount=amount,
        description=f"Assinatura da plataforma ({plan_name}) - modo teste",
        transaction=transaction,
    )

    return {
        "message": "Pagamento de assinatura simulado no backend.",
        "notice": MOCK_PAYMENT_NOTICE,
        "plan_code": plan_code,
        "transaction": _serialize_datetime_values(transaction),
        "subscription": _serialize_datetime_values(updated_subscription),
    }


@router.post("/mock/token-overage/charge")
async def run_mock_token_overage_charge(
    payload: MockTokenOveragePayload,
    psychologist_id: str = Depends(get_psychologist_id),
):
    raw_psychologist = _get_psychologist_raw(psychologist_id)
    subscription = raw_psychologist.get("subscription") if isinstance(raw_psychologist.get("subscription"), dict) else {}
    effective_subscription = apply_plan_defaults(subscription)
    plan_code = str(effective_subscription.get("platform_plan_code") or "pro").strip().lower() or "pro"

    feature_check = _resolve_feature_access_with_plan(
        user_id=psychologist_id,
        tenant_id=psychologist_id,
        feature_code="token_overage",
        plan=effective_subscription,
        at=datetime.now(timezone.utc),
    )
    if not feature_check.get("allowed"):
        raise HTTPException(status_code=403, detail="Funcionalidade de excedente de tokens não habilitada.")

    used_tokens = max(int(payload.used_tokens or 0), 0)
    included_tokens = max(
        int(
            payload.included_tokens
            if payload.included_tokens is not None
            else effective_subscription.get("included_tokens_monthly", 0)
        ),
        0,
    )
    overage_tokens = max(used_tokens - included_tokens, 0)
    unit_price = _normalize_money(
        payload.unit_price if payload.unit_price is not None else effective_subscription.get("token_overage_unit_price"),
        0.0,
    )
    amount = round(overage_tokens * unit_price, 2)

    if amount <= 0:
        return {
            "message": "Sem cobrança: não houve excedente de tokens para este período.",
            "notice": MOCK_PAYMENT_NOTICE,
            "plan_code": plan_code,
            "included_tokens": included_tokens,
            "unit_price": unit_price,
            "overage_tokens": overage_tokens,
            "transaction": None,
        }

    psychologist_name = str(raw_psychologist.get("name") or "Psicólogo").strip() or "Psicólogo"

    transaction = create_mock_payment_transaction(
        psychologist_id=psychologist_id,
        flow_type="psychologist_token_overage",
        amount=amount,
        currency="BRL",
        payer=MockParty(
            entity_type="psychologist",
            entity_id=psychologist_id,
            display_name=psychologist_name,
        ),
        payee=MockParty(
            entity_type="platform",
            entity_id="psicosecretary",
            display_name="PsicoSecretary Plataforma",
        ),
        description=payload.description or "Cobrança de excedente de tokens (modo teste)",
        fee_percent=0.0,
        metadata={
            "used_tokens": used_tokens,
            "included_tokens": included_tokens,
            "overage_tokens": overage_tokens,
            "unit_price": unit_price,
            "plan_code": plan_code,
            "charge_type": "token_overage",
            "test_mode": True,
        },
        reference_key=f"token-overage:{psychologist_id}:{datetime.now(timezone.utc).isoformat()}",
    )

    _create_mock_expense_record(
        psychologist_id=psychologist_id,
        amount=amount,
        description="Excedente de tokens de IA - modo teste",
        transaction=transaction,
    )

    return {
        "message": "Cobrança de excedente simulada com sucesso.",
        "notice": MOCK_PAYMENT_NOTICE,
        "plan_code": plan_code,
        "included_tokens": included_tokens,
        "unit_price": unit_price,
        "overage_tokens": overage_tokens,
        "transaction": _serialize_datetime_values(transaction),
    }


@router.post("/mock/ai-feature/charge")
async def run_mock_ai_feature_charge(
    payload: MockAIFeaturePayload,
    psychologist_id: str = Depends(get_psychologist_id),
):
    raw_psychologist = _get_psychologist_raw(psychologist_id)
    subscription = raw_psychologist.get("subscription") if isinstance(raw_psychologist.get("subscription"), dict) else {}
    effective_subscription = apply_plan_defaults(subscription)
    plan_code = str(effective_subscription.get("platform_plan_code") or "pro").strip().lower() or "pro"

    feature_check = _resolve_feature_access_with_plan(
        user_id=psychologist_id,
        tenant_id=psychologist_id,
        feature_code=feature_code,
        plan=effective_subscription,
        at=datetime.now(timezone.utc),
    )
    if not feature_check.get("allowed"):
        raise HTTPException(status_code=403, detail=f"Funcionalidade {feature_code} não habilitada para este plano.")

    feature_code = (payload.feature_code or "").strip() or "ai_feature"
    quantity = max(float(payload.quantity or 0.0), 0.0)
    resolved_unit_price = (
        payload.unit_price
        if payload.unit_price is not None
        else get_ai_feature_price(effective_subscription, feature_code)
    )
    unit_price = _normalize_money(resolved_unit_price, 0.0)
    amount = round(quantity * unit_price, 2)
    if amount <= 0 and payload.unit_price is None:
        return {
            "message": "Sem cobrança: funcionalidade coberta pelo pacote atual.",
            "notice": MOCK_PAYMENT_NOTICE,
            "plan_code": plan_code,
            "feature_code": feature_code,
            "unit_price": unit_price,
            "transaction": None,
        }
    if amount <= 0:
        raise HTTPException(status_code=400, detail="Valor de cobrança inválido para funcionalidade de IA.")

    psychologist_name = str(raw_psychologist.get("name") or "Psicólogo").strip() or "Psicólogo"

    transaction = create_mock_payment_transaction(
        psychologist_id=psychologist_id,
        flow_type="psychologist_ai_feature",
        amount=amount,
        currency="BRL",
        payer=MockParty(
            entity_type="psychologist",
            entity_id=psychologist_id,
            display_name=psychologist_name,
        ),
        payee=MockParty(
            entity_type="platform",
            entity_id="psicosecretary",
            display_name="PsicoSecretary Plataforma",
        ),
        description=payload.description or f"Uso de funcionalidade IA avançada ({feature_code}) - modo teste",
        fee_percent=0.0,
        metadata={
            "feature_code": feature_code,
            "quantity": quantity,
            "unit_price": unit_price,
            "plan_code": plan_code,
            "charge_type": "ai_feature",
            "test_mode": True,
        },
        reference_key=f"ai-feature:{psychologist_id}:{feature_code}:{datetime.now(timezone.utc).isoformat()}",
    )

    _create_mock_expense_record(
        psychologist_id=psychologist_id,
        amount=amount,
        description=f"Funcionalidade de IA avançada ({feature_code}) - modo teste",
        transaction=transaction,
    )

    return {
        "message": "Cobrança de IA avançada simulada com sucesso.",
        "notice": MOCK_PAYMENT_NOTICE,
        "plan_code": plan_code,
        "feature_code": feature_code,
        "unit_price": unit_price,
        "transaction": _serialize_datetime_values(transaction),
    }


@router.post("/mock/accountant/pay")
async def run_mock_accountant_payment(
    payload: MockAccountantPaymentPayload,
    psychologist_id: str = Depends(get_psychologist_id),
):
    amount = _normalize_money(payload.amount, 0.0)
    if amount <= 0:
        raise HTTPException(status_code=400, detail="Valor deve ser maior que zero.")

    raw_psychologist = _get_psychologist_raw(psychologist_id)
    subscription = raw_psychologist.get("subscription") if isinstance(raw_psychologist.get("subscription"), dict) else {}
    effective_subscription = apply_plan_defaults(subscription)
    plan_code = str(effective_subscription.get("platform_plan_code") or "pro").strip().lower() or "pro"
    psychologist_name = str(raw_psychologist.get("name") or "Psicólogo").strip() or "Psicólogo"
    accountant_id = (payload.accountant_id or "").strip()
    if not accountant_id:
        raise HTTPException(status_code=400, detail="accountant_id é obrigatório.")

    feature_check = _resolve_feature_access_with_plan(
        user_id=psychologist_id,
        tenant_id=psychologist_id,
        feature_code="accountant_payout",
        plan=effective_subscription,
        at=datetime.now(timezone.utc),
    )
    if not feature_check.get("allowed"):
        raise HTTPException(status_code=403, detail="Funcionalidade de pagamento a contador não habilitada.")

    default_fee_percent = effective_subscription.get("accountant_payout_fee_percent")
    fee_percent = _normalize_money(
        payload.fee_percent if payload.fee_percent is not None else default_fee_percent,
        0.0,
    )
    if fee_percent < 0:
        fee_percent = 0.0
    if fee_percent > 100:
        fee_percent = 100.0

    description = payload.description or "Pagamento de serviço contábil via plataforma (modo teste)"
    transaction = create_mock_payment_transaction(
        psychologist_id=psychologist_id,
        flow_type="psychologist_to_accountant",
        amount=amount,
        currency="BRL",
        payer=MockParty(
            entity_type="psychologist",
            entity_id=psychologist_id,
            display_name=psychologist_name,
        ),
        payee=MockParty(
            entity_type="accountant",
            entity_id=accountant_id,
            display_name=f"Contador {accountant_id[:8]}",
        ),
        description=description,
        fee_percent=fee_percent,
        metadata={
            "accountant_id": accountant_id,
            "plan_code": plan_code,
            "charge_type": "accounting_service",
            "settlement_flow": "platform_split_then_payout",
            "test_mode": True,
        },
        reference_key=f"accountant-payment:{psychologist_id}:{accountant_id}:{datetime.now(timezone.utc).isoformat()}",
    )

    _create_mock_expense_record(
        psychologist_id=psychologist_id,
        amount=amount,
        description="Serviço contábil pago via plataforma - modo teste",
        transaction=transaction,
    )

    return {
        "message": "Pagamento ao contador simulado com sucesso.",
        "notice": MOCK_PAYMENT_NOTICE,
        "plan_code": plan_code,
        "split": {
            "gross_amount": transaction.get("amount"),
            "platform_fee_amount": transaction.get("platform_fee_amount"),
            "accountant_net_amount": transaction.get("net_amount"),
        },
        "transaction": _serialize_datetime_values(transaction),
    }

@router.get("/patient-balance/{patient_id}", response_model=Optional[PatientBalance])
async def get_patient_balance(patient_id: str, psychologist_id: str = Depends(get_psychologist_id)):
    supabase = get_supabase_client()
    result = supabase.table("patient_balances").select("*").eq("psychologist_id", psychologist_id).eq("patient_id", patient_id).execute()
    if result.data:
        return _pg_patient_balance(result.data[0])
    return None

@router.post("/patient-balance", response_model=str)
async def update_patient_balance(balance_in: PatientBalance, psychologist_id: str = Depends(get_psychologist_id)):
    balance_in.psychologist_id = psychologist_id
    supabase = get_supabase_client()
    # Check if exists
    result = supabase.table("patient_balances").select("id").eq("psychologist_id", psychologist_id).eq("patient_id", balance_in.patient_id).execute()
    if result.data:
        existing_id = result.data[0]["id"]
        supabase.table("patient_balances").update(_pg_patient_balance_update(balance_in)).eq("id", existing_id).eq("psychologist_id", psychologist_id).execute()
        return str(existing_id)
    else:
        pg_data = _pg_patient_balance_insert(balance_in)
        insert_result = supabase.table("patient_balances").insert(pg_data).execute()
        if insert_result.data:
            return str(insert_result.data[0]["id"])
        raise HTTPException(status_code=500, detail="Failed to create patient balance")

@router.get("/export-accountant")
async def export_accountant(month: int, year: int, psychologist_id: str = Depends(get_psychologist_id)):
    """
    Generates a consolidated report for the accountant.
    """
    _, last_day = calendar.monthrange(year, month)
    start_date = datetime(year, month, 1)
    end_date = datetime(year, month, last_day, 23, 59, 59)
    
    supabase = get_supabase_client()
    result = supabase.table("financial_records").select("*").eq("psychologist_id", psychologist_id)\
        .gte("due_date", start_date.isoformat())\
        .lte("due_date", end_date.isoformat())\
        .execute()
    records = [_pg_financial_record(item) for item in (result.data or [])]

    summary = {
        "period": f"{month}/{year}",
        "total_revenue": sum(r.amount for r in records if r.type == FinancialRecordType.REVENUE),
        "total_expense": sum(r.amount for r in records if r.type == FinancialRecordType.EXPENSE),
        "item_count": len(records),
        "records": [r.model_dump() for r in records]
    }
    
    return summary


@router.get("/accountant/dashboard")
async def get_accountant_dashboard(
    month: Optional[int] = None,
    year: Optional[int] = None,
    psychologist_id: Optional[str] = None,
    user: Dict = Security(get_current_user),
):
    roles = get_roles_for_user(user)
    if "accountant" not in roles and "owner" not in roles:
        raise HTTPException(status_code=403, detail="Acesso permitido apenas para contador ou admin.")

    now = datetime.now(timezone.utc)
    selected_month = month or now.month
    selected_year = year or now.year
    _validate_period(selected_month, selected_year)

    scope_psychologist_id = resolve_finance_scope_for_user(user, psychologist_id)
    data = _build_accountant_payload(scope_psychologist_id, selected_month, selected_year)
    return data


@router.get("/accountant/portfolio")
async def get_accountant_portfolio(
    month: Optional[int] = None,
    year: Optional[int] = None,
    psychologist_id: Optional[str] = None,
    user: Dict = Security(get_current_user),
):
    roles = get_roles_for_user(user)
    if "accountant" not in roles and "owner" not in roles:
        raise HTTPException(status_code=403, detail="Acesso permitido apenas para contador ou admin.")

    now = datetime.now(timezone.utc)
    selected_month = month or now.month
    selected_year = year or now.year
    _validate_period(selected_month, selected_year)

    if psychologist_id:
        # Forces scope validation before returning a filtered portfolio item.
        resolve_finance_scope_for_user(user, psychologist_id)

    return _build_accountant_portfolio_payload(user, selected_month, selected_year, psychologist_id)


@router.get("/accountant/settlement")
async def get_accountant_settlement(
    month: Optional[int] = None,
    year: Optional[int] = None,
    user: Dict = Security(get_current_user),
):
    roles = get_roles_for_user(user)
    if "accountant" not in roles and "owner" not in roles:
        raise HTTPException(status_code=403, detail="Acesso permitido apenas para contador ou admin.")

    now = datetime.now(timezone.utc)
    selected_month = month or now.month
    selected_year = year or now.year
    _validate_period(selected_month, selected_year)

    portfolio = _build_accountant_portfolio_payload(user, selected_month, selected_year)
    summary = portfolio.get("summary") or {}
    return {
        "scope": {"month": selected_month, "year": selected_year},
        "totals": {
            "gross": float(summary.get("gross") or 0.0),
            "cost": float(summary.get("cost") or 0.0),
            "net": float(summary.get("net") or 0.0),
            "payout": float(summary.get("payout") or 0.0),
            "charge": float(summary.get("charge") or 0.0),
            "additional_total": float(summary.get("additional_total") or 0.0),
        },
        "kpis": {
            "psychologists_count": int(summary.get("psychologists_count") or 0),
            "active_count": int(summary.get("active_count") or 0),
        },
        "relationships": portfolio.get("relationships") or [],
    }


@router.get("/accountant/export")
async def export_accountant_report(
    month: Optional[int] = None,
    year: Optional[int] = None,
    psychologist_id: Optional[str] = None,
    user: Dict = Security(get_current_user),
):
    roles = get_roles_for_user(user)
    if "accountant" not in roles and "owner" not in roles:
        raise HTTPException(status_code=403, detail="Acesso permitido apenas para contador ou admin.")

    now = datetime.now(timezone.utc)
    selected_month = month or now.month
    selected_year = year or now.year
    _validate_period(selected_month, selected_year)

    scope_psychologist_id = resolve_finance_scope_for_user(user, psychologist_id)
    report = _build_accountant_payload(scope_psychologist_id, selected_month, selected_year)
    report["generated_at"] = datetime.now(timezone.utc).isoformat()
    report["report_type"] = "monthly_accountant_report"
    return report


@router.post("/accountant/routines/close-month")
async def run_accountant_close_month(
    payload: AccountantMonthClosePayload,
    user: Dict = Security(get_current_user),
):
    roles = get_roles_for_user(user)
    if "accountant" not in roles and "owner" not in roles:
        raise HTTPException(status_code=403, detail="Acesso permitido apenas para contador ou admin.")

    _validate_period(payload.month, payload.year)
    scope_psychologist_id = resolve_finance_scope_for_user(user, payload.psychologist_id)
    report = _build_accountant_payload(scope_psychologist_id, payload.month, payload.year)

    closure_id = f"{scope_psychologist_id}_{payload.year}_{payload.month:02d}"
    closure_data = {
        "id": closure_id,
        "psychologist_id": scope_psychologist_id,
        "month": payload.month,
        "year": payload.year,
        "closed_at": datetime.now(timezone.utc),
        "closed_by": user.get("uid"),
        "totals": report["totals"],
        "pending_receivables": report["pending_receivables"],
        "created_at": datetime.now(timezone.utc),
        "updated_at": datetime.now(timezone.utc),
    }
    supabase = get_supabase_client()
    # upsert with on_conflict="id" handles both create and update.
    # No fallback insert needed — if upsert fails, let the error propagate
    # so the caller is informed of the failure.
    supabase.table("finance_month_closures").upsert(closure_data, on_conflict="id").execute()

    return {
        "message": "Fechamento mensal executado com sucesso.",
        "closure_id": closure_id,
        "checklist": [
            {
                "id": "reconcile_entries",
                "label": "Conferir lançamentos do período",
                "done": report["kpis"]["entries"] > 0,
            },
            {
                "id": "review_pending_receivables",
                "label": "Revisar pendências de recebimento",
                "done": report["pending_receivables"]["count"] == 0,
            },
            {
                "id": "issue_fiscal_documents",
                "label": "Validar documentos fiscais do mês",
                "done": report["kpis"]["documents"] > 0,
            },
        ],
        "summary": {
            "totals": report["totals"],
            "pending_receivables": report["pending_receivables"],
        },
    }

@router.get("/patient-statement/{patient_id}")
async def get_patient_statement(patient_id: str, psychologist_id: str = Depends(get_psychologist_id)):
    """
    Generates a detailed session and payment history for the patient.
    """
    supabase = get_supabase_client()

    # 1. Get Patient info
    pat_result = supabase.table("patients").select("*").eq("id", patient_id).eq("psychologist_id", psychologist_id).execute()
    if not pat_result.data:
        raise HTTPException(status_code=404, detail="Patient not found")
    patient = Patient(**pat_result.data[0])

    # 2. Get all appointments
    appt_result = supabase.table("appointments").select("*").eq("patient_id", patient_id).eq("psychologist_id", psychologist_id).execute()
    appts_raw = appt_result.data if appt_result.data else []
    appointments = [_pg_appointment(item) for item in appts_raw]

    # 3. Get all financial records
    fin_result = supabase.table("financial_records").select("*").eq("patient_id", patient_id).eq("psychologist_id", psychologist_id).eq("type", FinancialRecordType.REVENUE).execute()
    fin_raw = fin_result.data if fin_result.data else []
    records = [_pg_financial_record(item) for item in fin_raw]
    payment_transactions = list_mock_payment_transactions(
        psychologist_id=psychologist_id,
        patient_id=patient_id,
        limit=120,
    )
    payment_transactions_payload = []
    for tx in payment_transactions:
        enriched = dict(tx)
        enriched["integrity"] = verify_mock_payment_transaction(enriched)
        payment_transactions_payload.append(_serialize_datetime_values(enriched))
    
    return {
        "patient": {
            "name": patient.name,
            "cpf": patient.cpf
        },
        "appointments": sorted([a.model_dump() for a in appointments], key=lambda x: x['start_time'], reverse=True),
        "payments": sorted([r.model_dump() for r in records], key=lambda x: x['date'], reverse=True),
        "payment_transactions": payment_transactions_payload,
    }

@router.put("/records/{record_id}", response_model=bool)
async def update_record(record_id: str, record_in: FinancialRecord, psychologist_id: str = Depends(get_psychologist_id)):
    supabase = get_supabase_client()
    existing_result = supabase.table("financial_records").select("id,psychologist_id").eq("id", record_id).eq("psychologist_id", psychologist_id).execute()
    if not existing_result.data:
        raise HTTPException(status_code=404, detail="Record not found")
    record_in.psychologist_id = psychologist_id
    pg_data = _pg_financial_update(record_in)
    supabase.table("financial_records").update(pg_data).eq("id", record_id).eq("psychologist_id", psychologist_id).execute()
    return True

@router.delete("/records/{record_id}", response_model=bool)
async def delete_record(record_id: str, psychologist_id: str = Depends(get_psychologist_id)):
    supabase = get_supabase_client()
    existing_result = supabase.table("financial_records").select("id,psychologist_id").eq("id", record_id).eq("psychologist_id", psychologist_id).execute()
    if not existing_result.data:
        raise HTTPException(status_code=404, detail="Record not found")
    supabase.table("financial_records").delete().eq("id", record_id).eq("psychologist_id", psychologist_id).execute()
    return True

@router.get("/recurring-expenses", response_model=List[RecurringExpense])
async def list_recurring_expenses(psychologist_id: str = Depends(get_psychologist_id)):
    supabase = get_supabase_client()
    re_result = supabase.table("recurring_expenses").select("*").eq("psychologist_id", psychologist_id).execute()
    re_raw = re_result.data if re_result.data else []
    existing = [_pg_recurring_expense(item) for item in re_raw]
    if not existing:
        for template in RECURRING_EXPENSE_DEFAULTS:
            expense = RecurringExpense(
                psychologist_id=psychologist_id,
                preset_key=template.get("preset_key"),
                description=template["description"],
                enabled=True,
                type=template.get("type", RecurringExpenseType.FIXED),
                percentage_base=template.get("percentage_base", "faturamento"),
            )
            pg_expense = _pg_recurring_expense_insert(expense)
            supabase.table("recurring_expenses").insert(pg_expense).execute()
        re_result = supabase.table("recurring_expenses").select("*").eq("psychologist_id", psychologist_id).execute()
        existing = [_pg_recurring_expense(item) for item in (re_result.data or [])]
    as_of = datetime.now(timezone.utc)
    return [_normalize_recurring_expense_for_response(e, as_of) for e in existing]

@router.post("/recurring-expenses", response_model=str)
async def create_recurring_expense(expense_in: RecurringExpenseCreate, psychologist_id: str = Depends(get_psychologist_id)):
    now = datetime.now(timezone.utc)
    valid_from = _coerce_datetime(expense_in.value_valid_from) or now
    expense = RecurringExpense(
        psychologist_id=psychologist_id,
        description=expense_in.description,
        preset_key=expense_in.preset_key,
        enabled=expense_in.enabled,
        recurrence=expense_in.recurrence,
        due_day=expense_in.due_day,
        amount=expense_in.amount,
        type=expense_in.type,
        percentage=expense_in.percentage,
        percentage_base=expense_in.percentage_base,
    )
    if expense.type == RecurringExpenseType.FIXED and expense_in.amount is not None:
        expense.amount_history.append({"value": float(expense_in.amount or 0.0), "valid_from": valid_from})
        if valid_from <= now:
            expense.amount = float(expense_in.amount or 0.0)
    if expense.type == RecurringExpenseType.PERCENTAGE and expense_in.percentage is not None:
        expense.percentage_history.append({"value": float(expense_in.percentage or 0.0), "valid_from": valid_from})
        if valid_from <= now:
            expense.percentage = float(expense_in.percentage or 0.0)
    supabase = get_supabase_client()
    pg_expense = _pg_recurring_expense_insert(expense)
    result = supabase.table("recurring_expenses").insert(pg_expense).execute()
    if result.data:
        return str(result.data[0]["id"])
    raise HTTPException(status_code=500, detail="Failed to create recurring expense")

@router.put("/recurring-expenses/{expense_id}", response_model=bool)
async def update_recurring_expense(expense_id: str, expense_in: RecurringExpenseUpdate, psychologist_id: str = Depends(get_psychologist_id)):
    supabase = get_supabase_client()
    existing_result = supabase.table("recurring_expenses").select("*").eq("id", expense_id).eq("psychologist_id", psychologist_id).execute()
    if not existing_result.data:
        raise HTTPException(status_code=404, detail="Expense not found")
    existing = _pg_recurring_expense(existing_result.data[0])
    now = datetime.now(timezone.utc)
    valid_from = _coerce_datetime(expense_in.value_valid_from)

    if expense_in.description is not None:
        existing.description = expense_in.description
    if expense_in.enabled is not None:
        existing.enabled = expense_in.enabled
    if expense_in.recurrence is not None:
        existing.recurrence = expense_in.recurrence
    if expense_in.due_day is not None:
        existing.due_day = expense_in.due_day
    if expense_in.type is not None:
        existing.type = expense_in.type
    if expense_in.percentage_base is not None:
        existing.percentage_base = expense_in.percentage_base

    is_amount_change = expense_in.amount is not None and existing.type == RecurringExpenseType.FIXED
    is_percentage_change = expense_in.percentage is not None and existing.type == RecurringExpenseType.PERCENTAGE
    if (is_amount_change or is_percentage_change) and not valid_from:
        raise HTTPException(status_code=400, detail="value_valid_from is required when changing amount/percentage")
    is_valid_from_change_only = bool(valid_from) and not is_amount_change and not is_percentage_change

    if is_amount_change:
        existing.amount_history = _set_history_value_from(
            existing.amount_history or [],
            valid_from,
            float(expense_in.amount or 0.0),
        )
        existing.amount = _effective_from_history(existing.amount_history or [], existing.amount or 0.0, now)

    if is_percentage_change:
        existing.percentage_history = _set_history_value_from(
            existing.percentage_history or [],
            valid_from,
            float(expense_in.percentage or 0.0),
        )
        existing.percentage = _effective_from_history(
            existing.percentage_history or [],
            float(existing.percentage or 0.0),
            now,
        )

    if is_valid_from_change_only and existing.type == RecurringExpenseType.FIXED:
        history = existing.amount_history or []
        latest_index = _latest_history_index(history)
        if latest_index is None:
            current_amount = float(existing.amount or 0.0)
            if current_amount > 0:
                history.append({"value": current_amount, "valid_from": valid_from})
        else:
            point = history[latest_index]
            if isinstance(point, dict):
                point["valid_from"] = valid_from
            else:
                point.valid_from = valid_from
        existing.amount_history = history
        existing.amount = _effective_from_history(existing.amount_history or [], existing.amount or 0.0, now)

    if is_valid_from_change_only and existing.type == RecurringExpenseType.PERCENTAGE:
        history = existing.percentage_history or []
        latest_index = _latest_history_index(history)
        if latest_index is None:
            current_percentage = float(existing.percentage or 0.0)
            if current_percentage > 0:
                history.append({"value": current_percentage, "valid_from": valid_from})
        else:
            point = history[latest_index]
            if isinstance(point, dict):
                point["valid_from"] = valid_from
            else:
                point.valid_from = valid_from
        existing.percentage_history = history
        existing.percentage = _effective_from_history(
            existing.percentage_history or [],
            float(existing.percentage or 0.0),
            now,
        )

    existing.updated_at = datetime.now(timezone.utc)
    supabase_update = get_supabase_client()
    supabase_update.table("recurring_expenses").update(_pg_recurring_expense_insert(existing)).eq("id", expense_id).eq("psychologist_id", psychologist_id).execute()
    return True

@router.delete("/recurring-expenses/{expense_id}", response_model=bool)
async def delete_recurring_expense(expense_id: str, psychologist_id: str = Depends(get_psychologist_id)):
    supabase = get_supabase_client()
    existing_result = supabase.table("recurring_expenses").select("id,psychologist_id").eq("id", expense_id).eq("psychologist_id", psychologist_id).execute()
    if not existing_result.data:
        raise HTTPException(status_code=404, detail="Expense not found")
    supabase.table("recurring_expenses").delete().eq("id", expense_id).eq("psychologist_id", psychologist_id).execute()
    return True
