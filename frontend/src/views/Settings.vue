<script setup lang="ts">
import { ref, onMounted, computed } from 'vue'
import { api } from '@/services/api'
import { useUIPreferences } from '@/composables/useUIPreferences'
import { usePerspective } from '@/composables/usePerspective'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Label } from '@/components/ui/label'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Textarea } from '@/components/ui/textarea'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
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
  ArrowRight,
  MousePointer2,
  FileEdit,
  Brain
} from 'lucide-vue-next'
import AvailabilityManager from '@/components/agenda/AvailabilityManager.vue'
import WhatsappSettings from '@/components/integrations/WhatsappSettings.vue'
import { toast } from '@/components/ui/sonner'


const { preferences, setParticles, setDepthEffect, setOrbStyle, setOrbPosition, setScreensaverEnabled, setScreensaverTimeout } = useUIPreferences()
const { perspective } = usePerspective()

// Active tab state
const activeCategory = ref('atendimento')

const categories = [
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

// Computed properties to safely access the ref values
const particlesEnabled = computed({
  get: () => preferences.value.enableParticles,
  set: (val) => setParticles(val)
})

const depthEnabled = computed({
  get: () => preferences.value.enableDepthEffect,
  set: (val) => setDepthEffect(val)
})

const screensaverEnabled = computed({
  get: () => preferences.value.enableScreensaver,
  set: (val) => setScreensaverEnabled(val)
})

const screensaverTimeout = computed({
  get: () => preferences.value.screensaverTimeout,
  set: (val) => setScreensaverTimeout(val)
})

const orbPosition = computed({
  get: () => preferences.value.orbPosition,
  set: (val: any) => setOrbPosition(val)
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
  cancellation_policy: 'Padrão: 24h de antecedência para cancelamento gratuito.',
  reminder_rules: [
    { type: 'whatsapp', timing: 24, unit: 'hours' },
    { type: 'whatsapp', timing: 1, unit: 'hours' }
  ],
  availability: {},
  ai_ui_permissions: {
    navigate: false,
    click: false,
    fill_form: false
  }
})
const isLoading = ref(true)
const isSaving = ref(false)
const isDrafting = ref(false)

const startHour = computed(() => {
  const start = settings.value.working_hours?.start
  if (!start || typeof start !== 'string') return 7
  const parts = start.split(':')
  return parseInt(parts[0] || '7')
})

const endHour = computed(() => {
  const end = settings.value.working_hours?.end
  if (!end || typeof end !== 'string') return 22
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

const handleSave = async () => {
  try {
    isSaving.value = true
    await api.post('/psychologists/settings', settings.value)
    toast.success('Configurações salvas com sucesso!')
  } catch (error) {
    console.error('Failed to save settings:', error)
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

const generateDraft = async () => {
  try {
    isDrafting.value = true
    const response: any = await api.post('/chat/', { 
      message: "Gere um modelo de contrato terapêutico básico dividido em seções. Foco em honorários, faltas e sigilo." 
    })
    settings.value.base_contract.push({ 
      title: 'Sugestão da IA', 
      content: response.response 
    })
  } catch (error) {
    console.error('Failed to draft contract:', error)
  } finally {
    isDrafting.value = false
  }
}

const resetOnboarding = async () => {
  if (!confirm('Deseja realmente reiniciar o setup inicial? Você será redirecionado para o onboarding.')) return

  try {
    await api.post('/psychologists/profile', { setup_completed: false })
    toast.success('Reiniciando onboarding...')
    // Force a hard reload to the onboarding page to ensure clean state
    window.location.href = '/onboarding'
  } catch (error) {
    console.error('Failed to reset onboarding:', error)
    toast.error('Erro ao resetar onboarding. Tente novamente.')
  }
}

const addReminder = () => {
  settings.value.reminder_rules.push({ type: 'whatsapp', timing: 24, unit: 'hours' })
}

const removeReminder = (index: number) => {
  settings.value.reminder_rules.splice(index, 1)
}

onMounted(fetchSettings)
</script>

<template>
  <div class="flex flex-col gap-6 w-full max-w-7xl mx-auto pb-12">
    <!-- Header -->
    <header class="animate-fade-in-up flex flex-col md:flex-row justify-between items-start md:items-end gap-4 px-4 md:px-0">
      <div>
        <div class="flex items-center gap-2 mb-1">
          <div class="w-8 h-8 rounded-lg bg-slate-900 text-white flex items-center justify-center">
            <SettingsIcon class="w-5 h-5" />
          </div>
          <h2 class="text-3xl font-bold text-slate-800 tracking-tight">Painel de Controle</h2>
        </div>
        <p class="text-slate-500 text-sm ml-10">Configure o comportamento e a estética do RorschApp.</p>
      </div>
      <Button @click="handleSave" :disabled="isSaving" variant="neu" class="rounded-2xl px-8 bg-slate-900 text-white h-12 shadow-lg hover:shadow-xl hover:-translate-y-0.5 active:scale-95 transition-all duration-300 w-full md:w-auto">
        <Save v-if="!isSaving" class="w-4 h-4 mr-2" />
        {{ isSaving ? 'Salvando...' : 'Salvar Alterações' }}
      </Button>
    </header>

    <div class="flex flex-col lg:flex-row gap-8 items-start">
      <!-- Sidebar Navigation -->
      <aside class="w-full lg:w-72 shrink-0 animate-fade-in-up delay-75">
        <nav class="flex lg:flex-col gap-2 p-1 bg-white/40 backdrop-blur-md rounded-[2rem] border border-white/60 shadow-sm overflow-x-auto lg:overflow-x-visible no-scrollbar">
          <button 
            v-for="cat in categories" 
            :key="cat.id"
            @click="activeCategory = cat.id"
            :class="[
              'flex items-center gap-3 px-4 py-3.5 rounded-2xl transition-all duration-300 text-left whitespace-nowrap lg:whitespace-normal',
              activeCategory === cat.id 
                ? 'bg-slate-900 text-white shadow-md shadow-slate-900/10 scale-[1.02]' 
                : 'text-slate-500 hover:bg-white/60 hover:text-slate-900'
            ]"
          >
            <component :is="cat.icon" :class="['w-5 h-5 shrink-0', activeCategory === cat.id ? 'text-white' : 'text-slate-400']" />
            <div class="flex flex-col">
              <span class="text-sm font-bold leading-none">{{ cat.name }}</span>
              <span class="hidden lg:block text-[10px] opacity-60 mt-0.5 leading-none">{{ cat.description }}</span>
            </div>
          </button>
        </nav>

        <div class="hidden lg:flex flex-col mt-6 p-6 rounded-[2rem] bg-indigo-50/50 border border-indigo-100/50">
          <div class="flex items-center gap-2 mb-2">
            <Zap class="w-4 h-4 text-indigo-600" />
            <span class="text-xs font-bold text-indigo-900 uppercase tracking-widest">Dica Rápida</span>
          </div>
          <p class="text-xs text-indigo-700/80 leading-relaxed">
            As configurações de interface são aplicadas instantaneamente em todos os seus dispositivos sincronizados.
          </p>
        </div>
      </aside>

      <!-- Content Area -->
      <main class="flex-1 w-full min-h-[500px] animate-fade-in-up delay-100">
        
        <!-- ATENDIMENTO -->
        <div v-if="activeCategory === 'atendimento'" class="space-y-6">
          <Card class="rounded-[2.5rem] border-none shadow-sm glass overflow-hidden flex flex-col hover:shadow-md transition-all duration-500">
            <CardHeader class="border-b border-slate-200/20 pb-6 bg-slate-50/30">
              <div class="flex items-center gap-4">
                <div class="w-12 h-12 rounded-2xl bg-orange-100 text-orange-600 flex items-center justify-center">
                  <Calendar class="w-6 h-6" />
                </div>
                <div>
                  <CardTitle class="text-xl font-bold text-slate-800">Horários de Trabalho</CardTitle>
                  <CardDescription class="text-slate-500">Defina o intervalo padrão para sua agenda.</CardDescription>
                </div>
              </div>
            </CardHeader>
            <CardContent class="p-8">
              <div class="grid grid-cols-1 sm:grid-cols-2 gap-6 max-w-md">
                <div class="grid gap-3">
                  <Label class="ml-1 text-slate-500 font-bold uppercase tracking-widest text-[10px]">Início do Expediente</Label>
                  <Input type="time" v-model="settings.working_hours.start" class="rounded-2xl bg-white/60 border border-slate-100 h-14 shadow-sm font-bold text-center text-lg focus:ring-slate-400" />
                </div>
                <div class="grid gap-3">
                  <Label class="ml-1 text-slate-500 font-bold uppercase tracking-widest text-[10px]">Fim do Expediente</Label>
                  <Input type="time" v-model="settings.working_hours.end" class="rounded-2xl bg-white/60 border border-slate-100 h-14 shadow-sm font-bold text-center text-lg focus:ring-slate-400" />
                </div>
              </div>
            </CardContent>
          </Card>

          <Card class="rounded-[2.5rem] border-none shadow-sm glass overflow-hidden flex flex-col hover:shadow-md transition-all duration-500">
            <CardHeader class="border-b border-slate-200/20 pb-6 bg-slate-50/30">
              <div class="flex items-center gap-4">
                <div class="w-12 h-12 rounded-2xl bg-indigo-100 text-indigo-600 flex items-center justify-center">
                  <Layout class="w-6 h-6" />
                </div>
                <div>
                  <CardTitle class="text-xl font-bold text-slate-800">Grade de Disponibilidade</CardTitle>
                  <CardDescription class="text-slate-500">Determine quais horários estão abertos para agendamento.</CardDescription>
                </div>
              </div>
            </CardHeader>
            <CardContent class="p-8">
              <AvailabilityManager 
                v-model="settings.availability" 
                :start-hour="startHour" 
                :end-hour="endHour"
              />
              <div class="mt-8 p-5 rounded-3xl bg-slate-50 border border-slate-100 flex gap-4 items-start">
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

          <Card class="rounded-[2.5rem] border-none shadow-sm glass overflow-hidden flex flex-col hover:shadow-md transition-all duration-500">
            <CardHeader class="border-b border-slate-200/20 pb-6 bg-slate-50/30">
              <div class="flex items-center gap-4">
                <div class="w-12 h-12 rounded-2xl bg-red-100 text-red-600 flex items-center justify-center">
                  <ShieldCheck class="w-6 h-6" />
                </div>
                <div>
                  <CardTitle class="text-xl font-bold text-slate-800">Política de Cancelamento</CardTitle>
                  <CardDescription class="text-slate-500">Defina as regras para cancelamentos e faltas.</CardDescription>
                </div>
              </div>
            </CardHeader>
            <CardContent class="p-8">
              <div class="grid gap-3">
                <Label class="ml-1 text-slate-500 font-bold uppercase tracking-widest text-[10px]">Texto da Política</Label>
                <Textarea v-model="settings.cancellation_policy" class="min-h-[100px] rounded-2xl bg-white/60 border border-slate-100 p-4 focus:ring-slate-400" placeholder="Ex: Cancelamentos com menos de 24h serão cobrados..." />
              </div>
            </CardContent>
          </Card>

          <Card class="rounded-[2.5rem] border-none shadow-sm glass overflow-hidden flex flex-col hover:shadow-md transition-all duration-500">
            <CardHeader class="border-b border-slate-200/20 pb-6 bg-slate-50/30">
              <div class="flex items-center gap-4">
                <div class="w-12 h-12 rounded-2xl bg-blue-100 text-blue-600 flex items-center justify-center">
                  <Bot class="w-6 h-6" />
                </div>
                <div>
                  <CardTitle class="text-xl font-bold text-slate-800">Lembretes Automáticos</CardTitle>
                  <CardDescription class="text-slate-500">Configure quando enviar avisos aos pacientes.</CardDescription>
                </div>
              </div>
            </CardHeader>
            <CardContent class="p-8 space-y-4">
              <div v-for="(rule, idx) in settings.reminder_rules" :key="idx" class="flex items-center gap-4 animate-fade-in-up">
                <div class="flex-1 grid grid-cols-2 gap-3">
                  <div class="flex items-center gap-2 bg-white/60 border border-slate-100 rounded-2xl px-4 h-12">
                    <span class="text-xs font-bold text-slate-400">ENVIAR</span>
                    <Input type="number" v-model.number="rule.timing" class="border-none bg-transparent h-8 w-16 text-center focus-visible:ring-0 font-bold" />
                    <Select v-model="rule.unit">
                      <SelectTrigger class="border-none bg-transparent h-8 w-24 focus:ring-0 font-bold text-xs uppercase">
                        <SelectValue />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="hours">Horas</SelectItem>
                        <SelectItem value="days">Dias</SelectItem>
                      </SelectContent>
                    </Select>
                  </div>
                  <div class="flex items-center bg-slate-100/50 rounded-2xl px-4 h-12 text-[10px] font-bold text-slate-500 uppercase tracking-widest">
                    Via WhatsApp
                  </div>
                </div>
                <Button variant="ghost" size="icon" class="text-slate-300 hover:text-red-500" @click="removeReminder(idx)">
                  <Trash2 class="w-4 h-4" />
                </Button>
              </div>
              <Button variant="outline" class="w-full rounded-2xl border-dashed border-slate-200 text-slate-400 hover:text-slate-600 hover:border-slate-400 h-12" @click="addReminder">
                <Plus class="w-4 h-4 mr-2" />
                Adicionar Lembrete
              </Button>
            </CardContent>
          </Card>
        </div>

        <!-- INTERFACE -->
        <div v-if="activeCategory === 'interface'" class="grid grid-cols-1 md:grid-cols-2 gap-6">
          <Card class="rounded-[2.5rem] border-none shadow-sm glass overflow-hidden flex flex-col hover:shadow-md transition-all duration-500">
            <CardHeader class="border-b border-slate-200/20 pb-6 bg-slate-50/30">
              <div class="w-12 h-12 rounded-2xl bg-indigo-100 text-indigo-600 flex items-center justify-center mb-4">
                <Palette class="w-6 h-6" />
              </div>
              <CardTitle class="text-xl font-bold text-slate-800">Efeitos Visuais & Screensaver</CardTitle>
              <CardDescription class="text-slate-500">Personalize a fidelidade e comportamento.</CardDescription>
            </CardHeader>
            <CardContent class="flex flex-col gap-4 pt-8 h-full">
              <label class="group flex items-center justify-between p-5 rounded-[2rem] bg-white/60 border border-slate-100 shadow-sm cursor-pointer hover:bg-white transition-all">
                <div class="flex flex-col gap-1">
                  <span class="font-bold text-slate-700 text-sm group-hover:text-slate-900 transition-colors">Magnetic Ferrofluid</span>
                  <span class="text-xs text-slate-400 leading-none">Efeito de partículas ao fundo</span>
                </div>
                <div class="relative">
                  <input type="checkbox" v-model="particlesEnabled" class="sr-only peer" />
                  <div class="w-12 h-7 bg-slate-200 peer-focus:outline-none rounded-full peer peer-checked:after:translate-x-full rtl:peer-checked:after:-translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[4px] after:start-[4px] after:bg-white after:rounded-full after:h-[20px] after:w-[20px] after:transition-all peer-checked:bg-slate-900"></div>
                </div>
              </label>

              <label class="group flex items-center justify-between p-5 rounded-[2rem] bg-white/60 border border-slate-100 shadow-sm cursor-pointer hover:bg-white transition-all">
                <div class="flex flex-col gap-1">
                  <span class="font-bold text-slate-700 text-sm group-hover:text-slate-900 transition-colors">Profundidade Interativa</span>
                  <span class="text-xs text-slate-400 leading-none">Blur e profundidade ao focar</span>
                </div>
                <div class="relative">
                  <input type="checkbox" v-model="depthEnabled" class="sr-only peer" />
                  <div class="w-12 h-7 bg-slate-200 peer-focus:outline-none rounded-full peer peer-checked:after:translate-x-full rtl:peer-checked:after:-translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[4px] after:start-[4px] after:bg-white after:rounded-full after:h-[20px] after:w-[20px] after:transition-all peer-checked:bg-slate-900"></div>
                </div>
              </label>

              <label class="group flex items-center justify-between p-5 rounded-[2rem] bg-white/60 border border-slate-100 shadow-sm cursor-pointer hover:bg-white transition-all">
                <div class="flex flex-col gap-1">
                  <span class="font-bold text-slate-700 text-sm group-hover:text-slate-900 transition-colors">Protetor de Tela (Screensaver)</span>
                  <span class="text-xs text-slate-400 leading-none">Ativar quando estiver inativo</span>
                </div>
                <div class="relative">
                  <input type="checkbox" v-model="screensaverEnabled" class="sr-only peer" />
                  <div class="w-12 h-7 bg-slate-200 peer-focus:outline-none rounded-full peer peer-checked:after:translate-x-full rtl:peer-checked:after:-translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[4px] after:start-[4px] after:bg-white after:rounded-full after:h-[20px] after:w-[20px] after:transition-all peer-checked:bg-slate-900"></div>
                </div>
              </label>

              <div v-if="screensaverEnabled" class="flex flex-col gap-3 p-5 rounded-[2rem] bg-slate-50/50 border border-slate-100">
                <div class="flex justify-between items-center">
                  <Label class="text-slate-500 font-bold uppercase tracking-widest text-[10px]">Tempo de Espera (segundos)</Label>
                  <span class="text-xs font-bold text-slate-900 font-ios">{{ screensaverTimeout }}s</span>
                </div>
                <div class="flex gap-4 items-center">
                  <input 
                    type="range" 
                    v-model.number="screensaverTimeout" 
                    min="10" 
                    max="300" 
                    step="10" 
                    class="flex-1 accent-slate-900"
                  />
                </div>
              </div>
              
              <div class="mt-auto p-4 rounded-3xl bg-amber-50 border border-amber-100/50 flex gap-3 items-center">
                <Zap class="w-4 h-4 text-amber-600" />
                <p class="text-[10px] text-amber-700 font-bold uppercase tracking-wider">Desative em dispositivos mais lentos</p>
              </div>

              <div class="mt-4 p-4 rounded-3xl bg-slate-900 border border-slate-800 flex flex-col gap-3">
                <div class="flex items-center gap-2">
                  <Zap class="w-4 h-4 text-amber-400" />
                  <span class="text-[10px] text-white font-bold uppercase tracking-wider">Opções de Desenvolvedor</span>
                </div>
                <Button @click="resetOnboarding" size="sm" variant="outline" class="w-full rounded-2xl border-slate-700 text-slate-300 hover:bg-white/10 hover:text-white transition-all text-xs h-10">
                  Reiniciar Setup Inicial (Onboarding)
                </Button>
              </div>
            </CardContent>
          </Card>

          <Card class="rounded-[2.5rem] border-none shadow-sm glass overflow-hidden flex flex-col hover:shadow-md transition-all duration-500">
            <CardHeader class="border-b border-slate-200/20 pb-6 bg-slate-100/30">
              <div class="w-12 h-12 rounded-2xl bg-slate-900 text-white flex items-center justify-center mb-4 shadow-lg shadow-slate-900/20">
                <Bot class="w-6 h-6" />
              </div>
              <CardTitle class="text-xl font-bold text-slate-800">Assistente Físico</CardTitle>
              <CardDescription class="text-slate-500">Presença visual da IA.</CardDescription>
            </CardHeader>
            <CardContent class="flex flex-col gap-6 pt-8">
              <div class="grid gap-3">
                <Label class="ml-1 text-slate-500 font-bold uppercase tracking-widest text-[10px]">Estilo Estético</Label>
                <Select v-model="orbStyle">
                  <SelectTrigger class="rounded-2xl bg-white border-slate-100 h-14 shadow-sm focus:ring-slate-200">
                    <SelectValue placeholder="Escolha o estilo" />
                  </SelectTrigger>
                  <SelectContent class="rounded-2xl border-slate-200 shadow-xl">
                    <SelectItem value="liquid">Liquid Ink (Orgânico)</SelectItem>
                    <SelectItem value="rorschach">Symmetric Rorschach (Simétrico)</SelectItem>
                    <SelectItem value="ferrofluid">Inkblot + Ferrofluid (Vibrante)</SelectItem>
                  </SelectContent>
                </Select>
              </div>

              <div class="grid gap-3">
                <Label class="ml-1 text-slate-500 font-bold uppercase tracking-widest text-[10px]">Posição na Interface</Label>
                <Select v-model="orbPosition">
                  <SelectTrigger class="rounded-2xl bg-white border-slate-100 h-14 shadow-sm focus:ring-slate-200">
                    <SelectValue placeholder="Escolha a posição" />
                  </SelectTrigger>
                  <SelectContent class="rounded-2xl border-slate-200 shadow-xl">
                    <SelectItem value="navbar">Barra de Navegação (Topo)</SelectItem>
                    <SelectItem value="bottom-right">Canto Inferior Direito</SelectItem>
                  </SelectContent>
                </Select>
              </div>
            </CardContent>
          </Card>
        </div>

        <!-- IA -->
        <div v-if="activeCategory === 'ia'">
          <Card class="rounded-[2.5rem] border-none shadow-sm glass overflow-hidden flex flex-col hover:shadow-md transition-all duration-500 max-w-2xl">
            <CardHeader class="border-b border-slate-200/20 pb-8 bg-slate-50/30">
              <div class="w-14 h-14 rounded-2xl bg-emerald-100 text-emerald-600 flex items-center justify-center mb-6">
                <Wand2 class="w-8 h-8" />
              </div>
              <CardTitle class="text-2xl font-bold text-slate-800">Motor de Inteligência</CardTitle>
              <CardDescription class="text-slate-500 text-base">Selecione o cérebro que processa suas solicitações.</CardDescription>
            </CardHeader>
            <CardContent class="p-8 space-y-8">
              <div class="grid gap-4">
                <Label for="model" class="ml-1 text-slate-500 font-bold uppercase tracking-widest text-[10px]">Modelo de Linguagem (LLM)</Label>
                <div class="grid grid-cols-1 gap-3">
                  <button 
                    v-for="model in [
                      { id: 'gpt-4o-mini', name: 'OpenAI GPT-4o Mini', desc: 'Rápido e eficiente para tarefas simples.', icon: Zap },
                      { id: 'gpt-4o', name: 'OpenAI GPT-4o', desc: 'Máximo raciocínio e precisão clínica.', icon: Sparkles },
                      { id: 'deepseek-chat', name: 'DeepSeek V3', desc: 'Excelente custo-benefício e velocidade.', icon: Bot }
                    ]"
                    :key="model.id"
                    @click="settings.ai_model = model.id"
                    :class="[
                      'flex items-start gap-4 p-5 rounded-3xl text-left border transition-all duration-300',
                      settings.ai_model === model.id 
                        ? 'bg-slate-900 border-slate-900 shadow-lg' 
                        : 'bg-white/60 border-slate-100 hover:border-slate-300 hover:bg-white'
                    ]"
                  >
                    <div :class="['w-10 h-10 rounded-xl flex items-center justify-center shrink-0', settings.ai_model === model.id ? 'bg-white/10 text-white' : 'bg-slate-100 text-slate-400']">
                      <component :is="model.icon" class="w-5 h-5" />
                    </div>
                    <div>
                      <p :class="['font-bold text-sm', settings.ai_model === model.id ? 'text-white' : 'text-slate-800']">{{ model.name }}</p>
                      <p :class="['text-xs mt-0.5', settings.ai_model === model.id ? 'text-slate-400' : 'text-slate-500']">{{ model.desc }}</p>
                    </div>
                    <div v-if="settings.ai_model === model.id" class="ml-auto">
                      <div class="w-5 h-5 rounded-full bg-emerald-500 flex items-center justify-center">
                        <ChevronRight class="w-3 h-3 text-white" />
                      </div>
                    </div>
                  </button>
                </div>
              </div>

              <!-- AI UI Permissions Section -->
              <div class="pt-8 border-t border-slate-100">
                <div class="flex items-center gap-3 mb-6">
                  <ShieldCheck class="w-6 h-6 text-emerald-600" />
                  <div>
                    <h4 class="text-lg font-bold text-slate-800">Privacidade & Autonomia</h4>
                    <p class="text-sm text-slate-500">Controle o que a IA pode fazer na sua interface (LGPD).</p>
                  </div>
                </div>

                <div class="grid gap-4">
                  <label v-for="perm in [
                    { id: 'navigate', label: 'Navegação Assistida', desc: 'Permitir que a IA mude de página por você.', icon: ArrowRight },
                    { id: 'click', label: 'Cliques Automáticos', desc: 'Permitir que a IA clique em botões e filtros.', icon: MousePointer2 },
                    { id: 'fill_form', label: 'Preenchimento de Formulários', desc: 'Permitir que a IA preencha cadastros e evoluções.', icon: FileEdit }
                  ]" :key="perm.id" 
                  class="group flex items-center justify-between p-5 rounded-[2rem] bg-white/60 border border-slate-100 shadow-sm cursor-pointer hover:bg-white transition-all">
                    <div class="flex items-center gap-4">
                      <div class="w-10 h-10 rounded-xl bg-slate-50 flex items-center justify-center text-slate-400 group-hover:text-slate-900 transition-colors">
                        <component :is="perm.icon" class="w-5 h-5" />
                      </div>
                      <div class="flex flex-col">
                        <span class="font-bold text-slate-700 text-sm group-hover:text-slate-900 transition-colors">{{ perm.label }}</span>
                        <span class="text-[10px] text-slate-400 leading-none">{{ perm.desc }}</span>
                      </div>
                    </div>
                    <div class="relative">
                      <input type="checkbox" v-model="settings.ai_ui_permissions[perm.id as keyof typeof settings.ai_ui_permissions]" class="sr-only peer" />
                      <div class="w-12 h-7 bg-slate-200 peer-focus:outline-none rounded-full peer peer-checked:after:translate-x-full rtl:peer-checked:after:-translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[4px] after:start-[4px] after:bg-white after:rounded-full after:h-[20px] after:w-[20px] after:transition-all peer-checked:bg-emerald-500"></div>
                    </div>
                  </label>
                </div>

                <div class="mt-6 p-4 rounded-3xl bg-blue-50 border border-blue-100/50 flex gap-3 items-center">
                  <ShieldCheck class="w-4 h-4 text-blue-600 shrink-0" />
                  <p class="text-[10px] text-blue-700 font-medium">
                    Suas preferências de privacidade são salvas criptografadas e nunca compartilhadas para treinamento de modelos públicos.
                  </p>
                </div>

                <div class="mt-8 pt-8 border-t border-slate-100" v-if="perspective === 'owner'">
                  <div class="bg-gradient-to-br from-slate-900 to-indigo-900 rounded-[2.5rem] p-8 text-white relative overflow-hidden group">
                    <div class="absolute -top-10 -right-10 w-40 h-40 bg-white/5 blur-3xl rounded-full group-hover:bg-white/10 transition-all duration-700"></div>
                    <div class="relative z-10">
                      <div class="flex items-center gap-3 mb-4">
                        <Brain class="w-6 h-6 text-indigo-400" />
                        <h4 class="text-xl font-bold">Curadoria de Inteligência</h4>
                      </div>
                      <p class="text-slate-300 text-sm mb-6 leading-relaxed">
                        Como dono do sistema, você pode visualizar todos os feedbacks dos usuários e refinar pessoalmente o que a IA aprendeu de forma autônoma.
                      </p>
                      <Button 
                        @click="$router.push('/curator')"
                        class="bg-white text-slate-900 hover:bg-indigo-50 border-none rounded-2xl h-12 px-8 font-bold gap-2 shadow-xl shadow-indigo-500/20 active:scale-95 transition-all"
                      >
                        Abri Painel de Curadoria
                        <ArrowRight class="w-4 h-4" />
                      </Button>
                    </div>
                  </div>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>

        <!-- CONTRATOS -->
        <div v-if="activeCategory === 'contratos'" class="space-y-6">
          <header class="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4 px-2">
            <div>
              <h3 class="text-xl font-bold text-slate-800">Modelo de Contrato Terapêutico</h3>
              <p class="text-sm text-slate-500">Estas cláusulas serão apresentadas para aceite digital do paciente.</p>
            </div>
            <Button variant="outline" size="sm" class="rounded-full gap-2 bg-white border-slate-200 shadow-sm h-11 px-6 hover:scale-105 active:scale-95 transition-all text-indigo-600 font-bold border-2" @click="generateDraft" :disabled="isDrafting">
              <Sparkles class="w-4 h-4 shrink-0" />
              <span>{{ isDrafting ? 'Gerando...' : 'Pedir Draft à IA' }}</span>
            </Button>
          </header>

          <div class="grid grid-cols-1 gap-6">
            <div v-for="(section, idx) in settings.base_contract" :key="idx" class="group relative animate-fade-in-up" :style="{ animationDelay: `${idx * 50}ms` }">
               <Card class="rounded-[2.5rem] border-none shadow-sm glass overflow-hidden hover:shadow-md transition-all duration-300">
                 <CardHeader class="pb-2 flex flex-row items-center justify-between">
                    <Input v-model="section.title" class="bg-transparent border-none p-0 h-auto font-bold text-lg text-slate-800 focus-visible:ring-0 w-full" placeholder="Título da Seção..." />
                    <Button variant="ghost" size="icon" class="h-10 w-10 text-slate-300 hover:text-red-500 hover:bg-red-50 rounded-full shrink-0" @click="removeSection(idx)">
                       <Trash2 class="w-5 h-5" />
                    </Button>
                 </CardHeader>
                 <CardContent class="pb-6">
                   <Textarea v-model="section.content" class="min-h-[160px] bg-white/50 border border-slate-100 rounded-[1.5rem] resize-none text-slate-600 text-sm leading-relaxed p-6 focus:ring-slate-300 transition-all" placeholder="Escreva o conteúdo da cláusula aqui..." />
                 </CardContent>
               </Card>
            </div>
            
            <button @click="addSection" class="w-full min-h-[120px] rounded-[2.5rem] border-2 border-dashed border-slate-200 hover:border-slate-400 hover:bg-white/60 flex flex-col items-center justify-center gap-3 text-slate-400 transition-all group">
              <div class="w-12 h-12 rounded-full border-2 border-dashed border-slate-200 flex items-center justify-center group-hover:bg-slate-100 group-hover:border-slate-400 transition-all">
                <Plus class="w-6 h-6 " />
              </div>
              <span class="font-bold text-xs uppercase tracking-widest group-hover:text-slate-600">Adicionar Nova Seção</span>
            </button>
          </div>
        </div>

        <!-- WHATSAPP -->
        <div v-if="activeCategory === 'whatsapp'">
          <WhatsappSettings />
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
