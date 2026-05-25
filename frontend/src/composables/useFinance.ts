import { ref } from 'vue'
import { api } from '@/services/api'

export interface FinancialRecord {
  id: string
  patient_id: string
  patient?: { id: string; name: string }
  type: string
  value: number
  due_date: string
  paid_date: string | null
  status: string
  description: string
  appointment_id: string | null
  asaas_id: string | null
  payment_method: string | null
}

export interface BillingInfo {
  charge_amount: number
  has_package: boolean
  note: string
  financial_record_id?: string
}

export interface AsaasChargeResult {
  asaas_payment_id: string
  invoice_url?: string
  bank_slip_url?: string
  pix_qr_code?: { encodedImage: string; payload: string } | null
  status: string
}

export function useFinance() {
  const records = ref<FinancialRecord[]>([])
  const isLoading = ref(false)
  const error = ref<string | null>(null)

  const fetchRecords = async (patientId?: string) => {
    isLoading.value = true
    error.value = null
    try {
      const endpoint = patientId
        ? `/finance/records?patient_id=${encodeURIComponent(patientId)}`
        : '/finance/records'
      const data = await api.get(endpoint)
      records.value = data
    } catch (e: any) {
      error.value = e.message || 'Failed to load financial records'
    } finally {
      isLoading.value = false
    }
  }

  const createCharge = async (
    financialRecordId: string,
    billingType: 'PIX' | 'BOLETO' | 'CREDIT_CARD' = 'PIX'
  ): Promise<AsaasChargeResult> => {
    const result = await api.post('/finance/billing/create-charge', {
      financial_record_id: financialRecordId,
      billing_type: billingType,
    })
    return result
  }

  return {
    records,
    isLoading,
    error,
    fetchRecords,
    createCharge,
  }
}
