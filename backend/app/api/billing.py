from fastapi import APIRouter, HTTPException, Depends
from app.services.supabase import get_supabase_client
from app.services.auth import get_psychologist_id
from app.services.asaas import AsaasClient
from pydantic import BaseModel
from typing import Optional
from datetime import datetime, timezone

router = APIRouter(prefix="/finance/billing", tags=["billing"])


class CreateChargeRequest(BaseModel):
    financial_record_id: str
    billing_type: str = "PIX"


@router.post("/create-charge")
async def create_asaas_charge(
    body: CreateChargeRequest,
    psychologist_id: str = Depends(get_psychologist_id),
):
    supabase = get_supabase_client()

    record_result = (
        supabase.table("financial_records")
        .select("*, patient:patients(*)")
        .eq("id", body.financial_record_id)
        .eq("psychologist_id", psychologist_id)
        .execute()
    )
    if not record_result.data:
        raise HTTPException(status_code=404, detail="Registro financeiro nao encontrado")

    record = record_result.data[0]
    if record.get("asaas_id"):
        raise HTTPException(status_code=409, detail="Cobranca ja criada no ASAAS")

    patient = record.get("patient")
    if not patient:
        raise HTTPException(status_code=400, detail="Paciente nao vinculado ao registro")

    asaas = AsaasClient()
    customer_id = await asaas.create_or_find_customer(
        name=patient["name"],
        cpf_cnpj=patient.get("cpf", "") or "00000000000",
        email=patient.get("email"),
        phone=patient.get("phone"),
    )

    payment = await asaas.create_payment(
        customer_id=customer_id,
        value=float(record["value"]),
        due_date=str(record.get("due_date", "")),
        billing_type=body.billing_type,
        description=record.get("description"),
    )

    if not payment or "id" not in payment:
        raise HTTPException(status_code=502, detail="ASAAS payment creation failed after retries")

    supabase.table("financial_records").update({
        "asaas_id": payment["id"],
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }).eq("id", record["id"]).execute()

    pix_data = None
    if body.billing_type == "PIX":
        try:
            pix_data = await asaas.get_pix_qr_code(payment["id"])
        except Exception:
            pix_data = None

    return {
        "asaas_payment_id": payment["id"],
        "invoice_url": payment.get("invoiceUrl"),
        "bank_slip_url": payment.get("bankSlipUrl"),
        "pix_qr_code": pix_data,
        "status": payment.get("status"),
    }
