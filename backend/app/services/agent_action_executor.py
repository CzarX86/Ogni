from __future__ import annotations

import asyncio
import hashlib
import os
import random
import inspect
from datetime import datetime, timedelta, timezone
from typing import Any, Awaitable, Callable, Dict, List, Optional

from app.models.schemas import (
    AgentActionPlan,
    AgentActionResult,
    AgentJobStatus,
)
from app.services.firebase import get_firestore_client
from app.services.whatsapp_dispatcher import whatsapp_dispatcher
from app.services.whatsapp_instance import resolve_whatsapp_instance_name_for_uid


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class AgentActionExecutor:
    def __init__(self) -> None:
        self.db = get_firestore_client()
        self.max_attempts = max(1, int(os.getenv("AI_ACTION_JOB_MAX_ATTEMPTS", "5")))
        self.base_retry_seconds = max(1, int(os.getenv("AI_ACTION_JOB_BASE_RETRY_SECONDS", "20")))
        self.batch_limit = max(1, int(os.getenv("AI_ACTION_JOB_BATCH_SIZE", "20")))
        self.max_concurrency = max(1, int(os.getenv("AI_ACTION_JOB_MAX_CONCURRENCY", "8")))
        self.tenant_concurrency = max(1, int(os.getenv("AI_ACTION_JOB_TENANT_CONCURRENCY", "2")))

    @staticmethod
    def _job_id_from_idempotency(idempotency_key: Optional[str], fallback: str) -> str:
        if not idempotency_key:
            return f"job_{fallback}"
        digest = hashlib.sha256(idempotency_key.encode("utf-8")).hexdigest()[:40]
        return f"job_{digest}"

    @staticmethod
    def _is_retryable(status: str, payload: Dict[str, Any]) -> bool:
        if status == "retry_scheduled":
            return True
        status_code = payload.get("status_code")
        try:
            status_code = int(status_code) if status_code is not None else None
        except Exception:
            status_code = None
        if status_code in {408, 429}:
            return True
        if isinstance(status_code, int) and status_code >= 500:
            return True
        message = str(payload.get("error") or "").lower()
        return any(token in message for token in ["timeout", "temporar", "temporary", "unavailable", "reset"])

    def _job_ref(self, job_id: str):
        return self.db.collection("ai_action_jobs").document(job_id)

    def _event_ref(self, event_id: str):
        return self.db.collection("ai_action_events").document(event_id)

    def _emit_event(
        self,
        *,
        tenant_id: str,
        job_id: str,
        event_type: str,
        message: str,
        action_id: Optional[str] = None,
        action_type: Optional[str] = None,
        payload: Optional[Dict[str, Any]] = None,
    ) -> str:
        now = _utc_now()
        event_id = f"evt_{hashlib.sha1(f'{job_id}:{event_type}:{now.isoformat()}:{random.random()}'.encode('utf-8')).hexdigest()[:24]}"
        self._event_ref(event_id).set(
            {
                "id": event_id,
                "tenant_id": tenant_id,
                "job_id": job_id,
                "action_id": action_id,
                "action_type": action_type,
                "event_type": event_type,
                "message": message,
                "payload": payload or {},
                "created_at": now,
                "updated_at": now,
            },
            merge=True,
        )
        return event_id

    async def execute_blocking(
        self,
        *,
        tenant_id: str,
        plan: AgentActionPlan,
        handler: Optional[Callable[[AgentActionPlan, str], Awaitable[Dict[str, Any]]]] = None,
    ) -> AgentActionResult:
        started = _utc_now()
        if handler is not None:
            payload = handler(plan, tenant_id)
            if inspect.isawaitable(payload):
                payload = await payload
        else:
            payload = await self._execute_action(plan=plan, tenant_id=tenant_id)
        status = str(payload.get("status") or "")
        ok = bool(payload.get("ok"))
        if not status:
            status = "completed" if ok else "failed"
        data_payload = dict(payload)
        for key in ("ok", "status", "queued_retry", "error"):
            data_payload.pop(key, None)
        return AgentActionResult(
            action_id=plan.action_id,
            type=plan.type,
            status=status,
            ok=ok,
            queued_retry=bool(payload.get("queued_retry") or status == "retry_scheduled"),
            error=None if ok else str(payload.get("error") or payload.get("result", {}).get("error") or ""),
            data=data_payload,
            started_at=started,
            completed_at=_utc_now(),
        )

    async def enqueue_deferred(
        self,
        *,
        tenant_id: str,
        plan: AgentActionPlan,
        context_type: str = "chat",
        context_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        now = _utc_now()
        plan_data = plan.model_dump()
        job_id = self._job_id_from_idempotency(plan.idempotency_key, plan.action_id)
        ref = self._job_ref(job_id)
        existing = ref.get()
        if existing.exists:
            current = existing.to_dict() or {}
            return {
                "job_id": job_id,
                "status": current.get("status"),
                "deduplicated": True,
                "action_id": plan.action_id,
                "action_type": plan.type,
            }

        ref.set(
            {
                "id": job_id,
                "tenant_id": tenant_id,
                "action_id": plan.action_id,
                "action_type": plan.type,
                "criticality": plan.criticality,
                "depends_on": plan.depends_on,
                "idempotency_key": plan.idempotency_key,
                "plan": plan_data,
                "status": AgentJobStatus.QUEUED,
                "attempt_count": 0,
                "max_attempts": self.max_attempts,
                "next_run_at": now,
                "context_type": context_type,
                "context_id": context_id,
                "queue_wait_ms": 0.0,
                "exec_ms": 0.0,
                "success_rate": 0.0,
                "created_at": now,
                "updated_at": now,
            },
            merge=True,
        )
        self._emit_event(
            tenant_id=tenant_id,
            job_id=job_id,
            event_type="queued",
            message=f"Ação {plan.type} enfileirada.",
            action_id=plan.action_id,
            action_type=plan.type,
            payload={"criticality": plan.criticality, "context_type": context_type, "context_id": context_id},
        )
        return {
            "job_id": job_id,
            "status": AgentJobStatus.QUEUED,
            "deduplicated": False,
            "action_id": plan.action_id,
            "action_type": plan.type,
        }

    async def _execute_action(self, *, plan: AgentActionPlan, tenant_id: str) -> Dict[str, Any]:
        payload = plan.payload or {}
        action_type = str(plan.type or "").strip().lower()

        if action_type in {"send_whatsapp_message", "send_whatsapp_invitation"}:
            instance_name = str(payload.get("instance_name") or resolve_whatsapp_instance_name_for_uid(tenant_id))
            number = str(payload.get("number") or "").strip()
            text = str(payload.get("text") or "").strip()
            if not number or not text:
                return {
                    "ok": False,
                    "status": "failed",
                    "error": "number/text ausentes para envio de WhatsApp.",
                    "status_code": 400,
                }

            result = await whatsapp_dispatcher.send_text_reliable(
                instance_name=instance_name,
                number=number,
                text=text,
                idempotency_key=plan.idempotency_key or f"agent_action:{tenant_id}:{plan.action_id}",
                context_type=str(payload.get("context_type") or "agent_action"),
                context_id=str(payload.get("context_id") or plan.action_id),
                metadata=payload.get("metadata") if isinstance(payload.get("metadata"), dict) else None,
            )
            return {
                "ok": bool(result.get("ok")),
                "queued_retry": bool(result.get("queued_retry")),
                "status": result.get("status"),
                "message_id": result.get("message_id"),
                "result": result.get("result") if isinstance(result.get("result"), dict) else {},
                "error": str((result.get("result") or {}).get("error") or ""),
            }

        return {
            "ok": False,
            "status": "failed",
            "error": f"Ação '{plan.type}' não suportada pelo executor.",
            "status_code": 400,
        }

    async def run_deferred_job(self, job_id: str) -> Dict[str, Any]:
        now = _utc_now()
        ref = self._job_ref(job_id)
        snapshot = ref.get()
        if not snapshot.exists:
            return {"ok": False, "status": "not_found", "job_id": job_id}
        data = snapshot.to_dict() or {}
        tenant_id = str(data.get("tenant_id") or "")
        if not tenant_id:
            return {"ok": False, "status": "invalid", "job_id": job_id}

        status = str(data.get("status") or "")
        if status == AgentJobStatus.CANCELED:
            return {"ok": False, "status": AgentJobStatus.CANCELED, "job_id": job_id}
        next_run_at = data.get("next_run_at")
        next_run_at = next_run_at if isinstance(next_run_at, datetime) else now
        if status not in {AgentJobStatus.QUEUED, AgentJobStatus.IN_PROGRESS}:
            return {"ok": status == AgentJobStatus.COMPLETED, "status": status, "job_id": job_id}
        if status == AgentJobStatus.QUEUED and next_run_at > now:
            return {"ok": False, "status": "not_due", "job_id": job_id}

        created_at = data.get("created_at")
        created_at = created_at if isinstance(created_at, datetime) else now
        queue_wait_ms = max(0.0, (now - created_at).total_seconds() * 1000)
        attempt_count = int(data.get("attempt_count") or 0) + 1

        ref.set(
            {
                "status": AgentJobStatus.IN_PROGRESS,
                "attempt_count": attempt_count,
                "queue_wait_ms": queue_wait_ms,
                "started_at": now,
                "updated_at": now,
            },
            merge=True,
        )
        self._emit_event(
            tenant_id=tenant_id,
            job_id=job_id,
            event_type="started",
            message=f"Executando ação {data.get('action_type')}.",
            action_id=data.get("action_id"),
            action_type=data.get("action_type"),
            payload={"attempt_count": attempt_count},
        )

        started = _utc_now()
        plan_raw = data.get("plan") if isinstance(data.get("plan"), dict) else {}
        plan = AgentActionPlan(**plan_raw)
        latest_before_exec = ref.get().to_dict() or {}
        if bool(latest_before_exec.get("cancel_requested")):
            ref.set(
                {
                    "status": AgentJobStatus.CANCELED,
                    "canceled_at": _utc_now(),
                    "updated_at": _utc_now(),
                },
                merge=True,
            )
            self._emit_event(
                tenant_id=tenant_id,
                job_id=job_id,
                event_type="canceled",
                message=f"Ação {plan.type} cancelada antes da execução.",
                action_id=plan.action_id,
                action_type=plan.type,
                payload={"reason": latest_before_exec.get("cancel_reason")},
            )
            return {"ok": False, "status": AgentJobStatus.CANCELED, "job_id": job_id}
        action_result = await self._execute_action(plan=plan, tenant_id=tenant_id)
        exec_ms = max(0.0, (_utc_now() - started).total_seconds() * 1000)
        action_status = str(action_result.get("status") or "")
        action_ok = bool(action_result.get("ok"))
        latest_after_exec = ref.get().to_dict() or {}
        if bool(latest_after_exec.get("cancel_requested")):
            ref.set(
                {
                    "status": AgentJobStatus.CANCELED,
                    "exec_ms": exec_ms,
                    "last_result": action_result,
                    "canceled_at": _utc_now(),
                    "updated_at": _utc_now(),
                },
                merge=True,
            )
            self._emit_event(
                tenant_id=tenant_id,
                job_id=job_id,
                event_type="canceled",
                message=f"Ação {plan.type} cancelada durante processamento.",
                action_id=plan.action_id,
                action_type=plan.type,
                payload={"reason": latest_after_exec.get("cancel_reason")},
            )
            return {"ok": False, "status": AgentJobStatus.CANCELED, "job_id": job_id}

        if action_ok:
            ref.set(
                {
                    "status": AgentJobStatus.COMPLETED,
                    "exec_ms": exec_ms,
                    "success_rate": 1.0,
                    "last_result": action_result,
                    "completed_at": _utc_now(),
                    "updated_at": _utc_now(),
                },
                merge=True,
            )
            self._emit_event(
                tenant_id=tenant_id,
                job_id=job_id,
                event_type="completed",
                message=f"Ação {plan.type} concluída.",
                action_id=plan.action_id,
                action_type=plan.type,
                payload=action_result,
            )
            return {"ok": True, "status": AgentJobStatus.COMPLETED, "job_id": job_id}

        retryable = self._is_retryable(action_status, action_result)
        if retryable and attempt_count < self.max_attempts:
            jitter = random.uniform(0.8, 1.2)
            delay_seconds = int(self.base_retry_seconds * (2 ** (attempt_count - 1)) * jitter)
            next_at = _utc_now() + timedelta(seconds=max(1, delay_seconds))
            ref.set(
                {
                    "status": AgentJobStatus.QUEUED,
                    "next_run_at": next_at,
                    "exec_ms": exec_ms,
                    "last_result": action_result,
                    "updated_at": _utc_now(),
                },
                merge=True,
            )
            self._emit_event(
                tenant_id=tenant_id,
                job_id=job_id,
                event_type="retry_scheduled",
                message=f"Ação {plan.type} reagendada para retry.",
                action_id=plan.action_id,
                action_type=plan.type,
                payload={"next_run_at": next_at.isoformat(), "attempt_count": attempt_count, "error": action_result.get("error")},
            )
            return {"ok": False, "status": "retry_scheduled", "job_id": job_id}

        final_status = AgentJobStatus.DEAD_LETTER if attempt_count >= self.max_attempts else AgentJobStatus.FAILED
        ref.set(
            {
                "status": final_status,
                "exec_ms": exec_ms,
                "success_rate": 0.0,
                "last_result": action_result,
                "failed_at": _utc_now(),
                "updated_at": _utc_now(),
            },
            merge=True,
        )
        self._emit_event(
            tenant_id=tenant_id,
            job_id=job_id,
            event_type="failed",
            message=f"Ação {plan.type} falhou.",
            action_id=plan.action_id,
            action_type=plan.type,
            payload=action_result,
        )
        return {"ok": False, "status": final_status, "job_id": job_id}

    async def process_due_jobs(self, limit: Optional[int] = None) -> Dict[str, Any]:
        now = _utc_now()
        limit = max(1, int(limit or self.batch_limit))
        docs = list(
            self.db.collection("ai_action_jobs")
            .where("status", "==", AgentJobStatus.QUEUED)
            .limit(limit * 3)
            .stream()
        )
        due_docs = []
        for doc in docs:
            data = doc.to_dict() or {}
            next_run_at = data.get("next_run_at")
            next_run_at = next_run_at if isinstance(next_run_at, datetime) else now
            if next_run_at <= now:
                due_docs.append((doc.id, data))
            if len(due_docs) >= limit:
                break

        tenant_semaphores: Dict[str, asyncio.Semaphore] = {}
        global_sem = asyncio.Semaphore(self.max_concurrency)

        async def _run(job_id: str, tenant_id: str):
            tenant_sem = tenant_semaphores.setdefault(tenant_id, asyncio.Semaphore(self.tenant_concurrency))
            async with global_sem:
                async with tenant_sem:
                    return await self.run_deferred_job(job_id)

        tasks = [
            asyncio.create_task(_run(job_id, str(data.get("tenant_id") or "")))
            for job_id, data in due_docs
        ]

        processed = 0
        completed = 0
        failed = 0
        retry_scheduled = 0
        for task in tasks:
            result = await task
            processed += 1
            status = str(result.get("status") or "")
            if status == AgentJobStatus.COMPLETED:
                completed += 1
            elif status == "retry_scheduled":
                retry_scheduled += 1
            elif status in {AgentJobStatus.FAILED, AgentJobStatus.DEAD_LETTER}:
                failed += 1

        success_rate = (completed / processed) if processed > 0 else 0.0
        return {
            "processed": processed,
            "completed": completed,
            "failed": failed,
            "retry_scheduled": retry_scheduled,
            "success_rate": round(success_rate, 4),
        }

    async def cancel_job(self, *, job_id: str, tenant_id: str, reason: Optional[str] = None) -> Dict[str, Any]:
        ref = self._job_ref(job_id)
        snapshot = ref.get()
        if not snapshot.exists:
            return {"ok": False, "status": "not_found", "job_id": job_id}
        data = snapshot.to_dict() or {}
        owner = str(data.get("tenant_id") or "")
        if owner != tenant_id:
            return {"ok": False, "status": "forbidden", "job_id": job_id}

        status = str(data.get("status") or "")
        if status in {AgentJobStatus.COMPLETED, AgentJobStatus.FAILED, AgentJobStatus.DEAD_LETTER, AgentJobStatus.CANCELED}:
            return {"ok": False, "status": status, "job_id": job_id}

        now = _utc_now()
        action_id = data.get("action_id")
        action_type = data.get("action_type")
        cancel_reason = (reason or "cancelado pelo usuário").strip()
        if status == AgentJobStatus.QUEUED:
            ref.set(
                {
                    "status": AgentJobStatus.CANCELED,
                    "cancel_requested": True,
                    "cancel_reason": cancel_reason,
                    "canceled_at": now,
                    "updated_at": now,
                },
                merge=True,
            )
            self._emit_event(
                tenant_id=tenant_id,
                job_id=job_id,
                event_type="canceled",
                message=f"Ação {action_type} cancelada.",
                action_id=action_id,
                action_type=action_type,
                payload={"reason": cancel_reason},
            )
            return {"ok": True, "status": AgentJobStatus.CANCELED, "job_id": job_id}

        ref.set(
            {
                "cancel_requested": True,
                "cancel_reason": cancel_reason,
                "updated_at": now,
            },
            merge=True,
        )
        self._emit_event(
            tenant_id=tenant_id,
            job_id=job_id,
            event_type="cancel_requested",
            message=f"Cancelamento solicitado para ação {action_type}.",
            action_id=action_id,
            action_type=action_type,
            payload={"reason": cancel_reason},
        )
        return {"ok": True, "status": "cancel_requested", "job_id": job_id}


agent_action_executor = AgentActionExecutor()
