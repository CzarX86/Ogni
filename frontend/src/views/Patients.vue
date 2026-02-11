<script setup lang="ts">
import { ref, onMounted, watch } from 'vue'
import { useRouter } from 'vue-router'
import { api } from '../services/api'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Card, CardContent, CardHeader } from '@/components/ui/card'
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle, DialogTrigger } from '@/components/ui/dialog'
import { Label } from '@/components/ui/label'
import { Spinner } from '@/components/ui/spinner'
import { Switch } from '@/components/ui/switch'
import { HoverCard, HoverCardContent, HoverCardTrigger } from '@/components/ui/hover-card'
import { Users, LayoutList, LayoutGrid, Calendar, FileText, Banknote, MessageCircle } from 'lucide-vue-next'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Link, CheckCircle2 } from 'lucide-vue-next'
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

const viewMode = ref<'list' | 'grid'>('grid')

const newPatient = ref({
  name: '', phone: '', email: '', birth_date: '', cpf: '',
  address: '', occupation: '', emergency_contact_name: '',
  emergency_contact_phone: '', notes: '',
  value_per_session: 0,
  payment_modality: 'por_sessao',
  value_per_month: undefined as number | undefined,
  session_discount_value: undefined as number | undefined
})



const fetchPatients = async () => {
  try {
    isLoading.value = true
    patients.value = await api.get('/patients/')
  } catch (error) {
    console.error('Failed to fetch patients:', error)
  } finally {
    isLoading.value = false
  }
}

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
    await api.post('/invitations/send', {
      token: generatedToken.value,
      phone,
      patient_name: name
    })
    toast.success('Convite enviado via WhatsApp!')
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
    const res: any = await api.post('/patients/', newPatient.value)
    toast.success('Paciente cadastrado no sistema!')
    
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
      session_discount_value: undefined
    }
    await fetchPatients()
  } catch (error) {
    console.error('Failed to create patient:', error)
    toast.error('Erro ao cadastrar paciente.')
  } finally {
    isCreating.value = false
  }
}

onMounted(fetchPatients)
</script>

<template>
  <div class="flex flex-col gap-6 w-full max-w-5xl mx-auto pb-12">
    <header class="flex flex-col gap-4 sm:flex-row sm:justify-between sm:items-center animate-fade-in-up">
      <div>
        <h2 class="text-3xl font-bold text-slate-800 tracking-tight">Pacientes</h2>
        <p class="text-slate-500 text-sm mt-1">Gerencie seu banco de dados de pacientes.</p>
      </div>

      <div class="flex w-full sm:w-auto gap-3 flex-wrap sm:flex-nowrap">
        <Dialog v-model:open="showInviteDialog">
          <DialogContent class="sm:max-w-[450px] rounded-[2.5rem] neu-card border-none p-10 bg-paper">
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
            <Button variant="neu" class="rounded-full px-6 bg-slate-900 text-white hover:bg-slate-800 hover:scale-105 active:scale-95 transition-all duration-300 shadow-lg font-bold">Novo Paciente</Button>
          </DialogTrigger>
        <DialogContent class="sm:max-w-[600px] rounded-[2rem] neu-card border-none bg-paper max-h-[90vh] overflow-y-auto">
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
                <div v-if="newPatient.payment_modality === 'pacote_mensal'" class="mt-3 grid grid-cols-1 sm:grid-cols-2 gap-3">
                  <div class="space-y-2">
                    <Label class="text-xs text-slate-600">Valor Mensal (R$)</Label>
                    <Input type="number" v-model.number="newPatient.value_per_month" placeholder="870.00" class="neu-input border-none" />
                  </div>
                  <div class="space-y-2">
                    <Label class="text-xs text-slate-600">Desconto por Falta (R$)</Label>
                    <Input type="number" v-model.number="newPatient.session_discount_value" placeholder="150.00" class="neu-input border-none" />
                  </div>
                  <div class="sm:col-span-2 p-2 rounded-xl bg-emerald-50 border border-emerald-200/50">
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

    <Card class="rounded-[2rem] border-none shadow-none neu-card bg-paper overflow-hidden animate-fade-in-up delay-75">
      <CardHeader class="border-b border-slate-200/20 pb-6 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div class="relative flex-1">
          <span class="absolute left-4 top-1/2 -translate-y-1/2 text-slate-400 text-lg">🔍</span>
          <Input v-model="searchQuery" class="pl-12 rounded-2xl border-none neu-input focus-visible:bg-paper transition-all h-12" placeholder="Buscar por nome ou CPF..." />
        </div>
        <div class="flex items-center gap-2 bg-paper neu-input p-1.5 rounded-full border-none w-full sm:w-auto justify-center">
          <div :class="['p-2 rounded-full transition-all', viewMode === 'list' ? 'bg-slate-900 text-white shadow-md' : 'text-slate-400 hover:text-slate-600 cursor-pointer']" @click="viewMode = 'list'">
             <LayoutList class="w-4 h-4" />
          </div>
          <Switch :checked="viewMode === 'grid'" @update:checked="(v: boolean) => viewMode = v ? 'grid' : 'list'" class="data-[state=checked]:bg-slate-900" />
          <div :class="['p-2 rounded-full transition-all', viewMode === 'grid' ? 'bg-slate-900 text-white shadow-md' : 'text-slate-400 hover:text-slate-600 cursor-pointer']" @click="viewMode = 'grid'">
             <LayoutGrid class="w-4 h-4" />
          </div>
        </div>
      </CardHeader>
      <CardContent class="pt-6">
        <div v-if="isLoading" class="flex justify-center py-12"><Spinner class="w-8 h-8 text-slate-900" /></div>
        <div v-else-if="patients.length === 0" class="text-center py-16">
           <div class="w-16 h-16 bg-slate-100 rounded-full flex items-center justify-center mx-auto mb-4">
              <Users class="w-8 h-8 text-slate-300" />
            </div>
            <p class="text-slate-400 font-medium text-sm">Nenhum paciente cadastrado.</p>
        </div>
        <div v-else class="min-h-[300px]">
          <!-- List Mode -->
          <div v-if="viewMode === 'list'" class="flex flex-col gap-3">
             <div v-for="(patient, idx) in patients" :key="patient.id" 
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
                   <p class="text-md font-bold text-slate-800 tracking-tight">{{ patient.name }}</p>
                   <div class="flex items-center gap-2 mt-0.5">
                     <span class="text-[10px] text-slate-500 uppercase font-black tracking-widest">{{ patient.phone }}</span>
                     <span v-if="patient.cpf" class="w-1 h-1 rounded-full bg-slate-300"></span>
                     <span v-if="patient.cpf" class="text-[10px] text-slate-400 font-medium">{{ patient.cpf }}</span>
                   </div>
                 </div>
               </div>
	               <div class="w-full sm:w-auto flex gap-2 justify-end opacity-100 translate-x-0 md:opacity-0 md:group-hover:opacity-100 md:translate-x-4 md:group-hover:translate-x-0 transition-all">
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
            <HoverCard v-for="(patient, idx) in patients" :key="patient.id" :open-delay="200">
               <HoverCardTrigger asChild>
                 <div 
                   class="flex flex-col items-center p-6 rounded-[2.5rem] bg-paper neu-card border-none hover:bg-white/80 transition-all cursor-pointer group hover:scale-105 active:scale-95 shadow-none hover:shadow-none animate-fade-in-up"
                   :style="{ animationDelay: `${idx * 50}ms` }"
                   @click="router.push(`/patients/${patient.id}`)"
                 >
                    <Avatar class="w-20 h-20 rounded-[1.5rem] shadow-lg mb-4 group-hover:rotate-3 transition-transform duration-500">
                      <AvatarImage :src="patientAvatar(patient)" />
                      <AvatarFallback class="bg-slate-900 text-white text-2xl font-bold">
                        {{ patientInitials(patient) }}
                      </AvatarFallback>
                    </Avatar>
                    <p class="text-lg font-bold text-slate-800 text-center tracking-tight leading-tight">{{ patient.name.split(' ')[0] }}</p>
                    <p class="text-xs text-slate-500 font-medium text-center mt-1">{{ patient.name.split(' ').slice(1).join(' ') }}</p>
                    <div class="mt-4 flex gap-2 opacity-50 group-hover:opacity-100 transition-opacity">
                      <div class="w-1.5 h-1.5 rounded-full bg-slate-300"></div>
                      <div class="w-1.5 h-1.5 rounded-full bg-slate-300"></div>
                      <div class="w-1.5 h-1.5 rounded-full bg-slate-300"></div>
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
