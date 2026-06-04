<script setup lang="ts">
import { ref, onMounted, watch, computed } from 'vue'
import { useRouter } from 'vue-router'
import { api } from '../services/api'
import { triggerAppointmentsRefresh } from '@/composables/useAppointments'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Card, CardContent, CardHeader } from '@/components/ui/card'
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle, DialogTrigger } from '@/components/ui/dialog'
import { Label } from '@/components/ui/label'
import { Spinner } from '@/components/ui/spinner'
import { Switch } from '@/components/ui/switch'
import { HoverCard, HoverCardContent, HoverCardTrigger } from '@/components/ui/hover-card'
import { 
  Users, 
  LayoutList, 
  LayoutGrid, 
  Calendar, 
  FileText, 
  Banknote, 
  MessageCircle, 
  ChevronLeft, 
  ChevronRight, 
  Sparkles, 
  Link, 
  CheckCircle2, 
  Lock, 
  Unlock, 
  Zap, 
  X,
  Archive
} from 'lucide-vue-next'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'

import { toast } from '@/components/ui/sonner'
import { Avatar, AvatarFallback, AvatarImage } from '@/components/ui/avatar'
import { resolveAvatarUrl, avatarInitials } from '@/lib/avatar'


const normalizeWhatsappPhone = (phone: string) => {
  const digits = phone.replace(/\D/g, '')
  return digits.startsWith('55') ? digits : `55${digits}`
}

const openWhatsapp = (phone: string) => {
  window.open(`https://wa.me/${normalizeWhatsappPhone(phone)}`, '_blank')
}

const router = useRouter()
const patients = ref<any[]>([])
const isLoading = ref(true)
const isCreating = ref(false)
const searchQuery = ref('')
const currentFilter = ref<'active' | 'archived'>('active')

const viewMode = ref<'list' | 'grid'>('grid')

const filteredPatients = computed(() => {
  if (!searchQuery.value) return patients.value
  const q = searchQuery.value.toLowerCase().trim()
  return patients.value.filter(p => {
    const nameMatch = p.name?.toLowerCase().includes(q)
    const phoneMatch = p.phone?.replace(/\D/g, '').includes(q.replace(/\D/g, ''))
    const cpfMatch = p.cpf?.replace(/\D/g, '').includes(q.replace(/\D/g, ''))
    return nameMatch || phoneMatch || cpfMatch
  })
})

const newPatient = ref({
  name: '', phone: '', email: '', birth_date: '', cpf: '',
  address: '', occupation: '', emergency_contact_name: '',
  emergency_contact_phone: '', notes: '',
  value_per_session: 0,
  payment_modality: 'por_sessao',
  value_per_month: undefined as number | undefined,
  default_appointment: null as any
})

const selectedDayOfWeek = ref('')
const selectedTime = ref('')



const fetchPatients = async () => {
  try {
    isLoading.value = true
    const activeParam = currentFilter.value === 'active' ? 'true' : 'false'
    patients.value = await api.get(`/patients/?active=${activeParam}`)
  } catch (error) {
    console.error('Failed to fetch patients:', error)
  } finally {
    isLoading.value = false
  }
}

watch(currentFilter, async () => {
  await fetchPatients()
})

const patientAvatar = (patient: any) => resolveAvatarUrl(patient)
const patientInitials = (patient: any) => avatarInitials(patient?.name)

const formatCPF = (val: string) => {
  let v = val.replace(/\D/g, '')
  if (v.length > 11) {
    v = v.replace(/^(\d{2})(\d)/, '$1.$2')
    v = v.replace(/^(\d{2})\.(\d{3})(\d)/, '$1.$2.$3')
    v = v.replace(/\.(\d{3})(\d)/, '.$1/$2')
    v = v.replace(/(\d{4})(\d)/, '$1-$2')
    return v.slice(0, 18)
  } else {
    v = v.replace(/(\d{3})(\d)/, '$1.$2')
    v = v.replace(/(\d{3})(\d)/, '$1.$2')
    v = v.replace(/(\d{3})(\d{1,2})$/, '$1-$2')
    return v.slice(0, 14)
  }
}

watch(() => newPatient.value.cpf, (newVal) => {
  if (newVal) {
    const formatted = formatCPF(newVal)
    if (formatted !== newVal) newPatient.value.cpf = formatted
  }
})

// Invitation State
const isGeneratingLink = ref(false)
const generatedLink = ref('')
const generatedToken = ref<string | null>(null)
const inviteName = ref('')
const invitePatientId = ref<string | null>(null)
const showInviteDialog = ref(false)

const copyToClipboard = () => {
  navigator.clipboard.writeText(generatedLink.value)
  toast.success('Link copiado!')
}

const generateInviteLink = async (patientId: string | null = null, name: string | null = null) => {
  try {
    isGeneratingLink.value = true
    invitePatientId.value = patientId
    inviteName.value = name || inviteName.value
    
    const res = await api.post('/invitations/', {
      patient_name: inviteName.value || null,
      patient_id: invitePatientId.value,
      expires_in_hours: 48
    })
    const publicBaseUrl = import.meta.env.VITE_PUBLIC_APP_URL || window.location.origin
    generatedToken.value = res.token
    generatedLink.value = `${publicBaseUrl.replace(/\/$/, '')}/register/${res.token}`
    showInviteDialog.value = true
    // If we're coming from a list action, toast. Success modal handles it for creation.
    if (!isCreating.value) toast.success('Link de convite gerado!')
    return res.token
  } catch (error) {
    console.error('Failed to generate invite:', error)
    toast.error('Erro ao gerar convite.')
  } finally {
    isGeneratingLink.value = false
  }
}

const buildInviteMessage = (name: string, link: string) => (
  `Olá ${name}! 👋\n\n` +
  `Para agilizarmos seu atendimento, por favor preencha seus dados cadastrais através deste link seguro: ${link}\n\n` +
  `Este link é válido por 48 horas. Se tiver qualquer dúvida, estou à disposição!`
)

const openWhatsappInvite = (phone?: string | null) => {
  if (!generatedLink.value) {
    toast.error('Gere o link antes de enviar')
    return
  }
  const name = inviteName.value || 'Paciente'
  const message = buildInviteMessage(name, generatedLink.value)
  const base = phone ? `https://wa.me/${normalizeWhatsappPhone(phone)}` : 'https://wa.me/'
  window.open(`${base}?text=${encodeURIComponent(message)}`, '_blank')
}

const sendInvitationWhatsapp = async (phone: string, name: string) => {
  try {
    if (!generatedToken.value) {
      toast.error('Gere o link antes de enviar')
      return
    }
    const response: any = await api.post('/invitations/send', {
      token: generatedToken.value,
      phone,
      patient_name: name
    })
    toast.success(response?.message || 'Convite enviado via WhatsApp!')
    showInviteDialog.value = false
  } catch (error: any) {
    console.error('Failed to send WhatsApp:', error)
    toast.error(error.response?.data?.detail || 'Erro ao enviar WhatsApp')
  }
}

const handleCreatePatient = async () => {
  if (!newPatient.value.name) {
    toast.error('O nome é obrigatório')
    return
  }
  try {
    isCreating.value = true
    
    if (selectedDayOfWeek.value && selectedTime.value) {
      newPatient.value.default_appointment = {
        day_of_week: Number(selectedDayOfWeek.value),
        time: selectedTime.value
      }
    } else {
      newPatient.value.default_appointment = null
    }

    const res: any = await api.post('/patients/', newPatient.value)
    toast.success('Paciente cadastrado no sistema!')

    // Trigger agenda refresh so new appointments appear immediately
    if (newPatient.value.default_appointment) {
      triggerAppointmentsRefresh()
    }

    // Auto-generate invite link for the new patient
    const createdName = newPatient.value.name
    await generateInviteLink(res, createdName)
    
    // Reset form
    newPatient.value = {
      name: '', phone: '', email: '', birth_date: '', cpf: '',
      address: '', occupation: '', emergency_contact_name: '',
      emergency_contact_phone: '', notes: '',
      value_per_session: 0,
      payment_modality: 'por_sessao',
      value_per_month: undefined,
      default_appointment: null
    }
    selectedDayOfWeek.value = ''
    selectedTime.value = ''
    await fetchPatients()
  } catch (error: any) {
    console.error('Failed to create patient:', error)
    toast.error(error.message || 'Erro ao cadastrar paciente.')
  } finally {
    isCreating.value = false
  }
}

// Custom weekly availability selector states
const showAvailabilityPicker = ref(false)
const availabilitySettings = ref<any>({})
const workingHoursSettings = ref<{start: string, end: string}>({ start: '07:00', end: '20:00' })

const fetchPsychologistAvailability = async () => {
  try {
    const res = await api.get('/psychologists/settings')
    availabilitySettings.value = res?.availability || {}
    if (res?.working_hours) {
      workingHoursSettings.value = res.working_hours
    }
  } catch (e) {
    console.error('Failed to fetch psychologist availability', e)
  }
}

// Days to render (0: Seg, 1: Ter, 2: Qua, 3: Qui, 4: Sex, 5: Sáb, 6: Dom)
const workingDays = [
  { value: 0, label: 'Seg' },
  { value: 1, label: 'Ter' },
  { value: 2, label: 'Qua' },
  { value: 3, label: 'Qui' },
  { value: 4, label: 'Sex' },
  { value: 5, label: 'Sáb' },
  { value: 6, label: 'Dom' }
]

const workingHoursList = computed(() => {
  const start = parseInt(workingHoursSettings.value.start.split(':')[0] || '7')
  const end = parseInt(workingHoursSettings.value.end.split(':')[0] || '20')
  const hours = []
  for (let h = start; h <= end; h++) {
    hours.push(`${h.toString().padStart(2, '0')}:00`)
  }
  return hours
})

// Calculate the status of each slot in the weekly grid
const getWeeklySlotStatus = (dayIdx: number, hourStr: string) => {
  // Check if occupied by another patient
  const occupiedBy = patients.value.find(p => {
    return p.default_appointment && 
           Number(p.default_appointment.day_of_week) === dayIdx && 
           p.default_appointment.time === hourStr
  })
  
  if (occupiedBy) {
    return { status: 'occupied', label: occupiedBy.name }
  }
  
  // Check if configured in psychologist availability settings (0 = Seg, 1 = Ter...)
  const dKey = dayIdx.toString()
  const hKey = parseInt(hourStr.split(':')[0]).toString()
  const state = availabilitySettings.value[dKey]?.[hKey]
  
  if (state === 'free') return { status: 'free', label: 'Livre' }
  if (state === 'flexible') return { status: 'flexible', label: 'Flexível' }
  if (state === 'blocked') return { status: 'blocked', label: 'Bloqueado' }
  
  return { status: 'inactive', label: 'Sem turno' }
}

const getSlotClasses = (dayIdx: number, hourStr: string) => {
  const slot = getWeeklySlotStatus(dayIdx, hourStr)
  const isSelected = selectedDayOfWeek.value === dayIdx.toString() && selectedTime.value === hourStr
  
  if (isSelected) {
    return 'h-8 w-full rounded-lg transition-all duration-300 flex items-center justify-center relative overflow-hidden bg-slate-900 text-white shadow-xl scale-[1.05] z-30 ring-2 ring-slate-900 ring-offset-1 cursor-pointer'
  }

  let baseColor = 'bg-white/5 border-slate-200/30 border border-dashed text-slate-400'
  if (slot.status === 'free') baseColor = 'bg-gradient-to-br from-emerald-400 to-emerald-600 text-white shadow-sm'
  if (slot.status === 'flexible') baseColor = 'bg-gradient-to-br from-amber-400 to-amber-600 text-white shadow-sm'
  if (slot.status === 'blocked') baseColor = 'bg-gradient-to-br from-slate-400 to-slate-600 text-white shadow-sm'
  if (slot.status === 'occupied') baseColor = 'bg-gradient-to-br from-slate-500 to-slate-700 text-white shadow-sm'

  const interactiveClasses = (slot.status === 'free' || slot.status === 'flexible') 
    ? 'cursor-pointer hover:scale-[1.1] hover:z-10' 
    : 'cursor-not-allowed opacity-80'

  return `h-8 w-full rounded-lg transition-all duration-300 flex items-center justify-center relative overflow-hidden ${baseColor} ${interactiveClasses}`
}

const selectedSlotLabel = computed(() => {
  if (!selectedDayOfWeek.value || !selectedTime.value) return null
  const dayNames = ['Segunda-feira', 'Terça-feira', 'Quarta-feira', 'Quinta-feira', 'Sexta-feira', 'Sábado', 'Domingo']
  return `${dayNames[Number(selectedDayOfWeek.value)]}, ${selectedTime.value}`
})

function selectWeeklySlot(dayIdx: number, hourStr: string) {
  const status = getWeeklySlotStatus(dayIdx, hourStr).status
  if (status === 'free' || status === 'flexible') {
    selectedDayOfWeek.value = dayIdx.toString()
    selectedTime.value = hourStr
    showAvailabilityPicker.value = false
  }
}

watch(showAvailabilityPicker, async (isOpen) => {
  if (isOpen && Object.keys(availabilitySettings.value).length === 0) {
    await fetchPsychologistAvailability()
  }
})

onMounted(async () => {
  await fetchPatients()
})
</script>

<template>
  <div class="app-page">
    <header class="app-header">
    <div>
      <h2 class="app-title">Pacientes</h2>
      <div class="flex items-center gap-3 mt-1.5">
        <p class="app-subtitle">Gerencie seu banco de dados de pacientes.</p>
        <span
          v-if="!isLoading"
          :class="['px-2.5 py-0.5 rounded-full text-[9px] font-black uppercase tracking-widest flex items-center gap-1.5 transition-all', currentFilter === 'active' ? 'bg-emerald-50 text-emerald-700 border border-emerald-200/60' : 'bg-slate-100 text-slate-600']"
        >
          <span class="w-1.5 h-1.5 rounded-full" :class="currentFilter === 'active' ? 'bg-emerald-500' : 'bg-slate-400'"></span>
          {{ patients.length }} {{ currentFilter === 'active' ? 'ativos' : 'arquivados' }}
        </span>
      </div>
    </div>

      <div class="flex w-full sm:w-auto gap-3 flex-wrap sm:flex-nowrap">
        <Dialog v-model:open="showInviteDialog">
          <DialogContent class="sm:max-w-[450px] app-dialog">
            <DialogHeader>
              <DialogTitle class="text-2xl font-bold text-slate-800">Convidar Paciente</DialogTitle>
              <DialogDescription class="text-slate-500">
                Gere um link para que o paciente preencha seus detalhes.
              </DialogDescription>
            </DialogHeader>
            <div v-if="!generatedLink" class="space-y-6 py-6 font-medium text-slate-600">
              <div class="space-y-2">
                <Label class="text-[10px] font-black uppercase tracking-widest text-slate-400">Paciente</Label>
                <div class="p-4 rounded-2xl bg-paper neu-input">{{ inviteName || 'Novo Paciente' }}</div>
              </div>
              <Button @click="generateInviteLink(invitePatientId, inviteName)" :disabled="isGeneratingLink" class="w-full h-14 rounded-full bg-slate-900 text-lg font-bold shadow-xl">
                {{ isGeneratingLink ? 'Gerando...' : 'Gerar Link de Convite' }}
              </Button>
            </div>
            <div v-else class="space-y-6 py-6 animate-in fade-in zoom-in-95">
              <div class="p-6 rounded-[2rem] bg-emerald-50 border border-emerald-100 flex flex-col items-center gap-2 text-center">
                 <CheckCircle2 class="w-10 h-10 text-emerald-500" />
                 <p class="text-sm font-bold text-emerald-800">Convite Pronto!</p>
                 <p class="text-[10px] text-emerald-600/80 uppercase tracking-widest">Válido por 48 horas</p>
              </div>
              <div class="relative">
                <Input :value="generatedLink" readonly class="h-14 pr-24 rounded-2xl border-none neu-input font-medium text-xs text-slate-500 overflow-ellipsis" />
                <Button @click="copyToClipboard" class="absolute right-2 top-2 bottom-2 rounded-xl bg-slate-900 px-4 h-auto text-[10px] font-black uppercase tracking-widest">
                  Copiar
                </Button>
              </div>
              <div class="flex gap-2">
                <Button variant="neu" @click="generatedLink = ''; generatedToken = null; showInviteDialog = false" class="flex-1 h-12 rounded-full border border-slate-200">Fechar</Button>
                <!-- Only show WhatsApp internal send if we have a phone -->
                <Button v-if="patients.find(p => p.id === invitePatientId)?.phone" variant="neu" @click="sendInvitationWhatsapp(patients.find(p => p.id === invitePatientId).phone, inviteName)" class="flex-1 h-12 rounded-full bg-[#25D366] text-white border-none shadow-lg shadow-emerald-500/20">Enviar Direto</Button>
                <Button v-else variant="neu" @click="openWhatsappInvite(null)" class="flex-1 h-12 rounded-full bg-[#25D366] text-white border-none shadow-lg shadow-emerald-500/20">WhatsApp</Button>
              </div>
            </div>
          </DialogContent>
        </Dialog>

        <Dialog>
          <DialogTrigger asChild>
            <Button class="rounded-full px-6 bg-slate-800 text-white hover:bg-slate-700 hover:shadow-lg hover:-translate-y-px hover:scale-105 active:scale-95 transition-all duration-300 shadow-md font-bold gap-2">
              <span class="text-base leading-none font-black">+</span>
              Novo Paciente
            </Button>
          </DialogTrigger>
        <DialogContent class="sm:max-w-[600px] app-dialog">
          <DialogHeader>
            <DialogTitle class="text-2xl font-bold text-slate-900">Cadastro de Paciente</DialogTitle>
            <DialogDescription class="text-slate-500">Insira as informações clínicas e de contato.</DialogDescription>
          </DialogHeader>
          <div class="grid gap-6 py-4">
            <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div class="sm:col-span-2 space-y-2"><Label>Nome Completo</Label><Input v-model="newPatient.name" placeholder="Ex: João da Silva" class="neu-input border-none" /></div>
              <div class="space-y-2"><Label>CPF ou CNPJ</Label><Input v-model="newPatient.cpf" placeholder="000.000.000-00" class="neu-input border-none" /></div>
              <div class="space-y-2"><Label>Data de Nascimento</Label><Input v-model="newPatient.birth_date" type="date" class="neu-input border-none" /></div>
              <div class="space-y-2"><Label>Telefone (WhatsApp)</Label><Input v-model="newPatient.phone" placeholder="(11) 99999-9999" class="neu-input border-none" /></div>
              <div class="space-y-2"><Label>E-mail</Label><Input v-model="newPatient.email" placeholder="email@exemplo.com" class="neu-input border-none" /></div>
              
              <!-- Horário Padrão da Consulta com Seletor de Disponibilidade Inteligente -->
              <div class="sm:col-span-2 mt-4 p-4 rounded-2xl bg-slate-50/50 border border-slate-200/20 space-y-4">
                <div class="flex items-center justify-between mb-1">
                  <Label class="text-sm font-bold text-slate-700">Horário Padrão da Consulta (Recorrente)</Label>
                </div>
                
                <div class="relative">
                  <!-- Trigger Button for Custom Popover -->
                  <button 
                    type="button"
                    @click="showAvailabilityPicker = !showAvailabilityPicker"
                    class="w-full py-2.5 px-3 rounded-2xl bg-white border border-slate-200/50 hover:bg-slate-50/80 transition-all text-left flex items-center justify-between text-xs font-bold text-slate-800 shadow-sm cursor-pointer group"
                  >
                    <span class="flex items-center gap-3">
                      <div :class="['w-10 h-10 rounded-xl flex items-center justify-center transition-all', selectedSlotLabel ? 'bg-emerald-500 text-white shadow-md shadow-emerald-500/20' : 'bg-slate-100 text-slate-400 group-hover:bg-slate-200']">
                        <CheckCircle2 v-if="selectedSlotLabel" class="w-5 h-5" />
                        <Calendar v-else class="w-5 h-5" />
                      </div>
                      <span class="flex flex-col gap-0.5">
                        <span v-if="selectedSlotLabel" class="text-slate-900 text-sm">{{ selectedSlotLabel }}</span>
                        <span v-else class="text-sm text-slate-600">Visualizar grade de horários livres</span>
                        
                        <span v-if="selectedSlotLabel" class="text-[9px] font-black uppercase tracking-widest text-emerald-500">Horário Selecionado • Clique para alterar</span>
                        <span v-else class="text-[9px] font-black uppercase tracking-widest text-slate-400">Ver vagas na agenda do psicólogo</span>
                      </span>
                    </span>
                  </button>

                  <!-- FLOATING WEEKLY AVAILABILITY GRID POPOVER -->
                  <div 
                    v-if="showAvailabilityPicker" 
                    class="absolute left-0 top-full mt-2 z-50 bg-white border border-slate-200 shadow-2xl rounded-[2rem] p-4 w-[340px] sm:w-[460px] md:w-[500px] flex flex-col gap-3"
                  >
                    <!-- Header & Legend -->
                    <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-2 pb-2.5">
                      <span class="text-[11px] font-black text-slate-800 uppercase tracking-wider flex items-center gap-1.5">
                        <Calendar class="w-4 h-4 text-emerald-500" />
                        Grade de Disponibilidade
                      </span>
                      <div class="flex items-center gap-2 overflow-x-auto pb-1 no-scrollbar text-[9px] font-bold uppercase tracking-wider text-slate-500 select-none">
                        <div class="flex items-center gap-1 whitespace-nowrap">
                          <span class="w-2 h-2 rounded bg-gradient-to-br from-emerald-400 to-emerald-600"></span> Livre
                        </div>
                        <div class="flex items-center gap-1 whitespace-nowrap">
                          <span class="w-2 h-2 rounded bg-gradient-to-br from-amber-400 to-amber-600"></span> Flexível
                        </div>
                        <div class="flex items-center gap-1 whitespace-nowrap">
                          <span class="w-2 h-2 rounded bg-gradient-to-br from-slate-500 to-slate-700"></span> Ocupado
                        </div>
                        <div class="flex items-center gap-1 whitespace-nowrap">
                          <span class="w-2 h-2 rounded bg-slate-900"></span> Selecionado
                        </div>
                      </div>
                    </div>

                    <!-- Weekly Time Grid -->
                    <div class="bg-slate-50/50 rounded-[1.5rem] p-3 border border-slate-100 overflow-hidden">
                      <div class="overflow-x-auto overflow-y-auto no-scrollbar max-h-[280px] pr-1 pb-1">
                        <div class="grid grid-cols-[45px_repeat(7,1fr)] gap-1.5 text-center min-w-[340px]">
                          <!-- Column Headers (Days) -->
                          <div class="flex items-center justify-center sticky left-0 bg-slate-50/90 z-10"></div>
                          <div 
                            v-for="day in workingDays" 
                            :key="day.value"
                            class="py-1.5 rounded-xl bg-white border border-slate-100 text-[9px] font-black text-slate-600 uppercase tracking-widest sticky top-0 z-10 shadow-sm"
                          >
                            {{ day.label }}
                          </div>

                          <!-- Rows (Hours) -->
                          <template v-for="hour in workingHoursList" :key="hour">
                            <div class="flex items-center justify-end pr-2 text-[10px] font-black text-slate-400 sticky left-0 bg-slate-50/90 z-10">
                              {{ hour }}
                            </div>
                            
                            <div v-for="day in workingDays" :key="day.value + '-' + hour" class="relative group">
                              <div 
                                :class="getSlotClasses(day.value, hour)"
                                @click.stop="selectWeeklySlot(day.value, hour)"
                                :title="selectedDayOfWeek === day.value.toString() && selectedTime === hour ? 'Selecionado' : getWeeklySlotStatus(day.value, hour).label"
                              >
                                <!-- Icons based on state -->
                                <CheckCircle2 v-if="selectedDayOfWeek === day.value.toString() && selectedTime === hour" class="w-4 h-4 text-emerald-400" />
                                <template v-else>
                                  <Zap v-if="getWeeklySlotStatus(day.value, hour).status === 'free'" class="w-3.5 h-3.5 text-white/70" />
                                  <Unlock v-else-if="getWeeklySlotStatus(day.value, hour).status === 'flexible'" class="w-3.5 h-3.5 text-white/70" />
                                  <Lock v-else-if="getWeeklySlotStatus(day.value, hour).status === 'blocked'" class="w-3.5 h-3.5 text-white/70" />
                                  <Users v-else-if="getWeeklySlotStatus(day.value, hour).status === 'occupied'" class="w-3.5 h-3.5 text-white/90" />
                                </template>
                              </div>
                            </div>
                          </template>
                        </div>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
              
              <!-- Payment Modality Section -->
              <div class="sm:col-span-2 mt-4 p-4 rounded-2xl bg-slate-50/50 border border-slate-200/20">
                <Label class="text-sm font-bold text-slate-700 mb-3 block">Modalidade de Pagamento</Label>
                <Select v-model="newPatient.payment_modality">
                  <SelectTrigger class="bg-paper neu-input border-none">
                    <SelectValue placeholder="Selecione a modalidade" />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="por_sessao">Por Sessão</SelectItem>
                    <SelectItem value="pacote_mensal">Pacote Mensal</SelectItem>
                  </SelectContent>
                </Select>
                
                <!-- Per Session Fields -->
                <div v-if="newPatient.payment_modality === 'por_sessao'" class="mt-3 space-y-2">
                  <Label class="text-xs text-slate-600">Valor por Sessão (R$)</Label>
                  <Input type="number" v-model.number="newPatient.value_per_session" placeholder="150.00" class="neu-input border-none" />
                </div>
                
                <!-- Package Fields -->
                <div v-if="newPatient.payment_modality === 'pacote_mensal'" class="mt-3 grid grid-cols-1 gap-3">
                  <div class="space-y-2">
                    <Label class="text-xs text-slate-600">Valor Mensal (R$)</Label>
                    <Input type="number" v-model.number="newPatient.value_per_month" placeholder="870.00" class="neu-input border-none" />
                  </div>
                  <div class="p-2 rounded-xl bg-emerald-50 border border-emerald-200/50">
                    <p class="text-[10px] text-emerald-700 font-medium">
                      ℹ️ O valor mensal será considerado para a previsão de receita do mês.
                    </p>
                  </div>
                </div>
              </div>
            </div>
          </div>
          <DialogFooter>
            <Button type="submit" @click="handleCreatePatient" :disabled="isCreating || !newPatient.name" class="rounded-full w-full bg-slate-900 h-12">
              <Spinner v-if="isCreating" class="w-4 h-4 mr-2" />
              {{ isCreating ? 'Salvando...' : 'Finalizar Cadastro' }}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  </header>

  <Card class="app-card animate-fade-in-up delay-75">
      <CardHeader class="app-card-header flex flex-col gap-4">
        <!-- Icon + title + controls row -->
        <div class="flex flex-col sm:flex-row sm:items-center gap-4">
          <div class="flex items-center gap-4 flex-1 min-w-0">
            <div class="w-12 h-12 rounded-[1.25rem] bg-slate-900 text-white flex items-center justify-center shadow-lg shadow-slate-900/20 flex-shrink-0">
              <Users class="w-6 h-6" />
            </div>
            <div class="min-w-0">
              <p class="text-sm font-bold text-slate-800 leading-tight">{{ currentFilter === 'active' ? 'Pacientes Ativos' : 'Pacientes Arquivados' }}</p>
              <p class="text-[10px] font-black uppercase tracking-widest text-slate-400 mt-0.5">
                {{ isLoading ? '—' : `${patients.length} paciente${patients.length !== 1 ? 's' : ''}` }}
              </p>
            </div>
          </div>
          <!-- Controls -->
          <div class="flex items-center gap-3 flex-wrap sm:flex-nowrap justify-start sm:justify-end">
            <div class="flex items-center gap-1 bg-paper neu-input p-1 rounded-full border-none">
              <button
                type="button"
                @click="currentFilter = 'active'"
                :class="['px-4 py-2 rounded-full text-xs font-bold transition-all duration-300 flex items-center gap-1.5 cursor-pointer', currentFilter === 'active' ? 'bg-slate-900 text-white shadow-md scale-105' : 'text-slate-500 hover:text-slate-700 hover:bg-slate-100/50']"
              >
                <span class="w-1.5 h-1.5 rounded-full bg-emerald-500"></span>
                Ativos
              </button>
              <button
                type="button"
                @click="currentFilter = 'archived'"
                :class="['px-4 py-2 rounded-full text-xs font-bold transition-all duration-300 flex items-center gap-1.5 cursor-pointer', currentFilter === 'archived' ? 'bg-slate-900 text-white shadow-md scale-105' : 'text-slate-500 hover:text-slate-700 hover:bg-slate-100/50']"
              >
                <Archive class="w-3.5 h-3.5" />
                Arquivados
              </button>
            </div>
            <div class="flex items-center gap-2 bg-paper neu-input p-1.5 rounded-full border-none">
              <div :class="['p-2 rounded-full transition-all', viewMode === 'list' ? 'bg-slate-900 text-white shadow-md' : 'text-slate-400 hover:text-slate-600 cursor-pointer']" @click="viewMode = 'list'">
                <LayoutList class="w-4 h-4" />
              </div>
              <Switch :checked="viewMode === 'grid'" @update:checked="(v: boolean) => viewMode = v ? 'grid' : 'list'" class="data-[state=checked]:bg-slate-900" />
              <div :class="['p-2 rounded-full transition-all', viewMode === 'grid' ? 'bg-slate-900 text-white shadow-md' : 'text-slate-400 hover:text-slate-600 cursor-pointer']" @click="viewMode = 'grid'">
                <LayoutGrid class="w-4 h-4" />
              </div>
            </div>
          </div>
        </div>
        <!-- Search row -->
        <div class="relative">
          <span class="absolute left-4 top-1/2 -translate-y-1/2 text-slate-400 text-lg">🔍</span>
          <Input v-model="searchQuery" class="pl-12 rounded-2xl border-none neu-input focus-visible:bg-paper transition-all h-12" placeholder="Buscar por nome ou CPF..." />
        </div>
      </CardHeader>
      <CardContent class="pt-6">
        <div v-if="isLoading" class="flex justify-center py-12"><Spinner class="w-8 h-8 text-slate-900" /></div>
        <div v-else-if="filteredPatients.length === 0" class="text-center py-10">
           <div class="w-16 h-16 bg-slate-100 rounded-full flex items-center justify-center mx-auto mb-4">
              <Users class="w-8 h-8 text-slate-300" />
            </div>
            <p class="text-slate-400 font-medium text-sm">
              {{ searchQuery ? 'Nenhum paciente encontrado para a busca.' : (currentFilter === 'active' ? 'Nenhum paciente cadastrado.' : 'Nenhum paciente arquivado.') }}
            </p>
        </div>
        <div v-else class="min-h-[300px]">
          <!-- List Mode -->
          <div v-if="viewMode === 'list'" class="flex flex-col gap-3">
             <div v-for="(patient, idx) in filteredPatients" :key="patient.id" 
               @click="router.push(`/patients/${patient.id}`)" 
               class="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between p-4 rounded-3xl bg-paper neu-card-sm border-none hover:bg-white/80 transition-all cursor-pointer group hover:scale-[1.01] active:scale-[0.99] animate-fade-in-up"
               :style="{ animationDelay: `${idx * 50}ms` }"
             >
               <div class="flex items-center gap-4">
                 <Avatar class="w-12 h-12 rounded-2xl shadow-md transition-transform group-hover:rotate-3">
                   <AvatarImage :src="patientAvatar(patient)" />
                   <AvatarFallback class="bg-slate-900 text-white font-bold">
                     {{ patientInitials(patient) }}
                   </AvatarFallback>
                 </Avatar>
                 <div>
                    <p class="text-md font-bold text-slate-800 tracking-tight flex items-center gap-2 flex-wrap">
                      {{ patient.name }}
                      <span v-if="!patient.default_appointment && patient.active" class="px-2 py-0.5 rounded-full bg-amber-50 text-amber-600 border border-amber-200/50 text-[8px] font-black uppercase tracking-widest flex items-center gap-1 animate-pulse">
                        ⚠️ Sem Agenda Fixa
                      </span>
                    </p>
                     <div class="flex items-center gap-2 mt-0.5 flex-wrap">
                       <span class="text-[10px] text-slate-500 uppercase font-black tracking-widest">{{ patient.phone }}</span>
                       <template v-if="patient.default_appointment">
                         <span class="w-1 h-1 rounded-full bg-slate-300"></span>
                         <span class="text-[10px] text-emerald-600 font-black uppercase tracking-widest">
                           {{ ['Seg','Ter','Qua','Qui','Sex','Sáb','Dom'][patient.default_appointment.day_of_week] }} {{ patient.default_appointment.time }}
                         </span>
                       </template>
                       <span v-if="patient.cpf" class="w-1 h-1 rounded-full bg-slate-300"></span>
                       <span v-if="patient.cpf" class="text-[10px] text-slate-400 font-medium">{{ patient.cpf }}</span>
                     </div>
                  </div>
               </div>
               <div class="w-full sm:w-auto flex items-center gap-2 justify-end opacity-100 translate-x-0 md:opacity-0 md:group-hover:opacity-100 md:translate-x-4 md:group-hover:translate-x-0 transition-all">
                  <span
                    v-if="patient.contract_status"
                    :class="['px-2.5 py-1 rounded-full text-[9px] font-black uppercase tracking-widest hidden sm:flex items-center gap-1', patient.contract_status === 'Assinado' ? 'bg-emerald-50 text-emerald-600 border border-emerald-200/50' : 'bg-amber-50 text-amber-600 border border-amber-200/50']"
                  >
                    {{ patient.contract_status === 'Assinado' ? '✓' : '○' }} {{ patient.contract_status }}
                  </span>
                  <Button variant="outline" size="sm" class="h-9 px-4 rounded-full border-slate-200 text-[10px] font-black uppercase tracking-widest text-slate-500 hover:bg-slate-50 transition-all gap-2" @click.stop="generateInviteLink(patient.id, patient.name)">
                    <Link class="w-3 h-3" />
                    Convidar
                  </Button>
                  <Button variant="neu" size="sm" class="h-9 px-4 rounded-full bg-white border-none text-xs font-bold text-slate-900" @click.stop="router.push(`/patients/${patient.id}`)">Visualizar</Button>
                </div>
             </div>
          </div>

          <!-- Grid Mode (Social Style) -->
          <div v-else class="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-6 p-2">
            <HoverCard v-for="(patient, idx) in filteredPatients" :key="patient.id" :open-delay="200">
               <HoverCardTrigger asChild>
                 <div 
                    class="flex flex-col items-center p-6 rounded-[2.5rem] bg-paper neu-card border-none hover:bg-white/90 transition-all duration-500 cursor-pointer group hover:scale-[1.04] active:scale-95 hover:shadow-xl hover:shadow-slate-900/6 animate-fade-in-up"
                    :style="{ animationDelay: `${idx * 50}ms` }"
                    @click="router.push(`/patients/${patient.id}`)"  
                 >
                    <Avatar class="w-20 h-20 rounded-[1.5rem] shadow-lg mb-4 group-hover:rotate-3 transition-transform duration-500">
                      <AvatarImage :src="patientAvatar(patient)" />
                      <AvatarFallback class="bg-slate-900 text-white text-2xl font-bold">
                        {{ patientInitials(patient) }}
                      </AvatarFallback>
                    </Avatar>
                     <p class="text-lg font-bold text-slate-800 text-center tracking-tight leading-tight flex items-center justify-center gap-1.5 w-full">
                       {{ patient.name.split(' ')[0] }}
                       <span v-if="!patient.default_appointment && patient.active" title="Sem horário fixo na agenda" class="w-2.5 h-2.5 rounded-full bg-amber-400 border border-white shadow-sm flex-shrink-0 animate-pulse"></span>
                     </p>
                    <p class="text-xs text-slate-500 font-medium text-center mt-1">{{ patient.name.split(' ').slice(1).join(' ') }}</p>
                     <div class="mt-3 w-full px-1">
                       <span v-if="patient.default_appointment" class="flex items-center justify-center gap-1.5 text-[9px] font-black uppercase tracking-widest text-emerald-600 bg-emerald-50 rounded-full px-3 py-1.5 border border-emerald-100/70 w-full">
                         <span class="w-1.5 h-1.5 rounded-full bg-emerald-500 flex-shrink-0"></span>
                         {{ ['Seg','Ter','Qua','Qui','Sex','Sáb','Dom'][patient.default_appointment.day_of_week] }} · {{ patient.default_appointment.time }}
                       </span>
                       <span v-else-if="patient.active" class="flex items-center justify-center gap-1 text-[9px] font-black uppercase tracking-widest text-amber-600 bg-amber-50 rounded-full px-3 py-1.5 border border-amber-100/70 w-full animate-pulse">
                         ⚠️ Sem Agenda
                       </span>
                       <span v-else class="flex items-center justify-center gap-1 text-[9px] font-black uppercase tracking-widest text-slate-500 bg-slate-50 rounded-full px-3 py-1.5 border border-slate-100 w-full">
                         📁 Arquivado
                       </span>
                     </div>
                 </div>
               </HoverCardTrigger>
               <HoverCardContent class="w-80 rounded-[2.5rem] neu-card border-none bg-paper p-0 overflow-hidden shadow-2xl">
                 <div class="bg-slate-900/5 p-4 border-b border-slate-200/10 flex items-center gap-3">
                   <Avatar class="w-10 h-10 rounded-xl">
                     <AvatarImage :src="patientAvatar(patient)" />
                     <AvatarFallback class="bg-slate-900 text-white font-bold">
                       {{ patientInitials(patient) }}
                     </AvatarFallback>
                   </Avatar>
                   <div>
                     <p class="font-bold text-slate-900">{{ patient.name }}</p>
                     <p class="text-[10px] uppercase font-black tracking-widest text-slate-500">{{ patient.phone || 'Sem telefone' }}</p>
                   </div>
                 </div>
                 <div class="p-4 grid grid-cols-2 gap-2">
                   <Button variant="ghost" class="h-auto flex-col gap-2 p-3 rounded-2xl hover:bg-slate-100/80 transition-all text-slate-600 hover:text-slate-900" @click="router.push(`/patients/${patient.id}`)">
                     <FileText class="w-5 h-5" />
                     <span class="text-[10px] font-bold uppercase tracking-wider">Prontuário</span>
                   </Button>
                   <Button variant="ghost" class="h-auto flex-col gap-2 p-3 rounded-2xl hover:bg-slate-100/80 transition-all text-slate-600 hover:text-slate-900">
                     <Calendar class="w-5 h-5" />
                     <span class="text-[10px] font-bold uppercase tracking-wider">Agendar</span>
                   </Button>
                   <Button variant="ghost" class="h-auto flex-col gap-2 p-3 rounded-2xl hover:bg-slate-100/80 transition-all text-slate-600 hover:text-slate-900" @click="router.push('/finance')">
                     <Banknote class="w-5 h-5" />
                     <span class="text-[10px] font-bold uppercase tracking-wider">Financeiro</span>
                   </Button>
                    <Button variant="ghost" class="h-auto flex-col gap-2 p-3 rounded-2xl hover:bg-slate-100/80 transition-all text-slate-600 hover:text-slate-900" @click.stop="generateInviteLink(patient.id, patient.name)">
                      <Link class="w-5 h-5" />
                      <span class="text-[10px] font-bold uppercase tracking-wider">Convidar</span>
                    </Button>
                    <Button v-if="patient.phone" variant="ghost" class="h-auto flex-col gap-2 p-3 rounded-2xl hover:bg-emerald-50 text-emerald-600 hover:text-emerald-700 transition-all" @click.stop="openWhatsapp(patient.phone)">
                      <MessageCircle class="w-5 h-5" />
                      <span class="text-[10px] font-bold uppercase tracking-wider">WhatsApp</span>
                    </Button>
                 </div>
               </HoverCardContent>
            </HoverCard>
          </div>
        </div>
      </CardContent>
    </Card>
  </div>
</template>
