from copy import deepcopy
from datetime import datetime
from typing import Any, Dict, List

from app.services.supabase import get_supabase_client

ORB_CONFIG_COLLECTION = "app_config"
ORB_CONFIG_DOC_ID = "orb_branding"
ORB_VERSION_IDS = ("classic", "premium", "rorschach")
ORB_FINE_TUNING_STATES = ("idle", "listening", "thinking", "speaking", "success", "error")


def _base_state_tuning() -> Dict[str, Dict[str, Any]]:
    return {
        "idle": {
            "color_hex": "#000000",
            "motion_speed": 0.05,
            "flow_direction": 1.0,
            "warp": 0.45,
            "threshold": 0.52,
            "edge_softness": 0.06,
            "response_intensity": 1.0,
            "reaction_speed": 1.0,
            "focus_points": [{"x": 0.5, "y": 0.5}],
            "radial_speed": 0.0,
        },
        "listening": {
            "color_hex": "#000000",
            "motion_speed": 0.10,
            "flow_direction": 1.0,
            "warp": 0.55,
            "threshold": 0.50,
            "edge_softness": 0.06,
            "response_intensity": 1.0,
            "reaction_speed": 1.0,
            "focus_points": [{"x": 0.5, "y": 0.5}],
            "radial_speed": 0.0,
        },
        "thinking": {
            "color_hex": "#000000",
            "motion_speed": 0.14,
            "flow_direction": 1.0,
            "warp": 0.85,
            "threshold": 0.53,
            "edge_softness": 0.06,
            "response_intensity": 1.0,
            "reaction_speed": 1.0,
            "focus_points": [{"x": 0.5, "y": 0.5}],
            "radial_speed": 0.0,
        },
        "speaking": {
            "color_hex": "#000000",
            "motion_speed": 0.12,
            "flow_direction": 1.0,
            "warp": 0.65,
            "threshold": 0.50,
            "edge_softness": 0.06,
            "response_intensity": 1.0,
            "reaction_speed": 1.0,
            "focus_points": [{"x": 0.5, "y": 0.5}],
            "radial_speed": 0.0,
        },
        "success": {
            "color_hex": "#0f7a2c",
            "motion_speed": 0.06,
            "flow_direction": 1.0,
            "warp": 0.35,
            "threshold": 0.48,
            "edge_softness": 0.06,
            "response_intensity": 1.0,
            "reaction_speed": 1.0,
            "focus_points": [{"x": 0.5, "y": 0.5}],
            "radial_speed": 0.0,
        },
        "error": {
            "color_hex": "#a51616",
            "motion_speed": 0.11,
            "flow_direction": 1.0,
            "warp": 0.75,
            "threshold": 0.58,
            "edge_softness": 0.06,
            "response_intensity": 1.0,
            "reaction_speed": 1.0,
            "focus_points": [{"x": 0.5, "y": 0.5}],
            "radial_speed": 0.0,
        },
    }


def _state_tuning_for_version(version_id: str) -> Dict[str, Dict[str, Any]]:
    base = _base_state_tuning()
    if version_id != "rorschach":
        return base

    base["idle"]["color_hex"] = "#080808"
    base["idle"]["motion_speed"] = 0.02
    base["idle"]["threshold"] = 0.56

    base["listening"]["motion_speed"] = 0.12
    base["listening"]["warp"] = 0.75
    base["listening"]["threshold"] = 0.52
    base["listening"]["radial_speed"] = 0.5

    base["thinking"]["color_hex"] = "#1a1a1a"
    base["thinking"]["motion_speed"] = 0.15
    base["thinking"]["warp"] = 0.95
    base["thinking"]["threshold"] = 0.58
    base["thinking"]["radial_speed"] = 0.2

    base["speaking"]["motion_speed"] = 0.14
    base["speaking"]["flow_direction"] = -1.0
    base["speaking"]["warp"] = 0.85
    base["speaking"]["threshold"] = 0.53
    base["speaking"]["radial_speed"] = 0.8

    base["success"]["motion_speed"] = 0.05
    base["success"]["warp"] = 0.40
    base["success"]["threshold"] = 0.50

    base["error"]["color_hex"] = "#8a0000"
    base["error"]["motion_speed"] = 0.20
    base["error"]["warp"] = 1.20
    base["error"]["threshold"] = 0.60
    base["error"]["radial_speed"] = 2.0

    return base


def default_orb_branding_config() -> Dict[str, Any]:
    return {
        "official_name": "Rorschach",
        "official_version": "rorschach",
        "landing_version": "rorschach",
        "versions": {
            "classic": {
                "display_name": "Classic Neumorphic",
                "tagline": "Primeira geração orgânica.",
                "tuning": {
                    "scale": 1.0,
                    "brightness": 100,
                    "contrast": 100,
                    "saturation": 100,
                    "hue_rotate": 0,
                    "blur": 0,
                    "glow": 20,
                    "motion_speed": 1.0,
                    "flow_direction": 1.0,
                    "response_intensity": 1.0,
                    "reaction_speed": 1.0,
                },
                "state_tuning": _state_tuning_for_version("classic"),
                "saved_default": None,
            },
            "premium": {
                "display_name": "Premium Glass",
                "tagline": "Reflexos e fluidez de nova geração.",
                "tuning": {
                    "scale": 1.0,
                    "brightness": 100,
                    "contrast": 100,
                    "saturation": 100,
                    "hue_rotate": 0,
                    "blur": 0,
                    "glow": 28,
                    "motion_speed": 1.0,
                    "flow_direction": 1.0,
                    "response_intensity": 1.0,
                    "reaction_speed": 1.0,
                },
                "state_tuning": _state_tuning_for_version("premium"),
                "saved_default": None,
            },
            "rorschach": {
                "display_name": "Rorschach Fabric",
                "tagline": "Textura simbólica e identidade oficial.",
                "tuning": {
                    "scale": 1.0,
                    "brightness": 100,
                    "contrast": 100,
                    "saturation": 100,
                    "hue_rotate": 0,
                    "blur": 0,
                    "glow": 34,
                    "motion_speed": 1.0,
                    "flow_direction": 1.0,
                    "response_intensity": 1.0,
                    "reaction_speed": 1.0,
                },
                "state_tuning": _state_tuning_for_version("rorschach"),
                "saved_default": None,
            },
        },
        "updated_at": None,
    }


def _clamp(value: Any, minimum: float, maximum: float, fallback: float) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        number = fallback
    return max(minimum, min(maximum, number))


def _clean_text(value: Any, fallback: str, max_length: int = 80) -> str:
    text = str(value or "").strip()
    if not text:
        text = fallback
    return text[:max_length]


def _clean_color_hex(value: Any, fallback: str) -> str:
    text = str(value or "").strip().lower()
    if len(text) == 7 and text.startswith("#"):
        valid = all(c in "0123456789abcdef" for c in text[1:])
        if valid:
            return text
    return fallback.lower()


def _normalize_tuning(raw: Dict[str, Any], base: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "scale": _clamp(raw.get("scale"), 0.6, 1.6, base.get("scale", 1.0)),
        "brightness": _clamp(raw.get("brightness"), 40, 180, base.get("brightness", 100)),
        "contrast": _clamp(raw.get("contrast"), 50, 180, base.get("contrast", 100)),
        "saturation": _clamp(raw.get("saturation"), 20, 220, base.get("saturation", 100)),
        "hue_rotate": _clamp(raw.get("hue_rotate"), -180, 180, base.get("hue_rotate", 0)),
        "blur": _clamp(raw.get("blur"), 0, 8, base.get("blur", 0)),
        "glow": _clamp(raw.get("glow"), 0, 100, base.get("glow", 30)),
        "motion_speed": _clamp(raw.get("motion_speed"), 0.2, 2.2, base.get("motion_speed", 1.0)),
        "flow_direction": _clamp(raw.get("flow_direction"), -1, 1, base.get("flow_direction", 1.0)),
        "response_intensity": _clamp(raw.get("response_intensity"), 0, 2, base.get("response_intensity", 1.0)),
        "reaction_speed": _clamp(raw.get("reaction_speed"), 0.4, 2, base.get("reaction_speed", 1.0)),
    }


def _normalize_focus_points(raw: Any, fallback: List[Dict[str, Any]]) -> List[Dict[str, float]]:
    source = raw if isinstance(raw, list) else []
    points: List[Dict[str, float]] = []
    for point in source[:2]:
        points.append(
            {
                "x": _clamp(point.get("x") if isinstance(point, dict) else None, 0, 1, 0.5),
                "y": _clamp(point.get("y") if isinstance(point, dict) else None, 0, 1, 0.5),
            }
        )

    if points:
        return points

    return [
        {
            "x": _clamp(point.get("x"), 0, 1, 0.5),
            "y": _clamp(point.get("y"), 0, 1, 0.5),
        }
        for point in fallback[:2]
    ]


def _normalize_state_tuning(raw: Dict[str, Any], base: Dict[str, Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
    normalized: Dict[str, Dict[str, Any]] = {}

    for state_id in ORB_FINE_TUNING_STATES:
        source_state = raw.get(state_id) if isinstance(raw, dict) else {}
        if not isinstance(source_state, dict):
            source_state = {}
        base_state = base[state_id]

        normalized[state_id] = {
            "color_hex": _clean_color_hex(source_state.get("color_hex"), base_state.get("color_hex", "#000000")),
            "motion_speed": _clamp(source_state.get("motion_speed"), 0, 0.4, base_state.get("motion_speed", 0.1)),
            "flow_direction": _clamp(source_state.get("flow_direction"), -1, 1, base_state.get("flow_direction", 1.0)),
            "warp": _clamp(source_state.get("warp"), 0.1, 1.8, base_state.get("warp", 0.5)),
            "threshold": _clamp(source_state.get("threshold"), 0.35, 0.8, base_state.get("threshold", 0.5)),
            "edge_softness": _clamp(source_state.get("edge_softness"), 0.01, 0.2, base_state.get("edge_softness", 0.06)),
            "response_intensity": _clamp(source_state.get("response_intensity"), 0, 2, base_state.get("response_intensity", 1.0)),
            "reaction_speed": _clamp(source_state.get("reaction_speed"), 0.4, 2, base_state.get("reaction_speed", 1.0)),
            "focus_points": _normalize_focus_points(source_state.get("focus_points"), base_state.get("focus_points", [{"x": 0.5, "y": 0.5}])),
            "radial_speed": _clamp(source_state.get("radial_speed"), -3, 3, base_state.get("radial_speed", 0.0)),
        }

    return normalized


def _normalize_saved_default(raw: Any, base_version: Dict[str, Any]) -> Dict[str, Any] | None:
    if not isinstance(raw, dict):
        return None

    return {
        "display_name": _clean_text(raw.get("display_name"), base_version.get("display_name", ""), 48),
        "tagline": _clean_text(raw.get("tagline"), base_version.get("tagline", ""), 120),
        "tuning": _normalize_tuning(raw.get("tuning") or {}, base_version.get("tuning", {})),
        "state_tuning": _normalize_state_tuning(raw.get("state_tuning") or {}, base_version.get("state_tuning", {})),
        "saved_at": _clean_text(raw.get("saved_at"), "", 80) if raw.get("saved_at") else None,
    }


def _serialize_dates(value: Any) -> Any:
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, dict):
        return {k: _serialize_dates(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_serialize_dates(v) for v in value]
    return value


def normalize_orb_branding_config(raw: Dict[str, Any] | None) -> Dict[str, Any]:
    defaults = default_orb_branding_config()
    merged = deepcopy(defaults)

    source = raw or {}
    merged["official_name"] = _clean_text(source.get("official_name"), defaults["official_name"], 50)

    official_version = source.get("official_version")
    landing_version = source.get("landing_version")
    merged["official_version"] = official_version if official_version in ORB_VERSION_IDS else defaults["official_version"]
    merged["landing_version"] = landing_version if landing_version in ORB_VERSION_IDS else defaults["landing_version"]

    source_versions = source.get("versions") or {}
    for version_id in ORB_VERSION_IDS:
        base_version = defaults["versions"][version_id]
        source_version = source_versions.get(version_id) or {}

        merged["versions"][version_id]["display_name"] = _clean_text(
            source_version.get("display_name"),
            base_version["display_name"],
            48,
        )
        merged["versions"][version_id]["tagline"] = _clean_text(
            source_version.get("tagline"),
            base_version["tagline"],
            120,
        )
        merged["versions"][version_id]["tuning"] = _normalize_tuning(
            source_version.get("tuning") or {},
            base_version["tuning"],
        )
        merged["versions"][version_id]["state_tuning"] = _normalize_state_tuning(
            source_version.get("state_tuning") or {},
            base_version["state_tuning"],
        )
        merged["versions"][version_id]["saved_default"] = _normalize_saved_default(
            source_version.get("saved_default"),
            base_version,
        )

    updated_at = source.get("updated_at")
    merged["updated_at"] = _serialize_dates(updated_at) if updated_at else None
    return merged


def load_orb_branding_config() -> Dict[str, Any]:
    supabase = get_supabase_client()
    result = supabase.table("orb_branding").select("*").order("updated_at", desc=True).limit(1).execute()
    data = result.data[0].get("config") if result.data else {}
    return normalize_orb_branding_config(data or {})


def save_orb_branding_config(payload: Dict[str, Any], user_id: str) -> Dict[str, Any]:
    normalized = normalize_orb_branding_config(payload)
    normalized["updated_at"] = datetime.utcnow()

    supabase = get_supabase_client()
    existing = supabase.table("orb_branding").select("*").limit(1).execute()

    record = {
        "psychologist_id": user_id,
        "config": _serialize_dates(normalized),
    }

    if existing.data:
        supabase.table("orb_branding").update(record).eq("id", existing.data[0]["id"]).execute()
    else:
        supabase.table("orb_branding").insert(record).execute()

    return normalize_orb_branding_config(_serialize_dates(normalized))
