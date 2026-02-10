from fastapi import APIRouter, HTTPException, Depends
from app.services.firebase import firebase_service
from app.services.auth import get_psychologist_id
from app.models.schemas import (
    FinancialRecord, RecurringExpense, Patient, Appointment, 
    FinancialRecordType, RecurringExpenseType,
    RecurringExpenseCreate, FinancialRecordCreate, PatientBalance
)
from typing import List, Dict, Optional
from datetime import datetime, timedelta
import calendar

router = APIRouter(prefix="/finance", tags=["finance"])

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
            appointment.status = "pago"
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
