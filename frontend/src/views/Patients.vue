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
import { computed } from 'vue'

const openWhatsapp = (phone: string) => {
  window.open(`https://wa.me/55${phone.replace(/\D/g, '')}`, '_blank')
}

const router = useRouter()
const patients = ref<any[]>([])
const isLoading = ref(true)
const isCreating = ref(false)
const searchQuery = ref('')
const validationError = ref('')
const viewMode = ref<'list' | 'grid'>('grid')

const newPatient = ref({
  name: '', phone: '', email: '', birth_date: '', cpf: '',
  address: '', occupation: '', emergency_contact_name: '',
  emergency_contact_phone: '', notes: '',
  value_per_session: 0,
  payment_modality: 'por_sessao',
  value_per_month: null,
  session_discount_value: null
})

const valuePerSessionCalculated = computed(() => {
  // Implicit session value for informational purposes or discount calculation
  if (newPatient.value.payment_modality === 'pacote_mensal' && newPatient.value.value_per_month) {
    // Assuming 4 sessions per month as a baseline for the implicit value if not specified
    return (newPatient.value.value_per_month / 4).toFixed(2)
  }
  return null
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

const handleCreatePatient = async () => {
  if (!newPatient.value.name) return
  try {
    isCreating.value = true
    validationError.value = ''
    const payload = Object.fromEntries(
      Object.entries(newPatient.value).map(([key, value]) => [key, value === '' ? null : value])
    )
    console.log('[Patients.vue] Sending payload:', payload)
    await api.post('/patients/', payload)
    newPatient.value = {
      name: '', phone: '', email: '', birth_date: '', cpf: '',
      address: '', occupation: '', emergency_contact_name: '',
      emergency_contact_phone: '', notes: '',
      value_per_session: 0,
      payment_modality: 'por_sessao',
      value_per_month: null,
      session_discount_value: null
    }
    await fetchPatients()
  } catch (error: any) {
    console.error('Failed to save patient:', error)
    if (error.message?.includes('401')) {
      router.push('/login')
    }
    validationError.value = error.response?.data?.detail?.[0]?.msg || 'Erro ao salvar paciente'
  } finally {
    isCreating.value = false
  }
}

onMounted(fetchPatients)
</script>

<template>
  <div class="flex flex-col gap-6 w-full max-w-5xl mx-auto pb-12">
    <header class="flex justify-between items-center animate-fade-in-up">
      <div>
        <h2 class="text-3xl font-bold text-slate-800 tracking-tight">Pacientes</h2>
        <p class="text-slate-500 text-sm mt-1">Gerencie seu banco de dados de pacientes.</p>
      </div>

      <Dialog>
        <DialogTrigger asChild>
          <Button variant="neu" class="rounded-full px-6 bg-slate-900 text-white hover:bg-slate-800 hover:scale-105 active:scale-95 transition-all duration-300 shadow-lg">Novo Paciente</Button>
        </DialogTrigger>
        <DialogContent class="sm:max-w-[600px] rounded-[2rem] glass border-none max-h-[90vh] overflow-y-auto">
          <DialogHeader>
            <DialogTitle class="text-2xl font-bold text-slate-900">Cadastro de Paciente</DialogTitle>
            <DialogDescription class="text-slate-500">Insira as informações clínicas e de contato.</DialogDescription>
          </DialogHeader>
          <div class="grid gap-6 py-4">
            <div class="grid grid-cols-2 gap-4">
              <div class="col-span-2 space-y-2"><Label>Nome Completo</Label><Input v-model="newPatient.name" placeholder="Ex: João da Silva" /></div>
              <div class="space-y-2"><Label>CPF ou CNPJ</Label><Input v-model="newPatient.cpf" placeholder="000.000.000-00" /></div>
              <div class="space-y-2"><Label>Data de Nascimento</Label><Input v-model="newPatient.birth_date" type="date" /></div>
              <div class="space-y-2"><Label>Telefone (WhatsApp)</Label><Input v-model="newPatient.phone" placeholder="(11) 99999-9999" /></div>
              <div class="space-y-2"><Label>E-mail</Label><Input v-model="newPatient.email" placeholder="email@exemplo.com" /></div>
              
              <!-- Payment Modality Section -->
              <div class="col-span-2 mt-4 p-4 rounded-2xl bg-slate-50/50 border border-slate-200/20">
                <Label class="text-sm font-bold text-slate-700 mb-3 block">Modalidade de Pagamento</Label>
                <Select v-model="newPatient.payment_modality">
                  <SelectTrigger class="bg-white border-none">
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
                  <Input type="number" v-model.number="newPatient.value_per_session" placeholder="150.00" />
                </div>
                
                <!-- Package Fields -->
                <div v-if="newPatient.payment_modality === 'pacote_mensal'" class="mt-3 grid grid-cols-2 gap-3">
                  <div class="space-y-2">
                    <Label class="text-xs text-slate-600">Valor Mensal (R$)</Label>
                    <Input type="number" v-model.number="newPatient.value_per_month" placeholder="870.00" />
                  </div>
                  <div class="space-y-2">
                    <Label class="text-xs text-slate-600">Desconto por Falta (R$)</Label>
                    <Input type="number" v-model.number="newPatient.session_discount_value" placeholder="150.00" />
                  </div>
                  <div class="col-span-2 p-2 rounded-xl bg-blue-50 border border-blue-200/50">
                    <p class="text-[10px] text-blue-700 font-medium">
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
    </header>

    <Card class="rounded-[2rem] border-none shadow-sm glass overflow-hidden animate-fade-in-up delay-75">
      <CardHeader class="border-b border-slate-200/20 pb-6 flex flex-row items-center justify-between gap-4">
        <div class="relative flex-1">
          <span class="absolute left-4 top-1/2 -translate-y-1/2 text-slate-400 text-lg">🔍</span>
          <Input v-model="searchQuery" class="pl-12 rounded-2xl bg-white/40 border-none focus-visible:bg-white transition-all h-12" placeholder="Buscar por nome ou CPF..." />
        </div>
        <div class="flex items-center gap-2 bg-white/40 p-1.5 rounded-full border border-white/20">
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
               class="flex items-center justify-between p-4 rounded-3xl bg-white/40 border border-white/20 hover:bg-white/80 transition-all cursor-pointer group hover:scale-[1.01] active:scale-[0.99] animate-fade-in-up"
               :style="{ animationDelay: `${idx * 50}ms` }"
             >
               <div class="flex items-center gap-4">
                 <div class="w-12 h-12 rounded-2xl bg-slate-900 flex items-center justify-center text-white font-bold shadow-md transition-transform group-hover:rotate-3">
                   {{ patient.name[0].toUpperCase() }}
                 </div>
                 <div>
                   <p class="text-md font-bold text-slate-800 tracking-tight">{{ patient.name }}</p>
                   <div class="flex items-center gap-2 mt-0.5">
                     <span class="text-[10px] text-slate-500 uppercase font-black tracking-widest">{{ patient.phone }}</span>
                     <span v-if="patient.cpf" class="w-1 h-1 rounded-full bg-slate-300"></span>
                     <span v-if="patient.cpf" class="text-[10px] text-slate-400 font-medium">{{ patient.cpf }}</span>
                   </div>
                 </div>
               </div>
               <div class="opacity-0 group-hover:opacity-100 transition-all translate-x-4 group-hover:translate-x-0 flex gap-2">
                 <Button variant="neu" size="sm" class="h-9 px-4 rounded-full bg-white border-none text-xs font-bold text-slate-900" @click.stop="router.push(`/patients/${patient.id}`)">Visualizar</Button>
               </div>
             </div>
          </div>

          <!-- Grid Mode (Social Style) -->
          <div v-else class="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-6 p-2">
            <HoverCard v-for="(patient, idx) in patients" :key="patient.id" :open-delay="200">
               <HoverCardTrigger asChild>
                 <div 
                   class="flex flex-col items-center p-6 rounded-[2rem] bg-white/40 border border-white/20 hover:bg-white/80 transition-all cursor-pointer group hover:scale-105 active:scale-95 shadow-sm hover:shadow-xl animate-fade-in-up"
                   :style="{ animationDelay: `${idx * 50}ms` }"
                   @click="router.push(`/patients/${patient.id}`)"
                 >
                    <div class="w-20 h-20 rounded-[1.5rem] bg-slate-900 flex items-center justify-center text-white text-3xl font-bold shadow-lg mb-4 group-hover:rotate-3 transition-transform duration-500">
                      {{ patient.name[0].toUpperCase() }}
                    </div>
                    <p class="text-lg font-bold text-slate-800 text-center tracking-tight leading-tight">{{ patient.name.split(' ')[0] }}</p>
                    <p class="text-xs text-slate-500 font-medium text-center mt-1">{{ patient.name.split(' ').slice(1).join(' ') }}</p>
                    <div class="mt-4 flex gap-2 opacity-50 group-hover:opacity-100 transition-opacity">
                      <div class="w-1.5 h-1.5 rounded-full bg-slate-300"></div>
                      <div class="w-1.5 h-1.5 rounded-full bg-slate-300"></div>
                      <div class="w-1.5 h-1.5 rounded-full bg-slate-300"></div>
                    </div>
                 </div>
               </HoverCardTrigger>
               <HoverCardContent class="w-80 rounded-[2rem] glass border-none shadow-2xl p-0 overflow-hidden">
                 <div class="bg-slate-900/5 p-4 border-b border-slate-200/10 flex items-center gap-3">
                   <div class="w-10 h-10 rounded-xl bg-slate-900 text-white flex items-center justify-center font-bold">
                     {{ patient.name[0].toUpperCase() }}
                   </div>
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
                   <Button v-if="patient.phone" variant="ghost" class="h-auto flex-col gap-2 p-3 rounded-2xl hover:bg-emerald-50 text-emerald-600 hover:text-emerald-700 transition-all" @click="openWhatsapp(patient.phone)">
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
