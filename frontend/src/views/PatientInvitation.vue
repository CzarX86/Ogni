<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api } from '../services/api'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Spinner } from '@/components/ui/spinner'
import { CheckCircle2, AlertCircle, User, Smartphone, Mail, Calendar, FileText } from 'lucide-vue-next'
import { toast } from '@/components/ui/sonner'

const route = useRoute()
const router = useRouter()
const token = route.params.token as string

const isLoading = ref(true)
const isSubmitting = ref(false)
const isSuccess = ref(false)
const error = ref('')
const psychologist = ref<any>(null)
const invitation = ref<any>(null)
const isNameConfirmed = ref(false)

const patientData = ref({
  name: '',
  phone: '',
  email: '',
  birth_date: '',
  cpf: '',
})

const fetchInvitationStatus = async () => {
  try {
    isLoading.value = true
    const data = await api.get(`/invitations/${token}`)
    invitation.value = data.invitation
    psychologist.value = data.psychologist
    if (invitation.value.patient_name) {
      patientData.value.name = invitation.value.patient_name
    }
    
    // If we have a patient_id, we can pre-populate other fields if they exist
    if (invitation.value.patient_id) {
       try {
         const p = await api.get(`/patients/${invitation.value.patient_id}`)
         if (p) {
           patientData.value.phone = p.phone || patientData.value.phone
           patientData.value.email = p.email || patientData.value.email
           patientData.value.birth_date = p.birth_date || patientData.value.birth_date
           patientData.value.cpf = p.cpf || patientData.value.cpf
         }
       } catch (e) {
         console.warn('Could not pre-fetch patient data, continuing...', e)
       }
    }
  } catch (err: any) {
    console.error('Failed to fetch invitation:', err)
    error.value = err.response?.data?.detail || 'Convite inválido ou expirado'
  } finally {
    isLoading.value = false
  }
}

const handleSubmit = async () => {
  if (!patientData.value.name || !patientData.value.phone) {
    toast.error('Nome e Telefone são obrigatórios')
    return
  }

  if (!isNameConfirmed.value) {
    toast.error('Por favor, confirme se o nome está correto e completo')
    return
  }
  
  try {
    isSubmitting.value = true
    await api.post(`/invitations/${token}/register`, patientData.value)
    isSuccess.value = true
    toast.success('Cadastro realizado com sucesso!')
  } catch (err: any) {
    console.error('Registration failed:', err)
    toast.error(err.response?.data?.detail || 'Erro ao realizar cadastro')
  } finally {
    isSubmitting.value = false
  }
}

onMounted(fetchInvitationStatus)
</script>

<template>
  <div class="min-h-screen bg-slate-50 flex items-center justify-center p-4">
    <div v-if="isLoading" class="flex flex-col items-center gap-4">
      <Spinner class="w-12 h-12 text-slate-900" />
      <p class="text-slate-500 font-medium">Validando convite...</p>
    </div>

    <Card v-else-if="error" class="max-w-md w-full rounded-[2.5rem] border-none shadow-2xl glass p-8 text-center animate-in fade-in zoom-in-95">
      <div class="w-16 h-16 bg-red-50 text-red-500 rounded-full flex items-center justify-center mx-auto mb-6">
        <AlertCircle class="w-8 h-8" />
      </div>
      <h2 class="text-2xl font-bold text-slate-800 mb-2">Ops! Algo deu errado</h2>
      <p class="text-slate-500 mb-8">{{ error }}</p>
      <Button @click="router.push('/')" variant="neu" class="w-full h-12 rounded-full bg-slate-900">Voltar para o Início</Button>
    </Card>

    <Card v-else-if="isSuccess" class="max-w-md w-full rounded-[2.5rem] border-none shadow-2xl glass p-10 text-center animate-in fade-in zoom-in-95">
      <div class="w-20 h-20 bg-emerald-50 text-emerald-500 rounded-full flex items-center justify-center mx-auto mb-6">
        <CheckCircle2 class="w-10 h-10" />
      </div>
      <h2 class="text-3xl font-bold text-slate-800 mb-4">Tudo Pronto!</h2>
      <p class="text-slate-500 mb-8">
        Seu cadastro foi realizado com sucesso. 
        <span class="block mt-2 font-bold text-slate-700">O(A) profissional {{ psychologist?.name }} entrará em contato em breve para confirmar seu horário.</span>
      </p>
      <div class="p-6 rounded-3xl bg-slate-50 border border-slate-100 mb-8">
        <p class="text-xs text-slate-400 uppercase font-black tracking-widest mb-2">Dica</p>
        <p class="text-sm text-slate-600 leading-relaxed italic">"A psicoterapia é um investimento que você faz em si mesmo."</p>
      </div>
      <p class="text-[10px] text-slate-400 uppercase font-bold tracking-tighter">Você já pode fechar esta aba.</p>
    </Card>

    <div v-else class="max-w-4xl w-full flex flex-col md:flex-row gap-8 animate-in fade-in slide-in-from-bottom-8">
      <!-- Left side: Psychologist Profile -->
      <div class="md:w-1/3 flex flex-col gap-6">
        <Card class="rounded-[2.5rem] border-none shadow-sm glass overflow-hidden">
          <div class="bg-slate-900 p-8 text-white relative overflow-hidden">
            <div class="relative z-10">
              <div class="w-16 h-16 rounded-2xl bg-white/10 backdrop-blur-xl flex items-center justify-center text-3xl font-bold mb-6">
                {{ psychologist?.name?.[0] }}
              </div>
              <h1 class="text-2xl font-bold leading-tight">{{ psychologist?.name }}</h1>
              <p class="text-slate-400 text-sm mt-1">CRP {{ psychologist?.crp }}</p>
            </div>
            <div class="absolute top-0 right-0 w-32 h-32 bg-indigo-500/20 rounded-full blur-3xl -translate-y-1/2 translate-x-1/2"></div>
          </div>
          <CardContent class="p-8">
            <p class="text-slate-500 text-sm leading-relaxed">{{ psychologist?.bio }}</p>
          </CardContent>
        </Card>
        
        <div class="hidden md:flex flex-col gap-4 p-6 rounded-[2rem] bg-amber-50 border border-amber-100/50">
          <div class="flex items-center gap-3">
             <div class="w-8 h-8 rounded-lg bg-amber-200/50 flex items-center justify-center text-amber-700">
               <AlertCircle class="w-4 h-4" />
             </div>
             <span class="text-xs font-black text-amber-800 uppercase tracking-widest">Atenção</span>
          </div>
          <p class="text-xs text-amber-700 leading-relaxed">
            Seus dados estão protegidos por criptografia e serão acessíveis apenas pelo(a) profissional responsável.
          </p>
        </div>
      </div>

      <!-- Right side: Registration Form -->
      <Card class="flex-1 rounded-[2.5rem] border-none shadow-2xl glass p-8 md:p-12">
        <CardHeader class="p-0 mb-10">
          <CardTitle class="text-3xl font-bold text-slate-800 tracking-tight">Ficha Cadastral</CardTitle>
          <CardDescription class="text-slate-500 text-md mt-2">Por favor, preencha seus dados para completarmos seu registro.</CardDescription>
        </CardHeader>
        <CardContent class="p-0">
          <form @submit.prevent="handleSubmit" class="space-y-6">
            <div class="grid gap-2">
              <Label class="ml-1 text-[10px] font-bold uppercase tracking-widest text-slate-400">Nome Completo</Label>
              <div class="relative">
                <User class="absolute left-4 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
                <Input v-model="patientData.name" placeholder="Seu nome completo" class="h-14 pl-12 rounded-2xl border-slate-100 bg-white shadow-sm focus:ring-slate-900" required />
              </div>
              <div class="flex items-center gap-3 mt-2 ml-1 p-3 rounded-2xl bg-slate-50 border border-slate-100/50">
                <input 
                  type="checkbox" 
                  id="confirmName" 
                  v-model="isNameConfirmed"
                  class="w-5 h-5 rounded-lg border-slate-200 text-slate-900 focus:ring-slate-900 transition-all cursor-pointer"
                />
                <label for="confirmName" class="text-xs font-bold text-slate-600 cursor-pointer select-none">
                  Confirmo que meu nome acima está correto e completo
                </label>
              </div>
            </div>

            <div class="grid md:grid-cols-2 gap-6">
              <div class="grid gap-2">
                <Label class="ml-1 text-[10px] font-bold uppercase tracking-widest text-slate-400">WhatsApp / Telefone</Label>
                <div class="relative">
                  <Smartphone class="absolute left-4 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
                  <Input v-model="patientData.phone" placeholder="(00) 00000-0000" class="h-14 pl-12 rounded-2xl border-slate-100 bg-white shadow-sm focus:ring-slate-900" required />
                </div>
              </div>
              <div class="grid gap-2">
                <Label class="ml-1 text-[10px] font-bold uppercase tracking-widest text-slate-400">E-mail</Label>
                <div class="relative">
                  <Mail class="absolute left-4 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
                  <Input v-model="patientData.email" type="email" placeholder="seu@email.com" class="h-14 pl-12 rounded-2xl border-slate-100 bg-white shadow-sm focus:ring-slate-900" />
                </div>
              </div>
            </div>

            <div class="grid md:grid-cols-2 gap-6">
              <div class="grid gap-2">
                <Label class="ml-1 text-[10px] font-bold uppercase tracking-widest text-slate-400">Data de Nascimento</Label>
                <div class="relative">
                  <Calendar class="absolute left-4 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
                  <Input v-model="patientData.birth_date" type="date" class="h-14 pl-12 rounded-2xl border-slate-100 bg-white shadow-sm focus:ring-slate-900" />
                </div>
              </div>
              <div class="grid gap-2">
                <Label class="ml-1 text-[10px] font-bold uppercase tracking-widest text-slate-400">CPF</Label>
                <div class="relative">
                  <FileText class="absolute left-4 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
                  <Input v-model="patientData.cpf" placeholder="000.000.000-00" class="h-14 pl-12 rounded-2xl border-slate-100 bg-white shadow-sm focus:ring-slate-900" />
                </div>
              </div>
            </div>

            <Button type="submit" :disabled="isSubmitting" class="w-full h-16 rounded-full bg-slate-900 text-lg font-bold shadow-xl hover:scale-[1.02] active:scale-[0.98] transition-all mt-6">
              <Spinner v-if="isSubmitting" class="w-5 h-5 mr-3" />
              Finalizar Cadastro
            </Button>
            <p class="text-center text-[10px] text-slate-400 uppercase tracking-widest mt-4">RorschApp • Plataforma Segura</p>
          </form>
        </CardContent>
      </Card>
    </div>
  </div>
</template>

<style scoped>
.glass {
  background: rgba(255, 255, 255, 0.7);
  backdrop-filter: blur(20px) saturate(180%);
  -webkit-backdrop-filter: blur(20px) saturate(180%);
}
</style>
