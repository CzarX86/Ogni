<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api } from '../services/api'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Separator } from '@/components/ui/separator'
import { Spinner } from '@/components/ui/spinner'
import { Accordion, AccordionContent, AccordionItem, AccordionTrigger } from '@/components/ui/accordion'
import { Checkbox } from '@/components/ui/checkbox'
import { CheckCircle2, Sparkles } from 'lucide-vue-next'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { toast } from '@/components/ui/sonner'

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

const tabs = [
  { id: 'info', label: 'Dados Gerais', icon: '👤' },
  { id: 'evolution', label: 'Evolução', icon: '📝' },
  { id: 'finance', label: 'Financeiro', icon: '💰' },
  { id: 'docs', label: 'Contrato', icon: '📄' }
]

const fetchPatientData = async () => {
  try {
    isLoading.value = true
    const data = await api.get(`/patients/${patientId}`)
    // Ensure defaults for new fields if they don't exist in DB
    patient.value = {
      payment_modality: 'por_sessao',
      value_per_session: 0,
      value_per_month: null,
      session_discount_value: null,
      ...data
    }
    await Promise.all([
      fetchEvolutionNotes(), 
      fetchFinancialRecords(),
      fetchContractTemplate()
    ])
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

const fetchContractTemplate = async () => {
  try {
    const settingsResponse = await api.get('/psychologists/settings')
    contractTemplate.value = settingsResponse.base_contract || []
  } catch (error) {
    console.error('Failed to fetch contract template:', error)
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

const saveNote = async () => {
  if (!newNote.value.trim()) return
  if (!confirm('Confirmar o registro desta evolução?')) return
  try {
    isSavingNote.value = true
    await api.post(`/patients/${patientId}/evolution-notes`, { content: newNote.value.trim() })
    newNote.value = ''
    lastDraft.value = ''
    await fetchEvolutionNotes()
  } catch (error) {
    console.error('Failed to save note:', error)
  } finally {
    isSavingNote.value = false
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
      toast.info('Texto expandido pela IA. Use "Desfazer" se preferir o original.')
    }
  } catch (error) {
    console.error('Failed to process with AI:', error)
    toast.error('Erro ao processar com IA. Tente novamente.')
  } finally {
    isProcessingAI.value = false
  }
}

const revertAI = () => {
  if (lastDraft.value) {
    newNote.value = lastDraft.value
    lastDraft.value = ''
    toast.info('Texto original restaurado.')
  }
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

onMounted(fetchPatientData)
</script>

<template>
  <div v-if="isLoading" class="flex items-center justify-center h-full"><Spinner class="w-12 h-12 text-slate-900" /></div>
  <div v-else-if="patient" class="flex flex-col gap-6 w-full max-w-5xl mx-auto pb-12">
    <header class="flex items-center justify-between animate-fade-in-up">
      <div class="flex items-center gap-4">
        <Button variant="outline" size="sm" @click="router.back()" class="rounded-full bg-white/50 border-none shadow-sm h-10 px-6 hover:scale-105 active:scale-95 transition-all">← Voltar</Button>
        <div>
          <h2 class="text-3xl font-bold text-slate-800 tracking-tight">{{ patient.name }}</h2>
          <div class="flex items-center gap-2 mt-1">
            <span class="text-xs text-slate-500 font-medium">{{ patient.modality }}</span>
            <span class="w-1 h-1 rounded-full bg-slate-300"></span>
            <span class="text-xs text-slate-400 font-medium">{{ patient.recurrence }}</span>
          </div>
        </div>
      </div>
      <div v-if="patient.contract_status" :class="['px-6 py-2 rounded-full text-[10px] font-black uppercase tracking-widest shadow-lg transition-all hover:scale-105', patient.contract_status === 'Assinado' ? 'bg-emerald-500 text-white' : 'bg-amber-100 text-amber-700 border border-amber-200/50']">
        {{ patient.contract_status }}
      </div>
    </header>

    <div class="flex p-1 rounded-2xl w-fit glass shadow-sm animate-fade-in-up delay-75">
      <button v-for="tab in tabs" :key="tab.id" @click="activeTab = tab.id" :class="['px-6 py-2.5 rounded-xl text-sm font-bold transition-all whitespace-nowrap', activeTab === tab.id ? 'bg-slate-900 text-white shadow-xl scale-105' : 'text-slate-500 hover:text-slate-800 hover:bg-white/40']">
        <span class="mr-2">{{ tab.icon }}</span>{{ tab.label }}
      </button>
    </div>

    <div class="mt-2 animate-fade-in-up delay-150">
      <Card v-if="activeTab === 'info'" class="rounded-[2.5rem] border-none shadow-sm glass overflow-hidden">
        <CardHeader class="border-b border-slate-200/20 pb-6"><CardTitle class="text-2xl font-bold text-slate-800">Dados Gerais</CardTitle></CardHeader>
        <CardContent class="grid gap-10 pt-8">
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
                      <SelectItem value="apos_consulta">Pagar após a sessão</SelectItem>
                      <SelectItem value="antes_consulta">Pagar antes da sessão (Pré-pago)</SelectItem>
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
              
              <div v-if="patient.payment_timing === 'antes_consulta'" class="p-3 rounded-2xl bg-amber-50 border border-amber-100/50 flex gap-3 items-start">
                  <span class="text-lg">🛡️</span>
                  <p class="text-[10px] text-amber-700 font-medium">
                    Monitoramento Ativo: O sistema solicitará o comprovante de pagamento antes de liberar o link da sessão ou confirmar o agendamento no portal do paciente.
                  </p>
              </div>
            </div>

            <div class="flex justify-end border-t border-slate-200/20 pt-8">
              <Button @click="updatePatient" :disabled="isUpdating" variant="neu" class="rounded-full bg-slate-900 text-white px-10 h-12 shadow-xl hover:scale-105 active:scale-95 transition-all duration-300">
                <Spinner v-if="isUpdating" class="w-4 h-4 mr-2" />
                {{ isUpdating ? 'Rodando...' : 'Salvar Alterações' }}
              </Button>
            </div>
        </CardContent>
      </Card>

      <Card v-if="activeTab === 'evolution'" class="rounded-[2.5rem] border-none shadow-sm glass overflow-hidden">
        <CardHeader class="border-b border-slate-200/20 pb-6"><CardTitle class="text-2xl font-bold text-slate-800">Histórico de Evolução</CardTitle></CardHeader>
        <CardContent class="space-y-8 pt-8">
          <div class="space-y-4">
            <textarea v-model="newNote" class="w-full min-h-[150px] rounded-[1.5rem] border-none bg-white/40 p-6 text-sm focus:bg-white focus:ring-2 focus:ring-slate-100 transition-all shadow-inner" placeholder="O que evoluímos hoje?"></textarea>
            <div class="flex justify-between items-center">
              <Button @click="processWithAI" :disabled="isProcessingAI || !newNote.trim()" variant="outline" class="rounded-full border-slate-200 text-slate-600 px-6 h-12 hover:bg-slate-50 hover:text-slate-900 transition-all group">
                <Spinner v-if="isProcessingAI" class="w-4 h-4 mr-2" />
                <Sparkles v-else class="w-4 h-4 mr-2 text-amber-500 group-hover:scale-110 transition-transform" />
                {{ isProcessingAI ? 'Processando...' : 'Melhorar com IA' }}
              </Button>
              <div class="flex gap-3">
                <Button v-if="lastDraft" @click="revertAI" variant="outline" class="rounded-full border-slate-200 text-slate-500 px-6 h-12 hover:bg-slate-50 transition-all">
                  Desfazer
                </Button>
                <Button @click="saveNote" :disabled="isSavingNote || !newNote.trim()" variant="neu" class="rounded-full bg-slate-900 text-white px-8 h-12 hover:scale-105 active:scale-95 transition-all duration-300 shadow-md">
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

      <Card v-if="activeTab === 'finance'" class="rounded-[2.5rem] border-none shadow-sm glass overflow-hidden">
        <CardHeader class="border-b border-slate-200/20 pb-6"><CardTitle class="text-2xl font-bold text-slate-800">Vida Financeira</CardTitle></CardHeader>
        <CardContent class="space-y-4 pt-8">
           <div v-if="isLoadingFinance" class="flex justify-center py-12"><Spinner class="w-8 h-8 text-slate-900" /></div>
           <div v-else-if="financialRecords.length === 0" class="text-center py-20">
              <p class="text-slate-400 font-medium text-sm">Nenhum lançamento registrado.</p>
           </div>
           <div v-for="record in financialRecords" :key="record.id" class="flex justify-between items-center p-6 rounded-[2rem] bg-white/40 border border-white/20 hover:bg-white/80 transition-all shadow-sm">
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
          <div class="flex items-center justify-between">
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
