from app.models.schemas import AIUsageLog, AIToolCall
from app.services.supabase import get_supabase_client
from typing import Optional, Any, Dict, Tuple, Iterable, List
import os
import re
import json
from datetime import datetime, timezone


class UsageTrackingService:
    def __init__(self):
        # Fallback pricing in USD per 1K tokens. Admin rules can override by effective date.
        self.pricing = {
            "gpt-4o": {"input": 0.005, "output": 0.015},
            "gpt-4o-mini": {"input": 0.00015, "output": 0.0006},
            "deepseek-chat": {"input": 0.00014, "output": 0.00028},
        }
        self.pricing.update(self._load_pricing_overrides())
        self.usd_to_brl = float(os.getenv("AI_USD_TO_BRL", "5.0"))
        self.pricing_collection = os.getenv("AI_MODEL_PRICING_COLLECTION", "ai_model_pricing")
        self.store_full_text = os.getenv("AI_LOG_FULL_TEXT", "0") == "1"
        self.store_preview = os.getenv("AI_LOG_PREVIEW", "1") != "0"

    @staticmethod
    def _coerce_int(value: Any) -> int:
        if value is None:
            return 0
        if isinstance(value, bool):
            return int(value)
        if isinstance(value, int):
            return value
        if isinstance(value, float):
            return int(round(value))
        try:
            parsed = float(str(value).strip())
            return int(round(parsed))
        except (TypeError, ValueError):
            return 0

    @staticmethod
    def _coerce_float(value: Any) -> float:
        if value is None:
            return 0.0
        if isinstance(value, bool):
            return float(value)
        if isinstance(value, (int, float)):
            return float(value)
        try:
            return float(str(value).strip())
        except (TypeError, ValueError):
            return 0.0

    @staticmethod
    def _read_field(payload: Any, key: str) -> Any:
        if payload is None:
            return None
        if isinstance(payload, dict):
            return payload.get(key)
        return getattr(payload, key, None)

    @staticmethod
    def _coerce_datetime(value: Any) -> Optional[datetime]:
        if isinstance(value, datetime):
            if value.tzinfo is not None:
                return value.astimezone(timezone.utc).replace(tzinfo=None)
            return value
        if isinstance(value, str):
            raw = value.strip()
            if not raw:
                return None
            try:
                parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
            except Exception:
                return None
            if parsed.tzinfo is not None:
                return parsed.astimezone(timezone.utc).replace(tzinfo=None)
            return parsed
        return None

    @classmethod
    def _has_any_field(cls, payload: Any, keys: Iterable[str]) -> bool:
        for key in keys:
            if cls._read_field(payload, key) is not None:
                return True
        return False

    @classmethod
    def _parse_tokens_from_payload(cls, payload: Any) -> Optional[Tuple[int, int]]:
        if payload is None:
            return None

        input_keys = ("prompt_tokens", "input_tokens", "prompt_token_count", "input_token_count", "request_tokens")
        output_keys = ("completion_tokens", "output_tokens", "completion_token_count", "output_token_count", "response_tokens")
        total_keys = ("total_tokens", "total_token_count")

        has_usage_fields = cls._has_any_field(payload, [*input_keys, *output_keys, *total_keys])
        if not has_usage_fields:
            return None

        input_tokens = 0
        for key in input_keys:
            input_tokens = cls._coerce_int(cls._read_field(payload, key))
            if input_tokens:
                break

        output_tokens = 0
        for key in output_keys:
            output_tokens = cls._coerce_int(cls._read_field(payload, key))
            if output_tokens:
                break

        total_tokens = 0
        for key in total_keys:
            total_tokens = cls._coerce_int(cls._read_field(payload, key))
            if total_tokens:
                break

        if total_tokens > 0 and input_tokens + output_tokens == 0:
            input_tokens = total_tokens

        return max(input_tokens, 0), max(output_tokens, 0)

    @classmethod
    def _iter_usage_candidates(cls, response: Any, usage: Any) -> Iterable[Any]:
        initial = []
        if usage is not None:
            initial.append(usage)
        if response is not None:
            initial.append(response)
            initial.append(getattr(response, "usage", None))
            initial.append(getattr(response, "token_usage", None))
            initial.append(getattr(response, "metrics", None))

        queue = [item for item in initial if item is not None]
        seen = set()
        nested_keys = ("usage", "token_usage", "metrics", "response_metadata")

        while queue:
            current = queue.pop(0)
            marker = id(current)
            if marker in seen:
                continue
            seen.add(marker)
            yield current

            for key in nested_keys:
                nested = cls._read_field(current, key)
                if nested is not None:
                    queue.append(nested)

    def extract_token_usage(self, response: Any = None, usage: Any = None) -> Tuple[int, int]:
        """
        Extract input/output token counts across provider-specific usage payloads.
        """
        best_input = 0
        best_output = 0
        best_total = 0

        for candidate in self._iter_usage_candidates(response=response, usage=usage):
            parsed = self._parse_tokens_from_payload(candidate)
            if parsed is None:
                continue
            input_tokens, output_tokens = parsed
            score = input_tokens + output_tokens
            if score >= best_total:
                best_input = input_tokens
                best_output = output_tokens
                best_total = score

        return best_input, best_output

    @staticmethod
    def _normalize_model_key(model: str) -> str:
        normalized = (model or "").strip().lower()
        if "/" in normalized:
            normalized = normalized.split("/")[-1].strip()
        return normalized

    def _model_lookup_candidates(self, model: str) -> List[str]:
        normalized = self._normalize_model_key(model)
        if not normalized:
            return []

        candidates = [normalized]

        # Handle versioned aliases and provider-prefixed model ids.
        for known in ("gpt-4o-mini", "gpt-4o", "deepseek-chat"):
            if normalized.startswith(known):
                if known not in candidates:
                    candidates.append(known)
        if normalized.startswith("deepseek"):
            if "deepseek-chat" not in candidates:
                candidates.append("deepseek-chat")

        return candidates

    def list_pricing_rules(self) -> List[Dict[str, Any]]:
        """
        Returns model pricing rules from ai_pricing table.
        """
        rules: List[Dict[str, Any]] = []
        try:
            supabase = get_supabase_client()
            result = supabase.table("ai_pricing").select("*").execute()
            for row in result.data:
                model_id = self._normalize_model_key(
                    str(row.get("model_id") or row.get("model") or "")
                )
                effective_from = self._coerce_datetime(row.get("effective_from"))
                if not model_id or effective_from is None:
                    continue
                rules.append(
                    {
                        "id": row.get("id"),
                        "model_id": model_id,
                        "effective_from": effective_from,
                        "input": max(0.0, self._coerce_float(row.get("input_price"))),
                        "output": max(0.0, self._coerce_float(row.get("output_price"))),
                    }
                )
        except Exception:
            return []

        rules.sort(
            key=lambda item: (item["model_id"], item["effective_from"]), reverse=True
        )
        return rules

    def _resolve_model_pricing(
        self,
        model: str,
        at: Optional[Any] = None,
        pricing_rules: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, float]:
        candidates = self._model_lookup_candidates(model)
        normalized = candidates[0] if candidates else ""
        at_dt = self._coerce_datetime(at) or datetime.now(timezone.utc).replace(tzinfo=None)

        effective_rules = pricing_rules or []

        if candidates and effective_rules:
            matching = [item for item in effective_rules if str(item.get("model_id") or "") in candidates]
            eligible = [item for item in matching if (self._coerce_datetime(item.get("effective_from")) or at_dt) <= at_dt]
            if eligible:
                eligible.sort(key=lambda item: self._coerce_datetime(item.get("effective_from")) or at_dt, reverse=True)
                selected = eligible[0]
                return {
                    "input": max(0.0, self._coerce_float(selected.get("input"))),
                    "output": max(0.0, self._coerce_float(selected.get("output"))),
                }

        if normalized in self.pricing:
            return self.pricing[normalized]
        for known in ("gpt-4o-mini", "gpt-4o", "deepseek-chat"):
            if normalized.startswith(known):
                return self.pricing.get(known, {"input": 0.0, "output": 0.0})
        if normalized.startswith("deepseek"):
            return self.pricing.get("deepseek-chat", {"input": 0.0, "output": 0.0})

        return {"input": 0.0, "output": 0.0}

    def estimate_cost(
        self,
        model: str,
        input_tokens: int,
        output_tokens: int,
        at: Optional[Any] = None,
        pricing_rules: Optional[List[Dict[str, Any]]] = None,
    ) -> Tuple[float, float]:
        model_pricing = self._resolve_model_pricing(model=model, at=at, pricing_rules=pricing_rules)
        cost_usd = (input_tokens / 1000 * model_pricing["input"]) + (output_tokens / 1000 * model_pricing["output"])
        cost_brl = cost_usd * self.usd_to_brl
        return cost_usd, cost_brl

    def _load_pricing_overrides(self) -> Dict[str, Dict[str, float]]:
        raw = os.getenv("AI_MODEL_PRICING_JSON", "").strip()
        if not raw:
            return {}
        try:
            parsed = json.loads(raw)
        except Exception:
            return {}

        if not isinstance(parsed, dict):
            return {}

        normalized: Dict[str, Dict[str, float]] = {}
        for model_key, value in parsed.items():
            if not isinstance(value, dict):
                continue
            normalized_key = self._normalize_model_key(str(model_key))
            if not normalized_key:
                continue
            normalized[normalized_key] = {
                "input": max(0.0, self._coerce_float(value.get("input"))),
                "output": max(0.0, self._coerce_float(value.get("output"))),
            }
        return normalized

    def _sanitize_text(self, text: str) -> str:
        if not text:
            return ""
        sanitized = text
        sanitized = re.sub(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", "[email]", sanitized)
        sanitized = re.sub(r"https?://\S+", "[link]", sanitized)
        sanitized = re.sub(r"\b\d{11,14}\b", "[documento]", sanitized)
        sanitized = re.sub(r"\b\d{8,}\b", "[numero]", sanitized)
        return sanitized

    def _preview(self, text: str, limit: int = 220) -> str:
        if not text:
            return ""
        clean = self._sanitize_text(text).strip().replace("\n", " ")
        return clean if len(clean) <= limit else f"{clean[:limit]}..."

    def log_usage(
        self,
        tenant_id: str,
        agent_name: str,
        function_name: str,
        model: str,
        input_tokens: int,
        output_tokens: int,
        provider: str = "openai",
        user_id: Optional[str] = None,
        call_type: Optional[str] = None,
        context_type: Optional[str] = None,
        context_id: Optional[str] = None,
        input_text: Optional[str] = None,
        output_text: Optional[str] = None,
        metadata: Optional[dict] = None
    ):
        safe_input_tokens = max(0, self._coerce_int(input_tokens))
        safe_output_tokens = max(0, self._coerce_int(output_tokens))
        total_tokens = safe_input_tokens + safe_output_tokens

        # Calculate cost based on selected model pricing.
        pricing_rules = self.list_pricing_rules()
        cost_usd, cost_brl = self.estimate_cost(
            model=model,
            input_tokens=safe_input_tokens,
            output_tokens=safe_output_tokens,
            at=datetime.now(timezone.utc).replace(tzinfo=None),
            pricing_rules=pricing_rules,
        )

        usage_log = AIUsageLog(
            tenant_id=tenant_id,
            user_id=user_id,
            agent_name=agent_name,
            function_name=function_name,
            call_type=call_type,
            context_type=context_type,
            context_id=context_id,
            input_text=input_text if self.store_full_text else None,
            output_text=output_text if self.store_full_text else None,
            input_preview=self._preview(input_text or "") if self.store_preview else None,
            output_preview=self._preview(output_text or "") if self.store_preview else None,
            metadata=metadata,
            model=model,
            input_tokens=safe_input_tokens,
            output_tokens=safe_output_tokens,
            total_tokens=total_tokens,
            estimated_cost_usd=cost_usd,
            estimated_cost_brl=cost_brl
        )

        # Persist using supabase-py (maps tenant_id to psychologist_id for PG table schema)
        supabase = get_supabase_client()
        usage_log_data = usage_log.model_dump()
        pg_record = {
            "psychologist_id": usage_log_data.get("tenant_id"),
            "model_id": usage_log_data.get("model", ""),
            "input_tokens": safe_input_tokens,
            "output_tokens": safe_output_tokens,
            "duration_ms": None,
        }
        supabase.table("ai_usage_logs").insert(pg_record).execute()
        return usage_log

    def log_tool_call(
        self,
        *,
        tenant_id: str,
        agent_name: str,
        tool_name: str,
        user_id: Optional[str] = None,
        tool_args: Optional[Any] = None,
        result: Optional[Any] = None,
        duration_ms: float = 0.0,
        success: bool = True,
        error_message: Optional[str] = None,
        trace_id: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> AIToolCall:
        args_preview = ""
        result_preview = ""
        try:
            args_preview = self._preview(json.dumps(tool_args, ensure_ascii=False, default=str))
        except Exception:
            args_preview = self._preview(str(tool_args))

        try:
            result_preview = self._preview(json.dumps(result, ensure_ascii=False, default=str))
        except Exception:
            result_preview = self._preview(str(result))

        tool_call = AIToolCall(
            tenant_id=tenant_id,
            user_id=user_id,
            agent_name=agent_name,
            tool_name=tool_name,
            tool_args_preview=args_preview,
            result_preview=result_preview,
            duration_ms=round(max(0.0, float(duration_ms or 0.0)), 2),
            success=bool(success),
            error_message=error_message,
            trace_id=trace_id,
            metadata=metadata,
        )

        # Persist using supabase-py (maps to ai_tool_calls table)
        supabase = get_supabase_client()
        tool_call_data = tool_call.model_dump()
        pg_record = {
            "psychologist_id": tool_call_data.get("tenant_id"),
            "tool_name": tool_call_data.get("tool_name", ""),
            "input": {"args_preview": tool_call_data.get("tool_args_preview", "")},
            "output": {"result_preview": tool_call_data.get("result_preview", "")},
            "duration_ms": round(max(0, float(duration_ms or 0.0))),
        }
        supabase.table("ai_tool_calls").insert(pg_record).execute()
        return tool_call


# Singleton instance
usage_tracker = UsageTrackingService()
