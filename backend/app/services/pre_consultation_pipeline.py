from __future__ import annotations

import copy
import hashlib
import logging
import os
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple
from zoneinfo import ZoneInfo

from google.api_core.exceptions import AlreadyExists

from app.models.schemas import (
    Appointment,
    EvolutionNote,
    Patient,
    PreConsultationReport,
    Psychologist,
)
from app.services.clinical_ai import (
    ClinicalAIResponseError,
    ClinicalAIUnavailableError,
    get_clinical_ai_service,
)
from app.services.firebase import firebase_service
from app.services.model_router import resolve_model_for_task
from app.services.whatsapp_dispatcher import whatsapp_dispatcher


logger = logging.getLogger("psicosecretary")

HISTORY_CONTEXT_EXCLUDED = {
    "canceled",
    "cancelado",
    "noshow",
    "faltou",
    "draft",
    "pending_confirmation",
}

TODAY_PREGEN_EXCLUDED = {
    "canceled",
    "cancelado",
    "noshow",
    "faltou",
}

FINAL_REPORT_STATUSES = {
    "ready",
    "reused_last_week_no_consultation",
    "insufficient_context_first_session",
    "failed_ai_unavailable",
    "failed_generation",
}


def _normalize_status(value: Optional[str]) -> str:
    return (value or "").strip().lower()


def _to_naive_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt
    return dt.astimezone(timezone.utc).replace(tzinfo=None)


def _safe_dt(value: Optional[datetime]) -> datetime:
    if isinstance(value, datetime):
        return _to_naive_utc(value)
    return datetime.min


def _env_int(name: str, default: int) -> int:
    raw = os.getenv(name, str(default))
    try:
        return int(str(raw).strip())
    except Exception:
        return default


class PreConsultationPipeline:
    def __init__(self, tenant_id: str, user_id: Optional[str] = None, model_id: Optional[str] = None):
        self.tenant_id = tenant_id
        self.user_id = user_id or tenant_id
        self.model_id = model_id or resolve_model_for_task(
            tenant_id,
            task="pre_consultation",
            prompt_id="clinical.pre_report_template",
        )
        self.ai_service = get_clinical_ai_service(tenant_id, user_id=self.user_id, model_id=self.model_id)

    def _list_notes(self, patient_id: str) -> List[EvolutionNote]:
        filters = [("psychologist_id", "==", self.tenant_id), ("patient_id", "==", patient_id)]
        notes = firebase_service.list("evolution_notes", EvolutionNote, filters=filters)
        notes.sort(key=lambda item: _safe_dt(item.date), reverse=True)
        return notes

    def _list_patient_appointments(self, patient_id: str) -> List[Appointment]:
        filters = [("psychologist_id", "==", self.tenant_id), ("patient_id", "==", patient_id)]
        appointments = firebase_service.list("appointments", Appointment, filters=filters)
        appointments.sort(key=lambda item: _safe_dt(item.start_time), reverse=True)
        return appointments

    def _latest_report_for_appointment(self, appointment_id: str) -> Optional[PreConsultationReport]:
        filters = [("tenant_id", "==", self.tenant_id), ("appointment_id", "==", appointment_id)]
        reports = firebase_service.list("ai_pre_reports", PreConsultationReport, filters=filters)
        if not reports:
            return None
        reports.sort(key=lambda item: max(_safe_dt(item.updated_at), _safe_dt(item.created_at)), reverse=True)
        return reports[0]

    def _latest_ready_patient_report(
        self,
        patient_id: str,
        before_time: datetime,
        exclude_appointment_id: Optional[str] = None,
    ) -> Optional[PreConsultationReport]:
        filters = [("tenant_id", "==", self.tenant_id), ("patient_id", "==", patient_id)]
        reports = firebase_service.list("ai_pre_reports", PreConsultationReport, filters=filters)
        if not reports:
            return None

        cutoff = _to_naive_utc(before_time)
        candidates: List[PreConsultationReport] = []
        for report in reports:
            status = _normalize_status(getattr(report, "status", None))
            if status not in {"ready", "reused_last_week_no_consultation"}:
                continue
            if exclude_appointment_id and getattr(report, "appointment_id", None) == exclude_appointment_id:
                continue
            report_time = max(_safe_dt(report.updated_at), _safe_dt(report.created_at))
            if report_time >= cutoff:
                continue
            candidates.append(report)

        if not candidates:
            return None

        candidates.sort(key=lambda item: max(_safe_dt(item.updated_at), _safe_dt(item.created_at)), reverse=True)
        return candidates[0]

    def _build_no_context_report(self, patient: Patient) -> Dict[str, Any]:
        return {
            "clinical_summary": (
                f"Paciente {patient.name}: sem contexto clínico anterior suficiente para pré-relatório automático."
            ),
            "progress_signals": [
                "Primeira consulta sem evolução anterior registrada.",
                "Não há sessão anterior para comparação longitudinal.",
            ],
            "risk_alerts": [
                "Sem inferência de risco automatizada por ausência de histórico clínico.",
            ],
            "session_focus": [
                "Realizar anamnese estruturada e definição de objetivos terapêuticos.",
                "Registrar linha de base clínica para próximos acompanhamentos.",
            ],
            "recommended_interventions": [
                "Documentar hipótese inicial e fatores precipitantes relatados.",
            ],
            "questions_for_session": [
                "Quais são as queixas principais e a prioridade percebida pelo paciente?",
                "Quais metas iniciais fazem sentido para os próximos 30 dias?",
            ],
        }

    def _build_failure_report(self, patient: Patient, reason: str) -> Dict[str, Any]:
        return {
            "clinical_summary": (
                f"Paciente {patient.name}: não foi possível gerar o pré-relatório por indisponibilidade da IA."
            ),
            "progress_signals": [],
            "risk_alerts": [reason],
            "session_focus": [],
            "recommended_interventions": [],
            "questions_for_session": [],
        }

    def _append_no_consultation_note(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        report = copy.deepcopy(payload or {})
        signals = report.get("progress_signals")
        if not isinstance(signals, list):
            signals = []
        note = "Na última semana não houve consulta registrada; relatório mantido com contexto anterior."
        if note not in signals:
            signals.append(note)
        report["progress_signals"] = signals
        return report

    def _source_stats(
        self,
        notes: List[EvolutionNote],
        appointments: List[Appointment],
        prior_contextual: List[Appointment],
    ) -> Dict[str, int]:
        return {
            "notes_count": len(notes),
            "recent_appointments_count": len(appointments[:12]),
            "prior_contextual_appointments_count": len(prior_contextual),
        }

    def _save_report(
        self,
        *,
        appointment: Appointment,
        patient: Patient,
        status: str,
        report_payload: Dict[str, Any],
        report_markdown: str,
        notes_count: int,
        source_stats: Dict[str, int],
        generation_mode: str,
        model: Optional[str],
        provider: Optional[str],
        usage_log: Optional[Any] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> str:
        raw_ref = f"{patient.id}|{appointment.id}|{status}|{report_markdown[:500]}"
        record = {
            "tenant_id": self.tenant_id,
            "patient_id": patient.id,
            "appointment_id": appointment.id,
            "report": report_payload,
            "report_markdown": report_markdown,
            "model": model,
            "provider": provider,
            "notes_count": notes_count,
            "status": status,
            "raw_input_hash": hashlib.sha256(raw_ref.encode("utf-8")).hexdigest(),
            "source_stats": source_stats,
            "generation_mode": generation_mode,
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow(),
        }
        if metadata:
            record["metadata"] = metadata

        report_id = firebase_service.create("ai_pre_reports", record, user_id=self.user_id)

        if usage_log:
            firebase_service.update(
                "ai_usage_logs",
                usage_log.id,
                {"context_type": "pre_consultation_report", "context_id": report_id},
                user_id=self.user_id,
            )
        return report_id

    @staticmethod
    def _report_response(
        *,
        report_id: Optional[str],
        appointment: Appointment,
        patient: Patient,
        status: str,
        report_payload: Dict[str, Any],
        report_markdown: str,
        source_stats: Dict[str, int],
        message: str,
        is_cached: bool,
        outcome: str,
    ) -> Dict[str, Any]:
        return {
            "report_id": report_id,
            "appointment_id": appointment.id,
            "patient_id": patient.id,
            "generated_at": datetime.utcnow(),
            "status": status,
            "message": message,
            "is_cached": is_cached,
            "outcome": outcome,
            "report": report_payload,
            "report_markdown": report_markdown,
            "source_stats": source_stats,
        }

    async def ensure_report_for_appointment(
        self,
        *,
        appointment: Appointment,
        patient: Patient,
        force: bool = False,
        trigger: str = "on_demand",
    ) -> Dict[str, Any]:
        existing = self._latest_report_for_appointment(appointment.id)
        if existing and not force and _normalize_status(existing.status) in FINAL_REPORT_STATUSES:
            return self._report_response(
                report_id=existing.id,
                appointment=appointment,
                patient=patient,
                status=existing.status,
                report_payload=existing.report,
                report_markdown=existing.report_markdown,
                source_stats={"notes_count": existing.notes_count},
                message="Relatório pré-consulta já estava pronto para esta consulta.",
                is_cached=True,
                outcome="existing",
            )

        notes = self._list_notes(patient.id)
        appointments = self._list_patient_appointments(patient.id)
        appointment_start = _to_naive_utc(appointment.start_time)
        prior_appointments = [item for item in appointments if _to_naive_utc(item.start_time) < appointment_start]
        prior_contextual = [
            item for item in prior_appointments if _normalize_status(item.status) not in HISTORY_CONTEXT_EXCLUDED
        ]
        source_stats = self._source_stats(notes, appointments, prior_contextual)

        if not notes and not prior_contextual:
            payload = self._build_no_context_report(patient)
            markdown = self.ai_service.render_pre_report_markdown(patient, appointment, payload)
            report_id = self._save_report(
                appointment=appointment,
                patient=patient,
                status="insufficient_context_first_session",
                report_payload=payload,
                report_markdown=markdown,
                notes_count=len(notes),
                source_stats=source_stats,
                generation_mode=trigger,
                model=self.ai_service.model_id,
                provider=self.ai_service.provider,
                metadata={"guardrail": "first_session_without_context"},
            )
            return self._report_response(
                report_id=report_id,
                appointment=appointment,
                patient=patient,
                status="insufficient_context_first_session",
                report_payload=payload,
                report_markdown=markdown,
                source_stats=source_stats,
                message="Sem histórico suficiente: pré-relatório não foi gerado por IA para primeira sessão.",
                is_cached=False,
                outcome="skipped",
            )

        week_window_start = appointment_start - timedelta(days=7)
        had_recent_consultation = any(_to_naive_utc(item.start_time) >= week_window_start for item in prior_contextual)
        if not had_recent_consultation:
            previous_ready = self._latest_ready_patient_report(
                patient_id=patient.id,
                before_time=appointment.start_time,
                exclude_appointment_id=appointment.id,
            )
            if previous_ready and isinstance(previous_ready.report, dict):
                reused_report = self._append_no_consultation_note(previous_ready.report)
                markdown = self.ai_service.render_pre_report_markdown(patient, appointment, reused_report)
                report_id = self._save_report(
                    appointment=appointment,
                    patient=patient,
                    status="reused_last_week_no_consultation",
                    report_payload=reused_report,
                    report_markdown=markdown,
                    notes_count=len(notes),
                    source_stats=source_stats,
                    generation_mode=trigger,
                    model=previous_ready.model or self.ai_service.model_id,
                    provider=previous_ready.provider or self.ai_service.provider,
                    metadata={"guardrail": "reuse_last_report_no_weekly_consultation"},
                )
                return self._report_response(
                    report_id=report_id,
                    appointment=appointment,
                    patient=patient,
                    status="reused_last_week_no_consultation",
                    report_payload=reused_report,
                    report_markdown=markdown,
                    source_stats=source_stats,
                    message="Sem consulta na última semana: relatório anterior reaproveitado com anotação.",
                    is_cached=False,
                    outcome="reused",
                )

        try:
            recent_appointments = appointments[:12]
            report_payload, usage_log = await self.ai_service.generate_pre_consultation_report(
                patient=patient,
                appointment=appointment,
                notes=notes,
                recent_appointments=recent_appointments,
            )
            markdown = self.ai_service.render_pre_report_markdown(patient, appointment, report_payload)
            report_id = self._save_report(
                appointment=appointment,
                patient=patient,
                status="ready",
                report_payload=report_payload,
                report_markdown=markdown,
                notes_count=len(notes),
                source_stats=source_stats,
                generation_mode=trigger,
                model=self.ai_service.model_id,
                provider=self.ai_service.provider,
                usage_log=usage_log,
            )
            return self._report_response(
                report_id=report_id,
                appointment=appointment,
                patient=patient,
                status="ready",
                report_payload=report_payload,
                report_markdown=markdown,
                source_stats=source_stats,
                message="Relatório pré-consulta gerado com IA com sucesso.",
                is_cached=False,
                outcome="generated",
            )
        except ClinicalAIUnavailableError as exc:
            reason = str(exc)
            payload = self._build_failure_report(patient, reason)
            markdown = self.ai_service.render_pre_report_markdown(patient, appointment, payload)
            report_id = self._save_report(
                appointment=appointment,
                patient=patient,
                status="failed_ai_unavailable",
                report_payload=payload,
                report_markdown=markdown,
                notes_count=len(notes),
                source_stats=source_stats,
                generation_mode=trigger,
                model=self.ai_service.model_id,
                provider=self.ai_service.provider,
                metadata={"error": reason},
            )
            return self._report_response(
                report_id=report_id,
                appointment=appointment,
                patient=patient,
                status="failed_ai_unavailable",
                report_payload=payload,
                report_markdown=markdown,
                source_stats=source_stats,
                message=reason,
                is_cached=False,
                outcome="failed",
            )
        except (ClinicalAIResponseError, Exception) as exc:
            reason = str(exc)
            payload = self._build_failure_report(
                patient,
                "Falha ao estruturar resposta da IA para o pré-relatório desta consulta.",
            )
            markdown = self.ai_service.render_pre_report_markdown(patient, appointment, payload)
            report_id = self._save_report(
                appointment=appointment,
                patient=patient,
                status="failed_generation",
                report_payload=payload,
                report_markdown=markdown,
                notes_count=len(notes),
                source_stats=source_stats,
                generation_mode=trigger,
                model=self.ai_service.model_id,
                provider=self.ai_service.provider,
                metadata={"error": reason},
            )
            return self._report_response(
                report_id=report_id,
                appointment=appointment,
                patient=patient,
                status="failed_generation",
                report_payload=payload,
                report_markdown=markdown,
                source_stats=source_stats,
                message="Falha na geração da IA. Verifique conectividade/configuração do modelo.",
                is_cached=False,
                outcome="failed",
            )


class DailyPreConsultationScheduler:
    def __init__(self):
        self.enabled = os.getenv("PRE_REPORT_DAILY_ENABLED", "1") != "0"
        self.default_timezone = os.getenv("PRE_REPORT_DEFAULT_TIMEZONE", "America/Sao_Paulo")
        self.pre_generation_hour_local = max(0, min(23, _env_int("PRE_REPORT_PREGEN_HOUR_LOCAL", 6)))
        self.cron_minute = max(0, min(59, _env_int("PRE_REPORT_CRON_MINUTE", 5)))
        self.notify_whatsapp = os.getenv("PRE_REPORT_NOTIFY_WHATSAPP", "0") == "1"

    def is_enabled(self) -> bool:
        return self.enabled

    def _resolve_timezone(self, psychologist: Psychologist) -> Tuple[str, ZoneInfo]:
        timezone_name = self.default_timezone
        settings = getattr(psychologist, "settings", None)
        if settings:
            settings_dict = settings.model_dump() if hasattr(settings, "model_dump") else dict(settings)
            candidate = settings_dict.get("timezone")
            if isinstance(candidate, str) and candidate.strip():
                timezone_name = candidate.strip()
        try:
            return timezone_name, ZoneInfo(timezone_name)
        except Exception:
            return self.default_timezone, ZoneInfo(self.default_timezone)

    @staticmethod
    def _day_range_utc(local_now: datetime, tz: ZoneInfo) -> Tuple[datetime, datetime, str]:
        local_start = local_now.replace(hour=0, minute=0, second=0, microsecond=0)
        local_end = local_now.replace(hour=23, minute=59, second=59, microsecond=999999)
        start_utc = local_start.astimezone(timezone.utc).replace(tzinfo=None)
        end_utc = local_end.astimezone(timezone.utc).replace(tzinfo=None)
        return start_utc, end_utc, local_start.date().isoformat()

    def _job_doc(self, tenant_id: str, local_date: str) -> Tuple[str, Any]:
        doc_id = f"pre_reports_{tenant_id}_{local_date}"
        ref = firebase_service.db.collection("ai_daily_pre_report_runs").document(doc_id)
        return doc_id, ref

    def _claim_run(self, tenant_id: str, local_date: str, timezone_name: str) -> Tuple[bool, str, Any]:
        doc_id, doc_ref = self._job_doc(tenant_id, local_date)
        payload = {
            "id": doc_id,
            "tenant_id": tenant_id,
            "local_date": local_date,
            "timezone": timezone_name,
            "status": "running",
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow(),
        }
        try:
            doc_ref.create(payload)
            return True, doc_id, doc_ref
        except AlreadyExists:
            return False, doc_id, doc_ref

    async def _notify_tenant(self, psychologist: Psychologist, summary_text: str, metadata: Dict[str, Any]) -> None:
        tenant_id = psychologist.id
        notification_payload: Dict[str, Any] = {
            "tenant_id": tenant_id,
            "title": "Pré-consultas do dia prontas",
            "message": summary_text,
            "type": "daily_pre_reports_ready",
            "status": "unread",
            "metadata": metadata,
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow(),
        }

        if self.notify_whatsapp and psychologist.phone:
            instance_name = f"tenant_{tenant_id}"
            dispatch = await whatsapp_dispatcher.send_text_reliable(
                instance_name=instance_name,
                number=psychologist.phone,
                text=summary_text,
                idempotency_key=f"pre_report_daily:{tenant_id}:{metadata.get('local_date')}",
                context_type="pre_report_daily",
                context_id=str(metadata.get("run_id") or ""),
                metadata={"tenant_id": tenant_id},
            )
            notification_payload["metadata"]["whatsapp"] = {
                "dispatch_message_id": dispatch.get("message_id"),
                "dispatch_status": dispatch.get("status"),
                "ok": dispatch.get("ok", False),
            }

        firebase_service.create("clinic_notifications", notification_payload, user_id=tenant_id)

    async def run_for_tenant_id(
        self,
        tenant_id: str,
        *,
        force: bool = False,
        trigger: str = "manual_api",
        honor_schedule_window: bool = False,
    ) -> Dict[str, Any]:
        psychologist = firebase_service.get("psychologists", tenant_id, Psychologist)
        if not psychologist:
            return {
                "tenant_id": tenant_id,
                "status": "not_found",
                "message": "Psicólogo não encontrado para rotina de pré-consulta.",
            }

        timezone_name, tz = self._resolve_timezone(psychologist)
        now_utc = datetime.utcnow().replace(tzinfo=timezone.utc)
        local_now = now_utc.astimezone(tz)

        if honor_schedule_window and local_now.hour != self.pre_generation_hour_local:
            return {
                "tenant_id": tenant_id,
                "status": "outside_window",
                "local_time": local_now.isoformat(),
                "pre_generation_hour_local": self.pre_generation_hour_local,
            }

        start_utc, end_utc, local_date = self._day_range_utc(local_now, tz)
        if force:
            doc_id = f"pre_reports_{tenant_id}_{local_date}_force_{int(datetime.utcnow().timestamp())}"
            run_doc_ref = firebase_service.db.collection("ai_daily_pre_report_runs").document(doc_id)
            run_doc_ref.set(
                {
                    "id": doc_id,
                    "tenant_id": tenant_id,
                    "local_date": local_date,
                    "timezone": timezone_name,
                    "status": "running",
                    "trigger": trigger,
                    "created_at": datetime.utcnow(),
                    "updated_at": datetime.utcnow(),
                }
            )
        else:
            claimed, doc_id, run_doc_ref = self._claim_run(tenant_id, local_date, timezone_name)
            if not claimed:
                return {
                    "tenant_id": tenant_id,
                    "status": "already_processed",
                    "local_date": local_date,
                    "timezone": timezone_name,
                }

        try:
            filters = [
                ("psychologist_id", "==", tenant_id),
                ("start_time", ">=", start_utc),
                ("start_time", "<=", end_utc),
            ]
            appointments = firebase_service.list("appointments", Appointment, filters=filters)
            appointments.sort(key=lambda item: _to_naive_utc(item.start_time))

            pipeline = PreConsultationPipeline(tenant_id=tenant_id, user_id=tenant_id)
            counters = {
                "appointments_total": len(appointments),
                "eligible_today": 0,
                "generated": 0,
                "reused": 0,
                "skipped": 0,
                "existing": 0,
                "failed": 0,
                "skipped_status": 0,
                "missing_patient": 0,
            }

            details: List[Dict[str, Any]] = []
            for appointment in appointments:
                if _normalize_status(appointment.status) in TODAY_PREGEN_EXCLUDED:
                    counters["skipped_status"] += 1
                    continue

                patient = firebase_service.get("patients", appointment.patient_id, Patient)
                if not patient or patient.psychologist_id != tenant_id:
                    counters["missing_patient"] += 1
                    continue

                counters["eligible_today"] += 1
                result = await pipeline.ensure_report_for_appointment(
                    appointment=appointment,
                    patient=patient,
                    force=force,
                    trigger=f"daily_batch:{trigger}",
                )

                outcome = result.get("outcome")
                if outcome == "generated":
                    counters["generated"] += 1
                elif outcome == "reused":
                    counters["reused"] += 1
                elif outcome == "skipped":
                    counters["skipped"] += 1
                elif outcome == "existing":
                    counters["existing"] += 1
                elif outcome == "failed":
                    counters["failed"] += 1

                details.append(
                    {
                        "appointment_id": appointment.id,
                        "patient_id": patient.id,
                        "status": result.get("status"),
                        "outcome": outcome,
                    }
                )

            summary_text = (
                "Pré-relatórios do dia processados. "
                f"Elegíveis: {counters['eligible_today']}. "
                f"Gerados: {counters['generated']}. "
                f"Reaproveitados: {counters['reused']}. "
                f"Prontos em cache: {counters['existing']}. "
                f"Sem contexto: {counters['skipped']}. "
                f"Falhas: {counters['failed']}."
            )

            run_payload = {
                "status": "completed",
                "trigger": trigger,
                "timezone": timezone_name,
                "local_date": local_date,
                "window_start_utc": start_utc,
                "window_end_utc": end_utc,
                "counters": counters,
                "summary": summary_text,
                "details_preview": details[:40],
                "updated_at": datetime.utcnow(),
            }
            run_doc_ref.set(run_payload, merge=True)

            await self._notify_tenant(psychologist, summary_text, {"local_date": local_date, **counters})

            return {
                "tenant_id": tenant_id,
                "status": "completed",
                "local_date": local_date,
                "timezone": timezone_name,
                "summary": summary_text,
                "counters": counters,
            }
        except Exception as exc:
            run_doc_ref.set(
                {
                    "status": "failed",
                    "error": str(exc),
                    "updated_at": datetime.utcnow(),
                },
                merge=True,
            )
            raise

    async def run_for_all_tenants(self) -> Dict[str, Any]:
        psychologists = firebase_service.list("psychologists", Psychologist)
        totals = {
            "tenants": len(psychologists),
            "completed": 0,
            "already_processed": 0,
            "outside_window": 0,
            "failed": 0,
        }
        responses: List[Dict[str, Any]] = []

        for psychologist in psychologists:
            try:
                result = await self.run_for_tenant_id(
                    psychologist.id,
                    force=False,
                    trigger="scheduler",
                    honor_schedule_window=True,
                )
            except Exception as exc:
                logger.exception("Falha no job diário de pré-consulta para tenant %s", psychologist.id)
                result = {
                    "tenant_id": psychologist.id,
                    "status": "failed",
                    "error": str(exc),
                }

            status = result.get("status")
            if status in totals:
                totals[status] += 1
            else:
                totals["failed"] += 1
            responses.append(result)

        logger.info("Daily pre-consultation batch finished: %s", totals)
        return {
            "status": "completed",
            "totals": totals,
            "tenants_preview": responses[:30],
        }


daily_pre_consultation_scheduler: Optional[DailyPreConsultationScheduler] = None


def get_daily_pre_consultation_scheduler() -> DailyPreConsultationScheduler:
    global daily_pre_consultation_scheduler
    if daily_pre_consultation_scheduler is None:
        daily_pre_consultation_scheduler = DailyPreConsultationScheduler()
    return daily_pre_consultation_scheduler
