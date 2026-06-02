<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api } from '../services/api'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Spinner } from '@/components/ui/spinner'
import { CheckCircle2, AlertCircle, User, Smartphone, Mail, Calendar, FileText, BellRing } from 'lucide-vue-next'
import { toast } from '@/components/ui/sonner'
import { Avatar, AvatarFallback, AvatarImage } from '@/components/ui/avatar'
import { resolveAvatarUrl, avatarInitials, imageFileToAvatarDataUrl } from '@/lib/avatar'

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
const avatarInput = ref<HTMLInputElement | null>(null)
const isUploadingAvatar = ref(false)
const isEnablingPush = ref(false)
const isPushEnabled = ref(false)
const webPushPublicKey = String(import.meta.env.VITE_WEBPUSH_PUBLIC_KEY || '').trim()
const canUsePush =
  typeof window !== 'undefined' &&
  'Notification' in window &&
  'serviceWorker' in navigator &&
  'PushManager' in window
const pushPermission = ref<'default' | 'granted' | 'denied'>(
  canUsePush ? Notification.permission : 'default',
)
const formatDateTime = (value?: string) => {
  if (!value) return ''
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return ''
  return date.toLocaleString('pt-BR', { dateStyle: 'medium', timeStyle: 'short' })
}

const urlBase64ToUint8Array = (base64String: string) => {
  const padding = '='.repeat((4 - (base64String.length % 4)) % 4)
  const base64 = (base64String + padding).replace(/-/g, '+').replace(/_/g, '/')
  const rawData = window.atob(base64)
  const outputArray = new Uint8Array(rawData.length)
  for (let i = 0; i < rawData.length; i += 1) {
    outputArray[i] = rawData.charCodeAt(i)
  }
  return outputArray
}

const patientData = ref({
  name: '',
  phone: '',
  email: '',
  birth_date: '',
  cpf: '',
  avatar_custom_url: '',
  lgpd_consent: false,
  lgpd_consent_version: 'v1'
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
  } catch (err: any) {
    console.error('Failed to fetch invitation:', err)
    error.value = err.response?.data?.detail || 'Convite inválido ou expirado'
  } finally {
    isLoading.value = false
  }
}

const syncPushSubscription = async () => {
  if (!canUsePush || !webPushPublicKey || pushPermission.value !== 'granted') return
  try {
    const registration = await navigator.serviceWorker.ready
    const subscription = await registration.pushManager.getSubscription()
    if (!subscription) return
    await api.post(`/invitations/${token}/pwa-subscribe`, { subscription: subscription.toJSON() })
    isPushEnabled.value = true
  } catch (error) {
    console.error('Failed to sync push subscription:', error)
  }
}

const enablePushFallback = async () => {
  if (!canUsePush) {
    toast.error('Seu navegador não suporta notificações push.')
    return
  }
  if (!webPushPublicKey) {
    toast.error('Notificações indisponíveis no momento. Tente novamente depois.')
    return
  }
  try {
    isEnablingPush.value = true
    if (pushPermission.value !== 'granted') {
      const permission = await Notification.requestPermission()
      pushPermission.value = permission
      if (permission !== 'granted') {
        toast.error('Permissão de notificação não concedida.')
        return
      }
    }

    const registration = await navigator.serviceWorker.ready
    let subscription = await registration.pushManager.getSubscription()
    if (!subscription) {
      subscription = await registration.pushManager.subscribe({
        userVisibleOnly: true,
        applicationServerKey: urlBase64ToUint8Array(webPushPublicKey),
      })
    }
    await api.post(`/invitations/${token}/pwa-subscribe`, { subscription: subscription.toJSON() })
    isPushEnabled.value = true
    toast.success('Notificações do aplicativo ativadas.')
  } catch (error: any) {
    console.error('Failed to enable push fallback:', error)
    toast.error(error?.response?.data?.detail || 'Não foi possível ativar notificações.')
  } finally {
    isEnablingPush.value = false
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

  if (!patientData.value.lgpd_consent) {
    toast.error('É necessário concordar com o tratamento de dados pessoais')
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

onMounted(async () => {
  await fetchInvitationStatus()
  await syncPushSubscription()
})

const psychologistAvatar = () => resolveAvatarUrl(psychologist.value)
const psychologistInitials = () => avatarInitials(psychologist.value?.name)
const patientAvatar = () => patientData.value.avatar_custom_url || ''
const patientInitials = () => avatarInitials(patientData.value.name || 'Paciente')

const openAvatarPicker = () => avatarInput.value?.click()

const onPatientAvatarSelected = async (event: Event) => {
  const target = event.target as HTMLInputElement
  const file = target.files?.[0]
  if (!file) return

  try {
    isUploadingAvatar.value = true
    patientData.value.avatar_custom_url = await imageFileToAvatarDataUrl(file, { maxSize: 512, quality: 0.82 })
    toast.success('Foto carregada com sucesso.')
  } catch (error: any) {
    console.error('Failed to process patient photo:', error)
    toast.error(error?.message || 'Erro ao processar imagem.')
  } finally {
    isUploadingAvatar.value = false
    if (target) target.value = ''
  }
}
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
      <h2 class="text-2xl font-bold text-slate-800 mb-2">Algo deu errado</h2>
      <p class="text-slate-500 mb-4">{{ error }}</p>
      <p class="text-xs text-slate-400 mb-8">Tente novamente ou contate o suporte se o problema persistir.</p>
      <Button @click="router.push('/')" class="w-full h-12 rounded-full bg-slate-800 text-white shadow-md hover:bg-slate-700 hover:shadow-lg hover:-translate-y-px active:scale-95 transition-all duration-300" aria-label="Voltar para o Início">Voltar para o Início</Button>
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
              <Avatar class="w-16 h-16 rounded-2xl mb-6 border border-white/10">
                <AvatarImage :src="psychologistAvatar()" />
                <AvatarFallback class="bg-white/10 text-white font-bold text-2xl">
                  {{ psychologistInitials() }}
                </AvatarFallback>
              </Avatar>
              <h1 class="text-2xl font-bold leading-tight">{{ psychologist?.name }}</h1>
              <p class="text-slate-400 text-sm mt-1">CRP {{ psychologist?.crp }}</p>
            </div>
            <div class="absolute top-0 right-0 w-32 h-32 bg-emerald-500/20 rounded-full blur-3xl -translate-y-1/2 translate-x-1/2"></div>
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
        <p v-if="invitation?.expires_at" class="text-[10px] text-slate-400 uppercase font-black tracking-widest mt-4">
          Link válido até {{ formatDateTime(invitation.expires_at) }}
        </p>
        <div v-if="canUsePush" class="mt-5 rounded-2xl border border-emerald-100 bg-emerald-50/80 p-4 flex flex-col sm:flex-row sm:items-center gap-3">
          <div class="flex items-start gap-2">
            <BellRing class="w-4 h-4 text-emerald-700 mt-0.5" />
            <p class="text-xs text-emerald-900 leading-relaxed">
              Ative notificações do app para receber avisos no PWA caso o WhatsApp não esteja disponível.
            </p>
          </div>
          <Button
            type="button"
            class="sm:ml-auto rounded-full bg-emerald-700 hover:bg-emerald-800 text-white"
            :disabled="isEnablingPush || isPushEnabled || !webPushPublicKey"
            @click="enablePushFallback"
            aria-label="Ativar notificações do aplicativo"
          >
            {{
              isPushEnabled
                ? 'Notificações ativadas'
                : (isEnablingPush ? 'Ativando...' : (webPushPublicKey ? 'Ativar notificações' : 'Indisponível'))
            }}
          </Button>
        </div>
      </CardHeader>
        <CardContent class="p-0">
          <form @submit.prevent="handleSubmit" class="space-y-6">
            <div class="p-4 rounded-2xl bg-slate-50 border border-slate-100/60 flex flex-col sm:flex-row sm:items-center gap-4">
              <div class="flex items-center gap-3">
                <Avatar class="w-14 h-14 rounded-2xl">
                  <AvatarImage :src="patientAvatar()" />
                  <AvatarFallback class="bg-slate-900 text-white font-bold">{{ patientInitials() }}</AvatarFallback>
                </Avatar>
                <div>
                  <p class="text-xs font-bold text-slate-700 uppercase tracking-widest">Sua Foto</p>
                  <p class="text-[11px] text-slate-500">Opcional. Você pode trocar depois.</p>
                </div>
              </div>
              <div class="sm:ml-auto flex gap-2">
                <input ref="avatarInput" type="file" accept="image/*" class="hidden" @change="onPatientAvatarSelected" />
                <Button type="button" variant="outline" class="rounded-full" :disabled="isUploadingAvatar" @click="openAvatarPicker" aria-label="Enviar foto do paciente">
                  {{ isUploadingAvatar ? 'Enviando...' : 'Enviar Foto' }}
                </Button>
                <Button
                  v-if="patientData.avatar_custom_url"
                  type="button"
                  variant="outline"
                  class="rounded-full text-rose-600 border-rose-200 hover:bg-rose-50"
                  @click="patientData.avatar_custom_url = ''"
                  aria-label="Remover foto do paciente"
                >
                  Remover
                </Button>
              </div>
            </div>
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

            <div class="flex items-start gap-3 mt-2 p-4 rounded-2xl bg-slate-50 border border-slate-100/60">
              <input
                type="checkbox"
                id="consent"
                v-model="patientData.lgpd_consent"
                class="mt-0.5 w-5 h-5 rounded-lg border-slate-200 text-slate-900 focus:ring-slate-900 transition-all cursor-pointer"
              />
              <label for="consent" class="text-xs font-medium text-slate-600 leading-relaxed cursor-pointer select-none">
                Autorizo o tratamento dos meus dados pessoais para fins de cadastro e atendimento psicológico, conforme a LGPD.
              </label>
            </div>

            <Button type="submit" :disabled="isSubmitting" class="w-full h-16 rounded-full bg-slate-900 text-lg font-bold shadow-xl hover:scale-[1.02] active:scale-[0.98] transition-all mt-6" aria-label="Finalizar cadastro do paciente">
              <Spinner v-if="isSubmitting" class="w-5 h-5 mr-3" />
              Finalizar Cadastro
            </Button>
            <p class="text-center text-[10px] text-slate-400 uppercase tracking-widest mt-4">Ogni • Plataforma Segura</p>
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
