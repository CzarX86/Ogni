import re
from typing import Dict, List

from app.models.schemas import Psychologist
from app.services.bio_generator import get_bio_generator_service
from app.services.model_router import get_tenant_settings, resolve_model_for_task

_APPROACH_KEYWORDS = [
    "tcc",
    "psicanalise",
    "psicanálise",
    "junguiana",
    "humanista",
    "sistemica",
    "sistêmica",
    "fenomenologica",
    "fenomenológica",
    "esquema",
]


def _detect_approaches_from_bio(bio: str) -> List[str]:
    text = (bio or "").strip().lower()
    if not text:
        return []
    out: List[str] = []
    for keyword in _APPROACH_KEYWORDS:
        if keyword in text and keyword not in out:
            out.append(keyword.upper() if keyword == "tcc" else keyword.title())
    return out


def _extract_years_from_bio(bio: str) -> int | None:
    text = (bio or "").strip().lower()
    if not text:
        return None
    match = re.search(r"(\d{1,2})\s+anos", text)
    if not match:
        return None
    try:
        years = int(match.group(1))
    except Exception:
        return None
    if years < 0 or years > 60:
        return None
    return years


def _resolve_modalities(psychologist: Psychologist) -> List[str]:
    mode = str(getattr(psychologist.settings, "appointment_mode", "hybrid") or "hybrid").strip().lower()
    if mode == "online":
        return ["online"]
    if mode == "presencial":
        return ["presencial"]
    return ["online", "presencial"]


async def generate_supervision_profile_prefill(psychologist: Psychologist) -> Dict:
    bio = (psychologist.bio or "").strip()
    approaches = _detect_approaches_from_bio(bio)
    experience_years = _extract_years_from_bio(bio)

    suggested_bio = bio
    ai_hint = "fallback_local"

    # Optional AI refinement for supervision bio (best effort).
    if bio:
        try:
            tenant_id = psychologist.id
            settings = get_tenant_settings(tenant_id)
            model_id = resolve_model_for_task(
                tenant_id,
                task="supervision_profile",
                settings=settings,
                fallback_model=settings.get("ai_model") if isinstance(settings, dict) else None,
                prompt_id="bio.instructions",
            )
            service = get_bio_generator_service(tenant_id, model_id=model_id)
            generated, _usage = await service.generate_bio(
                {
                    "approach": ", ".join(approaches) or "Não informada",
                    "specialties": ", ".join(psychologist.specialties or []) or "Não informadas",
                    "target_audience": "Psicólogos que buscam supervisão clínica",
                    "experience_years": experience_years if experience_years is not None else "Não informado",
                    "tone": "profissional, acolhedor e objetivo",
                    "name": psychologist.name or "Profissional",
                }
            )
            if isinstance(generated, str) and generated.strip():
                suggested_bio = generated.strip()
                ai_hint = "bio_generator"
        except Exception:
            ai_hint = "fallback_local"

    return {
        "display_name": psychologist.name or "",
        "crp": psychologist.crp or "",
        "specialties": psychologist.specialties or [],
        "approaches": approaches,
        "audiences": ["adultos"],
        "languages": ["pt-BR"],
        "education": [],
        "experiences": [],
        "experience_years": experience_years,
        "supervision_years": None,
        "modalities": _resolve_modalities(psychologist),
        "timezone": getattr(psychologist.settings, "timezone", "America/Sao_Paulo") or "America/Sao_Paulo",
        "city": None,
        "bio_short": suggested_bio,
        "response_sla_hours": 24,
        "is_active": False,
        "visibility_consent": False,
        "prefill_source": ai_hint,
        "prefill_notes": [
            "Revise e complemente formacao, experiencias e anos de supervisao antes de publicar.",
            "Seu perfil sera exibido para psicologos cadastrados na plataforma quando ativado.",
        ],
    }
