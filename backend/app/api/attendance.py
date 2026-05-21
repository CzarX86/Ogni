from fastapi import APIRouter, HTTPException, Depends
from app.services.supabase import get_supabase_client
from app.services.auth import get_psychologist_id
from app.services.billing import calculate_charge_for_appointment
from pydantic import BaseModel

router = APIRouter(prefix="/appointments", tags=["attendance"])

ALLOWED_TRANSITIONS = {
    "agendado": ["confirmado", "cancelado"],
    "confirmado": ["realizado", "cancelado"],
    "realizado": [],
    "cancelado": [],
}


class StatusUpdate(BaseModel):
    status: str


async def update_appointment_status_internal(
    supabase,
    appointment_id: str,
    new_status: str,
    psychologist_id: str,
) -> dict:
    result = (
        supabase.table("appointments")
        .select("*")
        .eq("id", appointment_id)
        .eq("psychologist_id", psychologist_id)
        .execute()
    )
    if not result.data:
        raise HTTPException(status_code=404, detail="Consulta não encontrada")

    appointment = result.data[0]
    current_status = appointment["status"]

    allowed = ALLOWED_TRANSITIONS.get(current_status, [])
    if new_status not in allowed:
        raise HTTPException(
            status_code=422,
            detail=f"Transição inválida: {current_status} -> {new_status}",
        )

    supabase.table("appointments").update({
        "status": new_status,
        "updated_at": "now()",
    }).eq("id", appointment_id).eq("psychologist_id", psychologist_id).execute()

    billing_info = None
    if new_status == "realizado" and appointment.get("patient_id"):
        billing_info = await calculate_charge_for_appointment(
            psychologist_id, appointment["patient_id"], appointment_id
        )

    response = {
        "status": "ok",
        "new_status": new_status,
    }
    if billing_info:
        response["billing_info"] = billing_info

    return response


@router.patch("/{appointment_id}/status")
async def update_status_endpoint(
    appointment_id: str,
    body: StatusUpdate,
    psychologist_id: str = Depends(get_psychologist_id),
):
    supabase = get_supabase_client()
    return await update_appointment_status_internal(
        supabase, appointment_id, body.status, psychologist_id
    )
