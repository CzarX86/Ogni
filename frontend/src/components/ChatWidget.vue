<script setup lang="ts">
import { ref, nextTick, computed, watch } from 'vue'
import { useRoute } from 'vue-router'
import { api } from '../services/api'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Sheet, SheetContent, SheetHeader, SheetTitle, SheetTrigger } from '@/components/ui/sheet'
import { Spinner } from '@/components/ui/spinner'
import { MessageCircle, Send, Mic, MessageSquare, Phone, Mail, Sparkles, ExternalLink, X } from 'lucide-vue-next'
import { useAssistant } from '../composables/useAssistant'
import { useUIPreferences } from '../composables/useUIPreferences'
import AssistantOrb from '@/components/ui/AssistantOrb.vue'
import { toast } from '@/components/ui/sonner'

const { preferences } = useUIPreferences()
const props = defineProps<{
  screensaverActive?: boolean
}>()
const { state: assistantState, setThinking, setSpeaking, setIdle, setListening, setSuccess, setError } = useAssistant()
const route = useRoute()
const isOpen = ref(false)
const activeChannel = ref<'ai' | 'whatsapp' | 'email'>('ai')

// AI Chat State
const message = ref('')
const messages = ref<{role: 'user' | 'assistant', content: string}[]>([])
const isLoading = ref(false)
const isListening = ref(false)
const chatContainer = ref<HTMLElement | null>(null)
const floatingOrbRef = ref<InstanceType<typeof AssistantOrb> | null>(null)

// WhatsApp State (Simulated)
const whatsappTemplates = [
  { id: 1, title: 'Confirmar Sessão', text: 'Olá! Gostaria de confirmar nossa sessão para amanhã. Tudo certo?' },
  { id: 2, title: 'Boas-vindas', text: 'Olá! Seja bem-vindo(a) à RorschApp. Como posso ajudar hoje?' },
  { id: 3, title: 'Aviso de Atraso', text: 'Olá! Tive um pequeno imprevisto e vou atrasar 5 minutos. Pode ser?' }
]

const pageContext = computed(() => {
  const path = route.path
  if (path === '/') return 'Agenda/Calendário'
  if (path.startsWith('/patients/')) return 'Detalhes do Paciente'
  if (path === '/patients') return 'Lista de Pacientes'
  if (path === '/finance') return 'Financeiro'
  return 'Navegação Geral'
})

const scrollToBottom = async () => {
  await nextTick()
  if (chatContainer.value) {
    chatContainer.value.scrollTop = chatContainer.value.scrollHeight
  }
}

const startListening = () => {
  if (!('webkitSpeechRecognition' in window)) {
    toast.error('Seu navegador não suporta reconhecimento de voz.')
    return
  }
  const recognition = new (window as any).webkitSpeechRecognition()
  recognition.lang = 'pt-BR'
  recognition.onstart = () => { 
    isListening.value = true 
    setListening()
  }
  recognition.onresult = (event: any) => { message.value = event.results[0][0].transcript }
  recognition.onerror = () => { 
    isListening.value = false 
    setIdle()
  }
  recognition.onend = () => { 
    isListening.value = false 
    setIdle()
  }
  recognition.start()
}

const sendMessage = async () => {
  if (!message.value.trim() || isLoading.value) return
  const userMsg = message.value
  messages.value.push({ role: 'user', content: userMsg })
  message.value = ''
  isLoading.value = true
  setThinking()
  scrollToBottom()
  try {
    const response: any = await api.post('/chat/', { 
      message: userMsg,
      context: { page: pageContext.value, path: route.path }
    })
    messages.value.push({ role: 'assistant', content: response.response })
    setSpeaking(response.response)
    setSuccess() 
  } catch (error) {
    messages.value.push({ role: 'assistant', content: 'Erro ao processar mensagem.' })
    setError()
  } finally {
    isLoading.value = false
    scrollToBottom()
  }
}

const copyToClipboard = (text: string) => {
  navigator.clipboard.writeText(text)
  toast.success('Texto copiado com sucesso!')
}

const openWhatsApp = (text: string = '') => {
  const url = `https://wa.me/?text=${encodeURIComponent(text)}`
  window.open(url, '_blank')
}

const showOrbTrigger = computed(() => preferences.value.orbPosition === 'bottom-right')

// Watch for chat panel closing to re-sync hover state
watch(isOpen, (newVal, oldVal) => {
  if (oldVal === true && newVal === false) {
    // Panel just closed, give transition time then check hover
    setTimeout(() => {
      floatingOrbRef.value?.checkHoverState()
    }, 100)
  }
})
</script>

<template>
  <Sheet v-model:open="isOpen">
    <!-- Trigger container -->
    <div v-if="showOrbTrigger" 
         :class="['fixed bottom-20 right-4 z-[200] transition-all duration-500 ease-out', 
                  (isOpen || screensaverActive) ? 'opacity-0 translate-y-10 pointer-events-none' : 'opacity-100 translate-y-0 pointer-events-auto']">
      <div class="group relative pointer-events-auto">
        <SheetTrigger asChild>
          <AssistantOrb 
            ref="floatingOrbRef"
            :size="64" 
            :state="assistantState" 
            :audio-reactive="true" 
            class="shadow-none border-none" 
          />
        </SheetTrigger>
        <span class="absolute -top-1 -right-1 flex h-4 w-4 pointer-events-none">
          <span class="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75"></span>
          <span class="relative inline-flex rounded-full h-4 w-4 bg-emerald-500 border-2 border-white"></span>
        </span>
      </div>
    </div>
    
    <SheetTrigger asChild v-else-if="!isOpen">
      <Button 
        variant="neu"
        class="fixed bottom-20 right-4 h-14 w-14 rounded-full bg-slate-900 border-none flex items-center justify-center z-40 animate-subtle-float hover:scale-110 active:scale-95 shadow-[0_8px_32px_rgba(0,0,0,0.3)]"
      >
        <MessageCircle class="w-7 h-7 text-white" />
        <span class="absolute -top-1 -right-1 flex h-4 w-4">
          <span class="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75"></span>
          <span class="relative inline-flex rounded-full h-4 w-4 bg-emerald-500 border-2 border-white"></span>
        </span>
      </Button>
    </SheetTrigger>

    <SheetContent
 side="right" class="w-full sm:max-w-[450px] p-0 flex flex-col border-none glass shadow-[-20px_0_50px_rgba(0,0,0,0.1)] [&>button]:hidden">
      <!-- Header with Tabs -->
      <SheetHeader class="p-4 bg-slate-900 text-white shrink-0">
        <SheetTitle class="text-white flex items-center justify-between w-full">
           <div class="flex items-center gap-3">
             <AssistantOrb :size="40" :state="assistantState" :audio-reactive="true" class="rounded-full relative z-[150] pointer-events-auto" />
             <span>Comunicação</span>
           </div>
           <Button variant="ghost" size="icon" class="text-white/60 hover:text-white hover:bg-white/10 rounded-full" @click="isOpen = false">
             <X class="w-5 h-5" />
           </Button>
        </SheetTitle>
        <div class="flex bg-white/10 p-1 rounded-full mt-4">
          <button 
            type="button"
            @click="activeChannel = 'ai'"
            :class="['flex-1 flex items-center justify-center gap-2 py-1.5 rounded-full text-xs font-semibold transition-all', activeChannel === 'ai' ? 'bg-white text-slate-900 shadow-sm' : 'text-white/60 hover:text-white']"
          >
            <Sparkles class="w-3.5 h-3.5" /> IA
          </button>
          <button 
            type="button"
            @click="activeChannel = 'whatsapp'"
            :class="['flex-1 flex items-center justify-center gap-2 py-1.5 rounded-full text-xs font-semibold transition-all', activeChannel === 'whatsapp' ? 'bg-white text-slate-900 shadow-sm' : 'text-white/60 hover:text-white']"
          >
            <Phone class="w-3.5 h-3.5" /> WhatsApp
          </button>
          <button 
            type="button"
            @click="activeChannel = 'email'"
            :class="['flex-1 flex items-center justify-center gap-2 py-1.5 rounded-full text-xs font-semibold transition-all', activeChannel === 'email' ? 'bg-white text-slate-900 shadow-sm' : 'text-white/60 hover:text-white']"
          >
            <Mail class="w-3.5 h-3.5" /> Email
          </button>
        </div>
      </SheetHeader>

      <!-- Channel Content -->
      <div class="flex-1 flex flex-col overflow-hidden bg-slate-50/30">
        
        <!-- AI CHANNEL -->
        <div v-show="activeChannel === 'ai'" class="flex-1 flex flex-col h-full overflow-hidden">
          <div class="p-3 bg-white/80 backdrop-blur-sm border-b border-slate-100/50 flex items-center justify-between shrink-0">
            <div class="flex items-center gap-2">
              <span class="w-2 h-2 rounded-full bg-emerald-500 animate-pulse"></span>
              <span class="text-[10px] font-bold text-slate-400 uppercase tracking-wider">Secretária Online</span>
            </div>
            <span class="text-[10px] text-slate-400">{{ pageContext }}</span>
          </div>
          
          <div ref="chatContainer" class="flex-1 p-4 overflow-y-auto space-y-4">
            <div v-if="messages.length === 0" class="text-center py-12 flex flex-col items-center gap-3">
              <div class="w-16 h-16 rounded-full bg-slate-100 flex items-center justify-center text-slate-400">
                <MessageSquare class="w-8 h-8" />
              </div>
              <div>
                <p class="text-sm font-semibold text-slate-600">Como posso ajudar hoje?</p>
                <p class="text-[10px] text-slate-400 max-w-[200px] mt-1 mx-auto">Posso verificar sua agenda, consultar detalhes de pacientes ou preencher evoluções.</p>
              </div>
            </div>
            
            <div v-for="(msg, idx) in messages" :key="idx" :class="['flex', msg.role === 'user' ? 'justify-end' : 'justify-start']">
              <div :class="['max-w-[85%] rounded-2xl px-4 py-2.5 text-sm shadow-sm', msg.role === 'user' ? 'bg-slate-900 text-white rounded-tr-none' : 'bg-white text-slate-700 border border-slate-100 rounded-tl-none']">
                {{ msg.content }}
              </div>
            </div>
            <div v-if="isLoading" class="flex justify-start">
              <div class="bg-white px-4 py-3 rounded-2xl border border-slate-100 flex gap-1 animate-pulse">
                <span class="w-1.5 h-1.5 rounded-full bg-slate-300"></span>
                <span class="w-1.5 h-1.5 rounded-full bg-slate-300"></span>
                <span class="w-1.5 h-1.5 rounded-full bg-slate-300"></span>
              </div>
            </div>
          </div>

          <div class="p-4 bg-white border-t border-slate-100 pb-safe shrink-0">
            <form @submit.prevent="sendMessage" class="relative">
              <Input v-model="message" placeholder="Pergunte qualquer coisa..." class="pr-24 rounded-2xl h-12 bg-slate-50 border-none focus:ring-slate-900/10" />
              <div class="absolute right-1.5 top-1.5 flex gap-1.5">
                <Button type="button" @click="startListening" size="icon" :class="['h-9 w-9 rounded-xl transition-all', isListening ? 'bg-red-500 animate-pulse' : 'bg-white text-slate-400 hover:text-slate-900 shadow-sm border border-slate-100']"><Mic class="w-4 h-4" /></Button>
                <Button type="submit" :disabled="isLoading || !message" size="icon" class="h-9 w-9 rounded-xl bg-slate-900 shadow-lg shadow-slate-900/20">
                  <Spinner v-if="isLoading" class="w-4 h-4 text-white" />
                  <Send v-else class="w-4 h-4 text-white" />
                </Button>
              </div>
            </form>
          </div>
        </div>

        <!-- WHATSAPP CHANNEL -->
        <div v-show="activeChannel === 'whatsapp'" class="flex-1 p-6 space-y-6 overflow-y-auto">
          <div class="space-y-2">
            <h4 class="text-sm font-bold text-slate-800">Mensagens Rápidas</h4>
            <p class="text-[10px] text-slate-400 uppercase font-bold tracking-widest">Templates de Atendimento</p>
          </div>
          <div class="grid gap-3">
            <div v-for="template in whatsappTemplates" :key="template.id" class="p-4 rounded-3xl bg-white/80 backdrop-blur-sm border-none neu-flat hover:neu-convex hover:-translate-y-1 transition-all duration-300 group">
              <div class="flex justify-between items-start mb-2">
                <span class="text-xs font-bold text-slate-700">{{ template.title }}</span>
                <div class="flex gap-1 opacity-0 group-hover:opacity-100 transition-opacity">
                   <Button variant="ghost" size="icon" class="h-7 w-7 rounded-full" @click="copyToClipboard(template.text)"><ExternalLink class="w-3 h-3" /></Button>
                </div>
              </div>
              <p class="text-xs text-slate-500 mb-4 line-clamp-2 italic">"{{ template.text }}"</p>
              <Button class="w-full rounded-2xl bg-emerald-500 hover:bg-emerald-600 gap-2 h-10 text-xs font-bold" @click="openWhatsApp(template.text)">
                <Phone class="w-3.5 h-3.5 text-white" /> Enviar no WhatsApp
              </Button>
            </div>
          </div>
          <div class="pt-6 border-t border-slate-100">
            <Button variant="outline" class="w-full rounded-2xl gap-2 h-12 border-slate-200 text-slate-600 font-bold" @click="openWhatsApp()">
              Chat Livre com WhatsApp
            </Button>
          </div>
        </div>

        <!-- EMAIL CHANNEL -->
        <div v-show="activeChannel === 'email'" class="flex-1 p-6 flex flex-col items-center justify-center text-center space-y-4">
           <div class="w-20 h-20 rounded-full bg-blue-50 flex items-center justify-center text-blue-500">
             <Mail class="w-10 h-10" />
           </div>
           <div>
             <h4 class="text-lg font-bold text-slate-800">Gestão de Email</h4>
             <p class="text-sm text-slate-500 max-w-[250px] mt-1">Integração para envio de recibos e agendamentos via email em desenvolvimento.</p>
           </div>
           <Button variant="outline" class="rounded-full px-8">Ver Histórico de Envios</Button>
        </div>

      </div>
    </SheetContent>
  </Sheet>
</template>

<style scoped>
.pb-safe { padding-bottom: max(0.75rem, env(safe-area-inset-bottom)); }
</style>
