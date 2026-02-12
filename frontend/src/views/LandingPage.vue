<script setup lang="ts">
import { ref, computed, nextTick, onMounted, onUnmounted } from 'vue'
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
  Star
} from 'lucide-vue-next'
import OrbRenderer from '@/components/assistant/orb/OrbRenderer.vue'
import { useOrbBranding } from '@/composables/useOrbBranding'

const router = useRouter()
const { orbBranding, fetchPublicOrbBranding } = useOrbBranding()

const landingVersion = computed(() => orbBranding.value.landing_version)
const landingTuning = computed(() => orbBranding.value.versions[landingVersion.value]?.tuning)
const landingStateTuning = computed(() => orbBranding.value.versions[landingVersion.value]?.state_tuning)
const officialName = computed(() => orbBranding.value.official_name || 'Rorschach')
const currentYear = new Date().getFullYear()
const trustPillars = [
  'Confirmação automática em D-1',
  'Revisão humana para registros clínicos',
  'LGPD com trilha de auditoria',
]

const governanceItems = [
  {
    title: 'LGPD e rastreabilidade',
    description: 'Dados sensíveis protegidos com controle de acesso, criptografia e histórico auditável.',
    icon: FileText,
  },
  {
    title: 'IA com supervisão clínica',
    description: 'A IA organiza o operacional e sugere rascunhos. A decisão final permanece com o terapeuta.',
    icon: CheckCircle2,
  },
  {
    title: 'Guardrails de atendimento',
    description: 'Automação para rotinas administrativas, com limites claros e escalonamento para humano.',
    icon: MessageSquare,
  },
]

type SectionNavItem = {
  id: string
  label: string
  shortLabel: string
}

const sectionNav: SectionNavItem[] = [
  { id: 'hero', label: 'Início', shortLabel: 'Início' },
  { id: 'how-it-works', label: 'Fluxo', shortLabel: 'Fluxo' },
  { id: 'features', label: 'Módulos', shortLabel: 'Módulos' },
  { id: 'trust', label: 'Segurança', shortLabel: 'Segurança' },
  { id: 'pricing', label: 'Planos', shortLabel: 'Planos' },
  { id: 'faq', label: 'FAQ', shortLabel: 'FAQ' },
]
const mainNav = sectionNav.filter((section) => section.id !== 'hero')

// --- Phase 2: PRICING TOGGLE ---
const isYearly = ref(false)
const plans = computed(() => [
  {
    name: 'Essência',
    price: '0',
    description: 'Base para organizar os primeiros atendimentos.',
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
    description: 'Para consultórios que precisam de rotina previsível.',
    features: [
      'Secretária IA com políticas',
      'Pacientes ilimitados',
      'Financeiro automatizado',
      'Prontuário rastreável'
    ],
    buttonText: 'Escolher Jornada',
    highlight: true,
    badge: isYearly.value ? '20% OFF' : 'Mais Popular'
  },
  {
    name: 'Plenitude',
    price: isYearly.value ? '199' : '249',
    description: 'Estrutura avançada para clínicas com equipe.',
    features: [
      'Tudo do Jornada',
      'Multiusuários',
      'API personalizada',
      'Suporte prioritário'
    ],
    buttonText: 'Falar com Vendas',
    highlight: false
  }
])

// --- Phase 2: INTERACTIVE AI DEMO ---
const chatMessages = ref([
  { id: 1, text: 'Olá! Gostaria de agendar uma consulta com a Dra. Mariana.', sender: 'patient' },
  { id: 2, text: 'Olá! Consultando a agenda e suas regras... Temos disponibilidade amanhã às 14h ou 16h. Qual horário prefere?', sender: 'ai' },
  { id: 3, text: 'Às 14h está ótimo!', sender: 'patient' },
  { id: 4, text: 'Perfeito. Consulta confirmada para amanhã às 14h. Também envio agora o link de pré-cadastro.', sender: 'ai' }
])

// --- Phase 2: HOW IT WORKS ---
const steps = [
  {
    title: 'Antes da sessão',
    description: 'Confirmação em D-1, triagem administrativa e agenda alinhada às suas políticas.',
    icon: Calendar
  },
  {
    title: 'Durante a rotina',
    description: 'WhatsApp, agenda e financeiro no mesmo fluxo para reduzir interrupções operacionais.',
    icon: MessageSquare
  },
  {
    title: 'Depois da sessão',
    description: 'Rascunho e evolução em prontuário com revisão humana antes da versão final.',
    icon: FileText
  }
]

// --- Phase 2: TESTIMONIALS ---
const testimonials = [
  {
    name: 'Dra. Ana Paula',
    role: 'Psicóloga Clínica',
    content: 'Consegui padronizar confirmação, cobrança e registro sem perder o tom humano do atendimento.',
    avatar: 'https://api.dicebear.com/7.x/avataaars/svg?seed=Ana'
  },
  {
    name: 'Dr. Ricardo M.',
    role: 'Terapeuta Cognitivo',
    content: 'Antes eu alternava entre planilhas e mensagens. Agora minha rotina clínica está previsível.',
    avatar: 'https://api.dicebear.com/7.x/avataaars/svg?seed=Ricardo'
  }
]

const featuresList = [
  {
    title: 'Secretária IA no WhatsApp',
    description: 'Atendimento administrativo com contexto da agenda e das regras do seu consultório.',
    icon: MessageSquare,
    color: 'bg-slate-100/50 text-slate-600'
  },
  {
    title: 'Agenda e políticas',
    description: 'Cancelamento, reposição e disponibilidade com critérios claros e previsíveis.',
    icon: Calendar,
    color: 'bg-orange-100/50 text-orange-600'
  },
  {
    title: 'Prontuário rastreável',
    description: 'Registros organizados, criptografados e com revisão humana antes da versão final.',
    icon: FileText,
    color: 'bg-cyan-100/50 text-cyan-700'
  },
  {
    title: 'Financeiro e contador',
    description: 'Cobrança, extrato e documentação fiscal em uma operação com menos retrabalho.',
    icon: Wallet,
    color: 'bg-emerald-100/50 text-emerald-600'
  }
]

const faqs = ref([
  {
    question: 'A IA realmente responde meus pacientes sozinha?',
    answer: 'Ela responde o fluxo administrativo (agenda, confirmação, cobrança e dúvidas recorrentes) conforme as regras que você define.',
    open: false
  },
  {
    question: 'A IA substitui a decisão clínica do terapeuta?',
    answer: 'Não. A IA auxilia operação e rascunhos. Decisão clínica, validação final e condução terapêutica seguem 100% com você.',
    open: false
  },
  {
    question: 'Meus dados e dos meus pacientes estão seguros?',
    answer: 'Sim. A plataforma opera com criptografia, trilha de auditoria e diretrizes de LGPD para dados sensíveis de saúde.',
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
const clamp = (value: number, min: number, max: number) => Math.max(min, Math.min(max, value))
const lerp = (start: number, end: number, t: number) => start + (end - start) * t
const easeInOut = (value: number) => value * value * (3 - 2 * value)

type OrbAnchorRect = {
  x: number
  y: number
  size: number
}

const activeSectionId = ref(sectionNav[0]!.id)
const mobileTimelineOpen = ref(false)
const paperCanvasRef = ref<HTMLElement | null>(null)
const heroOrbAnchorRef = ref<HTMLElement | null>(null)
const logoOrbAnchorRef = ref<HTMLElement | null>(null)
const orbMorphLayerRef = ref<HTMLElement | null>(null)
const inkDisplacementRef = ref<SVGElement | null>(null)

const activeSectionIndex = computed(() => {
  const index = sectionNav.findIndex((item) => item.id === activeSectionId.value)
  return index >= 0 ? index : 0
})

const activeSectionLabel = computed(() => sectionNav[activeSectionIndex.value]!.label)
const activeSectionProgress = computed(() => (activeSectionIndex.value + 1) / sectionNav.length)

const mobileNodeStyle = (index: number, total: number) => {
  const startAngle = -155
  const endAngle = -82
  const angle = total <= 1 ? -120 : startAngle + ((endAngle - startAngle) * index) / (total - 1)
  const radius = 142
  const radians = (angle * Math.PI) / 180
  const x = Math.cos(radians) * radius
  const y = Math.sin(radians) * radius
  return {
    '--node-x': `${x.toFixed(1)}px`,
    '--node-y': `${y.toFixed(1)}px`,
    transitionDelay: `${(index * 26).toFixed(0)}ms`,
  }
}

const readAnchorRect = (element: HTMLElement | null): OrbAnchorRect | null => {
  if (!element) return null
  const rect = element.getBoundingClientRect()
  const size = Math.max(rect.width, rect.height)
  return {
    x: rect.left + rect.width / 2,
    y: rect.top + rect.height / 2,
    size,
  }
}

let heroOrbRect: OrbAnchorRect | null = null
let logoOrbRect: OrbAnchorRect | null = null
let orbProgress = 0
let orbBaseSize = 0

const syncPaperVariables = (progress = orbProgress) => {
  const canvas = paperCanvasRef.value
  if (!canvas) return
  canvas.style.setProperty('--orb-progress', progress.toFixed(4))
}

const applyOrbTransform = (progress = orbProgress) => {
  if (!heroOrbRect || !logoOrbRect || !orbMorphLayerRef.value || orbBaseSize <= 0) return

  const eased = easeInOut(progress)
  const startLeft = heroOrbRect.x - orbBaseSize / 2
  const startTop = heroOrbRect.y - orbBaseSize / 2
  const endLeft = logoOrbRect.x - orbBaseSize / 2
  const endTop = logoOrbRect.y - orbBaseSize / 2
  const scaleTo = logoOrbRect.size / orbBaseSize
  const x = lerp(startLeft, endLeft, eased)
  const y = lerp(startTop, endTop, eased)
  const scale = lerp(1, scaleTo, eased)
  const layer = orbMorphLayerRef.value

  layer.style.transform = `translate3d(${x}px, ${y}px, 0) scale(${scale})`
  layer.style.opacity = '1'
  syncPaperVariables(progress)
}

const measureOrbAnchors = () => {
  const heroRect = readAnchorRect(heroOrbAnchorRef.value)
  const logoRect = readAnchorRect(logoOrbAnchorRef.value)
  if (!heroRect || !logoRect || !orbMorphLayerRef.value) return

  heroOrbRect = heroRect
  logoOrbRect = logoRect
  orbBaseSize = heroRect.size
  orbMorphLayerRef.value.style.width = `${orbBaseSize}px`
  orbMorphLayerRef.value.style.height = `${orbBaseSize}px`
  applyOrbTransform(orbProgress)
}

const updateOrbTravel = () => {
  const travelDistance = Math.max(260, Math.min(window.innerHeight * 0.72, 560))
  const raw = (window.scrollY - 22) / travelDistance
  const nextProgress = clamp(raw, 0, 1)
  if (Math.abs(nextProgress - orbProgress) < 0.0006) return
  orbProgress = nextProgress
  applyOrbTransform(orbProgress)
}

const updateActiveSection = () => {
  const pivot = window.innerHeight * 0.34
  let nextActive = sectionNav[0]!.id

  for (const section of sectionNav) {
    const element = document.getElementById(section.id)
    if (!element) continue
    if (element.getBoundingClientRect().top <= pivot) {
      nextActive = section.id
    } else {
      break
    }
  }

  activeSectionId.value = nextActive
}

const scrollToSection = (id: string) => {
  const target = document.getElementById(id)
  if (!target) return

  const prefersReducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches
  target.scrollIntoView({
    behavior: prefersReducedMotion ? 'auto' : 'smooth',
    block: 'start',
  })
  mobileTimelineOpen.value = false
}

const applyInkSurface = (tilt: number, sheen: number, ripple: number) => {
  const canvas = paperCanvasRef.value
  if (canvas) {
    canvas.style.setProperty('--ink-tilt', tilt.toFixed(4))
    canvas.style.setProperty('--ink-sheen', sheen.toFixed(4))
    canvas.style.setProperty('--ink-ripple', ripple.toFixed(4))
  }

  if (inkDisplacementRef.value) {
    inkDisplacementRef.value.setAttribute('scale', (1.5 + ripple * 6.5).toFixed(3))
  }
}

let inkRafId: number | null = null
let scrollQueued = false
let lastScrollY = 0
let inkTilt = 0
let inkSheen = 0
let inkRipple = 0
let targetTilt = 0
let targetSheen = 0
let targetRipple = 0
let anchorRefreshTimeout: number | null = null

const captureScrollEnergy = () => {
  scrollQueued = false
  const currentY = window.scrollY || 0
  const delta = currentY - lastScrollY
  lastScrollY = currentY
  const velocity = clamp(delta / 22, -1, 1)

  targetTilt = velocity
  targetSheen = velocity * 0.85
  targetRipple = Math.max(targetRipple, Math.abs(velocity))
  updateOrbTravel()
  updateActiveSection()
}

const onScroll = () => {
  if (scrollQueued) return
  scrollQueued = true
  window.requestAnimationFrame(captureScrollEnergy)
}

const onResize = () => {
  measureOrbAnchors()
  updateOrbTravel()
  updateActiveSection()
}

const animateInkSurface = () => {
  inkTilt += (targetTilt - inkTilt) * 0.12
  inkSheen += (targetSheen - inkSheen) * 0.1
  inkRipple += (targetRipple - inkRipple) * 0.16

  targetTilt *= 0.92
  targetSheen *= 0.9
  targetRipple *= 0.88

  applyInkSurface(inkTilt, inkSheen, inkRipple)
  inkRafId = window.requestAnimationFrame(animateInkSurface)
}

onMounted(() => {
  fetchPublicOrbBranding().catch((error) => {
    console.warn('Failed to load public orb branding:', error)
  })

  nextTick(() => {
    syncPaperVariables(orbProgress)
    applyInkSurface(inkTilt, inkSheen, inkRipple)
    measureOrbAnchors()
    updateOrbTravel()
    updateActiveSection()
  })

  lastScrollY = window.scrollY || 0
  window.addEventListener('scroll', onScroll, { passive: true })
  window.addEventListener('resize', onResize, { passive: true })
  inkRafId = window.requestAnimationFrame(animateInkSurface)

  anchorRefreshTimeout = window.setTimeout(() => {
    measureOrbAnchors()
    updateOrbTravel()
    updateActiveSection()
  }, 240)
})

onUnmounted(() => {
  window.removeEventListener('scroll', onScroll)
  window.removeEventListener('resize', onResize)
  if (inkRafId !== null) {
    window.cancelAnimationFrame(inkRafId)
  }
  if (anchorRefreshTimeout !== null) {
    window.clearTimeout(anchorRefreshTimeout)
  }
})
</script>

<template>
  <div ref="paperCanvasRef" class="paper-canvas min-h-screen bg-paper text-slate-900 selection:bg-paper-darker selection:text-slate-900 relative">
    <svg class="ink-filter-defs" width="0" height="0" aria-hidden="true" focusable="false">
      <defs>
        <filter id="ink-liquid-filter" x="-20%" y="-20%" width="140%" height="140%" color-interpolation-filters="sRGB">
          <feTurbulence
            type="fractalNoise"
            baseFrequency="0.012 0.04"
            numOctaves="2"
            seed="11"
            result="inkNoise"
          />
          <feDisplacementMap
            ref="inkDisplacementRef"
            in="SourceGraphic"
            in2="inkNoise"
            scale="1.5"
            xChannelSelector="R"
            yChannelSelector="G"
          />
        </filter>
      </defs>
    </svg>
    
    <!-- Orb Shared Element -->
    <div class="pointer-events-none fixed inset-0 z-[52]">
      <div ref="orbMorphLayerRef" class="orb-morph-layer">
        <div class="orb-morph-shell">
          <OrbRenderer :version="landingVersion" size="100%" state="idle" :audio-reactive="true" :tuning="landingTuning" :state-tuning="landingStateTuning" />
        </div>
      </div>
    </div>

    <!-- Desktop Timeline Navigation -->
    <aside class="fixed left-5 top-1/2 -translate-y-1/2 z-40 hidden xl:block">
      <div class="timeline-float">
        <div class="timeline-float-line"></div>
        <button
          v-for="section in sectionNav"
          :key="section.id"
          @click="scrollToSection(section.id)"
          class="timeline-float-item"
          :class="{ 'is-active': activeSectionId === section.id }"
        >
          <span class="timeline-float-dot">
            <span class="timeline-float-dot-core"></span>
          </span>
          <span class="timeline-float-label">{{ section.shortLabel }}</span>
        </button>
      </div>
    </aside>

    <!-- Navbar -->
    <nav class="fixed safe-top-offset left-1/2 -translate-x-1/2 z-50 glass w-[calc(100%-1.5rem)] max-w-6xl rounded-full px-4 md:px-6 py-2.5 flex items-center justify-between transition-all duration-300">
      <div class="flex items-center gap-3">
        <div ref="logoOrbAnchorRef" class="logo-orb-slot">
          <span class="logo-fallback">P</span>
        </div>
        <div class="leading-tight">
          <span class="font-black text-lg md:text-xl tracking-tight">Psico<span class="text-slate-500">Secretary</span></span>
          <p class="hidden md:block text-[10px] font-semibold uppercase tracking-[0.2em] text-slate-500">
            {{ activeSectionLabel }}
          </p>
        </div>
      </div>

      <div class="hidden md:flex items-center gap-1.5 text-[13px]">
        <button
          v-for="section in mainNav"
          :key="`nav-${section.id}`"
          @click="scrollToSection(section.id)"
          class="px-3 py-2 rounded-full text-slate-600 font-semibold hover:text-slate-900 hover:bg-white/50 transition-colors"
          :class="{ 'text-slate-900 bg-white/45': activeSectionId === section.id }"
        >
          {{ section.label }}
        </button>
      </div>

      <button
        @click="navigateToLogin"
        class="ink-button px-5 md:px-6 py-2 rounded-full text-sm font-bold tap-bounce transition-all duration-300"
      >
        Entrar
      </button>
    </nav>

    <!-- Hero Section (Split Layout) -->
    <header id="hero" class="max-w-6xl mx-auto px-6 pt-24 md:pt-28 pb-14 md:pb-16 flex flex-col-reverse md:flex-row md:justify-between items-center gap-8 md:gap-10 relative z-10">
      <!-- Left: Content -->
      <div class="flex-1 text-center md:text-left animate-fade-in-up">
        <div class="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-slate-900/5 border border-slate-900/10 mb-7 backdrop-blur-sm">
          <span class="w-2 h-2 rounded-full bg-emerald-500 animate-pulse"></span>
          <span class="text-xs font-bold uppercase tracking-wider text-slate-700">Sistema Operacional da Clínica</span>
        </div>

        <h1 class="text-4xl md:text-6xl lg:text-7xl font-black tracking-tight mb-7 leading-[1.08] text-slate-900">
          Da confirmação ao prontuário, <span class="italic text-slate-500">em um único fluxo.</span>
        </h1>

        <p class="text-base md:text-xl text-slate-600 mb-8 leading-relaxed max-w-xl mx-auto md:mx-0">
          Conheça a <strong>{{ officialName }}</strong>, a IA que organiza agenda, regras, financeiro e registro clínico para você voltar ao foco do atendimento.
        </p>

        <div class="flex flex-col sm:flex-row items-center md:items-start gap-3.5">
          <button
            @click="navigateToLogin"
            class="ink-button px-7 md:px-8 py-3.5 rounded-2xl text-base md:text-lg font-black flex items-center gap-2 group tap-bounce transition-all duration-300"
          >
            Começar Grátis
            <ArrowRight class="w-5 h-5 group-hover:translate-x-1 transition-transform" />
          </button>

          <button class="px-7 md:px-8 py-3.5 rounded-2xl text-base md:text-lg font-bold text-slate-600 hover:text-slate-900 transition-colors flex items-center gap-3">
            <div class="w-9 h-9 rounded-full bg-white flex items-center justify-center shadow-sm">
              <div class="w-0 h-0 border-t-4 border-t-transparent border-l-8 border-l-slate-900 border-b-4 border-b-transparent ml-1"></div>
            </div>
            Ver em ação
          </button>
        </div>

        <ul class="mt-6 grid grid-cols-1 sm:grid-cols-3 gap-2.5 text-[11px] text-slate-600 max-w-2xl mx-auto md:mx-0">
          <li v-for="pillar in trustPillars" :key="pillar" class="neu-flat rounded-xl px-3 py-2 text-center sm:text-left">
            {{ pillar }}
          </li>
        </ul>

        <p class="mt-4 text-[12px] text-slate-500 max-w-xl mx-auto md:mx-0">
          A IA auxilia no operacional e em rascunhos. A decisão clínica e a validação final permanecem com o terapeuta.
        </p>
      </div>

      <!-- Right: Orb Stage -->
      <div class="orb-stage w-64 h-64 md:w-[21rem] md:h-[21rem] flex-shrink-0 relative animate-fade-in-up" style="animation-delay: 0.2s">
        <div ref="heroOrbAnchorRef" class="absolute inset-0"></div>
        <div class="orb-hero-decor absolute inset-0 rounded-full border border-slate-900/8 scale-110 transition-opacity duration-300"></div>
        <div class="orb-hero-decor absolute inset-0 rounded-full border border-slate-900/8 scale-125 border-dashed transition-opacity duration-300"></div>

        <div class="orb-hero-decor absolute -right-3 top-20 bg-white/75 px-4 py-2 rounded-xl shadow-sm border border-white/40 cursor-default md:block hidden transition-opacity duration-300">
          <span class="text-xs font-bold text-slate-700">Oi, sou a {{ officialName }}!</span>
        </div>
        <div class="orb-hero-decor absolute -left-2 bottom-20 bg-white/75 px-4 py-2 rounded-xl shadow-sm border border-white/40 cursor-default md:block hidden transition-opacity duration-300">
          <span class="text-xs font-bold text-slate-700">Agenda Otimizada</span>
        </div>
      </div>
    </header>

    <transition name="mobile-orbit-backdrop">
      <button
        v-if="mobileTimelineOpen"
        class="xl:hidden fixed inset-0 z-[54] bg-slate-900/22 backdrop-blur-[1px]"
        @click="mobileTimelineOpen = false"
        aria-label="Fechar navegação"
      ></button>
    </transition>

    <div class="xl:hidden fixed right-4 bottom-4 z-[56]">
      <div class="mobile-orbit-cluster" :class="{ 'is-open': mobileTimelineOpen }">
        <button
          v-for="(section, index) in sectionNav"
          :key="`mobile-${section.id}`"
          @click="scrollToSection(section.id)"
          class="mobile-orbit-node"
          :class="{ 'is-active': activeSectionId === section.id }"
          :style="mobileNodeStyle(index, sectionNav.length)"
        >
          <span class="mobile-orbit-node-dot">{{ index + 1 }}</span>
          <span class="mobile-orbit-node-label">{{ section.shortLabel }}</span>
        </button>

        <button
          class="mobile-orbit-trigger"
          @click="mobileTimelineOpen = !mobileTimelineOpen"
          :aria-expanded="mobileTimelineOpen"
          aria-label="Abrir navegação da página"
        >
          <span class="mobile-orbit-progress" :style="{ '--orbit-progress': activeSectionProgress.toFixed(3) }">
            <span class="mobile-orbit-core">
              <OrbRenderer :version="landingVersion" :size="28" state="idle" :audio-reactive="false" :tuning="landingTuning" :state-tuning="landingStateTuning" />
            </span>
          </span>
        </button>

        <div class="mobile-orbit-caption">
          <p class="mobile-orbit-caption-eyebrow">Capítulo atual</p>
          <p class="mobile-orbit-caption-title">{{ activeSectionLabel }}</p>
        </div>
      </div>
    </div>

    <!-- Flow -->
    <section id="how-it-works" class="scroll-mt-28 md:scroll-mt-32 max-w-7xl mx-auto px-6 py-16 md:py-20 border-y border-slate-200/50 bg-paper-darker/40 rounded-[3rem]">
      <div class="text-center mb-14 md:mb-16">
        <h2 class="text-3xl md:text-4xl font-black tracking-tight mb-4">Fluxo operacional em três etapas</h2>
        <p class="text-slate-500">Antes, durante e depois da sessão com menos fricção administrativa.</p>
      </div>
      <div class="grid grid-cols-1 md:grid-cols-3 gap-8 md:gap-10">
        <div v-for="(step, i) in steps" :key="i" class="text-center animate-fade-in-up neu-flat neu-card-lift rounded-[2rem] p-6 md:p-7" :style="{ animationDelay: `${i * 150}ms` }">
          <div class="w-16 h-16 bg-paper neu-flat rounded-2xl flex items-center justify-center mx-auto mb-5 text-slate-900">
            <component :is="step.icon" class="w-8 h-8" />
          </div>
          <h3 class="text-xl font-black mb-2">{{ step.title }}</h3>
          <p class="text-slate-500 text-sm leading-relaxed">{{ step.description }}</p>
        </div>
      </div>
    </section>

    <!-- Modules -->
    <section id="features" class="scroll-mt-28 md:scroll-mt-32 max-w-7xl mx-auto px-6 py-20 md:py-24">
      <div class="text-center mb-12 md:mb-14">
        <h2 class="text-3xl md:text-4xl font-black tracking-tight mb-4">Módulos que conversam entre si</h2>
        <p class="text-slate-500">Agenda, atendimento administrativo, financeiro e prontuário em continuidade.</p>
      </div>

      <div class="grid grid-cols-1 md:grid-cols-12 gap-4 md:gap-5">
        <!-- Secretária IA + DEMO -->
        <div class="md:col-span-8 bg-paper-darker rounded-[2.5rem] p-7 md:p-10 neu-flat neu-card-lift flex flex-col md:flex-row justify-between overflow-hidden relative group transition-all duration-500">
          <div class="flex-1 z-10">
            <!-- Replacing icon with mini Rorschach Orb -->
            <div class="mb-6">
               <OrbRenderer :version="landingVersion" :size="48" state="listening" :audio-reactive="false" :tuning="landingTuning" :state-tuning="landingStateTuning" />
            </div>
            <h3 class="text-2xl font-black mb-4">{{ featuresList[0]!.title }}</h3>
            <p class="text-slate-500 max-w-sm leading-relaxed mb-8">
              Conheça a <strong>{{ officialName }}</strong>, nossa secretária IA para atendimento administrativo com linguagem natural e políticas do consultório.
            </p>
            <div class="flex items-center gap-2 text-sm font-bold text-slate-900 transition-all group-hover:gap-4 cursor-pointer">
              Ver demonstração completa <ArrowRight class="w-4 h-4" />
            </div>
          </div>
          
          <!-- Phase 2: Interactive Chat Demo -->
          <div class="flex-1 mt-6 md:mt-0 max-w-md w-full bg-white/50 backdrop-blur rounded-[2rem] p-4 shadow-inner border border-white relative z-10 h-60 md:h-auto overflow-hidden">
             <div class="flex items-center gap-2 mb-4 p-2 bg-paper/50 rounded-xl">
               <!-- Orb in chat simulator -->
               <OrbRenderer :version="landingVersion" :size="24" state="speaking" :audio-reactive="false" :tuning="landingTuning" :state-tuning="landingStateTuning" />
               <span class="text-xs font-bold text-slate-600">{{ officialName }} AI Assistant</span>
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
          <div class="absolute -right-8 -bottom-8 w-48 h-48 bg-slate-200/45 rounded-full blur-3xl"></div>
        </div>

        <!-- Financeiro -->
        <div class="md:col-span-4 bg-paper-darker rounded-[2.5rem] p-7 neu-flat neu-card-lift flex flex-col justify-between transition-all duration-300">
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
        <div class="md:col-span-4 bg-paper-darker rounded-[2.5rem] p-7 neu-flat neu-card-lift flex flex-col justify-between transition-all duration-300">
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
        <div class="md:col-span-8 bg-paper-darker rounded-[2.5rem] p-7 md:p-10 neu-flat neu-card-lift flex flex-col md:flex-row items-center gap-6 md:gap-8 overflow-hidden group transition-all duration-500">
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

    <!-- Trust -->
    <section id="trust" class="scroll-mt-28 md:scroll-mt-32 max-w-7xl mx-auto px-6 pb-8 md:pb-12">
      <div class="neu-flat rounded-[2.8rem] p-8 md:p-10">
        <div class="text-center mb-8 md:mb-10">
          <h2 class="text-3xl md:text-4xl font-black tracking-tight mb-4">Segurança e governança da IA</h2>
          <p class="text-slate-500">Automação operacional com limites explícitos para preservar ética clínica e proteção de dados.</p>
        </div>
        <div class="grid grid-cols-1 md:grid-cols-3 gap-4 md:gap-5">
          <article v-for="item in governanceItems" :key="item.title" class="neu-flat neu-card-lift rounded-2xl p-6">
            <div class="w-11 h-11 rounded-xl bg-paper flex items-center justify-center text-slate-700 mb-4">
              <component :is="item.icon" class="w-5 h-5" />
            </div>
            <h3 class="font-black text-slate-900 mb-2">{{ item.title }}</h3>
            <p class="text-sm text-slate-600 leading-relaxed">{{ item.description }}</p>
          </article>
        </div>
      </div>
    </section>

    <!-- Phase 2: Testimonials -->
    <section class="max-w-7xl mx-auto px-6 py-16 md:py-20 mb-8">
      <div class="text-center mb-8 md:mb-10">
        <h2 class="text-3xl md:text-4xl font-black tracking-tight mb-3">Quem usa sente a diferença na rotina</h2>
        <p class="text-slate-500">Tempo operacional reduzido e mais atenção no que importa: o cuidado clínico.</p>
      </div>
      <div class="grid grid-cols-1 md:grid-cols-2 gap-5 md:gap-6">
        <div v-for="(test, i) in testimonials" :key="i" class="p-7 rounded-[2.5rem] bg-paper-darker/30 backdrop-blur-sm neu-flat neu-card-lift group">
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
    <section id="pricing" class="scroll-mt-28 md:scroll-mt-32 max-w-7xl mx-auto px-6 py-20 md:py-24 bg-paper-darker/50 rounded-[3rem] relative z-10">
      <div class="text-center mb-12 md:mb-14">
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

      <div class="grid grid-cols-1 md:grid-cols-3 gap-5 md:gap-6 px-2 md:px-3">
        <div 
          v-for="plan in plans" 
          :key="plan.name"
          class="relative p-7 rounded-[2rem] transition-all duration-500 flex flex-col group neu-card-lift"
          :class="plan.highlight ? 'bg-white neu-flat z-10' : 'bg-paper neu-flat'"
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
            class="w-full py-4 rounded-2xl font-black transition-all tap-bounce duration-300"
            :class="plan.highlight ? 'ink-button text-white' : 'neu-flat hover:bg-slate-50'"
          >
            {{ plan.buttonText }}
          </button>
        </div>
      </div>
    </section>

    <!-- FAQ Section -->
    <section id="faq" class="scroll-mt-28 md:scroll-mt-32 max-w-3xl mx-auto px-6 py-20 md:py-24">
      <h2 class="text-3xl font-black tracking-tight mb-10 text-center text-slate-900">Perguntas Frequentes</h2>
      <div class="space-y-3">
        <div 
          v-for="(faq, index) in faqs" 
          :key="index"
          class="neu-flat neu-card-lift rounded-2xl overflow-hidden transition-all duration-300"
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
    <section class="max-w-7xl mx-auto px-6 py-16 md:py-20 mb-8">
      <div class="bg-slate-900 rounded-[3rem] p-9 md:p-10 text-center text-white relative overflow-hidden group">
        <div class="relative z-10 animate-fade-in-up">
          <h2 class="text-4xl md:text-5xl font-black tracking-tight mb-8">Pronto para transformar sua clínica?</h2>
          <p class="text-slate-400 text-lg max-w-2xl mx-auto mb-12">
            Organize sua operação clínica com previsibilidade, segurança e menos esforço operacional.
          </p>
          <button
            @click="navigateToLogin"
            class="bg-white text-slate-900 px-10 py-5 rounded-[1.5rem] text-xl font-black hover:scale-105 transition-all duration-300 tap-bounce"
          >
            Começar Agora Grátis
          </button>
        </div>
        <!-- Decorative blob -->
        <div class="absolute -right-20 -top-20 w-96 h-96 bg-slate-800 rounded-full blur-[100px] opacity-70"></div>
        <div class="absolute -left-20 -bottom-20 w-96 h-96 bg-slate-800 rounded-full blur-[100px] opacity-70"></div>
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
          <router-link to="/docs/overview" class="hover:text-slate-900 transition-colors">Termos</router-link>
          <router-link to="/docs/ai-secretary" class="hover:text-slate-900 transition-colors">Privacidade</router-link>
          <router-link to="/docs" class="hover:text-slate-900 transition-colors">Contato</router-link>
          <router-link to="/orb-test" class="hover:text-slate-900 transition-colors">Orb Explorer</router-link>
        </div>

        <p class="text-sm">© {{ currentYear }} PsicoSecretary. Todos os direitos reservados.</p>
      </div>
    </footer>
  </div>
</template>

<style scoped>
.glass {
  background: rgba(246, 236, 218, 0.84);
  backdrop-filter: blur(3px) saturate(108%);
  -webkit-backdrop-filter: blur(3px) saturate(108%);
  border: 1px solid rgba(132, 105, 68, 0.1);
}

.paper-canvas {
  --ink-tilt: 0;
  --ink-sheen: 0;
  --ink-ripple: 0;
  --orb-progress: 0;
  background-image:
    radial-gradient(circle at 16% 14%, rgba(255, 255, 255, 0.3), transparent 30%),
    radial-gradient(circle at 86% 84%, rgba(166, 135, 90, 0.11), transparent 30%),
    repeating-linear-gradient(
      90deg,
      rgba(118, 92, 54, 0.018) 0,
      rgba(118, 92, 54, 0.018) 1px,
      transparent 1px,
      transparent 6px
    ),
    repeating-linear-gradient(
      0deg,
      rgba(118, 92, 54, 0.015) 0,
      rgba(118, 92, 54, 0.015) 1px,
      transparent 1px,
      transparent 4px
    );
}

.orb-morph-layer {
  position: absolute;
  left: 0;
  top: 0;
  opacity: 0;
  transform-origin: center center;
  transition: transform 0.28s linear, opacity 0.2s ease;
  will-change: transform;
}

.orb-morph-layer,
.orb-morph-layer * {
  pointer-events: none !important;
}

.orb-morph-shell {
  width: 100%;
  height: 100%;
  border-radius: 999px;
  filter: drop-shadow(0 12px 22px rgba(49, 34, 16, 0.22));
}

.logo-orb-slot {
  width: 2rem;
  height: 2rem;
  border-radius: 0.7rem;
  border: 1px solid rgba(77, 57, 32, 0.2);
  background: linear-gradient(160deg, #f4e7d0, #ead9bd);
  box-shadow:
    inset 0 1px 0 rgba(255, 255, 255, 0.4),
    inset 0 -1px 0 rgba(123, 93, 53, 0.08);
  display: flex;
  align-items: center;
  justify-content: center;
}

.logo-fallback {
  font-weight: 900;
  font-style: italic;
  color: #2d1d0f;
  font-size: 1rem;
  line-height: 1;
  opacity: max(0.08, calc(1 - (var(--orb-progress, 0) * 1.3)));
  transition: opacity 0.2s ease;
}

.orb-hero-decor {
  opacity: calc(1 - (var(--orb-progress, 0) * 1.5));
}

.timeline-float {
  position: relative;
  display: flex;
  flex-direction: column;
  gap: 0.68rem;
  padding: 0.8rem 0 0.8rem 0.15rem;
}

.timeline-float-line {
  position: absolute;
  left: 0.8rem;
  top: 0;
  bottom: 0;
  width: 2px;
  border-radius: 999px;
  background: linear-gradient(to bottom, rgba(99, 77, 43, 0.26), rgba(99, 77, 43, 0.06));
}

.timeline-float-item {
  position: relative;
  display: flex;
  align-items: center;
  gap: 0.62rem;
  padding: 0.08rem 0.22rem;
  border-radius: 999px;
  color: rgba(86, 65, 39, 0.78);
  transition: color 0.24s ease;
}

.timeline-float-dot {
  width: 1.15rem;
  height: 1.15rem;
  border-radius: 999px;
  border: 1px solid rgba(97, 72, 39, 0.28);
  background: rgba(240, 231, 213, 0.95);
  display: inline-flex;
  align-items: center;
  justify-content: center;
  box-shadow: inset 0 1px 1px rgba(255, 255, 255, 0.5);
  flex-shrink: 0;
  transition: transform 0.25s ease, border-color 0.25s ease, box-shadow 0.25s ease;
}

.timeline-float-dot-core {
  width: 0.38rem;
  height: 0.38rem;
  border-radius: 999px;
  background: rgba(76, 58, 35, 0.52);
  transition: transform 0.25s ease, background-color 0.25s ease;
}

.timeline-float-label {
  font-size: 0.62rem;
  font-weight: 800;
  letter-spacing: 0.12em;
  text-transform: uppercase;
  padding: 0.28rem 0.54rem;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.52);
  border: 1px solid rgba(129, 100, 60, 0.12);
  opacity: 0.62;
  transform: translateX(-3px);
  transition: opacity 0.25s ease, transform 0.25s ease, background-color 0.25s ease;
}

.timeline-float-item:hover .timeline-float-label {
  opacity: 0.84;
  transform: translateX(0);
}

.timeline-float-item.is-active {
  color: #24180d;
}

.timeline-float-item.is-active .timeline-float-dot {
  transform: scale(1.08);
  border-color: rgba(52, 37, 18, 0.45);
  box-shadow:
    0 0 0 4px rgba(50, 35, 18, 0.1),
    inset 0 1px 1px rgba(255, 255, 255, 0.5);
}

.timeline-float-item.is-active .timeline-float-dot-core {
  transform: scale(1.2);
  background: rgba(38, 26, 11, 0.92);
}

.timeline-float-item.is-active .timeline-float-label {
  opacity: 1;
  transform: translateX(0);
  background: rgba(255, 255, 255, 0.82);
}

.neu-flat {
  background: linear-gradient(160deg, #f7edd9, #f2e6cf);
  border: 1px solid rgba(120, 95, 61, 0.09);
  box-shadow: 
    0 8px 16px rgba(97, 76, 46, 0.12),
    inset 0 1px 0 rgba(255, 255, 255, 0.34),
    inset 0 -1px 0 rgba(115, 90, 57, 0.05);
}

.neu-pressed {
  background: linear-gradient(160deg, #efe2ca, #f7ecda);
  box-shadow: 
    inset 3px 3px 7px rgba(96, 74, 42, 0.13),
    inset -1px -1px 2px rgba(255, 255, 255, 0.3);
}

.neu-convex {
  background: linear-gradient(160deg, #f8efdd, #f0e3cd);
  box-shadow: 
    0 7px 14px rgba(94, 72, 41, 0.11),
    inset 0 1px 0 rgba(255, 255, 255, 0.34);
}

.neu-card-lift {
  transition: transform 0.25s ease, box-shadow 0.25s ease, filter 0.25s ease;
  will-change: transform;
}

.neu-card-lift:hover {
  transform: translateY(-2px) scale(1.004);
  box-shadow:
    0 11px 20px rgba(94, 73, 42, 0.15),
    inset 0 1px 0 rgba(255, 255, 255, 0.34);
}

.ink-filter-defs {
  position: absolute;
  width: 0;
  height: 0;
  pointer-events: none;
}

.ink-button {
  position: relative;
  overflow: hidden;
  isolation: isolate;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  color: #f8fafc;
  border: 1px solid rgba(5, 6, 7, 0.9);
  background: transparent;
  text-shadow: 0 1px 2px rgba(0, 0, 0, 0.45);
  box-shadow:
    0 10px 18px rgba(21, 17, 11, 0.26),
    inset 0 1px 0 rgba(255, 255, 255, 0.06);
  transform: translate3d(0, calc(var(--ink-tilt, 0) * -0.45px), 0);
}

.ink-button::before {
  content: '';
  position: absolute;
  inset: 0;
  border-radius: inherit;
  z-index: -1;
  background:
    radial-gradient(150% 105% at calc(20% + (var(--ink-sheen, 0) * 8%)) 5%, rgba(255, 255, 255, 0.16), rgba(255, 255, 255, 0) 40%),
    radial-gradient(100% 140% at 80% 95%, rgba(0, 0, 0, 0.6), rgba(0, 0, 0, 0) 56%),
    linear-gradient(165deg, #14181b 0%, #090b0d 55%, #040506 100%);
  filter: url(#ink-liquid-filter);
  transform: translate3d(0, calc(var(--ink-tilt, 0) * 1px), 0) scale(calc(1 + (var(--ink-ripple, 0) * 0.015)));
}

.ink-button::after {
  content: '';
  position: absolute;
  inset: 0;
  border-radius: inherit;
  z-index: -1;
  pointer-events: none;
  background:
    radial-gradient(
      90% 55% at calc(28% + (var(--ink-sheen, 0) * 18%)) calc(8% + (var(--ink-ripple, 0) * 2%)),
      rgba(255, 255, 255, calc(0.26 + (var(--ink-ripple, 0) * 0.12))),
      rgba(255, 255, 255, 0) 68%
    );
}

.ink-button:hover {
  transform: translate3d(0, calc(var(--ink-tilt, 0) * -0.45px - 1px), 0);
  box-shadow:
    0 12px 20px rgba(21, 16, 10, 0.29),
    inset 0 1px 0 rgba(255, 255, 255, 0.08);
}

.ink-button:active {
  transform: translate3d(0, calc(var(--ink-tilt, 0) * -0.3px), 0) scale(0.985);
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

.mobile-orbit-backdrop-enter-active,
.mobile-orbit-backdrop-leave-active {
  transition: opacity 0.2s ease;
}

.mobile-orbit-backdrop-enter-from,
.mobile-orbit-backdrop-leave-to {
  opacity: 0;
}

.mobile-orbit-cluster {
  width: 18rem;
  height: 18rem;
  position: relative;
  pointer-events: none;
}

.mobile-orbit-trigger {
  position: absolute;
  right: 0;
  bottom: 0;
  width: 3.6rem;
  height: 3.6rem;
  border: 1px solid rgba(90, 66, 35, 0.2);
  border-radius: 999px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(160deg, #f6ebd8, #efdfc2);
  box-shadow:
    0 8px 18px rgba(74, 57, 32, 0.23),
    inset 0 1px 1px rgba(255, 255, 255, 0.46);
  pointer-events: auto;
}

.mobile-orbit-progress {
  width: 2.8rem;
  height: 2.8rem;
  border-radius: 999px;
  padding: 0.18rem;
  background:
    conic-gradient(
      rgba(29, 21, 12, 0.95) 0 calc(var(--orbit-progress, 0) * 1turn),
      rgba(84, 62, 31, 0.2) calc(var(--orbit-progress, 0) * 1turn) 1turn
    );
  display: inline-flex;
  align-items: center;
  justify-content: center;
}

.mobile-orbit-core {
  width: 100%;
  height: 100%;
  border-radius: 999px;
  background: #f7eddc;
  display: inline-flex;
  align-items: center;
  justify-content: center;
}

.mobile-orbit-caption {
  position: absolute;
  right: 4.4rem;
  bottom: 0.65rem;
  padding: 0.5rem 0.7rem 0.45rem;
  border-radius: 0.95rem;
  background: rgba(250, 244, 232, 0.9);
  border: 1px solid rgba(126, 99, 63, 0.13);
  box-shadow: 0 8px 16px rgba(79, 60, 33, 0.13);
  pointer-events: auto;
  max-width: 10.7rem;
}

.mobile-orbit-caption-eyebrow {
  margin: 0;
  font-size: 0.56rem;
  line-height: 1;
  font-weight: 800;
  letter-spacing: 0.16em;
  text-transform: uppercase;
  color: rgba(86, 65, 38, 0.64);
}

.mobile-orbit-caption-title {
  margin: 0.28rem 0 0;
  font-size: 0.84rem;
  line-height: 1.2;
  font-weight: 900;
  color: rgba(28, 20, 10, 0.92);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.mobile-orbit-node {
  position: absolute;
  right: 1.78rem;
  bottom: 1.78rem;
  border-radius: 999px;
  padding: 0.24rem 0.34rem 0.24rem 0.26rem;
  background: rgba(252, 248, 240, 0.96);
  border: 1px solid rgba(112, 84, 47, 0.16);
  box-shadow: 0 8px 16px rgba(68, 50, 24, 0.13);
  display: inline-flex;
  align-items: center;
  gap: 0.33rem;
  transform: translate3d(0, 0, 0) scale(0.72);
  transform-origin: center center;
  opacity: 0;
  pointer-events: none;
  transition: transform 0.25s cubic-bezier(0.22, 1, 0.36, 1), opacity 0.18s ease;
}

.mobile-orbit-cluster.is-open .mobile-orbit-node {
  transform: translate3d(var(--node-x, 0), var(--node-y, 0), 0) scale(1);
  opacity: 1;
  pointer-events: auto;
}

.mobile-orbit-node-dot {
  width: 1.28rem;
  height: 1.28rem;
  border-radius: 999px;
  background: rgba(41, 28, 14, 0.92);
  color: #f5e7d0;
  font-size: 0.58rem;
  font-weight: 900;
  display: inline-flex;
  align-items: center;
  justify-content: center;
}

.mobile-orbit-node-label {
  font-size: 0.58rem;
  font-weight: 900;
  letter-spacing: 0.1em;
  text-transform: uppercase;
  color: rgba(46, 32, 16, 0.85);
  padding-right: 0.08rem;
}

.mobile-orbit-node.is-active {
  background: rgba(253, 250, 245, 1);
  box-shadow:
    0 8px 16px rgba(68, 50, 24, 0.15),
    0 0 0 3px rgba(55, 40, 21, 0.1);
}

@media (prefers-reduced-motion: reduce) {
  .orb-morph-layer,
  .timeline-float-item,
  .mobile-orbit-node,
  .mobile-orbit-trigger,
  .ink-button {
    transition: none !important;
  }
}
</style>
