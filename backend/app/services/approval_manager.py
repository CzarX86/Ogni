from datetime import datetime, timedelta, timezone
from typing import Any, Optional

from app.models.schemas import HLApprovalTask, HLApprovalStatus
from app.services.firebase import firebase_service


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
        firebase_service.create(self.COLLECTION, task, user_id=requester_id)
        return task

    def decide_task(
        self,
        *,
        task_id: str,
        decision: str,
        decision_by: str,
        decision_note: Optional[str] = None,
    ) -> Optional[HLApprovalTask]:
        raw = firebase_service.db.collection(self.COLLECTION).document(task_id).get()
        if not raw.exists:
            return None

        task = HLApprovalTask(**raw.to_dict())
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

        firebase_service.update(self.COLLECTION, task.id, task, user_id=decision_by)
        return task

    def expire_pending_tasks(self, *, now: Optional[datetime] = None) -> int:
        now = now or datetime.now(timezone.utc)
        docs = firebase_service.db.collection(self.COLLECTION).where("status", "==", HLApprovalStatus.PENDING).stream()

        expired_count = 0
        for doc in docs:
            task = HLApprovalTask(**doc.to_dict())
            if task.expires_at and task.expires_at <= now:
                task.status = HLApprovalStatus.EXPIRED
                task.updated_at = now
                firebase_service.update(self.COLLECTION, task.id, task, user_id="system")
                expired_count += 1

        return expired_count


approval_manager = ApprovalManager()
