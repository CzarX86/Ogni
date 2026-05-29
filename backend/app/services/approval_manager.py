from datetime import datetime, timedelta, timezone
from typing import Any, Optional

from app.models.schemas import HLApprovalTask, HLApprovalStatus
from app.services.supabase import get_supabase_client


class ApprovalManager:
    COLLECTION = "hl_approval_tasks"

    def create_approval_request(
        self,
        *,
        tenant_id: str,
        requester_id: str,
        approval_type: str,
        payload: dict[str, Any],
        source_agent: Optional[str] = None,
        context_type: Optional[str] = None,
        context_id: Optional[str] = None,
        reason: Optional[str] = None,
        deadline_hours: int = 24,
    ) -> HLApprovalTask:
        now = datetime.now(timezone.utc)
        task = HLApprovalTask(
            tenant_id=tenant_id,
            requester_id=requester_id,
            approval_type=approval_type,
            status=HLApprovalStatus.PENDING,
            source_agent=source_agent,
            context_type=context_type,
            context_id=context_id,
            payload=payload,
            reason=reason,
            expires_at=now + timedelta(hours=max(1, int(deadline_hours))),
        )
        supabase = get_supabase_client()
        supabase.table(self.COLLECTION).insert(task.model_dump()).execute()
        return task

    def decide_task(
        self,
        *,
        task_id: str,
        decision: str,
        decision_by: str,
        decision_note: Optional[str] = None,
    ) -> Optional[HLApprovalTask]:
        supabase = get_supabase_client()
        result = supabase.table(self.COLLECTION).select("*").eq("id", task_id).execute()
        if not result.data:
            return None

        task = HLApprovalTask(**result.data[0])
        if task.status != HLApprovalStatus.PENDING:
            return task

        normalized = (decision or "").strip().lower()
        if normalized not in {HLApprovalStatus.APPROVED, HLApprovalStatus.REJECTED}:
            raise ValueError("decision must be 'approved' or 'rejected'")

        now = datetime.now(timezone.utc)
        task.status = HLApprovalStatus(normalized)
        task.decision_by = decision_by
        task.decision_note = decision_note
        task.decided_at = now
        task.updated_at = now

        supabase.table(self.COLLECTION).update(task.model_dump()).eq("id", task.id).execute()
        return task

    def expire_pending_tasks(self, *, now: Optional[datetime] = None) -> int:
        now = now or datetime.now(timezone.utc)
        supabase = get_supabase_client()
        result = supabase.table(self.COLLECTION).select("*").eq("status", HLApprovalStatus.PENDING).execute()

        expired_count = 0
        for row in result.data:
            task = HLApprovalTask(**row)
            if task.expires_at and task.expires_at <= now:
                task.status = HLApprovalStatus.EXPIRED
                task.updated_at = now
                supabase.table(self.COLLECTION).update(task.model_dump()).eq("id", task.id).execute()
                expired_count += 1

        return expired_count


approval_manager = ApprovalManager()
