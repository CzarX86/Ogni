"""Admin Overview Dashboard Module

Endpoints for admin overview, AI insights, and finance dashboard.
Extracted from the monolithic admin.py.
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from app.services.auth import get_current_user, is_owner
from app.services.firebase import firebase_service
from ._shared import (
    _ensure_owner,
    _to_iso,
    _to_iso_deep,
    _coerce_datetime,
    _coerce_float,
    _shift_month_start,
    _month_key,
    _month_label,
    _tomorrow_brt_midnight_utc,
)

router = APIRouter(prefix="/admin", tags=["admin"])

TZ_BRT = ZoneInfo("America/Sao_Paulo")


# ============================================================================
# Local Helpers (extracted from admin.py — dict-based versions)
# ============================================================================


def _monthly_subscription_amount(subscription: Dict[str, Any]) -> float:
    """Normalize subscription amount to monthly from a subscription dict."""
    amount = _coerce_float(subscription.get("amount"), 0.0)
    cycle = str(subscription.get("billing_cycle") or "monthly").strip().lower()
    if cycle == "yearly":
        return amount / 12.0
    return amount


# ============================================================================
# API Endpoints
# ============================================================================


@router.get("/overview")
async def get_admin_overview(owner: bool = Depends(is_owner)):
    _ensure_owner(owner)

    psychologists_docs = list(firebase_service.db.collection("psychologists").stream())
    feedback_docs = list(firebase_service.db.collection("chat_feedback").stream())

    total_psychologists = len(psychologists_docs)
    setup_pending = 0
    active_subscriptions = 0
    trialing_subscriptions = 0
    support_pending = 0

    for doc in psychologists_docs:
        item = doc.to_dict() or {}
        setup_completed = bool(item.get("setup_completed"))
        subscription = item.get("subscription") or {}
        subscription_status = (subscription.get("status") or "inactive").lower()

        if not setup_completed:
            setup_pending += 1
        if subscription_status == "active":
            active_subscriptions += 1
        if subscription_status == "trialing":
            trialing_subscriptions += 1
        if (not setup_completed) or subscription_status in {"inactive", "past_due", "canceled"}:
            support_pending += 1

    feedback_pending = 0
    for doc in feedback_docs:
        item = doc.to_dict() or {}
        status = item.get("status") or "pending_curation"
        if status == "pending_curation":
            feedback_pending += 1

    return {
        "total_psychologists": total_psychologists,
        "setup_pending": setup_pending,
        "active_subscriptions": active_subscriptions,
        "trialing_subscriptions": trialing_subscriptions,
        "support_pending": support_pending,
        "feedback_pending": feedback_pending,
        "feedback_total": len(feedback_docs),
        "generated_at": datetime.utcnow().isoformat(),
    }


@router.get("/ai/insights")
async def get_admin_ai_insights(
    days: int = Query(default=30, ge=1, le=180),
    owner: bool = Depends(is_owner),
):
    _ensure_owner(owner)

    now = datetime.utcnow()
    window_start = now - timedelta(days=days)
    trend_days = min(days, 14)
    trend_start = now - timedelta(days=trend_days - 1)

    docs = list(firebase_service.db.collection("ai_usage_logs").stream())

    model_map: Dict[str, Dict[str, Any]] = {}
    feature_map: Dict[str, Dict[str, Any]] = {}
    automation_map: Dict[str, Dict[str, Any]] = {}
    call_type_map: Dict[str, Dict[str, Any]] = {}
    tenant_ids: set[str] = set()
    daily_trend_map: Dict[str, Dict[str, Any]] = {}

    for index in range(trend_days):
        bucket_day = (trend_start + timedelta(days=index)).date()
        day_key = bucket_day.isoformat()
        daily_trend_map[day_key] = {
            "date": day_key,
            "calls": 0,
            "tokens": 0,
            "cost_usd": 0.0,
        }

    totals = {
        "calls": 0,
        "tokens": 0,
        "cost_usd": 0.0,
        "cost_brl": 0.0,
        "automations_calls": 0,
    }

    for doc in docs:
        data = doc.to_dict() or {}
        timestamp = _coerce_datetime(data.get("timestamp")) or _coerce_datetime(data.get("created_at"))
        if not timestamp or timestamp < window_start:
            continue

        total_tokens = int(data.get("total_tokens") or 0)
        if total_tokens <= 0:
            input_tokens = int(data.get("input_tokens") or 0)
            output_tokens = int(data.get("output_tokens") or 0)
            total_tokens = max(0, input_tokens + output_tokens)

        cost_usd = _coerce_float(data.get("estimated_cost_usd"), 0.0)
        cost_brl = _coerce_float(data.get("estimated_cost_brl"), 0.0)
        model_id = str(data.get("model") or "unknown").strip().lower() or "unknown"
        call_type = str(data.get("call_type") or "chat").strip().lower() or "chat"
        feature_id = str(
            data.get("function_name")
            or data.get("context_type")
            or data.get("agent_name")
            or "feature_desconhecida"
        ).strip()
        tenant_id = str(data.get("tenant_id") or "").strip()

        totals["calls"] += 1
        totals["tokens"] += total_tokens
        totals["cost_usd"] += cost_usd
        totals["cost_brl"] += cost_brl
        if tenant_id:
            tenant_ids.add(tenant_id)

        model_row = model_map.get(model_id)
        if not model_row:
            model_row = {
                "model": model_id,
                "calls": 0,
                "tokens": 0,
                "cost_usd": 0.0,
            }
            model_map[model_id] = model_row
        model_row["calls"] += 1
        model_row["tokens"] += total_tokens
        model_row["cost_usd"] += cost_usd

        feature_row = feature_map.get(feature_id)
        if not feature_row:
            feature_row = {
                "feature": feature_id,
                "calls": 0,
                "tokens": 0,
            }
            feature_map[feature_id] = feature_row
        feature_row["calls"] += 1
        feature_row["tokens"] += total_tokens

        call_type_row = call_type_map.get(call_type)
        if not call_type_row:
            call_type_row = {
                "type": call_type,
                "calls": 0,
            }
            call_type_map[call_type] = call_type_row
        call_type_row["calls"] += 1

        if call_type in {"user_automation", "background"}:
            totals["automations_calls"] += 1
            automation_row = automation_map.get(feature_id)
            if not automation_row:
                automation_row = {
                    "name": feature_id,
                    "calls": 0,
                    "tokens": 0,
                }
                automation_map[feature_id] = automation_row
            automation_row["calls"] += 1
            automation_row["tokens"] += total_tokens

        day_key = timestamp.date().isoformat()
        if day_key in daily_trend_map:
            daily_trend_map[day_key]["calls"] += 1
            daily_trend_map[day_key]["tokens"] += total_tokens
            daily_trend_map[day_key]["cost_usd"] += cost_usd

    models = sorted(model_map.values(), key=lambda item: (item["tokens"], item["calls"]), reverse=True)
    features = sorted(feature_map.values(), key=lambda item: (item["calls"], item["tokens"]), reverse=True)
    automations = sorted(automation_map.values(), key=lambda item: (item["calls"], item["tokens"]), reverse=True)
    call_types = sorted(call_type_map.values(), key=lambda item: item["calls"], reverse=True)
    daily_trend = sorted(daily_trend_map.values(), key=lambda item: item["date"])

    total_calls = max(1, totals["calls"])
    for row in models:
        row["share_pct"] = round((row["calls"] / total_calls) * 100, 2)
        row["cost_usd"] = round(float(row["cost_usd"]), 6)
    for row in features:
        row["share_pct"] = round((row["calls"] / total_calls) * 100, 2)
    for row in call_types:
        row["share_pct"] = round((row["calls"] / total_calls) * 100, 2)
    for row in automations:
        row["share_pct"] = round((row["calls"] / total_calls) * 100, 2)
    for row in daily_trend:
        row["cost_usd"] = round(float(row["cost_usd"]), 6)

    risk_flags: List[Dict[str, Any]] = []
    if models:
        top_model = models[0]
        if float(top_model.get("share_pct", 0.0)) >= 75.0:
            risk_flags.append({
                "id": "model_concentration",
                "severity": "warning",
                "title": "Alta concentracao em um unico modelo",
                "detail": f"{top_model['model']} representa {top_model['share_pct']}% das chamadas no periodo.",
            })

    if totals["calls"] > 0:
        automation_ratio = (totals["automations_calls"] / totals["calls"]) * 100
        if automation_ratio >= 65:
            risk_flags.append({
                "id": "automation_pressure",
                "severity": "info",
                "title": "Automacao com participacao elevada",
                "detail": f"{automation_ratio:.1f}% das chamadas vieram de fluxos automaticos/background.",
            })

    recent_24h_tokens = 0
    previous_days_tokens = 0
    cutoff_24h = now - timedelta(hours=24)
    for doc in docs:
        data = doc.to_dict() or {}
        timestamp = _coerce_datetime(data.get("timestamp")) or _coerce_datetime(data.get("created_at"))
        if not timestamp or timestamp < window_start:
            continue
        total_tokens = int(data.get("total_tokens") or 0)
        if total_tokens <= 0:
            total_tokens = int(data.get("input_tokens") or 0) + int(data.get("output_tokens") or 0)
        if timestamp >= cutoff_24h:
            recent_24h_tokens += max(0, total_tokens)
        else:
            previous_days_tokens += max(0, total_tokens)

    if days > 1:
        baseline_days = max(1, days - 1)
        baseline_avg = previous_days_tokens / baseline_days
        if baseline_avg > 0 and recent_24h_tokens >= baseline_avg * 2.0:
            risk_flags.append({
                "id": "token_spike",
                "severity": "warning",
                "title": "Pico de tokens nas ultimas 24h",
                "detail": f"Consumo recente ({recent_24h_tokens} tokens) acima de 2x da media diaria da janela.",
            })

    return {
        "window_days": days,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "totals": {
            "calls": totals["calls"],
            "tokens": totals["tokens"],
            "cost_usd": round(float(totals["cost_usd"]), 6),
            "cost_brl": round(float(totals["cost_brl"]), 6),
            "tenants_active": len(tenant_ids),
            "automations_calls": totals["automations_calls"],
            "avg_tokens_per_call": round((totals["tokens"] / totals["calls"]), 2) if totals["calls"] > 0 else 0.0,
        },
        "models": models[:10],
        "features": features[:10],
        "automations": automations[:10],
        "call_types": call_types,
        "daily_trend": daily_trend,
        "risk_flags": risk_flags,
    }


@router.get("/finance/dashboard")
async def get_admin_finance_dashboard(
    months: int = Query(default=6, ge=3, le=18),
    owner: bool = Depends(is_owner),
):
    _ensure_owner(owner)

    now = datetime.utcnow()
    month_start = datetime(now.year, now.month, 1)
    month_keys: List[str] = []
    trend_by_month: Dict[str, Dict[str, Any]] = {}
    for index in range(months):
        bucket_start = _shift_month_start(month_start, -(months - 1 - index))
        key = _month_key(bucket_start)
        month_keys.append(key)
        trend_by_month[key] = {
            "month_key": key,
            "month_label": _month_label(key),
            "new_subscriptions": 0,
            "new_mrr": 0.0,
            "cumulative_mrr": 0.0,
        }

    status_keys = ["active", "trialing", "past_due", "canceled", "inactive"]
    status_counts: Dict[str, int] = {key: 0 for key in status_keys}
    plan_breakdown_map: Dict[str, Dict[str, Any]] = {}
    upcoming_renewals: List[Dict[str, Any]] = []
    trial_expirations: List[Dict[str, Any]] = []
    attention_accounts: List[Dict[str, Any]] = []
    total_mrr = 0.0

    psychologists_docs = list(firebase_service.db.collection("psychologists").stream())
    for doc in psychologists_docs:
        raw = doc.to_dict() or {}
        psychologist_id = raw.get("id") or doc.id
        name = raw.get("name") or "Psicologo"
        email = raw.get("email") or ""
        subscription = raw.get("subscription") or {}

        status = str(subscription.get("status") or "inactive").strip().lower()
        if status not in status_counts:
            status = "inactive"
        status_counts[status] += 1

        plan_name = str(subscription.get("plan_name") or "Plano nao definido").strip() or "Plano nao definido"
        monthly_amount = _monthly_subscription_amount(subscription)
        started_at = _coerce_datetime(subscription.get("started_at"))
        next_billing_date = _coerce_datetime(subscription.get("next_billing_date"))
        trial_ends_at = _coerce_datetime(subscription.get("trial_ends_at"))
        cancel_at_period_end = bool(subscription.get("cancel_at_period_end"))

        if status in {"active", "trialing"}:
            total_mrr += monthly_amount
            plan_row = plan_breakdown_map.get(plan_name)
            if not plan_row:
                plan_row = {
                    "plan_name": plan_name,
                    "active": 0,
                    "trialing": 0,
                    "mrr": 0.0,
                }
                plan_breakdown_map[plan_name] = plan_row
            if status == "active":
                plan_row["active"] += 1
            else:
                plan_row["trialing"] += 1
            plan_row["mrr"] += monthly_amount

        if started_at:
            started_key = _month_key(started_at)
            if started_key in trend_by_month:
                trend_by_month[started_key]["new_subscriptions"] += 1
                trend_by_month[started_key]["new_mrr"] += monthly_amount

        if next_billing_date and status in {"active", "trialing"}:
            days_left = (next_billing_date.date() - now.date()).days
            if 0 <= days_left <= 30:
                upcoming_renewals.append(
                    {
                        "psychologist_id": psychologist_id,
                        "name": name,
                        "email": email,
                        "plan_name": plan_name,
                        "status": status,
                        "date": _to_iso(next_billing_date),
                        "days_left": days_left,
                        "mrr": round(monthly_amount, 2),
                    }
                )

        if trial_ends_at and status == "trialing":
            days_left = (trial_ends_at.date() - now.date()).days
            if 0 <= days_left <= 30:
                trial_expirations.append(
                    {
                        "psychologist_id": psychologist_id,
                        "name": name,
                        "email": email,
                        "plan_name": plan_name,
                        "trial_ends_at": _to_iso(trial_ends_at),
                        "days_left": days_left,
                        "mrr": round(monthly_amount, 2),
                    }
                )

        if status in {"past_due", "inactive", "canceled"} or cancel_at_period_end:
            reason = "cancel_at_period_end" if cancel_at_period_end and status not in {"past_due", "inactive", "canceled"} else status
            attention_accounts.append(
                {
                    "psychologist_id": psychologist_id,
                    "name": name,
                    "email": email,
                    "plan_name": plan_name,
                    "status": status,
                    "reason": reason,
                    "next_billing_date": _to_iso(next_billing_date),
                    "trial_ends_at": _to_iso(trial_ends_at),
                    "mrr": round(monthly_amount, 2),
                }
            )

    cumulative_mrr = 0.0
    monthly_trend: List[Dict[str, Any]] = []
    for key in month_keys:
        row = trend_by_month[key]
        cumulative_mrr += row["new_mrr"]
        monthly_trend.append(
            {
                **row,
                "new_mrr": round(row["new_mrr"], 2),
                "cumulative_mrr": round(cumulative_mrr, 2),
            }
        )

    active_plus_trialing = status_counts["active"] + status_counts["trialing"]
    plan_breakdown = sorted(
        [
            {
                **item,
                "mrr": round(item["mrr"], 2),
                "accounts": int(item["active"] + item["trialing"]),
            }
            for item in plan_breakdown_map.values()
        ],
        key=lambda value: (value["mrr"], value["accounts"]),
        reverse=True,
    )
    top_plan = plan_breakdown[0] if plan_breakdown else None

    upcoming_renewals.sort(key=lambda value: (value["days_left"], value.get("name") or ""))
    trial_expirations.sort(key=lambda value: (value["days_left"], value.get("name") or ""))
    attention_accounts.sort(key=lambda value: (value.get("reason") != "past_due", value.get("name") or ""))

    mrr = round(total_mrr, 2)
    arr = round(mrr * 12, 2)
    average_ticket = round((mrr / active_plus_trialing), 2) if active_plus_trialing > 0 else 0.0

    return {
        "kpis": {
            "psychologists_total": len(psychologists_docs),
            "subscriptions_active": status_counts["active"],
            "subscriptions_trialing": status_counts["trialing"],
            "subscriptions_past_due": status_counts["past_due"],
            "subscriptions_canceled": status_counts["canceled"],
            "subscriptions_inactive": status_counts["inactive"],
            "pending_subscriptions": status_counts["inactive"] + status_counts["past_due"],
            "monthly_run_rate_mrr": mrr,
            "annual_run_rate_arr": arr,
            "average_ticket_mrr": average_ticket,
        },
        "plan_breakdown": plan_breakdown,
        "top_plan": top_plan,
        "monthly_trend": monthly_trend,
        "upcoming_renewals": upcoming_renewals[:20],
        "trial_expirations": trial_expirations[:20],
        "attention_accounts": attention_accounts[:40],
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "window_months": months,
        "renewal_window_days": 30,
    }
