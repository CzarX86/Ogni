<script setup lang="ts">
import { ref, computed } from 'vue'
import { useFinance } from '@/composables/useFinance'
import { Button } from '@/components/ui/button'
import Badge from '@/components/ui/badge.vue'
import { Label } from '@/components/ui/label'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Spinner } from '@/components/ui/spinner'
import { toast } from '@/components/ui/sonner'
import { Check, Copy, ExternalLink, X } from 'lucide-vue-next'

const props = defineProps<{
  patientName: string
  appointmentDate: string
  chargeAmount: number
  billingNote: string
  financialRecordId: string
  appointmentId: string
}>()

const emit = defineEmits<{
  close: []
  chargeCreated: []
}>()

const { createCharge } = useFinance()

const isCreating = ref(false)
const selectedBillingType = ref<'PIX' | 'BOLETO' | 'CREDIT_CARD'>('PIX')
const chargeResult = ref<any>(null)
const chargeCreated = ref(false)
const isLoading = ref(false)
const copied = ref(false)

const formattedDate = computed(() => {
  if (!props.appointmentDate) return ''
  try {
    return new Date(props.appointmentDate).toLocaleDateString('pt-BR', {
      day: '2-digit',
      month: '2-digit',
      year: 'numeric',
    })
  } catch {
    return props.appointmentDate
  }
})

async function handleConfirmCharge() {
  if (!props.financialRecordId) return
  isCreating.value = true
  try {
    chargeResult.value = await createCharge(props.financialRecordId, selectedBillingType.value)
    chargeCreated.value = true
    emit('chargeCreated')
  } catch (e: any) {
    toast.error(e?.message || 'Erro ao criar cobranca')
  } finally {
    isCreating.value = false
  }
}

async function copyPixPayload() {
  if (!chargeResult.value?.pix_qr_code?.payload) return
  try {
    await navigator.clipboard.writeText(chargeResult.value.pix_qr_code.payload)
    copied.value = true
    setTimeout(() => (copied.value = false), 2000)
  } catch {
    toast.error('Erro ao copiar')
  }
}
</script>

<template>
  <div class="fixed inset-0 bg-black/50 z-50 flex items-center justify-center" @click.self="emit('close')">
    <div class="bg-white rounded-xl shadow-2xl p-6 w-full max-w-md mx-4 max-h-[90vh] overflow-y-auto">
      <div v-if="isLoading" class="flex flex-col items-center py-8">
        <Spinner class="h-8 w-8 text-blue-600 mb-3" />
        <p class="text-sm text-gray-600">Calculando valor a cobrar...</p>
      </div>

      <template v-else-if="!chargeCreated">
        <div class="flex items-center justify-between mb-4">
          <h2 class="text-lg font-semibold">Resumo da Consulta</h2>
          <Button variant="ghost" size="icon" @click="emit('close')">
            <X class="h-4 w-4" />
          </Button>
        </div>
        <p class="text-sm text-gray-500 mb-4">{{ patientName }} — {{ formattedDate }}</p>

        <div class="bg-gray-50 rounded-lg p-4 mb-4">
          <div class="flex justify-between items-center">
            <span class="text-gray-600">Valor a cobrar</span>
            <span
              class="text-2xl font-bold"
              :class="chargeAmount === 0 ? 'text-green-600' : 'text-gray-900'"
            >
              {{ chargeAmount === 0 ? 'Incluso no pacote' : `R$ ${chargeAmount.toFixed(2)}` }}
            </span>
          </div>
          <p v-if="billingNote" class="text-xs text-gray-400 mt-1">{{ billingNote }}</p>
        </div>

        <div v-if="chargeAmount > 0" class="mb-4">
          <Label class="mb-2 block">Forma de pagamento</Label>
          <Select v-model="selectedBillingType">
            <SelectTrigger>
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="PIX">PIX</SelectItem>
              <SelectItem value="BOLETO">Boleto</SelectItem>
              <SelectItem value="CREDIT_CARD">Cartao de Credito</SelectItem>
            </SelectContent>
          </Select>
        </div>

        <div class="flex justify-end gap-2">
          <Button variant="outline" @click="emit('close')">Fechar</Button>
          <Button v-if="chargeAmount > 0" @click="handleConfirmCharge" :disabled="isCreating">
            <Spinner v-if="isCreating" class="h-4 w-4 animate-spin mr-2" />
            Gerar Cobranca
          </Button>
          <Button v-else variant="secondary" @click="emit('close')"> Ok </Button>
        </div>
      </template>

      <template v-else>
        <div class="flex items-center justify-between mb-4">
          <h2 class="text-lg font-semibold">Cobranca Gerada</h2>
          <Button variant="ghost" size="icon" @click="emit('close')">
            <X class="h-4 w-4" />
          </Button>
        </div>
        <p class="text-sm text-green-600 mb-4 flex items-center gap-1">
          <Check class="h-4 w-4" /> Cobranca enviada com sucesso
        </p>

        <div class="space-y-3">
          <div
            v-if="chargeResult?.invoice_url"
            class="flex items-center justify-between bg-gray-50 p-3 rounded-lg"
          >
            <span class="text-sm">Fatura</span>
            <a
              :href="chargeResult.invoice_url"
              target="_blank"
              class="text-blue-600 text-sm flex items-center gap-1 hover:underline"
            >
              Abrir <ExternalLink class="h-3 w-3" />
            </a>
          </div>
          <div
            v-if="chargeResult?.bank_slip_url"
            class="flex items-center justify-between bg-gray-50 p-3 rounded-lg"
          >
            <span class="text-sm">Boleto</span>
            <a
              :href="chargeResult.bank_slip_url"
              target="_blank"
              class="text-blue-600 text-sm flex items-center gap-1 hover:underline"
            >
              Abrir <ExternalLink class="h-3 w-3" />
            </a>
          </div>
          <div v-if="chargeResult?.pix_qr_code" class="bg-gray-50 p-3 rounded-lg text-center">
            <p class="text-sm font-medium mb-2">PIX Copia e Cola</p>
            <div class="relative">
              <p class="text-xs text-gray-600 bg-white p-2 rounded border break-all font-mono">
                {{ chargeResult.pix_qr_code.payload }}
              </p>
              <Button variant="ghost" size="sm" @click="copyPixPayload" class="mt-1">
                <Copy class="h-3 w-3 mr-1" /> {{ copied ? 'Copiado' : 'Copiar' }}
              </Button>
            </div>
          </div>
        </div>

        <Button class="w-full mt-4" @click="emit('close')">Concluido</Button>
      </template>
    </div>
  </div>
</template>
