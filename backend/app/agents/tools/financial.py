from typing import List, Optional
from app.services.firebase import firebase_service
from app.models.schemas import FinancialRecord, FinancialRecordType
import json
from datetime import datetime

class FinancialTools:
    def __init__(self, tenant_id: str):
        self.tenant_id = tenant_id

    def get_financial_summary(self, month: Optional[int] = None, year: Optional[int] = None) -> str:
        """
        Get a summary of revenues and expenses for a given month and year.
        Defaults to the current month if not provided.
        """
        try:
            now = datetime.now()
            month = month or now.month
            year = year or now.year
            
            # Simple list and filtering for the month
            filters = [("psychologist_id", "==", self.tenant_id)]
            records = firebase_service.list("financial_records", FinancialRecord, filters=filters)
            
            month_records = [
                r for r in records 
                if r.date.month == month and r.date.year == year
            ]
            
            total_revenue = sum(r.amount for r in month_records if r.type == FinancialRecordType.REVENUE)
            total_expense = sum(r.amount for r in month_records if r.type == FinancialRecordType.EXPENSE)
            
            summary = {
                "period": f"{year}-{month:02d}",
                "total_revenue": total_revenue,
                "total_expense": total_expense,
                "net_profit": total_revenue - total_expense,
                "record_count": len(month_records)
            }
            
            return json.dumps(summary, ensure_ascii=False)
        except Exception as e:
            return f"Error getting financial summary: {str(e)}"
