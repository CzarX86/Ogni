<script setup lang="ts">
import { ref, computed } from 'vue'
import { useRouter } from 'vue-router'
import { 
  MessageSquare, 
  Wallet, 
  FileText, 
  Calendar, 
  Check, 
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  ArrowRight,
  Star,
  Settings,
  TrendingUp,
  Zap
} from 'lucide-vue-next'
import MagneticParticles from '@/components/assistant/visuals/MagneticParticles.vue'
import AssistantOrbRorschach from '@/components/assistant/orb/AssistantOrbRorschach.vue'

const router = useRouter()

// --- Phase 2: Magnetic Effect Logic ---
const handleMagneticMove = (e: MouseEvent, el: HTMLElement) => {
  const rect = el.getBoundingClientRect()
  const centerX = rect.left + rect.width / 2
  const centerY = rect.top + rect.height / 2
  const distanceX = e.clientX - centerX
  const distanceY = e.clientY - centerY
  
  // Strength of the magnetic pull
  const strength = 0.3
  el.style.transform = `translate(${distanceX * strength}px, ${distanceY * strength}px)`
}

const handleMagneticLeave = (el: HTMLElement) => {
  el.style.transform = 'translate(0, 0)'
}

// --- Phase 2: PRICING TOGGLE ---
const isYearly = ref(false)
const plans = computed(() => [
  {
    name: 'Essência',
    price: '0',
    description: 'O essencial para iniciar sua prática clínica.',
    features: [
      'Gestão de até 20 pacientes',
      'Agenda simples',
      'Prontuário básico'
    ],
    buttonText: 'Começar Grátis',
    highlight: false
  },
  {
    name: 'Jornada',
    price: isYearly.value ? '71' : '89',
    description: 'Para psicólogos em pleno crescimento.',
    features: [
      'Secretária IA Completa',
      'Pacientes ilimitados',
      'Financeiro Automatizado',
      'Prontuário Criptografado'
    ],
    buttonText: 'Escolher Jornada',
    highlight: true,
    badge: isYearly.value ? '20% OFF' : 'Mais Popular'
  },
  {
    name: 'Plenitude',
    price: isYearly.value ? '199' : '249',
    description: 'Gestão completa para clínicas expandidas.',
    features: [
      'Tudo do Jornada',
      'Multi-usuários',
      'API Personalizada',
      'Suporte 24/7 Prioritário'
    ],
    buttonText: 'Falar com Vendas',
    highlight: false
  }
])

// --- Phase 2: INTERACTIVE AI DEMO ---
const chatMessages = ref([
  { id: 1, text: 'Olá! Gostaria de agendar uma consulta com a Dra. Mariana.', sender: 'patient' },
  { id: 2, text: 'Olá! Consultando a agenda... A Dra. Mariana tem disponibilidade amanhã às 14h ou 16h. Algum desses horários funciona?', sender: 'ai' },
  { id: 3, text: 'Às 14h está ótimo!', sender: 'patient' },
  { id: 4, text: 'Confirmando... Consulta agendada para amanhã, 07/02 às 14:00. Deseja que eu envie o link de pré-cadastro?', sender: 'ai' }
])

// --- Phase 2: HOW IT WORKS ---
const steps = [
  {
    title: 'Conecte',
    description: 'Vincule seu WhatsApp e importe sua agenda atual em segundos.',
    icon: Zap
  },
  {
    title: 'Configure',
    description: 'Defina suas regras de atendimento e deixe a IA aprender seu estilo.',
    icon: Settings
  },
  {
    title: 'Evolua',
    description: 'Acompanhe o crescimento da sua clínica com relatórios automáticos.',
    icon: TrendingUp
  }
]

// --- Phase 2: TESTIMONIALS ---
const testimonials = [
  {
    name: 'Dra. Ana Paula',
    role: 'Psicóloga Clínica',
    content: 'A PsicoSecretary economiza pelo menos 5 horas da minha semana. A IA é assustadoramente gentil e eficiente.',
    avatar: 'https://api.dicebear.com/7.x/avataaars/svg?seed=Ana'
  },
  {
    name: 'Dr. Ricardo M.',
    role: 'Terapeuta Cognitivo',
    content: 'O melhor investimento que fiz no meu consultório este ano. Tudo centralizado e muito intuitivo.',
    avatar: 'https://api.dicebear.com/7.x/avataaars/svg?seed=Ricardo'
  }
]

const featuresList = [
  {
    title: 'Secretária IA',
    description: 'Agendamento e respostas automáticas via WhatsApp. Nunca perca um paciente por demora na resposta.',
    icon: MessageSquare,
    color: 'bg-blue-100/50 text-blue-600'
  },
  {
    title: 'Financeiro Simplificado',
    description: 'Controle total de pagamentos, emissão de faturas e lembretes automáticos de cobrança.',
    icon: Wallet,
    color: 'bg-emerald-100/50 text-emerald-600'
  },
  {
    title: 'Prontuário Digital',
    description: 'Notas criptografadas, organizadas e acessíveis de qualquer lugar. Segurança máxima para seus dados.',
    icon: FileText,
    color: 'bg-purple-100/50 text-purple-600'
  },
  {
    title: 'Agenda Inteligente',
    description: 'Calendário otimizado que aprende sua rotina e evita conflitos, integrando com Google e Outlook.',
    icon: Calendar,
    color: 'bg-orange-100/50 text-orange-600'
  }
]

const faqs = ref([
  {
    question: 'A IA realmente responde meus pacientes sozinha?',
    answer: 'Sim! Nossa IA é treinada para entender as necessidades dos seus pacientes e realizar agendamentos baseados na sua disponibilidade, tirando dúvidas frequentes e confirmando consultas.',
    open: false
  },
  {
    question: 'Meus dados e dos meus pacientes estão seguros?',
    answer: 'Com certeza. Utilizamos criptografia de ponta a ponta e seguimos rigorosamente as normas da LGPD, garantindo que apenas você tenha acesso aos prontuários e informações sensíveis.',
    open: false
  },
  {
    question: 'Posso cancelar minha assinatura a qualquer momento?',
    answer: 'Sim, não temos fidelidade. Você pode cancelar ou mudar de plano quando desejar, sem multas ou complicações.',
    open: false
  }
])

const toggleFaq = (index: number) => {
  if (faqs.value[index]) {
    faqs.value[index]!.open = !faqs.value[index]!.open
  }
}

const navigateToLogin = () => router.push('/login')
</script>

<template>
  <div class="min-h-screen bg-paper text-slate-900 selection:bg-paper-darker selection:text-slate-900 relative">
    
    <!-- Background Particles -->
    <MagneticParticles />

    <!-- Navbar -->
    <nav class="sticky top-0 z-50 glass mx-auto mt-4 max-w-7xl rounded-full px-6 py-3 flex items-center justify-between transition-all duration-300">
      <div class="flex items-center gap-2">
        <div class="w-8 h-8 bg-slate-900 rounded-lg flex items-center justify-center">
          <span class="text-white font-black text-xl italic">P</span>
        </div>
        <span class="font-black text-xl tracking-tight">Psico<span class="text-slate-500">Secretary</span></span>
      </div>
      
      <div class="hidden md:flex items-center gap-8 text-sm font-medium text-slate-600">
        <a href="#features" class="hover:text-slate-900 transition-colors">Recursos</a>
        <a href="#how-it-works" class="hover:text-slate-900 transition-colors">Como Funciona</a>
        <a href="#pricing" class="hover:text-slate-900 transition-colors">Preços</a>
        <a href="#faq" class="hover:text-slate-900 transition-colors">FAQ</a>
      </div>

      <button 
        @click="navigateToLogin"
        @mousemove="handleMagneticMove($event, $event.currentTarget as HTMLElement)"
        @mouseleave="handleMagneticLeave($event.currentTarget as HTMLElement)"
        class="neu-flat px-6 py-2 rounded-full text-sm font-bold tap-bounce hover:bg-slate-900 hover:text-white transition-all duration-300"
      >
        Entrar
      </button>
    </nav>

    <!-- Hero Section (Split Layout) -->
    <header class="max-w-7xl mx-auto px-6 pt-12 md:pt-24 pb-32 flex flex-col-reverse md:flex-row items-center gap-12 md:gap-24 relative z-10">
      
      <!-- Left: Content -->
      <div class="flex-1 text-center md:text-left animate-fade-in-up">
        <div class="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-slate-900/5 border border-slate-900/10 mb-8 backdrop-blur-sm">
          <span class="w-2 h-2 rounded-full bg-emerald-500 animate-pulse"></span>
          <span class="text-xs font-bold uppercase tracking-wider text-slate-700">Nova era da Psicologia</span>
        </div>
        
        <h1 class="text-5xl md:text-7xl font-black tracking-tight mb-8 leading-[1.1] text-slate-900">
          Sua clínica no <span class="italic text-slate-500">piloto automático</span>.
        </h1>
        
        <p class="text-lg md:text-xl text-slate-600 mb-10 leading-relaxed max-w-xl mx-auto md:mx-0">
          Conheça a <strong>Rorschach</strong>, a IA que gerencia sua agenda, financeiro e prontuários para você focar apenas nos seus pacientes.
        </p>

        <div class="flex flex-col sm:flex-row items-center md:items-start gap-4">
          <button 
            @click="navigateToLogin"
            @mousemove="handleMagneticMove($event, $event.currentTarget as HTMLElement)"
            @mouseleave="handleMagneticLeave($event.currentTarget as HTMLElement)"
            class="neu-convex px-8 py-4 rounded-2xl text-lg font-black flex items-center gap-2 group tap-bounce transition-all duration-300 bg-paper hover:bg-white"
          >
            Começar Grátis
            <ArrowRight class="w-5 h-5 group-hover:translate-x-1 transition-transform" />
          </button>
          
          <button class="px-8 py-4 rounded-2xl text-lg font-bold text-slate-600 hover:text-slate-900 transition-colors flex items-center gap-3">
             <div class="w-10 h-10 rounded-full bg-white flex items-center justify-center shadow-sm">
               <div class="w-0 h-0 border-t-4 border-t-transparent border-l-8 border-l-slate-900 border-b-4 border-b-transparent ml-1"></div>
             </div>
             Ver em ação
          </button>
        </div>
      </div>

      <!-- Right: Rorschach Orb Showcase -->
      <div class="w-72 h-72 md:w-[28rem] md:h-[28rem] flex-shrink-0 relative animate-fade-in-up" style="animation-delay: 0.2s">
        <!-- Decorative Rings -->
        <div class="absolute inset-0 border-2 border-slate-900/5 rounded-full scale-110 animate-[spin_60s_linear_infinite]"></div>
        <div class="absolute inset-0 border border-slate-900/10 rounded-full scale-125 border-dashed animate-[spin_40s_linear_infinite_reverse]"></div>
        
        <!-- The Orb -->
        <div class="w-full h-full relative z-10 flex items-center justify-center">
           <AssistantOrbRorschach size="100%" state="idle" :audioReactive="true" />
        </div>

        <!-- Floating Labels -->
        <div class="absolute -right-8 top-20 bg-white/80 backdrop-blur px-4 py-2 rounded-xl shadow-lg border border-white/50 animate-bounce cursor-default md:block hidden" style="animation-duration: 3s">
          <span class="text-xs font-bold text-slate-700">👋 Oi, sou a Rorschach!</span>
        </div>
        <div class="absolute -left-4 bottom-20 bg-white/80 backdrop-blur px-4 py-2 rounded-xl shadow-lg border border-white/50 animate-bounce cursor-default md:block hidden" style="animation-delay: 1.5s; animation-duration: 4s">
          <span class="text-xs font-bold text-slate-700">Agenda Otimizada ✅</span>
        </div>
      </div>

    </header>

    <!-- Phase 2: How It Works -->
    <section id="how-it-works" class="max-w-7xl mx-auto px-6 py-24 border-y border-slate-100 bg-white/30 backdrop-blur-sm rounded-[3rem]">
      <div class="text-center mb-20">
        <h2 class="text-3xl md:text-4xl font-black tracking-tight mb-4">Simples como deve ser</h2>
        <p class="text-slate-500">Três passos para a transformação da sua rotina.</p>
      </div>
      <div class="grid grid-cols-1 md:grid-cols-3 gap-12">
        <div v-for="(step, i) in steps" :key="i" class="text-center animate-fade-in-up" :style="{ animationDelay: `${i * 150}ms` }">
          <div class="w-16 h-16 bg-white neu-flat rounded-2xl flex items-center justify-center mx-auto mb-6 text-slate-900">
            <component :is="step.icon" class="w-8 h-8" />
          </div>
          <h3 class="text-xl font-black mb-2">{{ step.title }}</h3>
          <p class="text-slate-500 text-sm leading-relaxed">{{ step.description }}</p>
        </div>
      </div>
    </section>

    <!-- Bento Grid Features -->
    <section id="features" class="max-w-7xl mx-auto px-6 py-32">
      <div class="text-center mb-16">
        <h2 class="text-3xl md:text-4xl font-black tracking-tight mb-4">Tudo em um só lugar</h2>
        <p class="text-slate-500">Desenvolvido para simplificar cada etapa do seu atendimento clínico.</p>
      </div>

      <div class="grid grid-cols-1 md:grid-cols-12 gap-6">
        <!-- Secretária IA + DEMO -->
        <div class="md:col-span-8 bg-paper-darker rounded-[2.5rem] p-8 md:p-12 neu-flat flex flex-col md:flex-row justify-between overflow-hidden relative group transition-all duration-500 hover:scale-[1.01]">
          <div class="flex-1 z-10">
            <!-- Replacing icon with mini Rorschach Orb -->
            <div class="mb-6">
               <AssistantOrbRorschach :size="48" state="listening" />
            </div>
            <h3 class="text-2xl font-black mb-4">{{ featuresList[0]!.title }}</h3>
            <p class="text-slate-500 max-w-sm leading-relaxed mb-8">
              Conheça a **Rorschach**, nossa secretária IA que cuida dos seus agendamentos com a mesma empatia que você.
            </p>
            <div class="flex items-center gap-2 text-sm font-bold text-slate-900 transition-all group-hover:gap-4 cursor-pointer">
              Ver demonstração completa <ArrowRight class="w-4 h-4" />
            </div>
          </div>
          
          <!-- Phase 2: Interactive Chat Demo -->
          <div class="flex-1 mt-8 md:mt-0 max-w-md w-full bg-white/50 backdrop-blur rounded-[2rem] p-4 shadow-inner border border-white relative z-10 h-64 md:h-auto overflow-hidden">
             <div class="flex items-center gap-2 mb-4 p-2 bg-paper/50 rounded-xl">
               <!-- Orb in chat simulator -->
               <AssistantOrbRorschach :size="24" state="speaking" />
               <span class="text-xs font-bold text-slate-600">Rorschach AI Assistant</span>
             </div>
             <div class="space-y-3 overflow-y-auto max-h-[80%] pr-2">
                <div 
                  v-for="msg in chatMessages" 
                  :key="msg.id" 
                  :class="msg.sender === 'ai' ? 'bg-orange-50 text-slate-800' : 'bg-white text-slate-900 self-end ml-auto'"
                  class="p-3 rounded-2xl text-xs max-w-[85%] shadow-sm leading-tight animate-fade-in-up relative overflow-hidden"
                >
                  <!-- Visual cue for AI message -->
                  <div v-if="msg.sender === 'ai'" class="absolute left-0 top-0 bottom-0 w-1 bg-slate-900/10"></div>
                  {{ msg.text }}
                </div>
             </div>
          </div>

          <!-- Decorative element -->
          <div class="absolute -right-8 -bottom-8 w-48 h-48 bg-slate-200/50 rounded-full blur-3xl group-hover:scale-125 transition-transform duration-700"></div>
        </div>

        <!-- Financeiro -->
        <div 
          @mousemove="handleMagneticMove($event, $event.currentTarget as HTMLElement)"
          @mouseleave="handleMagneticLeave($event.currentTarget as HTMLElement)"
          class="md:col-span-4 bg-paper-darker rounded-[2.5rem] p-8 neu-flat flex flex-col justify-between transition-all duration-300"
        >
          <div :class="featuresList[1]!.color" class="w-12 h-12 rounded-2xl flex items-center justify-center mb-6">
            <component :is="featuresList[1]!.icon" class="w-6 h-6" />
          </div>
          <div>
            <h3 class="text-xl font-black mb-2">{{ featuresList[1]!.title }}</h3>
            <p class="text-slate-500 text-sm leading-relaxed">
              {{ featuresList[1]!.description }}
            </p>
          </div>
        </div>

        <!-- Prontuário -->
        <div 
          @mousemove="handleMagneticMove($event, $event.currentTarget as HTMLElement)"
          @mouseleave="handleMagneticLeave($event.currentTarget as HTMLElement)"
          class="md:col-span-4 bg-paper-darker rounded-[2.5rem] p-8 neu-flat flex flex-col justify-between transition-all duration-300"
        >
          <div :class="featuresList[2]!.color" class="w-12 h-12 rounded-2xl flex items-center justify-center mb-6">
            <component :is="featuresList[2]!.icon" class="w-6 h-6" />
          </div>
          <div>
            <h3 class="text-xl font-black mb-2">{{ featuresList[2]!.title }}</h3>
            <p class="text-slate-500 text-sm leading-relaxed">
              {{ featuresList[2]!.description }}
            </p>
          </div>
        </div>

        <!-- Agenda -->
        <div class="md:col-span-8 bg-paper-darker rounded-[2.5rem] p-8 md:p-12 neu-flat flex flex-col md:flex-row items-center gap-8 overflow-hidden group hover:scale-[1.01] transition-all duration-500">
          <div class="flex-1">
            <div :class="featuresList[3]!.color" class="w-12 h-12 rounded-2xl flex items-center justify-center mb-6">
              <component :is="featuresList[3]!.icon" class="w-6 h-6" />
            </div>
            <h3 class="text-2xl font-black mb-4">{{ featuresList[3]!.title }}</h3>
            <p class="text-slate-500 max-sm leading-relaxed">
              {{ featuresList[3]!.description }}
            </p>
          </div>
          <div class="flex-1 w-full h-48 md:h-full bg-paper rounded-2xl border-4 border-paper shadow-inner flex items-center justify-center overflow-hidden">
             <div class="p-6 w-full space-y-4">
               <div v-for="i in 3" :key="i" class="flex gap-4 items-center">
                 <div class="w-12 text-[10px] font-black text-slate-300">0{{i+8}}:00</div>
                 <div class="h-10 bg-paper-darker rounded-xl flex-1 animate-pulse" :style="{animationDelay: `${i*200}ms`}"></div>
               </div>
               <div class="flex gap-4 items-center">
                 <div class="w-12 text-[10px] font-black text-slate-300">11:00</div>
                 <div class="h-12 bg-orange-100 rounded-xl flex-1 border-l-4 border-orange-400 p-2 flex items-center gap-2">
                   <div class="w-6 h-6 bg-orange-200 rounded-full"></div>
                   <div class="h-2 w-20 bg-orange-300 rounded"></div>
                 </div>
               </div>
             </div>
          </div>
        </div>
      </div>
    </section>

    <!-- Phase 2: Testimonials -->
    <section class="max-w-7xl mx-auto px-6 py-24 mb-12">
      <div class="grid grid-cols-1 md:grid-cols-2 gap-8">
        <div v-for="(test, i) in testimonials" :key="i" class="p-8 rounded-[2.5rem] bg-paper-darker/30 backdrop-blur-sm neu-flat group">
           <div class="flex gap-1 mb-6">
             <Star v-for="s in 5" :key="s" class="w-4 h-4 fill-emerald-500 text-emerald-500" />
           </div>
           <p class="text-lg italic text-slate-700 mb-8 leading-relaxed">"{{ test.content }}"</p>
           <div class="flex items-center gap-4">
              <img :src="test.avatar" class="w-12 h-12 rounded-full border-2 border-white shadow-sm" />
              <div>
                <span class="block font-black text-slate-900">{{ test.name }}</span>
                <span class="text-sm text-slate-500">{{ test.role }}</span>
              </div>
           </div>
        </div>
      </div>
    </section>

    <!-- Pricing Section -->
    <section id="pricing" class="max-w-7xl mx-auto px-6 py-32 bg-paper-darker/50 rounded-[3rem] relative z-10">
      <div class="text-center mb-16">
        <h2 class="text-3xl md:text-4xl font-black tracking-tight mb-6">Planos que acompanham você</h2>
        
        <!-- Toggle Phase 2 -->
        <div class="flex items-center justify-center gap-4 mb-8">
          <span :class="!isYearly ? 'text-slate-900' : 'text-slate-400'" class="text-sm font-bold">Mensal</span>
          <button 
            @click="isYearly = !isYearly"
            class="w-14 h-7 bg-paper rounded-full relative p-1 neu-pressed transition-all duration-300"
          >
            <div 
              class="w-5 h-5 bg-slate-900 rounded-full transition-all duration-300 transform"
              :class="isYearly ? 'translate-x-7' : 'translate-x-0'"
            ></div>
          </button>
          <span :class="isYearly ? 'text-slate-900' : 'text-slate-400'" class="text-sm font-bold">Anual</span>
          <span class="bg-emerald-100 text-emerald-600 text-[10px] font-black px-2 py-0.5 rounded-full">20% OFF</span>
        </div>
      </div>

      <div class="grid grid-cols-1 md:grid-cols-3 gap-8 px-4">
        <div 
          v-for="plan in plans" 
          :key="plan.name"
          class="relative p-8 rounded-[2rem] transition-all duration-500 flex flex-col group"
          :class="plan.highlight ? 'bg-white shadow-2xl scale-105 z-10' : 'bg-paper neu-flat hover:-translate-y-2'"
        >
          <div v-if="plan.highlight" class="absolute -top-4 left-1/2 -translate-x-1/2 bg-slate-900 text-white text-[10px] font-black uppercase tracking-widest px-4 py-1 rounded-full">
            {{ plan.badge }}
          </div>

          <div class="mb-8">
            <h3 class="text-xl font-black mb-2">{{ plan.name }}</h3>
            <p class="text-slate-500 text-sm">{{ plan.description }}</p>
          </div>

          <div class="mb-8">
            <span class="text-4xl font-black tracking-tighter text-slate-900">R$ {{ plan.price }}</span>
            <span class="text-slate-500">/mês</span>
          </div>

          <ul class="space-y-4 mb-12 flex-1">
            <li v-for="feat in plan.features" :key="feat" class="flex items-start gap-3 text-sm text-slate-600">
              <CheckCircle2 v-if="plan.highlight" class="w-5 h-5 text-emerald-500 shrink-0" />
              <Check v-else class="w-5 h-5 text-slate-400 shrink-0" />
              {{ feat }}
            </li>
          </ul>

          <button 
            @click="navigateToLogin"
            @mousemove="plan.highlight ? handleMagneticMove($event, $event.currentTarget as HTMLElement) : null"
            @mouseleave="plan.highlight ? handleMagneticLeave($event.currentTarget as HTMLElement) : null"
            class="w-full py-4 rounded-2xl font-black transition-all tap-bounce duration-300"
            :class="plan.highlight ? 'bg-slate-900 text-white shadow-xl hover:shadow-2xl' : 'neu-flat hover:bg-slate-50'"
          >
            {{ plan.buttonText }}
          </button>
        </div>
      </div>
    </section>

    <!-- FAQ Section -->
    <section id="faq" class="max-w-3xl mx-auto px-6 py-32">
      <h2 class="text-3xl font-black tracking-tight mb-12 text-center text-slate-900">Perguntas Frequentes</h2>
      <div class="space-y-4">
        <div 
          v-for="(faq, index) in faqs" 
          :key="index"
          class="neu-flat rounded-2xl overflow-hidden transition-all duration-300"
        >
          <button 
            @click="toggleFaq(index)"
            class="w-full p-6 text-left flex items-center justify-between font-bold text-slate-700 hover:text-slate-900 transition-colors"
          >
            {{ faq.question }}
            <component :is="faq.open ? ChevronUp : ChevronDown" class="w-5 h-5 text-slate-400" />
          </button>
          <div 
            v-show="faq.open"
            class="px-6 pb-6 text-slate-500 leading-relaxed animate-fade-in-up"
          >
            {{ faq.answer }}
          </div>
        </div>
      </div>
    </section>

    <!-- CTA Footer -->
    <section class="max-w-7xl mx-auto px-6 py-24 mb-12">
      <div class="bg-slate-900 rounded-[3rem] p-12 text-center text-white relative overflow-hidden group">
        <div class="relative z-10 animate-fade-in-up">
          <h2 class="text-4xl md:text-5xl font-black tracking-tight mb-8">Pronto para transformar sua clínica?</h2>
          <p class="text-slate-400 text-lg max-w-2xl mx-auto mb-12">
            Junte-se a centenas de psicólogos que recuperaram seu tempo e organizaram seu consultório.
          </p>
          <button 
            @click="navigateToLogin"
            @mousemove="handleMagneticMove($event, $event.currentTarget as HTMLElement)"
            @mouseleave="handleMagneticLeave($event.currentTarget as HTMLElement)"
            class="bg-white text-slate-900 px-10 py-5 rounded-[1.5rem] text-xl font-black hover:scale-105 transition-all duration-300 tap-bounce"
          >
            Começar Agora Grátis
          </button>
        </div>
        <!-- Decorative blob -->
        <div class="absolute -right-20 -top-20 w-96 h-96 bg-slate-800 rounded-full blur-[100px] group-hover:scale-125 transition-transform duration-1000"></div>
        <div class="absolute -left-20 -bottom-20 w-96 h-96 bg-slate-800 rounded-full blur-[100px] group-hover:scale-125 transition-transform duration-1000"></div>
      </div>
    </section>

    <!-- Footer -->
    <footer class="max-w-7xl mx-auto px-6 pb-12 text-slate-400">
      <div class="flex flex-col md:flex-row justify-between items-center gap-8 pt-12 border-t border-slate-200">
        <div class="flex items-center gap-2">
           <div class="w-6 h-6 bg-slate-400 rounded-lg flex items-center justify-center">
            <span class="text-white font-black text-sm italic">P</span>
          </div>
          <span class="font-bold tracking-tight text-slate-600">PsicoSecretary</span>
        </div>
        
        <div class="flex gap-8 text-sm">
          <a href="#" class="hover:text-slate-900 transition-colors">Termos</a>
          <a href="#" class="hover:text-slate-900 transition-colors">Privacidade</a>
          <a href="#" class="hover:text-slate-900 transition-colors">Contato</a>
          <router-link to="/orb-test" class="hover:text-slate-900 transition-colors">Orb Explorer</router-link>
        </div>

        <p class="text-sm">© 2024 PsicoSecretary. Todos os direitos reservados.</p>
      </div>
    </footer>
  </div>
</template>

<style scoped>
.glass {
  background: rgba(253, 246, 227, 0.7);
  backdrop-filter: blur(12px) saturate(180%);
  -webkit-backdrop-filter: blur(12px) saturate(180%);
  border: 1px solid rgba(255, 255, 255, 0.3);
}

.neu-flat {
  box-shadow: 
    6px 6px 12px rgba(0, 0, 0, 0.08),
    -6px -6px 12px rgba(255, 255, 255, 0.9);
}

.neu-pressed {
  box-shadow: 
    inset 4px 4px 8px rgba(0, 0, 0, 0.08),
    inset -4px -4px 8px rgba(255, 255, 255, 0.9);
}

.neu-convex {
  background: linear-gradient(145deg, #FFFCF2, #EBE4D1);
  box-shadow: 
    6px 6px 14px rgba(0, 0, 0, 0.08),
    -6px -6px 14px rgba(255, 255, 255, 0.9);
}

.animate-fade-in-up {
  animation: fadeInUp 0.5s ease-out forwards;
}

@keyframes fadeInUp {
  from {
    opacity: 0;
    transform: translateY(20px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

.tap-bounce {
  transition: all 0.2s ease;
}

.tap-bounce:active {
  transform: scale(0.95);
}
</style>
