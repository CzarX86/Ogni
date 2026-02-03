from fastapi import APIRouter, HTTPException, Depends
from app.services.firebase import firebase_service
from app.services.auth import get_psychologist_id
from app.models.schemas import FinancialRecord, RecurringExpense, Patient, Appointment, FinancialRecordType, RecurringExpenseType
from typing import List, Dict, Optional
from datetime import datetime, timedelta
import calendar

router = APIRouter(prefix="/finance", tags=["finance"])

@router.get("/dashboard")
async def get_dashboard(psychologist_id: str = Depends(get_psychologist_id)):
    """
    Calculates financial history and forecast for the current month.
    """
    now = datetime.utcnow()
    year = now.year
    month = now.month
    
    # Get last day of month
    _, last_day = calendar.monthrange(year, month)
    start_of_month = datetime(year, month, 1)
    end_of_month = datetime(year, month, last_day, 23, 59, 59)

    # 1. Fetch History (Realized) - Records within the current month
    filters = [
        ("psychologist_id", "==", psychologist_id),
        ("date", ">=", start_of_month),
        ("date", "<=", end_of_month)
    ]
    records = firebase_service.list("financial_records", FinancialRecord, filters=filters)
    
    total_realized_revenue = sum(r.amount for r in records if r.type == FinancialRecordType.REVENUE)
    total_realized_expense = sum(r.amount for r in records if r.type == FinancialRecordType.EXPENSE)

    # 2. Fetch Patients for Forecast
    patient_filters = [("psychologist_id", "==", psychologist_id)]
    patients = firebase_service.list("patients", Patient, filters=patient_filters)
    
    # 3. Calculate Forecasted Revenue
    # We look at future appointments or recurring patterns
    # For now, let's use the recurrence pattern in the Patient model to estimate
    forecasted_revenue = 0.0
    
    for p in patients:
        # Prioritize monthly value if set, otherwise use per-session recurrence logic
        if p.value_per_month and p.value_per_month > 0:
            forecasted_revenue += p.value_per_month
        elif p.value_per_session and p.value_per_session > 0:
            # Simple estimation: Semanal = ~4 sessions, Quinzenal = 2, Mensal = 1
            multiplier = 4 if p.recurrence == "Semanal" else (2 if p.recurrence == "Quinzenal" else 1)
            
            # Check discharge date
            if p.discharge_date:
                try:
                    dd = datetime.fromisoformat(p.discharge_date)
                    if dd < start_of_month:
                        continue # Already discharged
                    elif dd < end_of_month:
                        # Partial month - just a primitive check for now
                        multiplier = multiplier // 2 # Rough estimate
                except ValueError:
                    pass
            
            forecasted_revenue += (p.value_per_session * multiplier)

    # 4. Calculate Forecasted Expenses
    expense_filters = [("psychologist_id", "==", psychologist_id)]
    recurring_expenses = firebase_service.list("recurring_expenses", RecurringExpense, filters=expense_filters)
    
    forecasted_expense = 0.0
    for re in recurring_expenses:
        if re.type == RecurringExpenseType.FIXED:
            forecasted_expense += re.amount
        elif re.type == RecurringExpenseType.PERCENTAGE and re.percentage:
            # Percentage based on forecasted revenue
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
        
        t_filters = [
            ("psychologist_id", "==", psychologist_id),
            ("date", ">=", t_start),
            ("date", "<=", t_end)
        ]
        t_records = firebase_service.list("financial_records", FinancialRecord, filters=t_filters)
        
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
        "records": records,
        "trend": trend
    }

@router.get("/records", response_model=List[FinancialRecord])
async def list_records(patient_id: Optional[str] = None, psychologist_id: str = Depends(get_psychologist_id)):
    filters = [("psychologist_id", "==", psychologist_id)]
    if patient_id:
        filters.append(("patient_id", "==", patient_id))
    return firebase_service.list("financial_records", FinancialRecord, filters=filters)

@router.post("/records", response_model=str)
async def create_record(record_in: FinancialRecord, psychologist_id: str = Depends(get_psychologist_id)):
    record_in.psychologist_id = psychologist_id
    return firebase_service.create("financial_records", record_in)

@router.put("/records/{record_id}", response_model=bool)
async def update_record(record_id: str, record_in: FinancialRecord, psychologist_id: str = Depends(get_psychologist_id)):
    existing = firebase_service.get("financial_records", record_id, FinancialRecord)
    if not existing or existing.psychologist_id != psychologist_id:
        raise HTTPException(status_code=404, detail="Record not found")
    record_in.psychologist_id = psychologist_id
    firebase_service.update("financial_records", record_id, record_in)
    return True

@router.delete("/records/{record_id}", response_model=bool)
async def delete_record(record_id: str, psychologist_id: str = Depends(get_psychologist_id)):
    existing = firebase_service.get("financial_records", record_id, FinancialRecord)
    if not existing or existing.psychologist_id != psychologist_id:
        raise HTTPException(status_code=404, detail="Record not found")
    firebase_service.delete("financial_records", record_id)
    return True

@router.get("/recurring-expenses", response_model=List[RecurringExpense])
async def list_recurring_expenses(psychologist_id: str = Depends(get_psychologist_id)):
    filters = [("psychologist_id", "==", psychologist_id)]
    return firebase_service.list("recurring_expenses", RecurringExpense, filters=filters)

@router.post("/recurring-expenses", response_model=str)
async def create_recurring_expense(expense_in: RecurringExpense, psychologist_id: str = Depends(get_psychologist_id)):
    expense_in.psychologist_id = psychologist_id
    return firebase_service.create("recurring_expenses", expense_in)

@router.put("/recurring-expenses/{expense_id}", response_model=bool)
async def update_recurring_expense(expense_id: str, expense_in: RecurringExpense, psychologist_id: str = Depends(get_psychologist_id)):
    existing = firebase_service.get("recurring_expenses", expense_id, RecurringExpense)
    if not existing or existing.psychologist_id != psychologist_id:
        raise HTTPException(status_code=404, detail="Expense not found")
    expense_in.psychologist_id = psychologist_id
    firebase_service.update("recurring_expenses", expense_id, expense_in)
    return True

@router.delete("/recurring-expenses/{expense_id}", response_model=bool)
async def delete_recurring_expense(expense_id: str, psychologist_id: str = Depends(get_psychologist_id)):
    existing = firebase_service.get("recurring_expenses", expense_id, RecurringExpense)
    if not existing or existing.psychologist_id != psychologist_id:
        raise HTTPException(status_code=404, detail="Expense not found")
    firebase_service.delete("recurring_expenses", expense_id)
    return True
