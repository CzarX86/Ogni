"""
Placeholder substitution engine for WhatsApp message templates.

Substitutes known placeholders like {paciente}, {data}, {hora} with
real values from appointment/patient/psychologist context.

Usage:
    body = substitute_placeholders("Ola {paciente}", {"patient_name": "Maria"})
    # -> "Ola Maria"

Unknown placeholders are preserved intact.
"""

from datetime import datetime
from typing import Dict, Any

PLACEHOLDER_DEFAULTS: Dict[str, Any] = {
    "{paciente}": lambda ctx: ctx.get("patient_name", ""),
    "{data}": lambda ctx: (
        datetime.fromisoformat(ctx["start_time"]).strftime("%d/%m/%Y")
        if ctx.get("start_time")
        else ""
    ),
    "{hora}": lambda ctx: (
        datetime.fromisoformat(ctx["start_time"]).strftime("%H:%M")
        if ctx.get("start_time")
        else ""
    ),
    "{psicologa}": lambda ctx: ctx.get("psychologist_name", ""),
    "{valor}": lambda ctx: f"R$ {ctx.get('value', 0):.2f}",
    "{forma_pagamento}": lambda ctx: ctx.get("payment_method", ""),
}


def substitute_placeholders(template_body: str, context: dict) -> str:
    """Replace known placeholders in template_body with values from context.

    Only PLACEHOLDER_DEFAULTS keys are substituted; any unknown
    curly-brace patterns (e.g. ``{foo}``) are left unchanged.

    Args:
        template_body: The template string containing placeholders.
        context: Dict with keys matching PLACEHOLDER_DEFAULTS lambda needs.

    Returns:
        Template string with placeholders replaced by their resolved values.
    """
    result = template_body
    for placeholder, resolver in PLACEHOLDER_DEFAULTS.items():
        if placeholder in result:
            result = result.replace(placeholder, resolver(context))
    return result


def build_message_context(
    appointment: dict,
    patient: dict,
    psychologist: dict,
) -> dict:
    """Build a context dict for placeholder substitution from domain objects.

    Extracts the relevant fields from appointment, patient and psychologist
    dicts (as returned by supabase-py) to produce the ``context`` dict
    expected by ``substitute_placeholders``.

    Args:
        appointment: Appointment dict (expects ``start_time``, ``value``,
            ``payment_method`` keys).
        patient: Patient dict (expects ``name`` key).
        psychologist: Psychologist dict (expects ``name`` key).

    Returns:
        Context dict with keys: patient_name, start_time, psychologist_name,
        value, payment_method.
    """
    return {
        "patient_name": patient.get("name", "") if isinstance(patient, dict) else "",
        "start_time": appointment.get("start_time", "") if isinstance(appointment, dict) else "",
        "psychologist_name": psychologist.get("name", "") if isinstance(psychologist, dict) else "",
        "value": appointment.get("value", 0) if isinstance(appointment, dict) else 0,
        "payment_method": appointment.get("payment_method", "") if isinstance(appointment, dict) else "",
    }
