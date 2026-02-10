<script setup lang="ts">
import { ref, nextTick, computed, watch } from 'vue'
import { useRoute } from 'vue-router'
import { api } from '@/services/api'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Sheet, SheetContent, SheetHeader, SheetTitle, SheetTrigger } from '@/components/ui/sheet'
import { Spinner } from '@/components/ui/spinner'
import { MessageCircle, Send, Mic, MessageSquare, Phone, Mail, Sparkles, ExternalLink, X, ThumbsUp, ThumbsDown } from 'lucide-vue-next'
import { useAssistant } from '@/composables/useAssistant'
import { useUIPreferences } from '@/composables/useUIPreferences'
import AssistantOrb from '@/components/assistant/orb/AssistantOrb.vue'
import { toast } from '@/components/ui/sonner'
import { useDOMScout } from '@/composables/useDOMScout'
import { useAIDispatcher } from '@/composables/useAIDispatcher'
import AIAuthorizationModal from '@/components/assistant/AIAuthorizationModal.vue'

const { getSemanticContext } = useDOMScout()
const { dispatchAction, showAuthModal, pendingAction, resolvePendingAction, initializePermissions } = useAIDispatcher()

const { preferences } = useUIPreferences()
const props = defineProps<{
  screensaverActive?: boolean
}>()
const { state: assistantState, setSpeaking, setIdle, setListening, setSuccess, setError, setAnalyzing } = useAssistant()
const route = useRoute()
const isOpen = ref(false)
const activeChannel = ref<'ai' | 'whatsapp' | 'email'>('ai')

// AI Chat State
const message = ref('')
const messages = ref<{id?: string, role: 'user' | 'assistant', content: string, feedback?: 'like' | 'dislike'}[]>([])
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
  setAnalyzing()
  scrollToBottom()
  try {
    const response: any = await api.post('/chat/', { 
      message: userMsg,
      context: { 
        page: pageContext.value, 
        path: route.path,
        dom_context: getSemanticContext()
      }
    })
    messages.value.push({ 
      id: response.message_id || Math.random().toString(36).substring(7),
      role: 'assistant', 
      content: response.response 
    })
    
    // Process UI Actions
    if (response.actions && response.actions.length > 0) {
      for (const action of response.actions) {
        await dispatchAction(action)
      }
    }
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

const submitFeedback = async (msgIdx: number, rating: 'like' | 'dislike') => {
  const msg = messages.value[msgIdx]
  if (!msg || !msg.id || msg.role !== 'assistant') return
  
  try {
    // Optimistic update
    msg.feedback = rating
    
    await api.post('/feedback/', {
      message_id: msg.id,
      content: msg.content,
      rating: rating,
      tenant_id: 'default_tenant', // TODO: Get from auth context
      path: route.path
    })
    
    if (rating === 'like') {
      toast.success('Obrigado pelo feedback!')
    } else {
      toast.info('Feedback recebido. Vou aprender com isso!')
    }
  } catch (e) {
    console.error('Failed to submit feedback:', e)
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
// Initial fetch for AI permissions
watch(isOpen, async (val) => {
  if (val) {
    try {
      const settings = await api.get('/psychologists/settings')
      if (settings?.ai_ui_permissions) {
        initializePermissions(settings.ai_ui_permissions)
      }
    } catch (e) {
      console.error('Failed to fetch AI permissions:', e)
    }
  }
})
</script>

<template>
  <Sheet v-model:open="isOpen">
    <!-- Trigger container -->
    <div v-if="showOrbTrigger" 
         :class="['fixed bottom-20 right-4 z-[200] transition-all duration-700 cubic-bezier(0.16, 1, 0.3, 1)', 
                  (isOpen || screensaverActive) ? 'opacity-0 translate-y-20 pointer-events-none scale-0' : 'opacity-100 translate-y-0 pointer-events-auto scale-100']">
      <div class="group relative pointer-events-auto">
        <SheetTrigger asChild>
          <AssistantOrb 
            ref="floatingOrbRef"
            :size="72" 
            :state="assistantState" 
            :audio-reactive="true" 
            class="shadow-[0_0_50px_rgba(16,185,129,0.2)] border-none hover:shadow-[0_0_80px_rgba(16,185,129,0.4)] transition-shadow duration-500" 
          />
        </SheetTrigger>
        <div class="absolute -top-1 -right-1 flex h-5 w-5 pointer-events-none">
          <span class="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75"></span>
          <span class="relative inline-flex rounded-full h-5 w-5 bg-emerald-500 border-2 border-white/20 shadow-[0_0_10px_rgba(16,185,129,0.5)]"></span>
        </div>
        
        <!-- Premium Tooltip -->
        <div class="absolute bottom-full right-0 mb-4 opacity-0 group-hover:opacity-100 translate-y-2 group-hover:translate-y-0 transition-all duration-300 pointer-events-none">
          <div class="px-3 py-1.5 rounded-xl glass-dark text-[10px] font-bold text-emerald-400 uppercase tracking-widest whitespace-nowrap shadow-2xl border border-emerald-500/20">
            Falar com Assistente
          </div>
        </div>
      </div>
    </div>
    
    <SheetTrigger asChild v-else-if="!isOpen">
      <Button 
        variant="neu"
        class="fixed bottom-20 right-4 h-16 w-16 rounded-full bg-slate-900 border-none flex items-center justify-center z-40 animate-subtle-float hover:scale-110 active:scale-95 shadow-[0_20px_50px_rgba(0,0,0,0.4)] transition-all duration-500 overflow-hidden group"
      >
        <div class="absolute inset-0 bg-gradient-to-tr from-emerald-500/20 to-transparent opacity-0 group-hover:opacity-100 transition-opacity"></div>
        <MessageCircle class="w-8 h-8 text-white relative z-10" />
        <span class="absolute -top-1 -right-1 flex h-5 w-5">
          <span class="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75"></span>
          <span class="relative inline-flex rounded-full h-5 w-5 bg-emerald-500 border-2 border-slate-900 shadow-[0_0_10px_rgba(16,185,129,0.5)]"></span>
        </span>
      </Button>
    </SheetTrigger>

    <SheetContent
      side="right" 
      class="w-full sm:max-w-[480px] p-0 flex flex-col border-none glass-dark shadow-[-40px_0_80px_rgba(0,0,0,0.5)] [&>button]:hidden overflow-hidden"
    >
      <AIAuthorizationModal 
        :open="showAuthModal" 
        :action-type="pendingAction?.type || ''" 
        @authorize="resolvePendingAction"
        @cancel="showAuthModal = false"
      />

      <!-- Premium Background Effects -->
      <div class="absolute inset-0 pointer-events-none overflow-hidden opacity-40">
        <div class="absolute -top-[10%] -right-[10%] w-[60%] h-[40%] bg-emerald-500/10 blur-[120px] rounded-full"></div>
        <div class="absolute bottom-[20%] -left-[10%] w-[50%] h-[30%] bg-blue-500/10 blur-[100px] rounded-full"></div>
      </div>

      <!-- Header with Tabs -->
      <SheetHeader class="p-6 shrink-0 relative z-10">
        <SheetTitle class="text-white flex items-center justify-between w-full">
           <div class="flex items-center gap-4">
             <div class="relative">
               <AssistantOrb :size="48" :state="assistantState" :audio-reactive="true" class="rounded-full pointer-events-auto" />
               <div v-if="isLoading" class="absolute -inset-1 rounded-full border border-emerald-500/30 animate-spin-slow"></div>
             </div>
             <div>
               <h3 class="text-lg font-bold tracking-tight bg-gradient-to-r from-white to-white/60 bg-clip-text text-transparent">Clinic AI</h3>
               <div class="flex items-center gap-2">
                 <span class="w-1.5 h-1.5 rounded-full bg-emerald-500 animate-pulse"></span>
                 <span class="text-[10px] font-bold text-emerald-500/80 uppercase tracking-widest">Ativo</span>
               </div>
             </div>
           </div>
           <Button variant="ghost" size="icon" class="text-white/40 hover:text-white hover:bg-white/5 rounded-full transition-colors" @click="isOpen = false">
             <X class="w-5 h-5" />
           </Button>
        </SheetTitle>

        <!-- Premium Tabs -->
        <div class="flex bg-white/5 p-1 rounded-2xl mt-8 border border-white/5">
          <button 
            v-for="tab in [{id: 'ai', icon: Sparkles, label: 'Assistente'}, {id: 'whatsapp', icon: Phone, label: 'WhatsApp'}, {id: 'email', icon: Mail, label: 'Email'}]"
            :key="tab.id"
            type="button"
            @click="activeChannel = tab.id as any"
            :class="['flex-1 flex items-center justify-center gap-2 py-2.5 rounded-xl text-[10px] font-bold uppercase tracking-wider transition-all duration-400', 
                     activeChannel === tab.id ? 'bg-white/10 text-white border border-white/10 shadow-lg' : 'text-white/40 hover:text-white/60']"
          >
            <component :is="tab.icon" class="w-3.5 h-3.5" :class="activeChannel === tab.id ? 'text-emerald-400' : ''" />
            {{ tab.label }}
          </button>
        </div>
      </SheetHeader>

      <!-- Channel Content -->
      <div class="flex-1 flex flex-col overflow-hidden relative z-10">
        
        <!-- AI CHANNEL -->
        <div v-show="activeChannel === 'ai'" class="flex-1 flex flex-col h-full overflow-hidden">
          <div class="px-6 py-2 flex items-center justify-between shrink-0 mb-2">
            <span class="text-[10px] font-bold text-white/30 uppercase tracking-widest">{{ pageContext }}</span>
            <span class="text-[10px] text-white/20 italic">High-Tech Environment</span>
          </div>
          
          <div ref="chatContainer" class="flex-1 p-6 overflow-y-auto space-y-6 scrollbar-hide">
            <div v-if="messages.length === 0" class="text-center py-20 flex flex-col items-center gap-6">
              <div class="w-20 h-20 rounded-3xl bg-white/5 border border-white/10 flex items-center justify-center text-white/10 relative group">
                <div class="absolute inset-0 bg-emerald-500/5 blur-2xl opacity-0 group-hover:opacity-100 transition-opacity"></div>
                <MessageSquare class="w-10 h-10 relative z-10" />
              </div>
              <div class="space-y-2">
                <p class="text-lg font-semibold text-white/90">Olá! Como posso ser útil?</p>
                <p class="text-xs text-white/40 max-w-[240px] mt-1 mx-auto leading-relaxed">
                  Consulte pacientes, verifique sua agenda ou preencha evoluções com linguagem natural.
                </p>
              </div>
            </div>
            
            <div v-for="(msg, idx) in messages" :key="idx" :class="['flex', msg.role === 'user' ? 'justify-end' : 'justify-start']" class="animate-fade-in-up">
              <div :class="[
                'max-w-[85%] rounded-[24px] px-5 py-3.5 text-sm transition-all duration-300', 
                msg.role === 'user' 
                  ? 'bg-gradient-to-br from-indigo-600 to-violet-700 text-white rounded-tr-none shadow-[0_10px_30px_rgba(79,70,229,0.3)] border border-white/10' 
                  : 'bg-white/5 text-white/90 border border-white/10 rounded-tl-none backdrop-blur-md shadow-xl'
              ]">
                <div class="leading-relaxed">{{ msg.content }}</div>
                <div class="mt-2 pt-2 border-t border-white/5 flex items-center justify-between" v-if="msg.role === 'assistant'">
                  <div class="flex items-center gap-2">
                    <button 
                      @click="submitFeedback(idx, 'like')"
                      :class="['p-1 rounded-md transition-colors', msg.feedback === 'like' ? 'text-emerald-400 bg-emerald-400/10' : 'text-white/20 hover:text-white/40']"
                    >
                      <ThumbsUp class="w-3 h-3" />
                    </button>
                    <button 
                      @click="submitFeedback(idx, 'dislike')"
                      :class="['p-1 rounded-md transition-colors', msg.feedback === 'dislike' ? 'text-red-400 bg-red-400/10' : 'text-white/20 hover:text-white/40']"
                    >
                      <ThumbsDown class="w-3 h-3" />
                    </button>
                  </div>
                  <div class="text-[9px] opacity-30">Assistente</div>
                </div>
                <div v-else class="text-[9px] mt-1.5 opacity-30 flex justify-end">Você</div>
              </div>
            </div>

            <div v-if="isLoading" class="flex justify-start animate-fade-in-up">
              <div class="bg-white/5 px-6 py-4 rounded-[24px] rounded-tl-none border border-white/10 flex gap-2">
                <span class="w-1.5 h-1.5 rounded-full bg-emerald-500 animate-bounce [animation-delay:-0.3s]"></span>
                <span class="w-1.5 h-1.5 rounded-full bg-emerald-500 animate-bounce [animation-delay:-0.15s]"></span>
                <span class="w-1.5 h-1.5 rounded-full bg-emerald-500 animate-bounce"></span>
              </div>
            </div>
          </div>

          <!-- Input Area -->
          <div class="p-6 pb-10 relative">
            <form @submit.prevent="sendMessage" class="relative group">
              <!-- Animated Border Gradient -->
              <div class="absolute -inset-0.5 bg-gradient-to-r from-emerald-500/20 via-blue-500/20 to-emerald-500/20 rounded-[24px] blur opacity-0 group-focus-within:opacity-100 transition duration-1000"></div>
              
              <div class="relative bg-slate-900/80 border border-slate-700/50 rounded-[24px] p-1.5 flex items-center gap-2 backdrop-blur-xl group-focus-within:border-emerald-500/50 transition-all shadow-2xl">
                <Input 
                  v-model="message" 
                  placeholder="Comande sua clínica..." 
                  class="flex-1 bg-transparent border-none focus-visible:ring-0 text-white placeholder:text-slate-400 h-11 px-4 text-xs font-medium" 
                />
                
                <div class="flex items-center gap-1.5">
                  <Button 
                    type="button" 
                    @click="startListening" 
                    variant="ghost" 
                    size="icon" 
                    :class="['h-10 w-10 rounded-2xl transition-all duration-300', 
                             isListening ? 'bg-red-500/20 text-red-500 animate-pulse' : 'text-white/30 hover:text-white/60 hover:bg-white/5']"
                  >
                    <Mic class="w-4 h-4" />
                  </Button>
                  
                  <Button 
                    type="submit" 
                    :disabled="isLoading || !message" 
                    size="icon" 
                    class="h-10 w-10 rounded-2xl bg-white text-slate-900 hover:bg-emerald-400 hover:text-slate-900 transition-all duration-300 shadow-[0_10px_20px_rgba(255,255,255,0.1)] active:scale-90 disabled:opacity-20"
                  >
                    <Spinner v-if="isLoading" class="w-4 h-4" />
                    <Send v-else class="w-4 h-4" />
                  </Button>
                </div>
              </div>
            </form>
          </div>
        </div>

        <!-- WHATSAPP CHANNEL -->
        <div v-show="activeChannel === 'whatsapp'" class="flex-1 p-8 space-y-8 overflow-y-auto scrollbar-hide">
          <div class="space-y-3">
            <h4 class="text-xl font-bold text-white tracking-tight">Atalhos WhatsApp</h4>
            <p class="text-[10px] text-emerald-500 uppercase font-black tracking-[0.2em] opacity-80">Smart Templates</p>
          </div>
          
          <div class="grid gap-5">
            <div v-for="template in whatsappTemplates" :key="template.id" 
                 class="p-6 rounded-[32px] bg-white/5 border border-white/10 hover:bg-white/[0.08] hover:-translate-y-2 transition-all duration-500 group relative overflow-hidden">
              <div class="absolute inset-0 bg-gradient-to-br from-emerald-500/5 to-transparent opacity-0 group-hover:opacity-100 transition-opacity"></div>
              
              <div class="flex justify-between items-start mb-4 relative z-10">
                <span class="text-xs font-black text-white/90 uppercase tracking-widest">{{ template.title }}</span>
                <Button variant="ghost" size="icon" class="h-8 w-8 rounded-full text-white/20 hover:text-white/60 hover:bg-white/5" @click="copyToClipboard(template.text)">
                  <ExternalLink class="w-4 h-4" />
                </Button>
              </div>
              
              <p class="text-xs text-white/50 mb-6 leading-relaxed italic relative z-10">"{{ template.text }}"</p>
              
              <Button 
                class="w-full rounded-2xl bg-emerald-500 hover:bg-emerald-400 text-slate-900 gap-3 h-12 text-[10px] font-black uppercase tracking-widest relative z-10 shadow-lg shadow-emerald-500/20 active:scale-95 transition-all" 
                @click="openWhatsApp(template.text)"
              >
                <Phone class="w-4 h-4" /> Enviar Agora
              </Button>
            </div>
          </div>
          
          <div class="pt-8 border-t border-white/5">
            <Button variant="outline" class="w-full rounded-2xl gap-3 h-14 border-white/10 text-white/60 hover:text-white hover:bg-white/5 font-bold text-xs" @click="openWhatsApp()">
              Chat Livre com WhatsApp
            </Button>
          </div>
        </div>

        <!-- EMAIL CHANNEL -->
        <div v-show="activeChannel === 'email'" class="flex-1 p-8 flex flex-col items-center justify-center text-center space-y-8">
           <div class="relative">
             <div class="w-24 h-24 rounded-[40px] bg-white/5 border border-white/10 flex items-center justify-center text-emerald-500 shadow-2xl relative z-10">
               <Mail class="w-10 h-10" />
             </div>
             <div class="absolute -inset-4 bg-emerald-500/10 blur-[40px] rounded-full"></div>
           </div>
           <div class="space-y-2">
             <h4 class="text-xl font-bold text-white tracking-tight">Gestão de Email</h4>
             <p class="text-xs text-white/40 max-w-[260px] mx-auto leading-relaxed">
               Integração para envio automático de recibos, faturas e lembretes de sessão.
             </p>
           </div>
           <div class="inline-flex items-center px-4 py-2 rounded-full bg-emerald-500/10 border border-emerald-500/20 text-[10px] font-bold text-emerald-400 uppercase tracking-widest animate-pulse">
             In Development
           </div>
           <Button variant="outline" class="rounded-2xl px-10 h-12 border-white/10 text-white/40 hover:text-white/80 transition-all">Ver Histórico</Button>
        </div>

      </div>
    </SheetContent>
  </Sheet>
</template>

<style scoped>
.pb-safe { padding-bottom: max(1.5rem, env(safe-area-inset-bottom)); }

.glass-dark {
  background: rgba(10, 10, 12, 0.85);
  backdrop-filter: blur(40px) saturate(150%);
  -webkit-backdrop-filter: blur(40px) saturate(150%);
  border-left: 1px solid rgba(255, 255, 255, 0.08);
}

.scrollbar-hide::-webkit-scrollbar {
  display: none;
}
.scrollbar-hide {
  -ms-overflow-style: none;
  scrollbar-width: none;
}

@keyframes spin-slow {
  from { transform: rotate(0deg); }
  to { transform: rotate(360deg); }
}
.animate-spin-slow {
  animation: spin-slow 8s linear infinite;
}

@keyframes fade-in-up {
  from {
    opacity: 0;
    transform: translateY(20px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}
.animate-fade-in-up {
  animation: fade-in-up 0.6s cubic-bezier(0.16, 1, 0.3, 1) forwards;
}
</style>
