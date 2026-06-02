<script setup lang="ts">
import { ref, onMounted, computed } from 'vue'
import { api } from '../services/api'
import { useUIPreferences } from '../composables/useUIPreferences'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Separator } from '@/components/ui/separator'
import { Label } from '@/components/ui/label'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Textarea } from '@/components/ui/textarea'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Avatar, AvatarFallback, AvatarImage } from '@/components/ui/avatar'
import { 
  Plus, 
  Trash2, 
  Sparkles, 
  Wand2, 
  Palette, 
  Zap, 
  Calendar, 
  FileText, 
  Bot, 
  Layout, 
  Save,
  ChevronRight,
  Settings as SettingsIcon,
  ShieldCheck,
  MessageSquare,
  User
} from 'lucide-vue-next'
import AvailabilityManager from '@/components/agenda/AvailabilityManager.vue'
import AvailabilityManagerMobile from '@/components/agenda/AvailabilityManagerMobile.vue'
import { useMediaQuery } from '@/composables/useMediaQuery'
import WhatsappSettings from '@/components/integrations/WhatsappSettings.vue'
import MessageTemplateEditor from '@/components/settings/MessageTemplateEditor.vue'
import WhatsAppNotificationToggles from '@/components/settings/WhatsAppNotificationToggles.vue'
import { toast } from '@/components/ui/sonner'
import { resolveAvatarUrl, avatarInitials, imageFileToAvatarDataUrl } from '@/lib/avatar'


const { preferences, setOrbStyle, setOrbPosition, setDensity, savePreferencesNow } = useUIPreferences()

// Active tab state
const activeCategory = ref('perfil')

const categories = [
  { id: 'perfil', name: 'Perfil', icon: User, description: 'Identificação Profissional' },
  { id: 'atendimento', name: 'Atendimento', icon: Calendar, description: 'Horários e Disponibilidade' },
  { id: 'interface', name: 'Aparência', icon: Palette, description: 'Efeitos e Interface' },
  { id: 'ia', name: 'IA & Motor', icon: Bot, description: 'Modelos e Inteligência' },
  { id: 'whatsapp', name: 'WhatsApp', icon: MessageSquare, description: 'Evolution API' },
  { id: 'contratos', name: 'Contratos', icon: FileText, description: 'Modelos e Cláusulas' }
]

// Computed properties to safely access preferences from the store
const orbStyle = computed({
  get: () => preferences.value.orbStyle,
  set: (val: any) => setOrbStyle(val)
})

const orbPosition = computed({
  get: () => preferences.value.orbPosition,
  set: (val: any) => setOrbPosition(val)
})

const uiDensity = computed({
  get: () => preferences.value.density,
  set: (val: any) => setDensity(val)
})


const settings = ref({
  ai_model: 'gpt-4o-mini',
  base_contract: [
    { title: 'Honorários e Pagamento', content: 'As sessões devem ser pagas mensalmente...' },
    { title: 'Sigilo Profissional', content: 'Todo o conteúdo discutido em sessão é estritamente confidencial...' }
  ],
  working_hours: {
    start: '07:00',
    end: '20:00'
  },
  cancellation_window_hours: 24,
  availability: {}
})
const isDesktop = useMediaQuery('(min-width: 768px)')
const isLoading = ref(true)
const isSaving = ref(false)
const isDrafting = ref(false)
const isUploadingAvatar = ref(false)
const isRefreshingAvatar = ref(false)
const avatarInput = ref<HTMLInputElement | null>(null)

const profile = ref({
  name: '',
  phone: '',
  crp: '',
  bio: '',
  avatar_url: '',
  avatar_source: '',
  avatar_custom_url: '',
  avatar_whatsapp_url: '',
  avatar_email_url: ''
})

const startHour = computed(() => {
  const start = settings.value.working_hours?.start
  if (!start) return 7
  const parts = start.split(':')
  return parseInt(parts[0] || '7')
})

const endHour = computed(() => {
  const end = settings.value.working_hours?.end
  if (!end) return 22
  const parts = end.split(':')
  return parseInt(parts[0] || '22')
})

const fetchSettings = async () => {
  try {
    isLoading.value = true
    const data = await api.get('/psychologists/settings')
    if (data) settings.value = { ...settings.value, ...data }
  } catch (error) {
    console.error('Failed to fetch settings:', error)
  } finally {
    isLoading.value = false
  }
}

const fetchProfile = async () => {
  try {
    const data = await api.get('/psychologists/me')
    if (data) {
      profile.value = { ...profile.value, ...data }
    }
  } catch (error) {
    console.error('Failed to fetch profile:', error)
  }
}

const handleSave = async () => {
  try {
    isSaving.value = true
    // 1. Profile first — does not touch settings jsonb column
    await api.post('/psychologists/profile', {
      name: profile.value.name,
      phone: profile.value.phone?.trim(),
      crp: profile.value.crp,
      bio: profile.value.bio,
    })
    // 2. Settings + UI preferences in single payload — single atomic write to settings jsonb
    await api.post('/psychologists/settings', {
      ...settings.value,
      ui: preferences.value,
      ui_by_perspective: {
        [preferences.value.preferredPerspective || 'psychologist']: preferences.value
      }
    })
    toast.success('Configurações salvas com sucesso!')
  } catch (error) {
    console.error('Failed to save settings:', error)
    const message =
      (error as any)?.response?.data?.detail ||
      (error as any)?.message ||
      'Não foi possível salvar suas configurações agora. Tente novamente.'
    toast.error(message)
  } finally {
    isSaving.value = false
  }
}

const addSection = () => {
  settings.value.base_contract.push({ title: 'Nova Seção', content: '' })
}

const removeSection = (index: number) => {
  settings.value.base_contract.splice(index, 1)
}

const CHAT_DRAFT_TIMEOUT_MS = 95_000

const generateDraft = async () => {
  try {
    isDrafting.value = true
    const controller = new AbortController()
    const timeoutId = window.setTimeout(() => controller.abort('Chat request timeout'), CHAT_DRAFT_TIMEOUT_MS)
    let response: any
    try {
      response = await api.post('/chat/', { 
        message: "Gere um modelo de contrato terapêutico básico dividido em seções. Foco em honorários, faltas e sigilo." 
      }, {
        signal: controller.signal,
      })
    } finally {
      window.clearTimeout(timeoutId)
    }
    settings.value.base_contract.push({ 
      title: 'Sugestão da IA', 
      content: response.response 
    })
  } catch (error) {
    console.error('Failed to draft contract:', error)
    const detail = (error as any)?.response?.data?.detail || (error as any)?.message
    toast.error(typeof detail === 'string' && detail.trim().length > 0 ? detail : 'Não foi possível gerar o rascunho no prazo.')
  } finally {
    isDrafting.value = false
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
    const dataUrl = await imageFileToAvatarDataUrl(file, { maxSize: 512, quality: 0.82 })
    await api.post('/psychologists/profile', { avatar_custom_url: dataUrl })
    profile.value.avatar_custom_url = dataUrl
    profile.value.avatar_url = dataUrl
    profile.value.avatar_source = 'manual'
    toast.success('Foto de perfil atualizada.')
  } catch (error: any) {
    console.error('Failed to upload profile avatar:', error)
    toast.error(error?.message || 'Não foi possível atualizar a foto de perfil.')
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

const clearManualAvatar = async () => {
  try {
    isRefreshingAvatar.value = true
    await api.post('/psychologists/profile', { avatar_custom_url: null })
    const refreshed = await api.post('/psychologists/me/avatar/refresh', {})
    profile.value = { ...profile.value, ...refreshed }
    toast.success('Foto manual removida.')
  } catch (error) {
    console.error('Failed to clear profile custom avatar:', error)
    toast.error('Não foi possível remover a foto manual.')
  } finally {
    isRefreshingAvatar.value = false
  }
}

onMounted(async () => {
  await Promise.all([fetchSettings(), fetchProfile()])
})
</script>

<template>
  <div class="app-page-wide">
    <!-- Header -->
    <header class="animate-fade-in-up flex flex-col md:flex-row justify-between items-start md:items-end gap-4 px-4 md:px-0">
      <div>
        <div class="flex items-center gap-2 mb-1">
          <div class="w-8 h-8 rounded-lg bg-slate-900 text-white flex items-center justify-center">
            <SettingsIcon class="w-5 h-5" />
          </div>
          <h2 class="app-title">Painel de Controle</h2>
        </div>
        <p class="app-subtitle ml-10">Configure o comportamento e a estética do Ogni.</p>
      </div>
      <Button @click="handleSave" :disabled="isSaving" variant="neu" class="rounded-[1.25rem] px-8 h-12 w-full md:w-auto">
        <Save v-if="!isSaving" class="w-4 h-4 mr-2" />
        {{ isSaving ? 'Salvando...' : 'Salvar Alterações' }}
      </Button>
    </header>

    <div class="flex flex-col lg:flex-row gap-8 items-start">
      <!-- Sidebar Navigation -->
      <aside class="w-full lg:w-72 shrink-0 animate-fade-in-up delay-75">
        <nav class="flex lg:flex-col gap-2 p-1 glass rounded-[2rem] overflow-x-auto lg:overflow-x-visible no-scrollbar">
          <button 
            v-for="cat in categories" 
            :key="cat.id"
            @click="activeCategory = cat.id"
            :class="[
              'flex items-center gap-3 px-4 py-3.5 rounded-[1.25rem] transition-all duration-300 text-left whitespace-nowrap lg:whitespace-normal',
              activeCategory === cat.id 
                ? 'bg-slate-900 text-white shadow-md shadow-slate-900/10 scale-[1.02]'
                : 'text-slate-700 hover:bg-white/80 hover:text-slate-900'
            ]"
          >
            <component :is="cat.icon" :class="['w-5 h-5 shrink-0', activeCategory === cat.id ? 'text-white' : 'text-slate-500']" />
            <div class="flex flex-col">
              <span class="text-sm font-bold leading-none">{{ cat.name }}</span>
              <span class="hidden lg:block text-[10px] opacity-60 mt-0.5 leading-none">{{ cat.description }}</span>
            </div>
          </button>
        </nav>

        <div class="hidden lg:flex flex-col mt-6 p-6 rounded-[2rem] bg-paper-darker/60 border border-amber-200/50">
          <div class="flex items-center gap-2 mb-2">
            <Zap class="w-4 h-4 text-amber-600" />
            <span class="text-xs font-black text-amber-800 uppercase tracking-widest">Dica Rápida</span>
          </div>
          <p class="text-xs text-amber-700/80 leading-relaxed">
            As configurações de interface são aplicadas instantaneamente em todos os seus dispositivos sincronizados.
          </p>
        </div>
      </aside>

      <!-- Content Area -->
      <main class="flex-1 w-full min-h-0 animate-fade-in-up delay-100">
        <!-- PERFIL -->
        <div v-if="activeCategory === 'perfil'">
          <Card class="app-card-soft mb-6">
            <CardHeader class="border-b border-slate-200/20 pb-6 bg-paper-darker/50">
              <div class="flex items-center gap-4">
                <div class="w-12 h-12 rounded-[1.25rem] bg-slate-900 text-white flex items-center justify-center shadow-lg shadow-slate-900/20">
                  <User class="w-6 h-6" />
                </div>
                <div>
                  <CardTitle class="text-xl font-bold text-slate-800">Perfil do Psicólogo</CardTitle>
                  <CardDescription class="text-slate-600">Defina sua identificação e imagem de perfil.</CardDescription>
                </div>
              </div>
            </CardHeader>
            <CardContent class="p-8">
              <div class="flex flex-col lg:flex-row gap-8">
                <div class="flex items-center gap-4">
                  <Avatar class="w-20 h-20 rounded-[1.25rem] shadow-md">
                    <AvatarImage :src="profileAvatar" />
                    <AvatarFallback class="bg-slate-900 text-white text-xl font-bold">{{ profileInitials }}</AvatarFallback>
                  </Avatar>
                  <div>
                    <p class="text-sm font-bold text-slate-800">{{ profile.name || 'Seu perfil' }}</p>
                    <p class="text-[11px] text-slate-500">Origem do avatar: {{ profile.avatar_source || 'none' }}</p>
                  </div>
                </div>
                <div class="flex flex-wrap gap-2 lg:ml-auto">
                  <input ref="avatarInput" type="file" accept="image/*" class="hidden" @change="onAvatarSelected" />
                  <Button type="button" variant="outline" class="rounded-full" :disabled="isUploadingAvatar" @click="openAvatarPicker">
                    {{ isUploadingAvatar ? 'Enviando...' : 'Enviar Foto Manual' }}
                  </Button>
                  <Button type="button" variant="outline" class="rounded-full" :disabled="isRefreshingAvatar" @click="refreshAutomaticAvatar">
                    {{ isRefreshingAvatar ? 'Atualizando...' : 'Reprocessar Automático' }}
                  </Button>
                  <Button
                    v-if="profile.avatar_custom_url"
                    type="button"
                    variant="outline"
                    class="rounded-full text-rose-600 border-rose-200 hover:bg-rose-50"
                    :disabled="isRefreshingAvatar"
                    @click="clearManualAvatar"
                  >
                    Remover Manual
                  </Button>
                </div>
              </div>

              <div class="grid grid-cols-1 md:grid-cols-2 gap-6 mt-8">
                <div class="grid gap-2">
                  <Label class="ml-1 text-slate-500 font-black uppercase tracking-widest text-[10px]">Nome Completo</Label>
                  <Input v-model="profile.name" class="rounded-[1.25rem] bg-white/60 border border-slate-100 h-12 shadow-sm" />
                </div>
                <div class="grid gap-2">
                  <Label class="ml-1 text-slate-500 font-black uppercase tracking-widest text-[10px]">WhatsApp</Label>
                  <Input v-model="profile.phone" placeholder="(11) 99999-9999" class="rounded-[1.25rem] bg-white/60 border border-slate-100 h-12 shadow-sm" />
                </div>
                <div class="grid gap-2">
                  <Label class="ml-1 text-slate-500 font-black uppercase tracking-widest text-[10px]">CRP</Label>
                  <Input v-model="profile.crp" class="rounded-[1.25rem] bg-white/60 border border-slate-100 h-12 shadow-sm" />
                </div>
                <div class="grid gap-2 md:col-span-2">
                  <Label class="ml-1 text-slate-500 font-black uppercase tracking-widest text-[10px]">Bio</Label>
                  <Textarea v-model="profile.bio" class="rounded-[1.25rem] bg-white/60 border border-slate-100 min-h-[80px] shadow-sm" />
                </div>
              </div>
            </CardContent>
          </Card>
        </div>
        
        <!-- ATENDIMENTO -->
        <div v-if="activeCategory === 'atendimento'" class="space-y-6">
          <Card class="app-card-soft flex flex-col hover:shadow-md hover:scale-[1.01] transition-all duration-500">
            <CardHeader class="border-b border-slate-200/20 pb-6 bg-paper-darker/50">
              <div class="flex items-center gap-4">
                <div class="w-12 h-12 rounded-[1.25rem] bg-slate-900 text-white flex items-center justify-center shadow-lg shadow-slate-900/20">
                  <Calendar class="w-6 h-6" />
                </div>
                <div>
                  <CardTitle class="text-xl font-bold text-slate-800">Horários de Trabalho</CardTitle>
                  <CardDescription class="text-slate-600">Defina o intervalo padrão para sua agenda.</CardDescription>
                </div>
              </div>
            </CardHeader>
            <CardContent class="p-8">
              <div class="grid grid-cols-1 sm:grid-cols-2 gap-6 max-w-md">
                <div class="grid gap-3">
                  <Label class="ml-1 text-slate-500 font-black uppercase tracking-widest text-[10px]">Início do Expediente</Label>
                  <Input type="time" v-model="settings.working_hours.start" class="rounded-[1.25rem] bg-white/60 border border-slate-100 h-14 shadow-sm font-bold text-center text-lg focus:ring-slate-400" />
                </div>
                <div class="grid gap-3">
                  <Label class="ml-1 text-slate-500 font-black uppercase tracking-widest text-[10px]">Fim do Expediente</Label>
                  <Input type="time" v-model="settings.working_hours.end" class="rounded-[1.25rem] bg-white/60 border border-slate-100 h-14 shadow-sm font-bold text-center text-lg focus:ring-slate-400" />
                </div>
              </div>
            </CardContent>
          </Card>

          <Card class="app-card-soft flex flex-col hover:shadow-md hover:scale-[1.01] transition-all duration-500 animate-fade-in-up delay-75">
            <CardHeader class="border-b border-slate-200/20 pb-6 bg-paper-darker/50">
              <div class="flex items-center gap-4">
                <div class="w-12 h-12 rounded-[1.25rem] bg-slate-900 text-white flex items-center justify-center shadow-lg shadow-slate-900/20">
                  <ShieldCheck class="w-6 h-6" />
                </div>
                <div>
                  <CardTitle class="text-xl font-bold text-slate-800">Política de Cancelamento</CardTitle>
                  <CardDescription class="text-slate-600">Janela de antecedência mínima para cancelamento ou remanejamento sem cobrança.</CardDescription>
                </div>
              </div>
            </CardHeader>
            <CardContent class="p-8">
              <div class="grid grid-cols-1 sm:grid-cols-2 gap-6 max-w-md">
                <div class="grid gap-3">
                  <Label class="ml-1 text-slate-500 font-black uppercase tracking-widest text-[10px]">Prazo Limite de Aviso</Label>
                  <Select v-model="settings.cancellation_window_hours">
                    <SelectTrigger class="rounded-[1.25rem] bg-white/60 border border-slate-100 h-14 shadow-sm font-bold text-lg focus:ring-slate-400">
                      <SelectValue placeholder="Selecione a janela" />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem :value="0">Sem limite (Qualquer aviso)</SelectItem>
                      <SelectItem :value="12">12 horas de antecedência</SelectItem>
                      <SelectItem :value="24">24 horas de antecedência (Padrão)</SelectItem>
                      <SelectItem :value="48">48 horas de antecedência</SelectItem>
                    </SelectContent>
                  </Select>
                </div>
              </div>
            </CardContent>
          </Card>

          <Card class="app-card-soft flex flex-col hover:shadow-md hover:scale-[1.01] transition-all duration-500">
            <CardHeader class="border-b border-slate-200/20 pb-6 bg-paper-darker/50">
              <div class="flex items-center gap-4">
                <div class="w-12 h-12 rounded-[1.25rem] bg-slate-900 text-white flex items-center justify-center shadow-lg shadow-slate-900/20">
                  <Layout class="w-6 h-6" />
                </div>
                <div>
                  <CardTitle class="text-xl font-bold text-slate-800">Grade de Disponibilidade</CardTitle>
                  <CardDescription class="text-slate-600">Determine quais horários estão abertos para agendamento.</CardDescription>
                </div>
              </div>
            </CardHeader>
            <CardContent class="p-8">
              <AvailabilityManager
                v-if="isDesktop"
                v-model="settings.availability"
                :start-hour="startHour"
                :end-hour="endHour"
              />
              <AvailabilityManagerMobile
                v-else
                v-model="settings.availability"
                :start-hour="startHour"
                :end-hour="endHour"
              />
              <div class="mt-8 p-5 rounded-[1.25rem] bg-paper-darker/50 border border-amber-200/30 flex gap-4 items-start">
                <ShieldCheck class="w-6 h-6 text-slate-400 mt-0.5" />
                <div>
                  <h4 class="text-sm font-bold text-slate-700 mb-1 font-ios">Controle de Privacidade</h4>
                  <p class="text-xs text-slate-500 leading-relaxed">
                    Apenas horários marcados como disponíveis serão sugeridos pela IA ao organizar novas sessões com pacientes via chat.
                  </p>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>

        <!-- INTERFACE -->
        <div v-if="activeCategory === 'interface'">
          <Card class="app-card-soft flex flex-col hover:shadow-md transition-all duration-500">
            <CardHeader class="border-b border-slate-200/20 pb-6 bg-paper-darker/50">
              <div class="flex items-center gap-4">
                <div class="w-12 h-12 rounded-[1.25rem] bg-slate-900 text-white flex items-center justify-center shadow-lg shadow-slate-900/20">
                  <Palette class="w-6 h-6" />
                </div>
                <div>
                  <CardTitle class="text-xl font-bold text-slate-800">Aparência & Interface</CardTitle>
                  <CardDescription class="text-slate-600">Personalize o estilo visual, comportamento e densidade do assistente Ogni.</CardDescription>
                </div>
              </div>
            </CardHeader>
            <CardContent class="p-8 space-y-8">
              <!-- Estilo Estético -->
              <div class="space-y-4">
                <Label class="ml-1 text-slate-500 font-black uppercase tracking-widest text-[10px]">Estilo Estético da Orbe</Label>
                <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  <button 
                    v-for="style in [
                      { id: 'liquid', name: 'Liquid Ink (Orgânico)', desc: 'Forma fluida, orgânica e reativa que se deforma suavemente.', icon: Wand2 },
                      { id: 'rorschach', name: 'Rorschach Simétrico', desc: 'Estética clássica inspirada no teste de Rorschach.', icon: Palette }
                    ]"
                    :key="style.id"
                    @click="orbStyle = style.id"
                    :class="[
                      'flex items-start gap-4 p-5 rounded-[1.5rem] text-left border transition-all duration-300 cursor-pointer hover:scale-[1.02] active:scale-95',
                      orbStyle === style.id
                        ? 'bg-slate-900 border-slate-900 text-white shadow-md shadow-slate-900/10'
                        : 'bg-white/60 border-slate-100 hover:border-slate-300 hover:bg-white text-slate-800 shadow-sm'
                    ]"
                  >
                    <div :class="['w-10 h-10 rounded-xl flex items-center justify-center shrink-0', orbStyle === style.id ? 'bg-white/10 text-white' : 'bg-slate-100 text-slate-500']">
                      <component :is="style.icon" class="w-5 h-5" />
                    </div>
                    <div>
                      <p :class="['font-bold text-sm', orbStyle === style.id ? 'text-white' : 'text-slate-800']">{{ style.name }}</p>
                      <p :class="['text-xs mt-0.5 leading-relaxed', orbStyle === style.id ? 'text-slate-400' : 'text-slate-500']">{{ style.desc }}</p>
                    </div>
                  </button>
                </div>
              </div>

              <Separator class="opacity-30" />

              <!-- Posição -->
              <div class="space-y-4">
                <Label class="ml-1 text-slate-500 font-black uppercase tracking-widest text-[10px]">Posição na Interface</Label>
                <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  <button 
                    v-for="pos in [
                      { id: 'navbar', name: 'Barra de Navegação', desc: 'Integrado perfeitamente na barra superior de navegação.', icon: Layout },
                      { id: 'bottom-right', name: 'Canto Inferior Direito', desc: 'Orbe flutuante clássico que acompanha a rolagem da tela.', icon: Bot }
                    ]"
                    :key="pos.id"
                    @click="orbPosition = pos.id"
                    :class="[
                      'flex items-start gap-4 p-5 rounded-[1.5rem] text-left border transition-all duration-300 cursor-pointer hover:scale-[1.02] active:scale-95',
                      orbPosition === pos.id
                        ? 'bg-slate-900 border-slate-900 text-white shadow-md shadow-slate-900/10'
                        : 'bg-white/60 border-slate-100 hover:border-slate-300 hover:bg-white text-slate-800 shadow-sm'
                    ]"
                  >
                    <div :class="['w-10 h-10 rounded-xl flex items-center justify-center shrink-0', orbPosition === pos.id ? 'bg-white/10 text-white' : 'bg-slate-100 text-slate-500']">
                      <component :is="pos.icon" class="w-5 h-5" />
                    </div>
                    <div>
                      <p :class="['font-bold text-sm', orbPosition === pos.id ? 'text-white' : 'text-slate-800']">{{ pos.name }}</p>
                      <p :class="['text-xs mt-0.5 leading-relaxed', orbPosition === pos.id ? 'text-slate-400' : 'text-slate-500']">{{ pos.desc }}</p>
                    </div>
                  </button>
                </div>
              </div>

              <Separator class="opacity-30" />

              <!-- Densidade -->
              <div class="space-y-4">
                <Label class="ml-1 text-slate-500 font-black uppercase tracking-widest text-[10px]">Densidade da Interface</Label>
                <div class="grid grid-cols-1 sm:grid-cols-3 gap-4">
                  <button 
                    v-for="density in [
                      { id: 'compact', name: 'Compacto', desc: 'Espaçamentos curtos com foco em densidade de informações.', icon: Zap },
                      { id: 'comfortable', name: 'Confortável', desc: 'Equilíbrio ideal entre respiro visual e ritmo de leitura.', icon: Sparkles },
                      { id: 'spacious', name: 'Arejado', desc: 'Espaçamentos generosos para máxima clareza e leveza.', icon: Layout }
                    ]"
                    :key="density.id"
                    @click="uiDensity = density.id"
                    :class="[
                      'flex flex-col items-start gap-4 p-5 rounded-[1.5rem] text-left border transition-all duration-300 cursor-pointer hover:scale-[1.02] active:scale-95',
                      uiDensity === density.id
                        ? 'bg-slate-900 border-slate-900 text-white shadow-md shadow-slate-900/10'
                        : 'bg-white/60 border-slate-100 hover:border-slate-300 hover:bg-white text-slate-800 shadow-sm'
                    ]"
                  >
                    <div :class="['w-10 h-10 rounded-xl flex items-center justify-center shrink-0', uiDensity === density.id ? 'bg-white/10 text-white' : 'bg-slate-100 text-slate-500']">
                      <component :is="density.icon" class="w-5 h-5" />
                    </div>
                    <div>
                      <p :class="['font-bold text-sm', uiDensity === density.id ? 'text-white' : 'text-slate-800']">{{ density.name }}</p>
                      <p :class="['text-xs mt-1 leading-relaxed', uiDensity === density.id ? 'text-slate-400' : 'text-slate-500']">{{ density.desc }}</p>
                    </div>
                  </button>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>

        <!-- IA -->
        <div v-if="activeCategory === 'ia'">
          <Card class="app-card-soft flex flex-col hover:shadow-md transition-all duration-500 max-w-2xl">
            <CardHeader class="border-b border-slate-200/20 pb-6 bg-paper-darker/50">
              <div class="flex items-center gap-4">
                <div class="w-12 h-12 rounded-[1.25rem] bg-slate-900 text-white flex items-center justify-center shadow-lg shadow-slate-900/20">
                  <Bot class="w-6 h-6" />
                </div>
                <div>
                  <CardTitle class="text-xl font-bold text-slate-800">Motor de Inteligência</CardTitle>
                  <CardDescription class="text-slate-600">Selecione o cérebro que processa suas solicitações.</CardDescription>
                </div>
              </div>
            </CardHeader>
            <CardContent class="p-8 space-y-8">
              <div class="grid gap-4">
                <Label for="model" class="ml-1 text-slate-500 font-black uppercase tracking-widest text-[10px]">Modelo de Linguagem (LLM)</Label>
                <div class="grid grid-cols-1 gap-4">
                  <button 
                    v-for="model in [
                      { id: 'gpt-4o-mini', name: 'OpenAI GPT-4o Mini', desc: 'Rápido e eficiente para tarefas simples.', icon: Zap },
                      { id: 'gpt-4o', name: 'OpenAI GPT-4o', desc: 'Máximo raciocínio e precisão clínica.', icon: Sparkles },
                      { id: 'deepseek-chat', name: 'DeepSeek V3', desc: 'Excelente custo-benefício e velocidade.', icon: Bot }
                    ]"
                    :key="model.id"
                    @click="settings.ai_model = model.id"
                    :class="[
                      'flex items-start gap-4 p-5 rounded-[1.5rem] text-left border transition-all duration-300 cursor-pointer hover:scale-[1.02] active:scale-95',
                      settings.ai_model === model.id
                        ? 'bg-slate-900 border-slate-900 text-white shadow-md shadow-slate-900/10'
                        : 'bg-white/60 border-slate-100 hover:border-slate-300 hover:bg-white text-slate-800 shadow-sm'
                    ]"
                  >
                    <div :class="['w-10 h-10 rounded-xl flex items-center justify-center shrink-0', settings.ai_model === model.id ? 'bg-white/10 text-white' : 'bg-slate-100 text-slate-500']">
                      <component :is="model.icon" class="w-5 h-5" />
                    </div>
                    <div>
                      <p :class="['font-bold text-sm', settings.ai_model === model.id ? 'text-white' : 'text-slate-800']">{{ model.name }}</p>
                      <p :class="['text-xs mt-0.5 leading-relaxed', settings.ai_model === model.id ? 'text-slate-400' : 'text-slate-500']">{{ model.desc }}</p>
                    </div>
                    <div v-if="settings.ai_model === model.id" class="ml-auto">
                      <div class="w-5 h-5 rounded-full bg-emerald-500 flex items-center justify-center shadow-sm">
                        <ChevronRight class="w-3 h-3 text-white" />
                      </div>
                    </div>
                  </button>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>

        <!-- CONTRATOS -->
        <div v-if="activeCategory === 'contratos'">
          <Card class="app-card-soft">
            <CardHeader class="border-b border-slate-200/20 pb-6 bg-paper-darker/50">
              <div class="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4 w-full">
                <div class="flex items-center gap-4">
                  <div class="w-12 h-12 rounded-[1.25rem] bg-slate-900 text-white flex items-center justify-center shadow-lg shadow-slate-900/20">
                    <FileText class="w-6 h-6" />
                  </div>
                  <div>
                    <CardTitle class="text-xl font-bold text-slate-800">Modelo de Contrato Terapêutico</CardTitle>
                    <CardDescription class="text-slate-600">Estas cláusulas serão apresentadas para aceite digital do paciente.</CardDescription>
                  </div>
                </div>
                <Button variant="neu" size="sm" class="rounded-full font-bold px-6 text-slate-800 hover:text-indigo-600 shadow-sm shrink-0" @click="generateDraft" :disabled="isDrafting">
                  <Sparkles class="w-4 h-4 text-indigo-500 mr-2" />
                  <span>{{ isDrafting ? 'Gerando...' : 'Pedir Draft à IA' }}</span>
                </Button>
              </div>
            </CardHeader>
            <CardContent class="p-8 space-y-6">
              <div class="grid grid-cols-1 gap-6">
                <div v-for="(section, idx) in settings.base_contract" :key="idx" class="group relative animate-fade-in-up" :style="{ animationDelay: `${idx * 50}ms` }">
                  <div class="border border-slate-200/40 rounded-[1.5rem] bg-white/40 overflow-hidden hover:shadow-md transition-all duration-300">
                    <div class="pb-3 flex flex-row items-center justify-between border-b border-slate-200/20 bg-paper-darker/30 px-6 py-4">
                      <div class="flex items-center gap-3 flex-1">
                        <FileText class="w-5 h-5 text-slate-400 shrink-0" />
                        <Input v-model="section.title" class="bg-transparent border-none p-0 h-auto font-bold text-base text-slate-800 focus-visible:ring-0 w-full" placeholder="Título da Seção (ex: Cláusula de Faltas)..." />
                      </div>
                      <Button variant="ghost" size="icon" class="h-9 w-9 text-slate-400 hover:text-red-500 hover:bg-red-50 rounded-full shrink-0 transition-colors ml-2" @click="removeSection(idx)">
                        <Trash2 class="w-4.5 h-4.5" />
                      </Button>
                    </div>
                    <div class="p-6">
                      <Textarea v-model="section.content" class="min-h-[160px] w-full bg-paper-darker/40 border border-slate-100 rounded-[1.25rem] resize-none text-slate-600 text-sm leading-relaxed p-5 focus:bg-white focus:ring-slate-300 transition-all focus:border-slate-200" placeholder="Escreva o conteúdo da cláusula aqui..." />
                    </div>
                  </div>
                </div>
                
                <button @click="addSection" class="w-full min-h-[120px] rounded-[2rem] border-2 border-dashed border-slate-200/80 hover:border-indigo-300 hover:bg-indigo-50/20 flex flex-col items-center justify-center gap-3 text-slate-400 hover:text-indigo-600 transition-all group cursor-pointer bg-white/10">
                  <div class="w-10 h-10 rounded-full bg-slate-900 text-white flex items-center justify-center shadow-md shadow-slate-900/10 group-hover:scale-110 transition-transform">
                    <Plus class="w-5 h-5" />
                  </div>
                  <span class="font-black text-[10px] uppercase tracking-widest text-slate-500 group-hover:text-indigo-600">Adicionar Nova Cláusula</span>
                </button>
              </div>
            </CardContent>
          </Card>
        </div>

        <!-- WHATSAPP -->
        <div v-if="activeCategory === 'whatsapp'" class="space-y-8">
          <WhatsappSettings />
          <WhatsAppNotificationToggles />
          <MessageTemplateEditor />
        </div>

      </main>
    </div>
  </div>
</template>

<style scoped>
.no-scrollbar::-webkit-scrollbar {
  display: none;
}
.no-scrollbar {
  -ms-overflow-style: none;
  scrollbar-width: none;
}
</style>
