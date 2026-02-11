from fastapi import APIRouter, HTTPException, Depends, Security
from app.services.firebase import firebase_service
from app.services.auth import get_psychologist_id, get_current_user, resolve_finance_scope_for_user, get_roles_for_user
from app.models.schemas import (
    FinancialRecord, RecurringExpense, Patient, Appointment, 
    FinancialRecordType, RecurringExpenseType, AppointmentStatus,
    RecurringExpenseCreate, FinancialRecordCreate, PatientBalance
)
from typing import List, Dict, Optional
from datetime import datetime, timedelta, timezone
from pydantic import BaseModel
import calendar
from google.cloud.firestore_v1.base_query import FieldFilter

router = APIRouter(prefix="/finance", tags=["finance"])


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
    if isinstance(value, str):
        try:
            parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
            if parsed.tzinfo is not None:
                return parsed.astimezone(timezone.utc).replace(tzinfo=None)
            return parsed
        except Exception:
            return None
    return None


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
    docs = firebase_service.db.collection("fiscal_documents").where(
        filter=FieldFilter("psychologist_id", "==", psychologist_id)
    ).stream()

    results: List[Dict] = []
    for doc in docs:
        data = doc.to_dict() or {}
        issued_at = _coerce_datetime(data.get("issued_at") or data.get("created_at") or data.get("updated_at"))
        if issued_at and not (start_date <= issued_at <= end_date):
            continue

        results.append({
            "id": data.get("id") or doc.id,
            "type": data.get("type") or "nf",
            "number": data.get("number"),
            "issued_at": issued_at.isoformat() if issued_at else None,
            "status": data.get("status") or "available",
            "amount": float(data.get("amount") or 0.0),
            "url": data.get("url"),
        })

    return sorted(results, key=lambda d: d.get("issued_at") or "", reverse=True)


def _calculate_pending_receivables(psychologist_id: str, start_date: datetime, end_date: datetime) -> Dict:
    app_filters = [
        ("psychologist_id", "==", psychologist_id),
        ("start_time", ">=", start_date),
        ("start_time", "<=", end_date),
    ]
    appointments = firebase_service.list("appointments", Appointment, filters=app_filters)

    pending = []
    for app in appointments:
        status = (app.status or "").lower()
        if status in {AppointmentStatus.PAID, AppointmentStatus.CANCELED}:
            continue
        pending.append(app)

    return {
        "count": len(pending),
        "amount": sum(float(app.amount or 0.0) for app in pending),
    }


def _build_accountant_payload(psychologist_id: str, month: int, year: int) -> Dict:
    start_date, end_date = _period_bounds(month, year)
    filters = [
        ("psychologist_id", "==", psychologist_id),
        ("date", ">=", start_date),
        ("date", "<=", end_date),
    ]
    records = firebase_service.list("financial_records", FinancialRecord, filters=filters)
    entries = _build_accountant_entries(records)
    total_revenue = sum(r.amount for r in records if r.type == FinancialRecordType.REVENUE)
    total_expense = sum(r.amount for r in records if r.type == FinancialRecordType.EXPENSE)
    pending_receivables = _calculate_pending_receivables(psychologist_id, start_date, end_date)
    documents = _list_fiscal_documents(psychologist_id, start_date, end_date)
    counterparties = len({entry["counterparty_ref"] for entry in entries if entry["counterparty_ref"]})

    closure_id = f"{psychologist_id}_{year}_{month:02d}"
    closure_doc = firebase_service.db.collection("finance_month_closures").document(closure_id).get()
    closure_data = closure_doc.to_dict() if closure_doc.exists else None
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

@router.get("/dashboard")
async def get_dashboard(psychologist_id: str = Depends(get_psychologist_id)):
    """
    Calculates financial history and forecast for the current month.
    """
    try:
        now = datetime.utcnow()
        year = now.year
        month = now.month
        
        # Get last day of month
        _, last_day = calendar.monthrange(year, month)
        start_of_month = datetime(year, month, 1)
        end_of_month = datetime(year, month, last_day, 23, 59, 59)

        # 1. Fetch all records for the last 6 months
        six_months_ago = now.replace(day=1) - timedelta(days=180)
        all_filters = [
            ("psychologist_id", "==", psychologist_id),
            ("date", ">=", six_months_ago)
        ]
        
        all_records = firebase_service.list("financial_records", FinancialRecord, filters=all_filters)
        
        # Ensure all records have valid datetime objects for sorting/filtering
        valid_records = []
        for r in all_records:
            if isinstance(r.date, str):
                try:
                    r.date = datetime.fromisoformat(r.date.replace("Z", "+00:00"))
                except:
                    continue
            valid_records.append(r)
        
        all_records = valid_records

        # 2. Calculate Realized for current month
        records = [r for r in all_records if start_of_month <= r.date <= end_of_month]
        total_realized_revenue = sum(r.amount for r in records if r.type == FinancialRecordType.REVENUE)
        total_realized_expense = sum(r.amount for r in records if r.type == FinancialRecordType.EXPENSE)

        # 3. Fetch Patients for Forecast
        patient_filters = [("psychologist_id", "==", psychologist_id)]
        patients = firebase_service.list("patients", Patient, filters=patient_filters)
        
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

        # 4. Calculate Forecasted Expenses
        expense_filters = [("psychologist_id", "==", psychologist_id)]
        recurring_expenses = firebase_service.list("recurring_expenses", RecurringExpense, filters=expense_filters)
        
        forecasted_expense = 0.0
        for re in recurring_expenses:
            if re.type == RecurringExpenseType.FIXED:
                forecasted_expense += re.amount
            elif re.type == RecurringExpenseType.PERCENTAGE and re.percentage:
                forecasted_expense += (forecasted_revenue * (re.percentage / 100))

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
            t_expense = sum(r.amount for r in t_records if r.type == FinancialRecordType.EXPENSE)
            
            trend.append({
                "month": calendar.month_name[t_month][:3],
                "revenue": t_revenue,
                "expense": t_expense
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
                "balance": forecasted_revenue - forecasted_expense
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

@router.get("/records", response_model=List[FinancialRecord])
async def list_records(patient_id: Optional[str] = None, psychologist_id: str = Depends(get_psychologist_id)):
    filters = [("psychologist_id", "==", psychologist_id)]
    if patient_id:
        filters.append(("patient_id", "==", patient_id))
    return firebase_service.list("financial_records", FinancialRecord, filters=filters)

@router.post("/records", response_model=str)
async def create_record(record_in: FinancialRecordCreate, psychologist_id: str = Depends(get_psychologist_id)):
    record = FinancialRecord(
        psychologist_id=psychologist_id,
        patient_id=record_in.patient_id,
        appointment_id=record_in.appointment_id,
        amount=record_in.amount,
        description=record_in.description,
        date=record_in.date or datetime.utcnow(),
        type=record_in.type
    )
    record_id = firebase_service.create("financial_records", record, user_id=psychologist_id)
    
    # If linked to an appointment, mark appointment as paid
    if record_in.appointment_id:
        appointment = firebase_service.get("appointments", record_in.appointment_id, Appointment)
        if appointment and appointment.psychologist_id == psychologist_id:
            appointment.status = AppointmentStatus.PAID
            appointment.payment_confirmed = True
            firebase_service.update("appointments", record_in.appointment_id, appointment, user_id=psychologist_id)
            
    return record_id

@router.get("/patient-balance/{patient_id}", response_model=Optional[PatientBalance])
async def get_patient_balance(patient_id: str, psychologist_id: str = Depends(get_psychologist_id)):
    filters = [
        ("psychologist_id", "==", psychologist_id),
        ("patient_id", "==", patient_id)
    ]
    balances = firebase_service.list("patient_balances", PatientBalance, filters=filters)
    return balances[0] if balances else None

@router.post("/patient-balance", response_model=str)
async def update_patient_balance(balance_in: PatientBalance, psychologist_id: str = Depends(get_psychologist_id)):
    balance_in.psychologist_id = psychologist_id
    # Check if exists
    filters = [
        ("psychologist_id", "==", psychologist_id),
        ("patient_id", "==", balance_in.patient_id)
    ]
    existing = firebase_service.list("patient_balances", PatientBalance, filters=filters)
    if existing:
        firebase_service.update("patient_balances", existing[0].id, balance_in, user_id=psychologist_id)
        return existing[0].id
    else:
        return firebase_service.create("patient_balances", balance_in, user_id=psychologist_id)

@router.get("/export-accountant")
async def export_accountant(month: int, year: int, psychologist_id: str = Depends(get_psychologist_id)):
    """
    Generates a consolidated report for the accountant.
    """
    _, last_day = calendar.monthrange(year, month)
    start_date = datetime(year, month, 1)
    end_date = datetime(year, month, last_day, 23, 59, 59)
    
    filters = [
        ("psychologist_id", "==", psychologist_id),
        ("date", ">=", start_date),
        ("date", "<=", end_date)
    ]
    
    records = firebase_service.list("financial_records", FinancialRecord, filters=filters)
    
    summary = {
        "period": f"{month}/{year}",
        "total_revenue": sum(r.amount for r in records if r.type == FinancialRecordType.REVENUE),
        "total_expense": sum(r.amount for r in records if r.type == FinancialRecordType.EXPENSE),
        "item_count": len(records),
        "records": [r.dict() for r in records]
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

    now = datetime.utcnow()
    selected_month = month or now.month
    selected_year = year or now.year
    _validate_period(selected_month, selected_year)

    scope_psychologist_id = resolve_finance_scope_for_user(user, psychologist_id)
    data = _build_accountant_payload(scope_psychologist_id, selected_month, selected_year)
    return data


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

    now = datetime.utcnow()
    selected_month = month or now.month
    selected_year = year or now.year
    _validate_period(selected_month, selected_year)

    scope_psychologist_id = resolve_finance_scope_for_user(user, psychologist_id)
    report = _build_accountant_payload(scope_psychologist_id, selected_month, selected_year)
    report["generated_at"] = datetime.utcnow().isoformat()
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
        "closed_at": datetime.utcnow(),
        "closed_by": user.get("uid"),
        "totals": report["totals"],
        "pending_receivables": report["pending_receivables"],
        "created_at": datetime.utcnow(),
        "updated_at": datetime.utcnow(),
    }
    firebase_service.db.collection("finance_month_closures").document(closure_id).set(closure_data, merge=True)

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
    # 1. Get Patient info
    patient = firebase_service.get("patients", patient_id, Patient)
    if not patient or patient.psychologist_id != psychologist_id:
        raise HTTPException(status_code=404, detail="Patient not found")
        
    # 2. Get all appointments
    app_filters = [
        ("patient_id", "==", patient_id),
        ("psychologist_id", "==", psychologist_id)
    ]
    appointments = firebase_service.list("appointments", Appointment, filters=app_filters)
    
    # 3. Get all financial records
    fin_filters = [
        ("patient_id", "==", patient_id),
        ("psychologist_id", "==", psychologist_id),
        ("type", "==", FinancialRecordType.REVENUE)
    ]
    records = firebase_service.list("financial_records", FinancialRecord, filters=fin_filters)
    
    return {
        "patient": {
            "name": patient.name,
            "cpf": patient.cpf
        },
        "appointments": sorted([a.dict() for a in appointments], key=lambda x: x['start_time'], reverse=True),
        "payments": sorted([r.dict() for r in records], key=lambda x: x['date'], reverse=True)
    }

@router.put("/records/{record_id}", response_model=bool)
async def update_record(record_id: str, record_in: FinancialRecord, psychologist_id: str = Depends(get_psychologist_id)):
    existing = firebase_service.get("financial_records", record_id, FinancialRecord)
    if not existing or existing.psychologist_id != psychologist_id:
        raise HTTPException(status_code=404, detail="Record not found")
    record_in.psychologist_id = psychologist_id
    firebase_service.update("financial_records", record_id, record_in, user_id=psychologist_id)
    return True

@router.delete("/records/{record_id}", response_model=bool)
async def delete_record(record_id: str, psychologist_id: str = Depends(get_psychologist_id)):
    existing = firebase_service.get("financial_records", record_id, FinancialRecord)
    if not existing or existing.psychologist_id != psychologist_id:
        raise HTTPException(status_code=404, detail="Record not found")
    firebase_service.delete("financial_records", record_id, user_id=psychologist_id)
    return True

@router.get("/recurring-expenses", response_model=List[RecurringExpense])
async def list_recurring_expenses(psychologist_id: str = Depends(get_psychologist_id)):
    filters = [("psychologist_id", "==", psychologist_id)]
    return firebase_service.list("recurring_expenses", RecurringExpense, filters=filters)

@router.post("/recurring-expenses", response_model=str)
async def create_recurring_expense(expense_in: RecurringExpenseCreate, psychologist_id: str = Depends(get_psychologist_id)):
    expense = RecurringExpense(
        psychologist_id=psychologist_id,
        description=expense_in.description,
        amount=expense_in.amount,
        type=expense_in.type,
        percentage=expense_in.percentage
    )
    return firebase_service.create("recurring_expenses", expense, user_id=psychologist_id)

@router.put("/recurring-expenses/{expense_id}", response_model=bool)
async def update_recurring_expense(expense_id: str, expense_in: RecurringExpense, psychologist_id: str = Depends(get_psychologist_id)):
    existing = firebase_service.get("recurring_expenses", expense_id, RecurringExpense)
    if not existing or existing.psychologist_id != psychologist_id:
        raise HTTPException(status_code=404, detail="Expense not found")
    expense_in.psychologist_id = psychologist_id
    firebase_service.update("recurring_expenses", expense_id, expense_in, user_id=psychologist_id)
    return True

@router.delete("/recurring-expenses/{expense_id}", response_model=bool)
async def delete_recurring_expense(expense_id: str, psychologist_id: str = Depends(get_psychologist_id)):
    existing = firebase_service.get("recurring_expenses", expense_id, RecurringExpense)
    if not existing or existing.psychologist_id != psychologist_id:
        raise HTTPException(status_code=404, detail="Expense not found")
    firebase_service.delete("recurring_expenses", expense_id, user_id=psychologist_id)
    return True
