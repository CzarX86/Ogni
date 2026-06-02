<script setup lang="ts">
import { ref, computed, onMounted, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api } from '../services/api'
import { user as authUser } from '../composables/useAuth'
import MarkdownIt from 'markdown-it'

import { Card } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Textarea } from '@/components/ui/textarea'
import { 
  Check, 
  ChevronRight, 
  Sparkles, 
  Calendar, 
  Bot, 
  User, 
  Zap,
  MessageSquare,
  ShieldCheck,
  Smartphone
} from 'lucide-vue-next'
import AvailabilityManager from '@/components/agenda/AvailabilityManager.vue'
import AvailabilityManagerMobile from '@/components/agenda/AvailabilityManagerMobile.vue'
import { useMediaQuery } from '@/composables/useMediaQuery'
import WhatsappSettings from '@/components/integrations/WhatsappSettings.vue'
import BioAIGenerator from '@/components/onboarding/BioAIGenerator.vue'
import { toast } from '@/components/ui/sonner'
import { Avatar, AvatarFallback, AvatarImage } from '@/components/ui/avatar'
import { resolveAvatarUrl, avatarInitials, imageFileToAvatarDataUrl } from '@/lib/avatar'
import {
  APP_STORAGE_KEYS,
  getSessionValue,
  migrateLocalToSession,
  removeEverywhere,
} from '@/services/clientStorage'

const router = useRouter()
const route = useRoute()
const CRP_DIGIT_LIMIT = 9
const md = new MarkdownIt({ html: false, breaks: true, linkify: true })

const isDesktop = useMediaQuery('(min-width: 768px)')
const currentStep = ref(1)
const steps = [
  { id: 1, title: 'Bem-vindo', icon: Sparkles },
  { id: 2, title: 'Perfil', icon: User },
  { id: 3, title: 'Agenda', icon: Calendar },
  { id: 4, title: 'Inteligência', icon: Bot },
  { id: 5, title: 'WhatsApp', icon: MessageSquare }
]

const profile = ref({
  name: '',
  phone: '',
  crp: '',
  bio: '',
  avatar_url: '',
  avatar_source: '',
  avatar_custom_url: '',
  avatar_whatsapp_url: '',
  avatar_email_url: '',
  setup_completed: false,
  settings: {
    ai_model: 'gpt-4o-mini',
    working_hours: {
      start: '08:00',
      end: '18:00'
    },
    consultation_duration_minutes: 50,
    availability: {}
  }
})

const isLoading = ref(true)
const isSaving = ref(false)
const isUploadingAvatar = ref(false)
const isRefreshingAvatar = ref(false)
const avatarInput = ref<HTMLInputElement | null>(null)
const bioEditorMode = ref<'edit' | 'preview'>('edit')

const startHour = computed(() => {
  const start = profile.value.settings?.working_hours?.start
  if (!start) return 8
  const parts = start.split(':')
  return parseInt(parts[0] || '8')
})
const endHour = computed(() => {
  const end = profile.value.settings?.working_hours?.end
  if (!end) return 18
  const parts = end.split(':')
  return parseInt(parts[0] || '18')
})

const normalizePhoneToE164 = (value: string): string => {
  const digits = (value || '').replace(/\D/g, '')
  if (!digits) return ''
  if (digits.length === 10 || digits.length === 11) return `+55${digits}`
  if (digits.length >= 12 && digits.length <= 15) return `+${digits}`
  return ''
}

const normalizeCrpDigits = (value: string): string => {
  return (value || '').replace(/\D/g, '').slice(0, CRP_DIGIT_LIMIT)
}

const formatCrp = (value: string): string => {
  const digits = normalizeCrpDigits(value)
  if (!digits) return ''
  if (digits.length <= 2) return digits
  return `${digits.slice(0, 2)}/${digits.slice(2)}`
}

const crpMasked = computed({
  get: () => formatCrp(profile.value.crp || ''),
  set: (value: string) => {
    profile.value.crp = normalizeCrpDigits(value)
  }
})

const bioPreviewHtml = computed(() => {
  const raw = (profile.value.bio || '').trim()
  if (!raw) {
    return '<p class="text-slate-400">A prévia da bio aparecerá aqui.</p>'
  }
  return md.render(raw)
})

const handleBioGenerated = (bio: string) => {
  profile.value.bio = bio || ''
  bioEditorMode.value = 'preview'
}

const applyPhonePrefillIfNeeded = () => {
  if (profile.value.phone?.trim()) return
  const fromAuth = normalizePhoneToE164(authUser.value?.phone || '')
  const fromStorage = normalizePhoneToE164(
    getSessionValue(APP_STORAGE_KEYS.whatsappPhonePrefill) ||
    migrateLocalToSession(APP_STORAGE_KEYS.whatsappPhonePrefill) ||
    '',
  )
  const fallbackPhone = fromAuth || fromStorage
  if (fallbackPhone) {
    profile.value.phone = fallbackPhone
  }
}

const parseStepFromQuery = (value: unknown): number => {
  const raw = Array.isArray(value) ? value[0] : value
  const parsed = Number.parseInt(String(raw ?? ''), 10)
  if (!Number.isFinite(parsed)) return 1
  if (parsed < 1) return 1
  if (parsed > steps.length) return steps.length
  return parsed
}

const fetchProfile = async () => {
  try {
    isLoading.value = true
    const data = await api.get('/psychologists/me')
    if (data) {
      // Deep merge settings to avoid losing default sub-properties
      const existingSettings = profile.value.settings
      profile.value = { ...profile.value, ...data }
      
      // Ensure settings structure exists
      if (!profile.value.settings) {
        profile.value.settings = existingSettings
      } else {
        profile.value.settings = {
          ...existingSettings,
          ...profile.value.settings,
          working_hours: {
            ...existingSettings.working_hours,
            ...(profile.value.settings.working_hours || {})
          }
        }
      }
    }
  } catch (error) {
    console.error('Failed to fetch profile:', error)
  } finally {
    applyPhonePrefillIfNeeded()
    isLoading.value = false
  }
}

const nextStep = () => {
  if (currentStep.value < steps.length) {
    currentStep.value++
  } else {
    completeOnboarding()
  }
}

const prevStep = () => {
  if (currentStep.value > 1) {
    currentStep.value--
  }
}

const completeOnboarding = async () => {
  const startedAt = performance.now()
  let telemetryStatus: 'success' | 'error' = 'success'
  let telemetryError = ''
  try {
    isSaving.value = true
    profile.value.setup_completed = true
    await api.post('/psychologists/profile?defer_avatar_refresh=true', profile.value)
    removeEverywhere(APP_STORAGE_KEYS.whatsappPhonePrefill)
    toast.success('Configuração inicial concluída!')
    router.push('/dashboard')
  } catch (error: any) {
    telemetryStatus = 'error'
    telemetryError = String(error?.message || 'unknown_error')
    console.error('Failed to complete onboarding:', error)
    toast.error('Erro ao salvar configurações.')
  } finally {
    const durationMs = Math.max(0, Math.round(performance.now() - startedAt))
    const connection = (navigator as any)?.connection
    const networkType =
      typeof connection?.effectiveType === 'string' ? String(connection.effectiveType) : null

    void api
      .post('/psychologists/onboarding/telemetry', {
        event_name: 'onboarding_submit_client',
        status: telemetryStatus,
        duration_ms: durationMs,
        step: currentStep.value,
        metadata: {
          defer_avatar_refresh: true,
          network_type: networkType,
        },
        error: telemetryError || undefined,
      })
      .catch(() => {})
    isSaving.value = false
  }
}

const profileAvatar = computed(() => resolveAvatarUrl(profile.value))
const profileInitials = computed(() => avatarInitials(profile.value.name))

const openAvatarPicker = () => {
  avatarInput.value?.click()
}

const onAvatarSelected = async (event: Event) => {
  const target = event.target as HTMLInputElement
  const file = target.files?.[0]
  if (!file) return

  try {
    isUploadingAvatar.value = true
    // TODO: Migrate avatar upload to Supabase Storage instead of storing base64
    // data URLs (~300KB each) directly in PostgreSQL. Upload to:
    //   supabase.storage.from('avatars').upload(`psychologists/${userId}/${file.name}`, file)
    // Then store only the storage path reference in avatar_url.
    const dataUrl = await imageFileToAvatarDataUrl(file, { maxSize: 512, quality: 0.82 })
    profile.value.avatar_custom_url = dataUrl
    profile.value.avatar_url = dataUrl
    profile.value.avatar_source = 'manual'
    toast.success('Foto de perfil atualizada.')
  } catch (error: any) {
    console.error('Failed to process profile image:', error)
    toast.error(error?.message || 'Erro ao processar imagem.')
  } finally {
    isUploadingAvatar.value = false
    if (target) target.value = ''
  }
}

const refreshAutomaticAvatar = async () => {
  try {
    isRefreshingAvatar.value = true
    const refreshed = await api.post('/psychologists/me/avatar/refresh', {})
    profile.value = { ...profile.value, ...refreshed }
    toast.success('Avatar automático atualizado.')
  } catch (error) {
    console.error('Failed to refresh profile avatar:', error)
    toast.error('Não foi possível atualizar o avatar automático.')
  } finally {
    isRefreshingAvatar.value = false
  }
}

watch(currentStep, (step) => {
  const stepQuery = String(step)
  if (String(route.query.step || '') === stepQuery) return
  router.replace({ query: { ...route.query, step: stepQuery } }).catch(() => {})
})

watch(() => route.query.step, (value) => {
  const parsed = parseStepFromQuery(value)
  if (parsed !== currentStep.value) {
    currentStep.value = parsed
  }
})

onMounted(() => {
  currentStep.value = parseStepFromQuery(route.query.step)
  fetchProfile()
})
</script>

<template>
  <div class="min-h-screen bg-slate-50 flex flex-col items-center justify-start md:justify-center p-4 md:p-8">
    <!-- Progress Indicator -->
    <div class="w-full max-w-4xl mb-6 md:mb-8 flex justify-between items-center px-2 md:px-4 overflow-x-auto">
      <div v-for="step in steps" :key="step.id" class="flex flex-col items-center gap-2 relative z-10 min-w-[56px]">
        <div :class="[
          'w-10 h-10 rounded-full flex items-center justify-center transition-all duration-500 border-2',
          currentStep >= step.id ? 'bg-slate-900 border-slate-900 text-white' : 'bg-white border-slate-200 text-slate-300'
        ]">
          <Check v-if="currentStep > step.id" class="w-5 h-5" />
          <component :is="step.icon" v-else class="w-5 h-5" />
        </div>
        <span :class="['text-[10px] font-bold uppercase tracking-widest hidden md:block', currentStep >= step.id ? 'text-slate-900' : 'text-slate-300']">
          {{ step.title }}
        </span>
      </div>
      <!-- Progress Bar Background -->
      <div class="absolute w-full max-w-2xl h-0.5 bg-slate-200 top-[calc(2rem + 1rem)] left-1/2 -translate-x-1/2 hidden md:block"></div>
    </div>

    <div class="w-full max-w-4xl relative min-h-[520px] md:min-h-[600px]">
      <transition 
        name="fade-slide" 
        mode="out-in"
      >
        <!-- STEP 1: WELCOME -->
        <Card v-if="currentStep === 1" :key="1" class="rounded-[2rem] md:rounded-[3rem] border-none shadow-2xl glass overflow-hidden flex flex-col md:flex-row min-h-[420px] md:min-h-[500px]">
          <div class="md:w-1/2 bg-slate-900 p-6 md:p-12 flex flex-col justify-between text-white relative">
            <div class="relative z-10">
              <div class="w-16 h-16 rounded-2xl bg-white/10 backdrop-blur-xl flex items-center justify-center text-4xl font-bold mb-8">R</div>
              <h1 class="text-3xl md:text-4xl font-bold leading-tight mb-4">Bem-vindo ao Ogni.</h1>
              <p class="text-slate-400 leading-relaxed">Sua jornada para uma gestão clínica integrada e inteligente começa aqui.</p>
            </div>
            <div class="relative z-10 p-6 rounded-3xl bg-white/5 border border-white/10 backdrop-blur-md">
              <p class="text-xs italic text-slate-300">"Nossa missão é automatizar a burocracia para que você possa focar no que realmente importa: o cuidado humano."</p>
            </div>
            <!-- Abstract shapes -->
            <div class="absolute top-0 right-0 w-64 h-64 bg-emerald-500/20 rounded-full blur-3xl -translate-y-1/2 translate-x-1/2"></div>
            <div class="absolute bottom-0 left-0 w-48 h-48 bg-emerald-500/10 rounded-full blur-3xl translate-y-1/2 -translate-x-1/2"></div>
          </div>
          <div class="md:w-1/2 p-6 md:p-12 flex flex-col justify-center gap-6 md:gap-8">
            <div class="space-y-4">
              <h2 class="text-2xl font-bold text-slate-800">Vamos configurar seu consultório?</h2>
              <p class="text-slate-500 text-sm">Levaremos apenas alguns minutos para deixar tudo pronto para seus primeiros atendimentos.</p>
            </div>
            <div class="space-y-4">
              <div v-for="info in [
                { icon: ShieldCheck, text: 'Segurança absoluta para dados sensíveis', color: 'text-emerald-500' },
                { icon: Zap, text: 'Agendamentos inteligentes via chat', color: 'text-amber-500' },
                { icon: Smartphone, text: 'Integração nativa com WhatsApp', color: 'text-emerald-500' }
              ]" :key="info.text" class="flex items-center gap-4">
                <div :class="['w-10 h-10 rounded-xl bg-slate-50 flex items-center justify-center', info.color]">
                  <component :is="info.icon" class="w-5 h-5" />
                </div>
                <span class="text-sm font-medium text-slate-600">{{ info.text }}</span>
              </div>
            </div>
            <Button @click="nextStep" class="w-full rounded-full bg-slate-900 h-14 text-lg font-bold shadow-xl hover:scale-105 active:scale-95 transition-all">
              Começar Configuração
              <ChevronRight class="w-5 h-5 ml-2" />
            </Button>
          </div>
        </Card>

        <!-- STEP 2: PROFILE -->
        <Card v-else-if="currentStep === 2" :key="2" class="rounded-[2rem] md:rounded-[3rem] border-none shadow-2xl glass p-6 md:p-12 flex flex-col gap-8 min-h-[420px] md:min-h-[500px]">
          <div class="space-y-2">
            <h2 class="text-3xl font-bold text-slate-800">Seu Perfil Profissional</h2>
            <p class="text-slate-500">Como você gostaria de ser identificado pelos seus pacientes?</p>
          </div>
          <div class="grid gap-6">
            <div class="p-5 rounded-2xl bg-slate-50 border border-slate-100 flex flex-col md:flex-row md:items-center gap-4">
              <div class="flex items-center gap-3">
                <Avatar class="w-16 h-16 rounded-2xl">
                  <AvatarImage :src="profileAvatar" />
                  <AvatarFallback class="bg-slate-900 text-white font-bold">{{ profileInitials }}</AvatarFallback>
                </Avatar>
                <div>
                  <p class="text-sm font-bold text-slate-800">Foto de Perfil</p>
                  <p class="text-[11px] text-slate-500">Origem: {{ profile.avatar_source || 'none' }}</p>
                </div>
              </div>
              <div class="flex flex-wrap gap-2 md:ml-auto">
                <input ref="avatarInput" type="file" accept="image/*" class="hidden" @change="onAvatarSelected" />
                <Button type="button" variant="outline" class="rounded-full" :disabled="isUploadingAvatar" @click="openAvatarPicker">
                  {{ isUploadingAvatar ? 'Enviando...' : 'Enviar Foto Manual' }}
                </Button>
                <Button type="button" variant="outline" class="rounded-full" :disabled="isRefreshingAvatar" @click="refreshAutomaticAvatar">
                  {{ isRefreshingAvatar ? 'Atualizando...' : 'Atualizar Automático' }}
                </Button>
              </div>
            </div>
            <div class="grid gap-2">
              <Label class="ml-1 text-[10px] font-bold uppercase tracking-widest text-slate-400">Nome Completo</Label>
              <Input v-model="profile.name" placeholder="Dr(a). Nome Sobrenome" class="h-14 rounded-2xl border-slate-100 bg-white shadow-sm focus:ring-slate-400" />
            </div>
            <div class="grid gap-2">
              <Label class="ml-1 text-[10px] font-bold uppercase tracking-widest text-slate-400">WhatsApp</Label>
              <Input v-model="profile.phone" placeholder="(11) 99999-9999" class="h-14 rounded-2xl border-slate-100 bg-white shadow-sm focus:ring-slate-400" />
            </div>
            <div class="grid gap-2">
              <Label class="ml-1 text-[10px] font-bold uppercase tracking-widest text-slate-400">CRP (Conselho Regional)</Label>
              <Input
                v-model="crpMasked"
                inputmode="numeric"
                placeholder="00/0000000"
                class="h-14 rounded-2xl border-slate-100 bg-white shadow-sm focus:ring-slate-400"
              />
            </div>
            <div class="grid gap-2">
              <div class="flex flex-wrap items-center justify-between gap-2 pr-1">
                <Label class="ml-1 text-[10px] font-bold uppercase tracking-widest text-slate-400">Bio / Especialidades (Breve)</Label>
                <div class="flex items-center gap-2">
                  <div class="inline-flex items-center rounded-full border border-slate-200 bg-white p-1">
                    <button
                      type="button"
                      @click="bioEditorMode = 'edit'"
                      :class="[
                        'px-3 py-1 text-[10px] font-bold uppercase tracking-wide rounded-full transition-colors',
                        bioEditorMode === 'edit' ? 'bg-slate-900 text-white' : 'text-slate-500 hover:text-slate-900'
                      ]"
                    >
                      Editar
                    </button>
                    <button
                      type="button"
                      @click="bioEditorMode = 'preview'"
                      :class="[
                        'px-3 py-1 text-[10px] font-bold uppercase tracking-wide rounded-full transition-colors',
                        bioEditorMode === 'preview' ? 'bg-slate-900 text-white' : 'text-slate-500 hover:text-slate-900'
                      ]"
                    >
                      Prévia
                    </button>
                  </div>
                  <BioAIGenerator :name="profile.name" @generated="handleBioGenerated" />
                </div>
              </div>
              <Textarea
                v-if="bioEditorMode === 'edit'"
                v-model="profile.bio"
                placeholder="Ex: Psicólogo Clínico com foco em TCC..."
                class="min-h-[120px] rounded-2xl border-slate-100 bg-white shadow-sm focus:ring-slate-400"
              />
              <div
                v-else
                class="bio-preview min-h-[120px] rounded-2xl border border-slate-100 bg-white p-4 text-sm text-slate-700"
                v-html="bioPreviewHtml"
              />
              <p class="text-[11px] text-slate-500">
                A prévia interpreta formatação markdown gerada pela IA (ex.: negrito e listas).
              </p>
            </div>
          </div>
          <div class="flex flex-col-reverse sm:flex-row justify-between items-stretch sm:items-center gap-3 mt-auto">
            <Button variant="ghost" @click="prevStep" class="rounded-full text-slate-400 font-bold w-full sm:w-auto">Voltar</Button>
            <Button @click="nextStep" :disabled="!profile.name" class="rounded-full bg-slate-900 px-12 h-14 text-lg font-bold shadow-xl hover:scale-105 transition-all w-full sm:w-auto">
              Próximo
              <ChevronRight class="w-5 h-5 ml-2" />
            </Button>
          </div>
        </Card>

        <!-- STEP 3: AGENDA -->
        <Card v-else-if="currentStep === 3" :key="3" class="rounded-[2rem] md:rounded-[3rem] border-none shadow-2xl glass p-5 md:p-10 flex flex-col gap-6 min-h-[520px] md:min-h-[600px]">
          <div class="space-y-2">
             <h2 class="text-3xl font-bold text-slate-800">Sua Disponibilidade</h2>
             <p class="text-slate-500">Defina seus horários gerais de atendimento, duração padrão das consultas e ajuste a grade semanal para orientar os agendamentos da IA.</p>
          </div>
          <div class="grid grid-cols-1 sm:grid-cols-3 gap-4 max-w-2xl mb-4">
            <div class="grid gap-2">
              <Label class="text-[10px] font-bold uppercase tracking-widest text-slate-400">Horário inicial de atendimento</Label>
              <Input type="time" v-model="profile.settings.working_hours.start" class="h-12 rounded-2xl border-slate-100 bg-white text-center font-bold" />
            </div>
            <div class="grid gap-2">
              <Label class="text-[10px] font-bold uppercase tracking-widest text-slate-400">Horário final de atendimento</Label>
              <Input type="time" v-model="profile.settings.working_hours.end" class="h-12 rounded-2xl border-slate-100 bg-white text-center font-bold" />
            </div>
            <div class="grid gap-2">
              <Label class="text-[10px] font-bold uppercase tracking-widest text-slate-400">Duração padrão da consulta</Label>
              <select v-model.number="profile.settings.consultation_duration_minutes" class="h-12 rounded-2xl border border-slate-100 bg-white text-center font-bold text-slate-700">
                <option :value="45">45 minutos</option>
                <option :value="50">50 minutos</option>
                <option :value="55">55 minutos</option>
                <option :value="60">60 minutos</option>
              </select>
            </div>
          </div>
          <div class="rounded-2xl border border-slate-200 bg-slate-50 p-4 text-xs text-slate-600 space-y-2">
            <p class="font-semibold text-slate-700">Como usar a grade:</p>
            <p>1. Clique no cabeçalho de um dia (Seg, Ter...) para selecionar e definir o dia inteiro.</p>
            <p>2. Clique no horário da linha (ex.: 09:00) para selecionar esse horário em todos os dias.</p>
            <p>3. Clique em uma célula específica para definir apenas aquele dia + horário.</p>
            <p>4. Você também pode arrastar para selecionar vários slots de uma vez e aplicar um status em lote.</p>
          </div>
          <div class="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
            <div class="rounded-2xl border border-emerald-100 bg-emerald-50 px-4 py-3">
              <p class="font-semibold text-emerald-800">Livre</p>
              <p class="text-emerald-700">Disponível para agendamento automático.</p>
            </div>
            <div class="rounded-2xl border border-slate-200 bg-slate-100 px-4 py-3">
              <p class="font-semibold text-slate-700">Bloqueado</p>
              <p class="text-slate-600">Indisponível para esse horário.</p>
            </div>
            <div class="rounded-2xl border border-amber-100 bg-amber-50 px-4 py-3">
              <p class="font-semibold text-amber-800">Flexível</p>
              <p class="text-amber-700">Não é livre por padrão, mas pode ser negociado.</p>
            </div>
            <div class="rounded-2xl border border-slate-200 bg-white px-4 py-3">
              <p class="font-semibold text-slate-700">Inativo</p>
              <p class="text-slate-600">Fora da rotina de atendimento. É o estado padrão quando o slot fica vazio/não configurado.</p>
            </div>
          </div>
          <div class="flex-1 min-h-[300px] bg-slate-50/50 rounded-[2rem] border border-slate-100 overflow-hidden">
            <div class="p-4 overflow-y-auto max-h-[400px]">
              <AvailabilityManager
                v-if="isDesktop"
                v-model="profile.settings.availability"
                :start-hour="startHour"
                :end-hour="endHour"
              />
              <AvailabilityManagerMobile
                v-else
                v-model="profile.settings.availability"
                :start-hour="startHour"
                :end-hour="endHour"
              />
            </div>
          </div>
          <div class="flex flex-col-reverse sm:flex-row justify-between items-stretch sm:items-center gap-3">
            <Button variant="ghost" @click="prevStep" class="rounded-full text-slate-400 font-bold w-full sm:w-auto">Voltar</Button>
            <Button @click="nextStep" class="rounded-full bg-slate-900 px-12 h-14 text-lg font-bold shadow-xl hover:scale-105 transition-all w-full sm:w-auto">
              Tudo Certo
              <ChevronRight class="w-5 h-5 ml-2" />
            </Button>
          </div>
        </Card>

        <!-- STEP 4: INTELLIGENCE -->
        <Card v-else-if="currentStep === 4" :key="4" class="rounded-[2rem] md:rounded-[3rem] border-none shadow-2xl glass p-6 md:p-12 flex flex-col gap-8 min-h-[420px] md:min-h-[500px]">
          <div class="space-y-2 text-center">
            <h2 class="text-3xl font-bold text-slate-800">O Cérebro da sua Secretaria</h2>
            <p class="text-slate-500">Escolha o modelo de IA que processará seus atendimentos e documentos.</p>
          </div>
          <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
            <button 
              v-for="model in [
                { id: 'gpt-4o-mini', name: 'Rápido (GPT-4o Mini)', desc: 'Ideal para o dia a dia, agendamentos e chat veloz.', icon: Zap, label: 'Standard' },
                { id: 'gpt-4o', name: 'Premium (GPT-4o Full)', desc: 'Máximo raciocínio clínico e análise de textos complexos.', icon: Sparkles, label: 'Superior' },
                { id: 'deepseek-chat', name: 'Eficiente (DeepSeek V3)', desc: 'Excelente custo-benefício com alto desempenho.', icon: Bot, label: 'Alternativo' }
              ]"
              :key="model.id"
              @click="profile.settings.ai_model = model.id"
              :class="[
                'flex flex-col items-start gap-4 p-6 rounded-[2.5rem] border text-left transition-all duration-300 relative',
                profile.settings.ai_model === model.id 
                  ? 'bg-slate-900 border-slate-900 shadow-2xl scale-[1.02] -translate-y-1' 
                  : 'bg-white/60 border-slate-100 hover:border-slate-300 hover:bg-white'
              ]"
            >
              <div :class="['w-12 h-12 rounded-2xl flex items-center justify-center', profile.settings.ai_model === model.id ? 'bg-white/10 text-white' : 'bg-slate-50 text-slate-400']">
                 <component :is="model.icon" class="w-6 h-6" />
              </div>
              <div>
                <span :class="['text-[8px] font-black uppercase tracking-widest mb-1 block opacity-50', profile.settings.ai_model === model.id ? 'text-white' : 'text-slate-500']">{{ model.label }}</span>
                <p :class="['font-bold text-lg leading-tight', profile.settings.ai_model === model.id ? 'text-white' : 'text-slate-800']">{{ model.name }}</p>
                <p :class="['text-xs mt-2 leading-relaxed', profile.settings.ai_model === model.id ? 'text-slate-400' : 'text-slate-500']">{{ model.desc }}</p>
              </div>
              <div v-if="profile.settings.ai_model === model.id" class="absolute top-6 right-6">
                <div class="w-6 h-6 rounded-full bg-emerald-500 flex items-center justify-center">
                  <Check class="w-3.5 h-3.5 text-white" />
                </div>
              </div>
            </button>
          </div>
          <div class="flex flex-col-reverse sm:flex-row justify-between items-stretch sm:items-center gap-3 mt-auto">
            <Button variant="ghost" @click="prevStep" class="rounded-full text-slate-400 font-bold w-full sm:w-auto">Voltar</Button>
            <Button @click="nextStep" class="rounded-full bg-slate-900 px-12 h-14 text-lg font-bold shadow-xl hover:scale-105 transition-all w-full sm:w-auto">
              Escolher Este
              <ChevronRight class="w-5 h-5 ml-2" />
            </Button>
          </div>
        </Card>

        <!-- STEP 5: WHATSAPP -->
        <Card v-else-if="currentStep === 5" :key="5" class="rounded-[2rem] md:rounded-[3rem] border-none shadow-2xl glass p-6 md:p-12 flex flex-col gap-8 min-h-[420px] md:min-h-[500px]">
          <div class="space-y-2">
            <h2 class="text-3xl font-bold text-slate-800">Conexão WhatsApp</h2>
            <p class="text-slate-500">Deseja conectar seu WhatsApp agora? Isso permitirá que a IA envie lembretes automáticos.</p>
          </div>
          
          <div class="flex-1 flex flex-col justify-center">
            <WhatsappSettings />
          </div>

          <div class="bg-emerald-50/50 border border-emerald-100 rounded-3xl p-6 flex items-start gap-4">
            <Sparkles class="w-6 h-6 text-emerald-500 mt-1" />
            <div>
              <h4 class="font-bold text-emerald-900 text-sm">Pule esta etapa se preferir</h4>
              <p class="text-xs text-emerald-700/80 leading-relaxed">Você pode conectar o WhatsApp a qualquer momento nas Configurações do painel.</p>
            </div>
          </div>

          <div class="flex flex-col-reverse sm:flex-row justify-between items-stretch sm:items-center gap-3">
            <Button variant="ghost" @click="prevStep" class="rounded-full text-slate-400 font-bold w-full sm:w-auto">Voltar</Button>
            <Button @click="completeOnboarding" :disabled="isSaving" class="rounded-full bg-slate-900 px-12 h-14 text-lg font-bold shadow-xl hover:scale-105 transition-all w-full sm:w-auto">
              {{ isSaving ? 'Finalizando...' : 'Concluir e Abrir Painel' }}
              <ChevronRight v-if="!isSaving" class="w-5 h-5 ml-2" />
            </Button>
          </div>
        </Card>
      </transition>
    </div>
  </div>
</template>

<style scoped>
.glass {
  background: rgba(255, 255, 255, 0.7);
  backdrop-filter: blur(20px) saturate(180%);
  -webkit-backdrop-filter: blur(20px) saturate(180%);
}

.fade-slide-enter-active,
.fade-slide-leave-active {
  transition: all 0.5s cubic-bezier(0.16, 1, 0.3, 1);
}

.fade-slide-enter-from {
  opacity: 0;
  transform: translateX(30px);
}

.fade-slide-leave-to {
  opacity: 0;
  transform: translateX(-30px);
}

.bio-preview :deep(p) {
  margin: 0 0 0.75rem;
  line-height: 1.5;
}

.bio-preview :deep(p:last-child) {
  margin-bottom: 0;
}

.bio-preview :deep(strong) {
  font-weight: 700;
  color: #0f172a;
}

.bio-preview :deep(ul),
.bio-preview :deep(ol) {
  margin: 0 0 0.75rem;
  padding-left: 1.25rem;
}
</style>
