<script setup lang="ts">
import { ref, onMounted, watch, computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api } from '../services/api'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Separator } from '@/components/ui/separator'
import { HoverCard, HoverCardContent, HoverCardTrigger } from '@/components/ui/hover-card'
import { Spinner } from '@/components/ui/spinner'
import { Accordion, AccordionContent, AccordionItem, AccordionTrigger } from '@/components/ui/accordion'
import { Checkbox } from '@/components/ui/checkbox'
import { CheckCircle2, Sparkles, Undo2 } from 'lucide-vue-next'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { toast } from '@/components/ui/sonner'
import { Avatar, AvatarFallback, AvatarImage } from '@/components/ui/avatar'
import { resolveAvatarUrl, avatarInitials, imageFileToAvatarDataUrl } from '@/lib/avatar'
import VoiceDictationInput from '@/components/ui/VoiceDictationInput.vue'

const route = useRoute()
const router = useRouter()
const patientId = route.params.id as string

const patient = ref<any>(null)
const isLoading = ref(true)
const isUpdating = ref(false)
const isSavingNote = ref(false)
const activeTab = ref('info')

const evolutionNotes = ref<any[]>([])
const financialRecords = ref<any[]>([])
const contractTemplate = ref<any[]>([])
const newNote = ref('')
const isLoadingFinance = ref(false)
const isAccepting = ref(false)
const isProcessingAI = ref(false)
const isRefreshingAvatar = ref(false)
const isUploadingAvatar = ref(false)
const avatarInput = ref<HTMLInputElement | null>(null)
const dictationInputRef = ref<InstanceType<typeof VoiceDictationInput> | null>(null)
const trackers = ref<any[]>([])
const isLoadingTrackers = ref(false)
const isSavingTracker = ref(false)
const isGeneratingTrackers = ref(false)
const newTracker = ref({
  title: '',
  description: '',
  target_value: undefined as number | undefined,
  current_value: 0,
  unit: '',
  frequency: 'semanal'
})
const targetValueInput = computed({
  get: () => newTracker.value.target_value ?? undefined,
  set: (value: string | number | undefined) => {
    if (value === '' || value === undefined) {
      newTracker.value.target_value = undefined
      return
    }

    const parsed = typeof value === 'number' ? value : Number(value)
    newTracker.value.target_value = Number.isFinite(parsed) ? parsed : undefined
  },
})
const preConsultationReport = ref<any | null>(null)
const isLoadingPreConsultation = ref(false)
const isImproveWithAIDisabled = computed(() => isProcessingAI.value || !newNote.value.trim())
const isImproveAIBlockedByEmptyContent = computed(() => !isProcessingAI.value && !newNote.value.trim())
const isImproveAIProcessing = computed(() => isProcessingAI.value)

const tabs = [
  { id: 'info', label: 'Dados Gerais', icon: '👤' },
  { id: 'evolution', label: 'Evolução', icon: '📝' },
  { id: 'followups', label: 'Acompanhamentos', icon: '🎯' },
  { id: 'finance', label: 'Financeiro', icon: '💰' },
  { id: 'docs', label: 'Contrato', icon: '📄' }
]
const tabIds = tabs.map(tab => tab.id)
const isPreConsultationContext = computed(() => String(route.query.context || '') === 'pre-consulta')
const preConsultationAppointmentId = computed(() => String(route.query.appointment_id || '').trim())
const preReportStatus = computed(() => String(preConsultationReport.value?.status || ''))
const preReportMessage = computed(() => String(preConsultationReport.value?.message || ''))

const normalizePaymentTiming = (value: string | undefined | null) => {
  const normalized = String(value || '').toLowerCase().trim()
  if (normalized === 'antes_consulta' || normalized === 'antes_da_consulta') return 'antes_da_consulta'
  if (normalized === 'apos_consulta' || normalized === 'apos_da_consulta') return 'apos_da_consulta'
  return 'apos_da_consulta'
}

const syncActiveTabFromRoute = () => {
  const queryTab = String(route.query.tab || '')
  if (tabIds.includes(queryTab)) {
    activeTab.value = queryTab
  }
  if (isPreConsultationContext.value) {
    activeTab.value = 'evolution'
  }
}

const fetchPatientData = async () => {
  try {
    isLoading.value = true
    const data = await api.get(`/patients/${patientId}`)
    // Ensure defaults for new fields if they don't exist in DB
    patient.value = {
      payment_modality: 'por_sessao',
      payment_timing: 'apos_da_consulta',
      value_per_session: 0,
      value_per_month: null,
      session_discount_value: null,
      ...data
    }
    patient.value.payment_timing = normalizePaymentTiming(patient.value.payment_timing)
    await Promise.all([
      fetchEvolutionNotes(), 
      fetchFinancialRecords(),
      fetchContractTemplate(),
      fetchTrackers()
    ])
    if (isPreConsultationContext.value && preConsultationAppointmentId.value) {
      await fetchPreConsultationReport()
    }
  } catch (error: any) {
    console.error('Failed to fetch patient:', error)
    if (error.message?.includes('401')) {
      toast.error('Sessão expirada. Por favor, faça login novamente.')
      router.push('/login')
    }
  } finally {
    isLoading.value = false
  }
}

const fetchEvolutionNotes = async () => {
  try {
    evolutionNotes.value = await api.get(`/patients/${patientId}/evolution-notes`)
  } catch (error) {
    console.error('Failed to fetch notes:', error)
  }
}

const fetchFinancialRecords = async () => {
  try {
    isLoadingFinance.value = true
    financialRecords.value = await api.get(`/finance/records?patient_id=${patientId}`)
  } catch (error) {
    console.error('Failed to fetch finance records:', error)
  } finally {
    isLoadingFinance.value = false
  }
}

const fetchTrackers = async () => {
  try {
    isLoadingTrackers.value = true
    trackers.value = await api.get(`/patients/${patientId}/trackers`)
  } catch (error) {
    console.error('Failed to fetch trackers:', error)
  } finally {
    isLoadingTrackers.value = false
  }
}

const fetchContractTemplate = async () => {
  try {
    const settingsResponse = await api.get('/psychologists/settings')
    contractTemplate.value = settingsResponse.base_contract || []
  } catch (error) {
    console.error('Failed to fetch contract template:', error)
  }
}

const fetchPreConsultationReport = async (force = false) => {
  if (!preConsultationAppointmentId.value) return
  try {
    isLoadingPreConsultation.value = true
    const suffix = force ? '?force=1' : ''
    preConsultationReport.value = await api.get(`/clinic/ai/pre-report/${preConsultationAppointmentId.value}${suffix}`)
  } catch (error: any) {
    console.error('Failed to fetch pre-consultation report:', error)
    toast.error(error?.response?.data?.detail || 'Não foi possível carregar o relatório pré-consulta.')
  } finally {
    isLoadingPreConsultation.value = false
  }
}

const isSectionAccepted = (index: number) => {
  return patient.value?.contract_acceptance?.some((a: any) => a.section_index === index && a.accepted)
}

const toggleAcceptance = async (index: number) => {
  try {
    isAccepting.value = true
    const currentAcceptance = [...(patient.value.contract_acceptance || [])]
    const existingIdx = currentAcceptance.findIndex((a: any) => a.section_index === index)
    
    if (existingIdx > -1) {
      currentAcceptance[existingIdx].accepted = !currentAcceptance[existingIdx].accepted
      currentAcceptance[existingIdx].timestamp = new Date().toISOString()
    } else {
      currentAcceptance.push({
        section_index: index,
        accepted: true,
        timestamp: new Date().toISOString()
      })
    }
    
    await api.put(`/patients/${patientId}`, {
      ...patient.value,
      contract_acceptance: currentAcceptance
    })
    
    patient.value.contract_acceptance = currentAcceptance
    
    // Auto-update global status
    const acceptedCount = currentAcceptance.filter(a => a.accepted).length
    const totalSections = contractTemplate.value.length
    
    if (totalSections > 0 && acceptedCount === totalSections) {
      patient.value.contract_status = 'Assinado'
      await api.put(`/patients/${patientId}`, { ...patient.value, contract_status: 'Assinado' })
    } else {
      patient.value.contract_status = 'Pendente'
      await api.put(`/patients/${patientId}`, { ...patient.value, contract_status: 'Pendente' })
    }
  } catch (error) {
    console.error('Failed to toggle acceptance:', error)
  } finally {
    isAccepting.value = false
  }
}

const lastDraft = ref('')
const aiDraftMeta = ref<{
  draftId: string
  promptVersion?: string
  model?: string
  generatedContent: string
} | null>(null)

const flushPendingDictation = async () => {
  if (dictationInputRef.value?.isSessionActive()) {
    await dictationInputRef.value.sendDictation()
  }
}

const saveNote = async () => {
  await flushPendingDictation()
  if (!newNote.value.trim()) return
  if (!confirm('Confirmar o registro desta evolução?')) return
  try {
    isSavingNote.value = true
    const payload: any = { content: newNote.value.trim() }
    if (aiDraftMeta.value?.draftId) {
      payload.source = 'ai_assisted'
      payload.ai_draft_id = aiDraftMeta.value.draftId
      payload.ai_prompt_version = aiDraftMeta.value.promptVersion || null
      payload.ai_model_id = aiDraftMeta.value.model || null
    }
    await api.post(`/patients/${patientId}/evolution-notes`, payload)
    newNote.value = ''
    lastDraft.value = ''
    aiDraftMeta.value = null
    await fetchEvolutionNotes()
  } catch (error) {
    console.error('Failed to save note:', error)
  } finally {
    isSavingNote.value = false
  }
}

const createTracker = async () => {
  if (!newTracker.value.title.trim()) return
  try {
    isSavingTracker.value = true
    await api.post(`/patients/${patientId}/trackers`, {
      title: newTracker.value.title.trim(),
      description: newTracker.value.description || null,
      target_value: newTracker.value.target_value ?? null,
      current_value: Number(newTracker.value.current_value || 0),
      unit: newTracker.value.unit || null,
      frequency: newTracker.value.frequency || 'semanal',
      source: 'manual'
    })
    newTracker.value = {
      title: '',
      description: '',
      target_value: undefined,
      current_value: 0,
      unit: '',
      frequency: 'semanal'
    }
    await fetchTrackers()
    toast.success('Acompanhamento criado.')
  } catch (error) {
    console.error('Failed to create tracker:', error)
    toast.error('Erro ao criar acompanhamento.')
  } finally {
    isSavingTracker.value = false
  }
}

const patchTracker = async (trackerId: string, payload: Record<string, any>) => {
  try {
    await api.patch(`/patients/${patientId}/trackers/${trackerId}`, payload)
    await fetchTrackers()
  } catch (error) {
    console.error('Failed to update tracker:', error)
    toast.error('Erro ao atualizar acompanhamento.')
  }
}

const deleteTracker = async (trackerId: string) => {
  if (!confirm('Remover este acompanhamento?')) return
  try {
    await api.delete(`/patients/${patientId}/trackers/${trackerId}`)
    await fetchTrackers()
    toast.success('Acompanhamento removido.')
  } catch (error) {
    console.error('Failed to delete tracker:', error)
    toast.error('Erro ao remover acompanhamento.')
  }
}

const generateTrackersWithAI = async () => {
  try {
    isGeneratingTrackers.value = true
    const sourceText = newNote.value.trim() || evolutionNotes.value?.[0]?.content || ''
    const response: any = await api.post(`/patients/${patientId}/ai/generate-trackers`, { text: sourceText })
    await fetchTrackers()
    toast.success(`${response.created_count || 0} acompanhamento(s) criado(s) pela IA.`)
  } catch (error) {
    console.error('Failed to generate trackers with AI:', error)
    toast.error('Falha ao gerar acompanhamentos com IA.')
  } finally {
    isGeneratingTrackers.value = false
  }
}

const processWithAI = async () => {
  if (!newNote.value.trim()) return
  try {
    isProcessingAI.value = true
    const originalDraft = newNote.value.trim()
    const response = await api.post(`/patients/${patientId}/ai/process-evolution`, { draft: originalDraft })
    if (response.processed_content) {
      lastDraft.value = originalDraft
      newNote.value = response.processed_content
      aiDraftMeta.value = {
        draftId: response.draft_id,
        promptVersion: response.prompt_version,
        model: response.model,
        generatedContent: response.processed_content,
      }
      toast.info('Texto expandido pela IA. Use "Desfazer" se preferir o original.')
    }
  } catch (error) {
    console.error('Failed to process with AI:', error)
    const detail = (error as any)?.response?.data?.detail
    toast.error(detail || 'Erro ao processar com IA. Tente novamente.')
  } finally {
    isProcessingAI.value = false
  }
}

const revertAI = () => {
  if (lastDraft.value) {
    newNote.value = lastDraft.value
    lastDraft.value = ''
    aiDraftMeta.value = null
    toast.info('Texto original restaurado.')
  }
}

const openEvolutionPromptManager = () => {
  router.push({
    path: '/curator',
    query: {
      tab: 'prompts',
      prompt_id: 'evolution.instructions',
    },
  })
}

const updatePatient = async () => {
  try {
    isUpdating.value = true
    await api.put(`/patients/${patientId}`, patient.value)
    toast.success('Paciente atualizado com sucesso!')
  } catch (error) {
    console.error('Failed to update patient:', error)
  } finally {
    isUpdating.value = false
  }
}

const formatDate = (dateStr: string) => {
  return new Date(dateStr).toLocaleDateString('pt-BR', {
    day: '2-digit', month: '2-digit', year: 'numeric',
    hour: '2-digit', minute: '2-digit'
  })
}

const exportPreConsultationReport = () => {
  const markdown = preConsultationReport.value?.report_markdown
  if (!markdown) return
  const blob = new Blob([markdown], { type: 'text/markdown;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const anchor = document.createElement('a')
  anchor.href = url
  anchor.download = `pre-consulta-${patient.value?.name || 'paciente'}.md`
  document.body.appendChild(anchor)
  anchor.click()
  document.body.removeChild(anchor)
  URL.revokeObjectURL(url)
}

const patientAvatar = () => resolveAvatarUrl(patient.value)
const patientInitials = () => avatarInitials(patient.value?.name)

const openAvatarPicker = () => {
  avatarInput.value?.click()
}

const handleAvatarFileChange = async (event: Event) => {
  if (!patient.value) return
  const target = event.target as HTMLInputElement
  const file = target.files?.[0]
  if (!file) return

  try {
    isUploadingAvatar.value = true
    const dataUrl = await imageFileToAvatarDataUrl(file, { maxSize: 512, quality: 0.82 })
    await api.put(`/patients/${patientId}`, { avatar_custom_url: dataUrl })
    patient.value.avatar_custom_url = dataUrl
    patient.value.avatar_url = dataUrl
    patient.value.avatar_source = 'manual'
    toast.success('Foto do paciente atualizada.')
  } catch (error: any) {
    console.error('Failed to upload avatar:', error)
    toast.error(error?.message || 'Erro ao enviar imagem.')
  } finally {
    isUploadingAvatar.value = false
    if (target) target.value = ''
  }
}

const refreshAutoAvatar = async () => {
  if (!patient.value) return
  try {
    isRefreshingAvatar.value = true
    const refreshed = await api.post(`/patients/${patientId}/avatar/refresh`, {})
    patient.value = { ...patient.value, ...refreshed }
    toast.success('Avatar reprocessado.')
  } catch (error) {
    console.error('Failed to refresh avatar:', error)
    toast.error('Não foi possível atualizar o avatar automático.')
  } finally {
    isRefreshingAvatar.value = false
  }
}

const clearCustomAvatar = async () => {
  if (!patient.value) return
  try {
    isRefreshingAvatar.value = true
    await api.put(`/patients/${patientId}`, { avatar_custom_url: null })
    const refreshed = await api.post(`/patients/${patientId}/avatar/refresh`, {})
    patient.value = { ...patient.value, ...refreshed }
    toast.success('Foto manual removida.')
  } catch (error) {
    console.error('Failed to clear custom avatar:', error)
    toast.error('Não foi possível remover a foto manual.')
  } finally {
    isRefreshingAvatar.value = false
  }
}

onMounted(() => {
  syncActiveTabFromRoute()
  fetchPatientData()
})

watch(() => route.query.tab, syncActiveTabFromRoute)
watch(
  () => [route.query.context, route.query.appointment_id],
  async () => {
    syncActiveTabFromRoute()
    if (isPreConsultationContext.value && preConsultationAppointmentId.value) {
      await fetchPreConsultationReport()
    }
  }
)
</script>

<template>
  <div v-if="isLoading" class="flex items-center justify-center h-full"><Spinner class="w-12 h-12 text-slate-900" /></div>
  <div v-else-if="patient" class="flex flex-col gap-6 w-full max-w-5xl mx-auto pb-12">
    <header class="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between animate-fade-in-up">
      <div class="flex items-center gap-3 sm:gap-4 w-full sm:w-auto">
        <Button variant="outline" size="sm" @click="router.back()" class="rounded-full bg-white/50 border-none shadow-sm h-10 px-6 hover:scale-105 active:scale-95 transition-all">← Voltar</Button>
        <Avatar class="w-14 h-14 rounded-2xl shadow-md">
          <AvatarImage :src="patientAvatar()" />
          <AvatarFallback class="bg-slate-900 text-white font-bold">
            {{ patientInitials() }}
          </AvatarFallback>
        </Avatar>
        <div>
          <h2 class="text-3xl font-bold text-slate-800 tracking-tight">{{ patient.name }}</h2>
          <div class="flex items-center gap-2 mt-1">
            <span class="text-xs text-slate-500 font-medium">{{ patient.modality }}</span>
            <span class="w-1 h-1 rounded-full bg-slate-300"></span>
            <span class="text-xs text-slate-400 font-medium">{{ patient.recurrence }}</span>
          </div>
        </div>
      </div>
      <div v-if="patient.contract_status" :class="['px-6 py-2 rounded-full text-[10px] font-black uppercase tracking-widest shadow-lg transition-all hover:scale-105 self-start sm:self-auto', patient.contract_status === 'Assinado' ? 'bg-emerald-500 text-white' : 'bg-amber-100 text-amber-700 border border-amber-200/50']">
        {{ patient.contract_status }}
      </div>
    </header>

    <div class="flex p-1 rounded-2xl w-full overflow-x-auto glass shadow-sm animate-fade-in-up delay-75">
      <button v-for="tab in tabs" :key="tab.id" @click="activeTab = tab.id" :class="['px-6 py-2.5 rounded-xl text-sm font-bold transition-all whitespace-nowrap', activeTab === tab.id ? 'bg-slate-900 text-white shadow-xl scale-105' : 'text-slate-500 hover:text-slate-800 hover:bg-white/40']">
        <span class="mr-2">{{ tab.icon }}</span>{{ tab.label }}
      </button>
    </div>

    <div class="mt-2 animate-fade-in-up delay-150">
      <Card v-if="activeTab === 'info'" class="rounded-[2.5rem] border-none shadow-sm glass overflow-hidden">
        <CardHeader class="border-b border-slate-200/20 pb-6"><CardTitle class="text-2xl font-bold text-slate-800">Dados Gerais</CardTitle></CardHeader>
        <CardContent class="grid gap-10 pt-8">
          <div class="p-6 rounded-[2rem] bg-slate-50/60 border border-slate-200/40">
            <div class="flex flex-col md:flex-row md:items-center gap-6">
              <div class="flex items-center gap-4">
                <Avatar class="w-20 h-20 rounded-[1.5rem] shadow-md">
                  <AvatarImage :src="patientAvatar()" />
                  <AvatarFallback class="bg-slate-900 text-white text-xl font-bold">
                    {{ patientInitials() }}
                  </AvatarFallback>
                </Avatar>
                <div>
                  <p class="text-sm font-bold text-slate-800">Foto do Paciente</p>
                  <p class="text-[11px] text-slate-500">
                    Origem atual: {{ patient.avatar_source || 'none' }}
                  </p>
                </div>
              </div>
              <div class="flex flex-wrap gap-2 md:ml-auto">
                <input
                  ref="avatarInput"
                  type="file"
                  accept="image/*"
                  class="hidden"
                  @change="handleAvatarFileChange"
                />
                <Button variant="outline" class="rounded-full" :disabled="isUploadingAvatar" @click="openAvatarPicker">
                  {{ isUploadingAvatar ? 'Enviando...' : 'Enviar Foto Manual' }}
                </Button>
                <Button variant="outline" class="rounded-full" :disabled="isRefreshingAvatar" @click="refreshAutoAvatar">
                  {{ isRefreshingAvatar ? 'Atualizando...' : 'Reprocessar Automático' }}
                </Button>
                <Button
                  v-if="patient.avatar_custom_url"
                  variant="outline"
                  class="rounded-full text-rose-600 border-rose-200 hover:bg-rose-50"
                  :disabled="isRefreshingAvatar"
                  @click="clearCustomAvatar"
                >
                  Remover Manual
                </Button>
              </div>
            </div>
          </div>
          <div class="grid md:grid-cols-2 gap-8">
            <div class="space-y-2"><Label class="ml-1 text-slate-500">Nome Completo</Label><Input v-model="patient.name" /></div>
            <div class="space-y-2"><Label class="ml-1 text-slate-500">CPF/CNPJ</Label><Input v-model="patient.cpf" /></div>
            <div class="space-y-2"><Label class="ml-1 text-slate-500">Telefone</Label><Input v-model="patient.phone" /></div>
            <div class="space-y-2"><Label class="ml-1 text-slate-500">E-mail</Label><Input v-model="patient.email" /></div>
          </div>
          <Separator class="opacity-30" />
          <div class="grid md:grid-cols-2 gap-8">
            <div class="space-y-2"><Label class="ml-1 text-slate-500">Modalidade</Label><Select v-model="patient.modality"><SelectTrigger class="bg-white/40 border-none"><SelectValue /></SelectTrigger><SelectContent><SelectItem value="Particular">Particular</SelectItem><SelectItem value="Convênio">Convênio</SelectItem><SelectItem value="Social">Social</SelectItem></SelectContent></Select></div>
            <div class="space-y-2"><Label class="ml-1 text-slate-500">Recorrência</Label><Select v-model="patient.recurrence"><SelectTrigger class="bg-white/40 border-none"><SelectValue /></SelectTrigger><SelectContent><SelectItem value="Semanal">Semanal</SelectItem><SelectItem value="Quinzenal">Quinzenal</SelectItem><SelectItem value="Mensal">Mensal</SelectItem></SelectContent></Select></div>
          </div>
            <div class="space-y-4">
              <Label class="text-sm font-bold text-slate-700">Configurações de Faturamento</Label>
              <div class="grid md:grid-cols-2 gap-6">
                <div class="space-y-2">
                  <Label class="text-xs text-slate-500">Modalidade de Pagamento</Label>
                  <Select v-model="patient.payment_modality">
                    <SelectTrigger class="bg-white border-none shadow-sm h-11">
                      <SelectValue placeholder="Selecione a modalidade" />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="por_sessao">Por Sessão</SelectItem>
                      <SelectItem value="pacote_mensal">Pacote Mensal</SelectItem>
                    </SelectContent>
                  </Select>
                </div>
                <div class="space-y-2">
                  <Label class="text-xs text-slate-500">Momento do Pagamento</Label>
                  <Select v-model="patient.payment_timing">
                    <SelectTrigger class="bg-white border-none shadow-sm h-11">
                      <SelectValue placeholder="Selecione o momento" />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="apos_da_consulta">Pagar após a sessão</SelectItem>
                      <SelectItem value="antes_da_consulta">Pagar antes da sessão (Pré-pago)</SelectItem>
                    </SelectContent>
                  </Select>
                </div>
              </div>
            </div>

            <!-- Specific fields based on modality -->
            <div class="p-6 rounded-[2rem] bg-slate-50/50 border border-slate-200/20 space-y-6">
              <!-- Fields for Per Session -->
              <div v-if="patient.payment_modality === 'por_sessao'" class="grid md:grid-cols-2 gap-6 animate-in fade-in slide-in-from-top-2">
                <div class="space-y-2">
                  <Label class="text-xs text-slate-500">Valor Unitário por Sessão (R$)</Label>
                  <Input type="number" v-model.number="patient.value_per_session" placeholder="150.00" />
                </div>
              </div>

              <!-- Fields for Monthly Package -->
              <div v-if="patient.payment_modality === 'pacote_mensal'" class="grid md:grid-cols-2 gap-6 animate-in fade-in slide-in-from-top-2">
                <div class="space-y-2">
                  <Label class="text-xs text-slate-500">Valor Mensal Fixo (R$)</Label>
                  <Input type="number" v-model.number="patient.value_per_month" placeholder="870.00" />
                </div>
                <div class="space-y-2">
                  <Label class="text-xs text-slate-500">Desconto por Falta do Terapeuta (R$)</Label>
                  <Input type="number" v-model.number="patient.session_discount_value" placeholder="150.00" />
                </div>
              </div>
              
              <div v-if="patient.payment_timing === 'antes_da_consulta'" class="p-3 rounded-2xl bg-amber-50 border border-amber-100/50 flex gap-3 items-start">
                  <span class="text-lg">🛡️</span>
                  <p class="text-[10px] text-amber-700 font-medium">
                    Monitoramento Ativo: O sistema solicitará o comprovante de pagamento antes de liberar o link da sessão ou confirmar o agendamento no portal do paciente.
                  </p>
              </div>
            </div>

            <div class="flex justify-end border-t border-slate-200/20 pt-8">
              <Button @click="updatePatient" :disabled="isUpdating" variant="neu" class="rounded-full bg-slate-900 text-white px-10 h-12 shadow-xl hover:scale-105 active:scale-95 transition-all duration-300 w-full sm:w-auto">
                <Spinner v-if="isUpdating" class="w-4 h-4 mr-2" />
                {{ isUpdating ? 'Rodando...' : 'Salvar Alterações' }}
              </Button>
            </div>
        </CardContent>
      </Card>

      <Card v-if="activeTab === 'evolution'" class="rounded-[2.5rem] border-none shadow-sm glass overflow-hidden">
        <CardHeader class="border-b border-slate-200/20 pb-6"><CardTitle class="text-2xl font-bold text-slate-800">Histórico de Evolução</CardTitle></CardHeader>
        <CardContent class="space-y-8 pt-8">
          <div v-if="isPreConsultationContext" class="p-6 rounded-[2rem] bg-emerald-50/50 border border-emerald-100/70 space-y-4">
            <div class="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
              <div>
                <p class="text-[10px] font-black uppercase tracking-widest text-emerald-700">Pré-consulta</p>
                <h4 class="text-lg font-bold text-emerald-900">Relatório inteligente da próxima sessão</h4>
                <p class="text-xs text-emerald-800/80 mt-1">Baseado no histórico clínico recente e contexto do paciente.</p>
              </div>
              <div class="flex gap-2 w-full sm:w-auto">
                <Button variant="outline" class="rounded-full w-full sm:w-auto" :disabled="isLoadingPreConsultation" @click="fetchPreConsultationReport(true)">
                  {{ isLoadingPreConsultation ? 'Atualizando...' : 'Regerar com IA' }}
                </Button>
                <Button v-if="preConsultationReport?.report_markdown" variant="outline" class="rounded-full w-full sm:w-auto" @click="exportPreConsultationReport">
                  Exportar .md
                </Button>
              </div>
            </div>

            <div v-if="preReportStatus === 'reused_last_week_no_consultation'" class="rounded-2xl border border-amber-200 bg-amber-50/80 px-4 py-3">
              <p class="text-[11px] font-semibold text-amber-800">Sem consulta na última semana: relatório anterior foi reaproveitado.</p>
            </div>

            <div v-if="preReportStatus === 'insufficient_context_first_session'" class="rounded-2xl border border-slate-200 bg-slate-50/90 px-4 py-3">
              <p class="text-[11px] font-semibold text-slate-700">Primeira sessão sem histórico: relatório inteligente não é gerado até existir contexto clínico.</p>
            </div>

            <div
              v-if="preReportStatus === 'failed_ai_unavailable' || preReportStatus === 'failed_generation'"
              class="rounded-2xl border border-rose-200 bg-rose-50/90 px-4 py-3"
            >
              <p class="text-[11px] font-semibold text-rose-700">
                {{ preReportMessage || 'Falha na geração da IA para este pré-relatório.' }}
              </p>
            </div>

            <div v-if="isLoadingPreConsultation" class="flex items-center justify-center py-8">
              <Spinner class="w-6 h-6 text-emerald-700" />
            </div>

            <div v-else-if="preConsultationReport?.report" class="grid md:grid-cols-2 gap-4">
              <div class="rounded-2xl bg-white/80 border border-emerald-100 p-4 md:col-span-2">
                <p class="text-[10px] font-black uppercase tracking-widest text-emerald-600 mb-2">Resumo Clínico</p>
                <p class="text-sm text-slate-700 leading-relaxed">{{ preConsultationReport.report.clinical_summary }}</p>
              </div>
              <div class="rounded-2xl bg-white/80 border border-emerald-100 p-4">
                <p class="text-[10px] font-black uppercase tracking-widest text-emerald-600 mb-2">Foco da Sessão</p>
                <ul class="list-disc pl-4 text-sm text-slate-700 space-y-1">
                  <li v-for="item in (preConsultationReport.report.session_focus || [])" :key="`focus-${item}`">{{ item }}</li>
                </ul>
              </div>
              <div class="rounded-2xl bg-white/80 border border-emerald-100 p-4">
                <p class="text-[10px] font-black uppercase tracking-widest text-emerald-600 mb-2">Alertas</p>
                <ul class="list-disc pl-4 text-sm text-slate-700 space-y-1">
                  <li v-for="item in (preConsultationReport.report.risk_alerts || [])" :key="`risk-${item}`">{{ item }}</li>
                </ul>
              </div>
            </div>
          </div>

          <div class="space-y-4">
            <div
              v-if="lastDraft && aiDraftMeta"
              class="space-y-3 rounded-[1.5rem] border border-amber-200/70 bg-amber-50/60 p-5"
            >
              <p class="text-[10px] font-black uppercase tracking-widest text-amber-700">Texto original (substituído)</p>
              <p class="text-sm text-slate-600 line-through whitespace-pre-wrap leading-relaxed">{{ lastDraft }}</p>
              <p class="text-[10px] font-black uppercase tracking-widest text-emerald-700 pt-1">Versão sugerida pela IA</p>
            </div>

            <div class="relative z-0 rounded-[1.5rem] border border-slate-200/60 bg-white/55 shadow-inner backdrop-blur-[1px] overflow-hidden">
              <div class="relative">
                <textarea
                  v-model="newNote"
                  class="w-full min-h-[150px] resize-none border-none bg-transparent p-6 pb-3 text-sm focus:bg-white/40 focus:ring-0 transition-all"
                  placeholder="O que evoluímos hoje?"
                ></textarea>
              </div>
              <VoiceDictationInput
                ref="dictationInputRef"
                v-model="newNote"
                preview-placeholder="Dite sua evolução"
                start-title="Iniciar ditado por voz"
              />
            </div>
            <div class="relative z-20 flex flex-col gap-3 lg:flex-row lg:justify-between lg:items-center">
              <div class="flex flex-col sm:flex-row gap-3">
                <HoverCard :open-delay="120">
                  <HoverCardTrigger asChild>
                    <span class="inline-flex">
                      <Button
                        @click="processWithAI"
                        :disabled="isImproveAIProcessing"
                        variant="outline"
                        :class="[
                          'rounded-full border-slate-200 text-slate-600 px-6 h-12 transition-all group w-full sm:w-auto',
                          isImproveAIBlockedByEmptyContent
                            ? 'opacity-50 cursor-not-allowed hover:bg-transparent hover:text-slate-600'
                            : 'hover:bg-slate-50 hover:text-slate-900'
                        ]"
                        :aria-disabled="isImproveWithAIDisabled"
                      >
                        <Spinner v-if="isProcessingAI" class="w-4 h-4 mr-2" />
                        <Sparkles v-else class="w-4 h-4 mr-2 text-amber-500 group-hover:scale-110 transition-transform" />
                        {{ isProcessingAI ? 'Processando...' : 'Melhorar com IA' }}
                      </Button>
                    </span>
                  </HoverCardTrigger>
                  <HoverCardContent side="top" align="start" class="w-[340px] rounded-2xl border border-slate-200 bg-white p-3 shadow-lg">
                    <p v-if="isImproveAIBlockedByEmptyContent" class="text-xs text-slate-600 leading-relaxed">
                      Este botão só fica habilitado quando houver conteúdo no campo "O que evoluímos hoje?".
                    </p>
                    <p v-else class="text-xs text-slate-600 leading-relaxed">
                      Reescreve sua anotação em linguagem clínica sem inventar fatos. Você pode revisar e ajustar antes de salvar.
                    </p>
                    <button
                      type="button"
                      class="mt-2 inline-flex items-center rounded-full border border-emerald-200 bg-emerald-50 px-3 py-1 text-[11px] font-semibold text-emerald-700 hover:bg-emerald-100 transition-colors"
                      @click="openEvolutionPromptManager"
                    >
                      Abrir prompt de evolução
                    </button>
                  </HoverCardContent>
                </HoverCard>

                <HoverCard :open-delay="120">
                  <HoverCardTrigger asChild>
                    <span class="inline-flex">
                      <Button
                        @click="generateTrackersWithAI"
                        :disabled="isGeneratingTrackers"
                        variant="outline"
                        class="rounded-full border-slate-200 text-slate-600 px-6 h-12 hover:bg-slate-50 hover:text-slate-900 transition-all group w-full sm:w-auto"
                      >
                        <Spinner v-if="isGeneratingTrackers" class="w-4 h-4 mr-2" />
                        <Sparkles v-else class="w-4 h-4 mr-2 text-emerald-500 group-hover:scale-110 transition-transform" />
                        {{ isGeneratingTrackers ? 'Gerando...' : 'Gerar Acompanhamentos IA' }}
                      </Button>
                    </span>
                  </HoverCardTrigger>
                  <HoverCardContent side="top" align="start" class="w-[300px] rounded-2xl border border-slate-200 bg-white p-3 shadow-lg">
                    <p class="text-xs text-slate-600 leading-relaxed">
                      Cria acompanhamentos sugeridos a partir da evolução atual para você revisar antes de salvar.
                    </p>
                  </HoverCardContent>
                </HoverCard>
              </div>
              <div class="flex flex-col sm:flex-row gap-3">
                <Button v-if="lastDraft" @click="revertAI" variant="outline" class="rounded-full border-slate-200 text-slate-500 px-6 h-12 hover:bg-slate-50 transition-all w-full sm:w-auto">
                  <Undo2 class="w-4 h-4 mr-2" />
                  Voltar alteração
                </Button>
                <Button @click="saveNote" :disabled="isSavingNote || !newNote.trim()" variant="neu" class="rounded-full bg-slate-900 text-white px-8 h-12 hover:scale-105 active:scale-95 transition-all duration-300 shadow-md w-full sm:w-auto">
                  <Spinner v-if="isSavingNote" class="w-4 h-4 mr-2" />
                  {{ isSavingNote ? 'Salvando...' : 'Registrar Evolução' }}
                </Button>
              </div>
            </div>
          </div>
          <Separator class="opacity-30" />
          <div class="flex flex-col gap-4">
            <div v-for="note in evolutionNotes" :key="note.id" class="p-6 rounded-[2rem] bg-white/40 border border-white/20 hover:bg-white/80 transition-all group shadow-sm hover:shadow-md">
              <div class="flex items-center gap-2 mb-3">
                <div class="w-2 h-2 rounded-full bg-slate-300"></div>
                <p class="text-[10px] font-black uppercase tracking-widest text-slate-400">{{ formatDate(note.date) }}</p>
              </div>
              <p class="text-sm text-slate-700 whitespace-pre-wrap leading-relaxed">{{ note.content }}</p>
            </div>
          </div>
        </CardContent>
      </Card>

      <Card v-if="activeTab === 'followups'" class="rounded-[2.5rem] border-none shadow-sm glass overflow-hidden">
        <CardHeader class="border-b border-slate-200/20 pb-6">
          <CardTitle class="text-2xl font-bold text-slate-800">Acompanhamentos Terapêuticos</CardTitle>
          <CardDescription>Metas e combinados entre sessões com acompanhamento contínuo.</CardDescription>
        </CardHeader>
        <CardContent class="space-y-8 pt-8">
          <div class="p-6 rounded-[2rem] bg-white/50 border border-white/30 grid md:grid-cols-2 gap-4">
            <div class="space-y-2 md:col-span-2">
              <Label class="ml-1 text-slate-500">Título do acompanhamento</Label>
              <Input v-model="newTracker.title" placeholder="Ex: Registro diário de ansiedade" />
            </div>
            <div class="space-y-2 md:col-span-2">
              <Label class="ml-1 text-slate-500">Descrição</Label>
              <Input v-model="newTracker.description" placeholder="Detalhe o que deve ser monitorado" />
            </div>
            <div class="space-y-2">
              <Label class="ml-1 text-slate-500">Meta</Label>
              <Input v-model="targetValueInput" type="number" placeholder="7" />
            </div>
            <div class="space-y-2">
              <Label class="ml-1 text-slate-500">Unidade</Label>
              <Input v-model="newTracker.unit" placeholder="escala_0_10, litros, vezes..." />
            </div>
            <div class="space-y-2">
              <Label class="ml-1 text-slate-500">Frequência</Label>
              <Select v-model="newTracker.frequency">
                <SelectTrigger class="bg-white border-none shadow-sm h-11"><SelectValue /></SelectTrigger>
                <SelectContent>
                  <SelectItem value="diario">Diário</SelectItem>
                  <SelectItem value="semanal">Semanal</SelectItem>
                  <SelectItem value="quinzenal">Quinzenal</SelectItem>
                  <SelectItem value="mensal">Mensal</SelectItem>
                </SelectContent>
              </Select>
            </div>
	            <div class="flex items-end justify-end md:col-span-1">
	              <Button @click="createTracker" :disabled="isSavingTracker || !newTracker.title.trim()" variant="neu" class="rounded-full bg-slate-900 text-white px-8 h-11 w-full sm:w-auto">
                <Spinner v-if="isSavingTracker" class="w-4 h-4 mr-2" />
                {{ isSavingTracker ? 'Salvando...' : 'Criar Acompanhamento' }}
              </Button>
            </div>
          </div>

          <div v-if="isLoadingTrackers" class="flex justify-center py-12">
            <Spinner class="w-8 h-8 text-slate-900" />
          </div>

          <div v-else-if="trackers.length === 0" class="text-center py-16">
            <p class="text-slate-400 font-medium text-sm">Nenhum acompanhamento cadastrado.</p>
          </div>

          <div v-else class="flex flex-col gap-3">
            <div v-for="tracker in trackers" :key="tracker.id" class="p-5 rounded-[1.75rem] bg-white/60 border border-white/40 shadow-sm">
              <div class="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
                <div>
                  <p class="text-sm font-bold text-slate-800">{{ tracker.title }}</p>
                  <p v-if="tracker.description" class="text-xs text-slate-500 mt-1">{{ tracker.description }}</p>
                  <div class="flex items-center gap-2 mt-2 text-[10px] uppercase font-black tracking-widest text-slate-400">
                    <span>{{ tracker.frequency || 'semanal' }}</span>
                    <span class="w-1 h-1 rounded-full bg-slate-300"></span>
                    <span>{{ tracker.status }}</span>
                    <span v-if="tracker.target_value !== null && tracker.target_value !== undefined" class="w-1 h-1 rounded-full bg-slate-300"></span>
                    <span v-if="tracker.target_value !== null && tracker.target_value !== undefined">
                      {{ tracker.current_value || 0 }} / {{ tracker.target_value }} {{ tracker.unit || '' }}
                    </span>
                  </div>
                </div>
                <div class="flex flex-wrap gap-2 justify-end">
                  <Button variant="outline" class="rounded-full h-8 px-3 text-[10px] font-black uppercase tracking-widest" @click="patchTracker(tracker.id, { current_value: Number(tracker.current_value || 0) + 1 })">
                    +1
                  </Button>
                  <Button v-if="tracker.status !== 'concluido'" variant="outline" class="rounded-full h-8 px-3 text-[10px] font-black uppercase tracking-widest" @click="patchTracker(tracker.id, { status: 'concluido' })">
                    Concluir
                  </Button>
                  <Button v-if="tracker.status === 'ativo'" variant="outline" class="rounded-full h-8 px-3 text-[10px] font-black uppercase tracking-widest" @click="patchTracker(tracker.id, { status: 'pausado' })">
                    Pausar
                  </Button>
                  <Button v-if="tracker.status === 'pausado'" variant="outline" class="rounded-full h-8 px-3 text-[10px] font-black uppercase tracking-widest" @click="patchTracker(tracker.id, { status: 'ativo' })">
                    Reativar
                  </Button>
                  <Button variant="outline" class="rounded-full h-8 px-3 text-[10px] font-black uppercase tracking-widest text-rose-600 border-rose-200 hover:bg-rose-50" @click="deleteTracker(tracker.id)">
                    Remover
                  </Button>
                </div>
              </div>
            </div>
          </div>
        </CardContent>
      </Card>

      <Card v-if="activeTab === 'finance'" class="rounded-[2.5rem] border-none shadow-sm glass overflow-hidden">
        <CardHeader class="border-b border-slate-200/20 pb-6"><CardTitle class="text-2xl font-bold text-slate-800">Vida Financeira</CardTitle></CardHeader>
        <CardContent class="space-y-4 pt-8">
           <div v-if="isLoadingFinance" class="flex justify-center py-12"><Spinner class="w-8 h-8 text-slate-900" /></div>
           <div v-else-if="financialRecords.length === 0" class="text-center py-20">
              <p class="text-slate-400 font-medium text-sm">Nenhum lançamento registrado.</p>
           </div>
	           <div v-for="record in financialRecords" :key="record.id" class="flex flex-col gap-3 sm:flex-row sm:justify-between sm:items-center p-6 rounded-[2rem] bg-white/40 border border-white/20 hover:bg-white/80 transition-all shadow-sm">
             <div class="flex items-center gap-4">
                <div :class="['w-10 h-10 rounded-2xl flex items-center justify-center shadow-sm', record.type === 'receita' ? 'bg-emerald-100 text-emerald-600' : 'bg-red-100 text-red-600']">
                  {{ record.type === 'receita' ? '↑' : '↓' }}
                </div>
                <div>
                  <p class="text-md font-bold text-slate-800">{{ record.description }}</p>
                  <p class="text-[10px] text-slate-400 font-black uppercase tracking-widest">{{ formatDate(record.date) }}</p>
                </div>
             </div>
             <p :class="['text-lg font-bold', record.type === 'receita' ? 'text-emerald-600' : 'text-red-600']">R$ {{ record.amount.toFixed(2) }}</p>
           </div>
        </CardContent>
      </Card>

      <Card v-if="activeTab === 'docs'" class="rounded-[2.5rem] border-none shadow-sm glass overflow-hidden">
        <CardHeader class="border-b border-slate-200/20 pb-6">
          <div class="flex items-center">
            <div>
              <CardTitle class="text-2xl font-bold text-slate-800">Contrato Terapêutico</CardTitle>
              <CardDescription class="text-slate-500 mt-1">Acordo formal de prestação de serviço.</CardDescription>
            </div>
          </div>
        </CardHeader>
        <CardContent class="space-y-6 pt-8">
          <div class="p-6 rounded-[1.5rem] bg-white/20 border-none shadow-inner mb-6">
            <p class="text-xs text-slate-600 leading-relaxed">
              <strong>Instruções:</strong> Este documento formaliza nossa parceria de trabalho. Leia atentamente e dê seu aceite em cada cláusula. Após todos os itens aceitos, o contrato será dado como **Assinado**.
            </p>
          </div>
          
          <Accordion type="single" collapsible class="w-full flex flex-col gap-3">
            <AccordionItem v-for="(section, idx) in contractTemplate" :key="idx" :value="'item-' + idx" 
              :class="['border-none rounded-[1.5rem] px-5 py-2 transition-all shadow-sm', isSectionAccepted(idx) ? 'bg-emerald-50/60' : 'bg-white/40 hover:bg-white/60']">
              <AccordionTrigger class="hover:no-underline py-3">
                <div class="flex items-center gap-4 w-full text-left">
                  <div :class="['w-8 h-8 rounded-full flex items-center justify-center transition-all', isSectionAccepted(idx) ? 'bg-emerald-500 text-white shadow-lg shadow-emerald-500/20' : 'bg-white text-slate-400 shadow-sm']">
                    <CheckCircle2 v-if="isSectionAccepted(idx)" class="w-4 h-4" />
                    <span v-else class="text-[10px] font-black">{{ idx + 1 }}</span>
                  </div>
                  <span :class="['font-bold text-sm transition-colors', isSectionAccepted(idx) ? 'text-emerald-900' : 'text-slate-700']">
                    {{ section.title }}
                  </span>
                </div>
              </AccordionTrigger>
              <AccordionContent class="pt-4 pb-6 px-1">
                <div class="prose prose-sm text-slate-600 mb-8 whitespace-pre-wrap leading-relaxed text-[13px] bg-white/30 p-6 rounded-2xl border border-white/20 shadow-inner">
                  {{ section.content }}
                </div>
                <div class="flex items-center space-x-3 p-5 rounded-[1.25rem] bg-white border-none shadow-md transition-all hover:bg-slate-50">
                  <Checkbox 
                    :id="'check-' + idx" 
                    :checked="isSectionAccepted(idx)"
                    @update:checked="toggleAcceptance(idx)"
                    :disabled="isAccepting"
                    class="rounded-md border-slate-200"
                  />
                  <Label :for="'check-' + idx" class="text-xs font-bold cursor-pointer leading-tight text-slate-600">
                    Confirmo o aceite desta cláusula
                  </Label>
                </div>
              </AccordionContent>
            </AccordionItem>
          </Accordion>

          <div v-if="contractTemplate.length === 0" class="text-center py-20 bg-white/20 border-2 border-dashed border-slate-200 rounded-[2.5rem]">
            <p class="text-sm text-slate-400 mb-4">Nenhum modelo de contrato definido.</p>
            <Button variant="outline" @click="router.push('/settings')" class="rounded-full px-6 bg-white border-none shadow-sm">Configurar agora</Button>
          </div>
        </CardContent>
      </Card>
    </div>
  </div>
</template>
