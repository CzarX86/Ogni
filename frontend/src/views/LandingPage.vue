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
  Lock,
  Fingerprint,
  ChevronDown,
  ChevronUp,
  ArrowRight,
  ArrowDown,
  Star,
  LogOut,
  Settings,
  LayoutDashboard
} from 'lucide-vue-next'
import OrbRenderer from '@/components/assistant/orb/OrbRenderer.vue'
import { useOrbBranding } from '@/composables/useOrbBranding'
import { useAuth } from '@/composables/useAuth'
import { resolveAvatarUrl, avatarInitials } from '@/lib/avatar'
import { api } from '@/services/api'
import { resolveDefaultPathByPerspective } from '@/config/perspectiveAccess'
import { Avatar, AvatarFallback, AvatarImage } from '@/components/ui/avatar'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'

const router = useRouter()
const { orbBranding, fetchPublicOrbBranding } = useOrbBranding()
const { user, logout } = useAuth()

const profileName = computed(() => user.value?.displayName || user.value?.email || 'Usuário')
const profileAvatar = computed(() => resolveAvatarUrl(null, user.value?.photoURL || ''))
const profileInitials = computed(() => avatarInitials(profileName.value))

const handleLogout = async () => {
  await logout()
  router.push('/login')
}

const goToPanel = async () => {
  try {
    const perms: any = await api.get('/psychologists/permissions')
    const isOwner = !!perms?.is_owner
    const roles: string[] = Array.isArray(perms?.roles) ? perms.roles : []
    const isAccountantMode = !isOwner && roles.includes('accountant')
    const isPatient = !isOwner && roles.includes('patient')

    const perspective = isPatient
      ? 'patient'
      : (isAccountantMode ? 'accountant' : (isOwner ? 'owner' : 'psychologist'))

    const path = resolveDefaultPathByPerspective(perspective, {
      isOwner,
      isAccountantMode,
    })
    await router.push(path)
    return
  } catch (error) {
    console.error('Failed to resolve panel destination:', error)
  }

  await router.push('/dashboard')
}

const landingVersion = computed(() => orbBranding.value.landing_version)
const landingTuning = computed(() => orbBranding.value.versions[landingVersion.value]?.tuning)
const landingStateTuning = computed(() => orbBranding.value.versions[landingVersion.value]?.state_tuning)
const officialName = computed(() => orbBranding.value.official_name || 'Ogni')
const currentYear = new Date().getFullYear()
const trustPillars = [] // Removed trust pillars

const securityBadges = [
  { label: 'Criptografia', icon: Lock },
  { label: 'Trilha de auditoria', icon: FileText },
  { label: 'Controle de acesso', icon: Fingerprint },
  { label: 'Supervisão humana', icon: CheckCircle2 },
]

const ogniAllyFeatures = [
  {
    title: 'Confirmação inteligente',
    description: 'Ela segue suas políticas e mantém o tom de voz do seu consultório.',
    icon: Calendar,
  },
  {
    title: 'Rascunhos de prontuário',
    description: 'Ela organiza pontos-chave da sessão. Você revisa, valida e assina.',
    icon: FileText,
  },
  {
    title: 'Ética intocável',
    description: 'Criptografia, controle de acesso e histórico auditável: operação segura do começo ao fim.',
    icon: CheckCircle2,
  },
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
const showComparisonTable = ref(false) // New: Toggle for alternative view

const comparisonFeatures = [
  { name: 'Gestão de Pacientes', essencia: 'Até 20', jornada: 'Ilimitado', plenitude: 'Ilimitado' },
  { name: 'Agenda Clínica', essencia: true, jornada: true, plenitude: true },
  { name: 'Assistente IA (WhatsApp)', essencia: 'Básico', jornada: 'Avançado', plenitude: 'Personalizado' },
  { name: 'Financeiro Automatizado', essencia: false, jornada: true, plenitude: true },
  { name: 'Prontuário com IA', essencia: 'Manual', jornada: 'Sugerido', plenitude: 'Sugerido' },
  { name: 'Suporte', essencia: 'Comunidade', jornada: 'Prioritário', plenitude: '24/7' },
]

const plans = computed(() => [
  {
    name: 'Essência',
    price: '0',
    description: 'A base ética para começar sua prática com organização.',
    features: [
      'Até 20 pacientes',
      'Agenda simplificada',
      'Prontuário básico'
    ],
    buttonText: 'Começar Grátis',
    note: 'Sem cartão de crédito.',
    highlight: false
  },
  {
    name: 'Jornada',
    price: isYearly.value ? '71' : '89',
    description: 'Paz mental e previsibilidade para crescer seu consultório.',
    features: [
      'Assistente IA avançada',
      'Pacientes ilimitados',
      'Financeiro automático'
    ],
    buttonText: 'Escolher Jornada',
    highlight: true,
    badge: isYearly.value ? 'Melhor Preço' : 'O Favorito'
  },
  {
    name: 'Plenitude',
    price: isYearly.value ? '199' : '249',
    description: 'Para quem busca impacto em escala e suporte exclusivo.',
    features: [
      'Tudo do Jornada',
      'Multiprofissionais',
      'Consultoria de Fluxo'
    ],
    buttonText: 'Falar com Especialista',
    highlight: false
  }
])

// --- Phase 2: "Ver Em Ação" Demo (Mocked) ---
type DemoSender = 'patient' | 'ai'
type DemoChatMessage = { id: number; text: string; sender: DemoSender }
type DemoApptStatus = 'draft' | 'confirmed' | 'canceled'
type DemoAppointment = { id: string; timeLabel: string; patient: string; status: DemoApptStatus }
type DemoLogTone = 'info' | 'ok' | 'warn'
type DemoLogItem = { id: number; text: string; tone: DemoLogTone }

const demoRunning = ref(false)
const demoHasPlayed = ref(false)

const demoAppointments = ref<DemoAppointment[]>([
  { id: 'a1', timeLabel: 'Hoje, 11:00', patient: 'Carlos M.', status: 'confirmed' },
  { id: 'a2', timeLabel: 'Hoje, 14:00', patient: 'Bruna S.', status: 'draft' },
])

const demoLog = ref<DemoLogItem[]>([
  { id: 1, tone: 'info', text: 'Simulador mocado. Nenhum dado financeiro é solicitado.' },
])

const demoChat = ref<DemoChatMessage[]>([
  { id: 1, sender: 'patient', text: 'Oi! Quero marcar uma sessão esta semana.' },
  { id: 2, sender: 'ai', text: 'Claro. Consultando a agenda e suas regras... Tenho hoje às 14h ou amanhã às 16h. Qual prefere?' },
])

const isDemoModalOpen = ref(false)

const openDemoModal = () => {
  isDemoModalOpen.value = true
  runDemo({ force: true }).catch(() => {})
}

const closeDemoModal = () => {
  isDemoModalOpen.value = false
  stopDemo()
}

const demoStatusLabel = (status: DemoApptStatus) => {
  if (status === 'confirmed') return 'Confirmada'
  if (status === 'canceled') return 'Cancelada'
  return 'Pré-reserva'
}

const demoStatusPillClass = (status: DemoApptStatus) => {
  if (status === 'confirmed') return 'bg-emerald-100 text-emerald-700'
  if (status === 'canceled') return 'bg-rose-100 text-rose-700'
  return 'bg-amber-100 text-amber-700'
}

let demoRunToken = 0

const sleep = (ms: number) => new Promise((resolve) => window.setTimeout(resolve, ms))
const nextDemoId = () => Math.floor(Date.now() + Math.random() * 1000)

const resetDemo = () => {
  demoAppointments.value = [
    { id: 'a1', timeLabel: 'Hoje, 11:00', patient: 'Carlos M.', status: 'confirmed' },
    { id: 'a2', timeLabel: 'Hoje, 14:00', patient: 'Bruna S.', status: 'draft' },
  ]
  demoLog.value = [{ id: 1, tone: 'info', text: 'Simulador mocado. Nenhum dado financeiro é solicitado.' }]
  demoChat.value = [
    { id: 1, sender: 'patient', text: 'Oi! Quero marcar uma sessão esta semana.' },
    { id: 2, sender: 'ai', text: 'Claro. Consultando a agenda e suas regras... Tenho hoje às 14h ou amanhã às 16h. Qual prefere?' },
  ]
}

const pushDemoLog = (tone: DemoLogTone, text: string) => {
  demoLog.value = [{ id: nextDemoId(), tone, text }, ...demoLog.value].slice(0, 8)
}

const pushDemoChat = (sender: DemoSender, text: string) => {
  demoChat.value = [...demoChat.value, { id: nextDemoId(), sender, text }].slice(-10)
}

const demoActionAddAppointment = () => {
  const id = `a-${Math.random().toString(16).slice(2, 8)}`
  demoAppointments.value = [
    ...demoAppointments.value,
    { id, timeLabel: 'Amanhã, 16:00', patient: 'Novo paciente', status: 'draft' },
  ]
  pushDemoLog('info', 'Nova consulta inserida (pré-reserva).')
}

const demoActionConfirmFirstDraft = () => {
  const idx = demoAppointments.value.findIndex((a) => a.status === 'draft')
  if (idx < 0) return
  const appt = demoAppointments.value[idx]!
  demoAppointments.value = demoAppointments.value.map((a, i) =>
    i === idx ? { ...appt, status: 'confirmed' } : a,
  )
  pushDemoLog('ok', `Consulta confirmada: ${appt.patient}.`)
}

const stopDemo = () => {
  demoRunToken += 1
  demoRunning.value = false
}

const runDemo = async (opts?: { force?: boolean }) => {
  const prefersReducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches
  if (prefersReducedMotion) return
  if (demoRunning.value) return
  if (demoHasPlayed.value && !opts?.force) return

  demoRunning.value = true
  const token = ++demoRunToken
  resetDemo()

  const guard = () => token === demoRunToken

  try {
    // 1. New request
    pushDemoLog('info', 'Processando nova solicitação via WhatsApp...')
    await sleep(800)
    if (!guard()) return

    pushDemoChat('patient', 'Olá! Preciso de uma consulta para esta semana.')
    await sleep(600)
    if (!guard()) return

    pushDemoChat('ai', `Claro. Consultando a agenda... Tenho hoje às 14h ou amanhã às 16h.`)
    await sleep(800)
    if (!guard()) return

    pushDemoChat('patient', 'Pode ser amanhã às 16h.')
    await sleep(600)
    if (!guard()) return

    demoActionAddAppointment() // Patient confirmed draft
    pushDemoLog('ok', 'Agendamento pré-reservado no sistema.')
    await sleep(1200)
    if (!guard()) return

    // 2. Cancellation
    pushDemoChat('patient', 'Acabei de ter um imprevisto. Posso cancelar amanhã?')
    await sleep(700)
    if (!guard()) return

    pushDemoLog('warn', 'Solicitação de cancelamento detectada.')
    await sleep(400)
    if (!guard()) return

    // 3. Negotiation/Auto-Confirm
    pushDemoChat('ai', 'Sem problemas. Já cancelei aqui. Deseja remarcar para o mesmo horário na próxima semana?')
    await sleep(900)
    if (!guard()) return

    pushDemoChat('patient', 'Sim, por favor.')
    await sleep(600)
    if (!guard()) return

    demoActionConfirmFirstDraft() // Logic to confirm/move
    pushDemoLog('ok', 'Sessão remarcada e confirmada automaticamente.')
    await sleep(1000)
    if (!guard()) return

    // 4. Invite/Completion
    pushDemoLog('info', 'Enviando convite de pré-cadastro para o paciente...')
    await sleep(800)
    if (!guard()) return

    pushDemoChat('ai', 'Tudo pronto! Agenda atualizada. Te enviei o link para o cadastro inicial.')
    
    demoHasPlayed.value = true
  } finally {
    if (guard()) demoRunning.value = false
  }
}

// --- Phase 2: HOW IT WORKS ---
const steps = [
  {
    title: 'O pré-sessão',
    description: 'Confirmação inteligente com antecedência. Se houver mudança, ela negocia e propõe remarcação seguindo rigorosamente suas regras.',
    icon: Calendar
  },
  {
    title: 'O durante',
    description: 'Foco total no divã: agenda e financeiro rodam no automático enquanto você está presente para o que realmente importa.',
    icon: MessageSquare
  },
  {
    title: 'O pós-sessão',
    description: 'O rascunho da evolução já está organizado para sua revisão final. Prontuário em dia e mente descansada para o próximo.',
    icon: FileText
  }
]

// --- Phase 2: TESTIMONIALS ---
const testimonials = [
  {
    name: 'Dra. Ana Paula',
    role: 'Psicóloga Clínica',
    content: 'Consegui padronizar confirmação, cobrança e registro sem perder o tom humano do atendimento. Recuperei horas do meu dia.',
    highlight: '≈ 4h/semana recuperadas',
    avatar: 'https://images.unsplash.com/photo-1551836022-d5d8b5c7190b?q=80&w=2670&auto=format&fit=crop'
  },
  {
    name: 'Dr. Ricardo M.',
    role: 'Terapeuta Cognitivo',
    content: 'Antes eu alternava entre planilhas e mensagens. Agora minha rotina clínica está previsível e profissional.',
    highlight: 'Menos WhatsApp, mais foco',
    avatar: 'https://images.unsplash.com/photo-1472099645785-5658abf4ff4e?q=80&w=2670&auto=format&fit=crop'
  },
  {
    name: 'Dra. Beatriz S.',
    role: 'Psicanalista',
    content: 'O suporte da Ogni no financeiro e no pós-sessão me deu a paz mental que eu não tinha há anos.',
    highlight: 'Paz administrativa',
    avatar: 'https://images.unsplash.com/photo-1544005313-94ddf0286df2?q=80&w=2576&auto=format&fit=crop'
  }
]

const featuresList = [
  {
    title: 'Inteligência Administrativa no WhatsApp',
    description: 'Sua assistente IA gerencia confirmações, remarcações e triagens iniciais seguindo o seu tom de voz e suas políticas. Você retoma o controle da sua agenda sem precisar estar online 24h.',
    icon: MessageSquare,
    image: 'https://images.unsplash.com/photo-1577563908411-5077b6dc7624?q=80&w=2670&auto=format&fit=crop',
    highlight: 'Diga adeus ao WhatsApp às 22h'
  },
  {
    title: 'Agenda com Políticas de Cancelamento',
    description: 'Suas regras de negócio aplicadas no automático. Faltas e cancelamentos são tratados com elegância e eficiência, garantindo previsibilidade financeira e respeito ao seu tempo profissional.',
    icon: Calendar,
    image: 'https://images.unsplash.com/photo-1484480974693-6ca0a78fb36b?q=80&w=2672&auto=format&fit=crop',
    highlight: 'Previsibilidade e Respeito'
  },
  {
    title: 'Prontuário Ético e Evolução Sugerida',
    description: 'A Ogni organiza os pontos-chave de cada sessão e sugere rascunhos de evolução. Você revisa, valida e assina em segundos, mantendo seu prontuário sempre em dia e com total segurança de dados.',
    icon: FileText,
    image: 'https://images.unsplash.com/photo-1554126807-6b10f6f6692a?q=80&w=2670&auto=format&fit=crop',
    highlight: 'Prontuários em dia, enfim'
  },
  {
    title: 'Financeiro Completo com Apoio Fiscal',
    description: 'Cobranças automáticas, extratos detalhados e organização para o Carnê-Leão. Toda a parte burocrática resolvida para que sua única preocupação seja a prática clínica.',
    icon: Wallet,
    image: 'https://images.unsplash.com/photo-1554224155-6726b3ff858f?q=80&w=2622&auto=format&fit=crop',
    highlight: 'Sua contabilidade simplificada'
  }
]

const faqs = ref([
  {
    question: 'A IA vai responder meus pacientes sozinha?',
    answer: 'Ela assume o pesado administrativo (agenda, confirmação, regras e cobranças) com o seu tom de voz. Se o assunto for sensível ou clínico, ela repassa para você na hora.',
    open: false
  },
  {
    question: 'E o sigilo? Meus dados estão seguros?',
    answer: 'Segurança é base. Operamos com criptografia, controle de acesso e trilha de auditoria, com supervisão humana para registros clínicos.',
    open: false
  },
  {
    question: 'Preciso instalar algo?',
    answer: 'Não. Você usa no seu navegador, e a rotina administrativa acontece onde você já está (incluindo o WhatsApp, quando conectado).',
    open: false
  },
  {
    question: 'Posso cancelar minha assinatura a qualquer momento?',
    answer: 'Sim. Sem fidelidade: você pode cancelar ou mudar de plano quando quiser, sem multa e sem burocracia.',
    open: false
  }
])

const toggleFaq = (index: number) => {
  if (faqs.value[index]) {
    faqs.value[index]!.open = !faqs.value[index]!.open
  }
}

const mobileStickyCtaDismissed = ref(false)
const showMobileStickyCta = ref(false)

const dismissMobileStickyCta = () => {
  mobileStickyCtaDismissed.value = true
  showMobileStickyCta.value = false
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

// --- Horizontal Scroll for Features ---
const featuresTrackRef = ref<HTMLElement | null>(null)
const featuresScrollRef = ref<HTMLElement | null>(null)
const horizontalProgress = ref(0)
const featuresSectionPinned = ref(false)
let syncingFeaturesScroll = false
let syncingWindowFromHorizontal = false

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

const measureOrbAnchors = () => {
  const logoRect = readAnchorRect(logoOrbAnchorRef.value)
  if (!logoRect || !orbMorphLayerRef.value) return

  logoOrbRect = logoRect
  orbBaseSize = logoRect.size
  orbMorphLayerRef.value.style.width = `${orbBaseSize}px`
  orbMorphLayerRef.value.style.height = `${orbBaseSize}px`
  applyOrbTransform(1) // Keep it locked to logo (progress=1)
}

const applyOrbTransform = (progress = 1) => {
  if (!logoOrbRect || !orbMorphLayerRef.value || orbBaseSize <= 0) return

  const endLeft = logoOrbRect.x - orbBaseSize / 2
  const endTop = logoOrbRect.y - orbBaseSize / 2
  const layer = orbMorphLayerRef.value

  layer.style.transform = `translate3d(${endLeft}px, ${endTop}px, 0)`
  layer.style.opacity = '1'
  syncPaperVariables(1)
}

// updateOrbTravel removed to stop scroll-based movement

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
let lastInkFrameTime = 0
let anchorRefreshTimeout: number | null = null
let revealObserver: IntersectionObserver | null = null
const prefersReducedMotion = ref(false)

const scheduleBackgroundTask = (task: () => void) => {
  const requestIdle = (window as any).requestIdleCallback as ((cb: () => void, opts?: { timeout: number }) => number) | undefined
  if (typeof requestIdle === 'function') {
    requestIdle(task, { timeout: 1200 })
    return
  }
  window.setTimeout(task, 140)
}

const setHorizontalProgress = (next: number) => {
  const clamped = clamp(next, 0, 1)
  if (Math.abs(clamped - horizontalProgress.value) < 0.002) return false
  horizontalProgress.value = clamped
  return true
}

const modulesProgress = computed(() => clamp(horizontalProgress.value, 0, 1))
const modulesComplete = computed(() => modulesProgress.value >= 0.995)
const modulesArrowReveal = computed(() => clamp((modulesProgress.value - 0.82) / 0.18, 0, 1))
const modulesLabelOpacity = computed(() => 1 - modulesArrowReveal.value)
const modulesArrowShouldPulse = computed(() => modulesComplete.value && featuresSectionPinned.value)
const modulesRingRadius = 17
const modulesRingCircumference = 2 * Math.PI * modulesRingRadius
const modulesRingOffset = computed(() => modulesRingCircumference * (1 - modulesProgress.value))
const modulesDownArrowStyle = computed<Record<string, string>>(() => {
  if (modulesComplete.value) return { opacity: '1' }
  const opacity = modulesArrowReveal.value.toFixed(3)
  const translateY = ((1 - modulesArrowReveal.value) * 5).toFixed(2)
  return {
    opacity,
    transform: `translateY(${translateY}px)`,
  }
})

const updateFeaturesPinnedState = () => {
  const track = featuresTrackRef.value
  if (!track) {
    featuresSectionPinned.value = false
    return null
  }
  const rect = track.getBoundingClientRect()
  const containerHeight = window.innerHeight
  const pinned = rect.top <= 0 && rect.bottom >= containerHeight
  featuresSectionPinned.value = pinned
  return { rect, containerHeight, pinned }
}

const setupScrollReveals = () => {
  if (revealObserver) {
    revealObserver.disconnect()
    revealObserver = null
  }

  const root = paperCanvasRef.value
  if (!root) return

  const elements = Array.from(root.querySelectorAll<HTMLElement>('[data-reveal]'))
  if (!elements.length) return

  const prefersReducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches
  if (prefersReducedMotion || typeof (window as any).IntersectionObserver === 'undefined') {
    elements.forEach((el) => el.classList.add('is-inview'))
    return
  }

  revealObserver = new IntersectionObserver(
    (entries) => {
      for (const entry of entries) {
        const el = entry.target as HTMLElement
        if (entry.isIntersecting) {
          el.classList.add('is-inview')
          revealObserver?.unobserve(el)
        }
      }
    },
    {
      threshold: 0.1,
      rootMargin: '0px 0px -5% 0px',
    },
  )

  elements.forEach((el) => revealObserver?.observe(el))
}

const captureScrollEnergy = () => {
  scrollQueued = false
  const currentY = window.scrollY || 0
  const delta = currentY - lastScrollY
  lastScrollY = currentY
  const velocity = clamp(delta / 22, -1, 1)

  if (!prefersReducedMotion.value) {
    targetTilt = velocity
    targetSheen = velocity * 0.85
    targetRipple = Math.max(targetRipple, Math.abs(velocity))
  }
  
  // Update horizontal progress from vertical scroll while inside features section
  const featuresState = updateFeaturesPinnedState()
  if (featuresState) {
    const { rect, containerHeight, pinned } = featuresState
    
    // We only care about the scroll range within the #features section itself
    // featuresTrackRef is the container with h-[600vh]
    const totalScrollableHeight = rect.height - containerHeight
    const currentScrollYWithinSection = Math.abs(rect.top)
    
    if (pinned) {
      const progress = currentScrollYWithinSection / totalScrollableHeight
      if (setHorizontalProgress(progress)) syncFeaturesScrollFromProgress()
    } else if (rect.top > 0) {
      if (setHorizontalProgress(0)) syncFeaturesScrollFromProgress()
    } else {
      if (setHorizontalProgress(1)) syncFeaturesScrollFromProgress()
    }
  }

  const isMobile = window.innerWidth < 768
  if (isMobile && !user.value && !mobileStickyCtaDismissed.value && !isDemoModalOpen.value) {
    showMobileStickyCta.value = currentY > 420
  } else {
    showMobileStickyCta.value = false
  }

  // updateOrbTravel() // Removed
  // updateActiveSection() // Moved to onScroll
}

const syncFeaturesScrollFromProgress = () => {
  const element = featuresScrollRef.value
  if (!element) return

  const maxScrollLeft = element.scrollWidth - element.clientWidth
  if (maxScrollLeft <= 0) return

  const targetScrollLeft = horizontalProgress.value * maxScrollLeft
  if (Math.abs(element.scrollLeft - targetScrollLeft) < 1) return

  syncingFeaturesScroll = true
  element.scrollLeft = targetScrollLeft
  window.requestAnimationFrame(() => {
    syncingFeaturesScroll = false
  })
}

const syncWindowScrollFromHorizontal = () => {
  const track = featuresTrackRef.value
  if (!track) return

  const rect = track.getBoundingClientRect()
  if (!(rect.top <= 0 && rect.bottom >= window.innerHeight)) return

  const sectionTop = window.scrollY + rect.top
  const totalScrollableHeight = Math.max(1, rect.height - window.innerHeight)
  const targetY = sectionTop + horizontalProgress.value * totalScrollableHeight

  if (Math.abs(targetY - window.scrollY) < 2) return

  syncingWindowFromHorizontal = true
  lastScrollY = targetY
  window.scrollTo({ top: targetY, behavior: 'auto' })
  window.requestAnimationFrame(() => {
    syncingWindowFromHorizontal = false
  })
}

const onFeaturesHorizontalScroll = () => {
  if (syncingFeaturesScroll) return
  const element = featuresScrollRef.value
  if (!element) return

  const maxScrollLeft = element.scrollWidth - element.clientWidth
  if (maxScrollLeft <= 0) {
    setHorizontalProgress(0)
    return
  }

  if (!setHorizontalProgress(element.scrollLeft / maxScrollLeft)) return
  if (!syncingWindowFromHorizontal) {
    syncWindowScrollFromHorizontal()
  }
}

const onScroll = () => {
  if (scrollQueued) return
  scrollQueued = true
  window.requestAnimationFrame(captureScrollEnergy)
}

const onResize = () => {
  measureOrbAnchors()
  // updateOrbTravel() - Removed to fix scroll issues
  updateActiveSection()
  updateFeaturesPinnedState()
  syncFeaturesScrollFromProgress()
}

const animateInkSurface = (timestamp: number) => {
  if (document.hidden) {
    inkRafId = window.requestAnimationFrame(animateInkSurface)
    return
  }

  if (timestamp - lastInkFrameTime < 1000 / 30) {
    inkRafId = window.requestAnimationFrame(animateInkSurface)
    return
  }

  lastInkFrameTime = timestamp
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
  prefersReducedMotion.value = window.matchMedia('(prefers-reduced-motion: reduce)').matches
  scheduleBackgroundTask(() => {
    fetchPublicOrbBranding().catch((error) => {
      console.warn('Failed to load public orb branding:', error)
    })
  })

  nextTick(() => {
    syncPaperVariables(orbProgress)
    applyInkSurface(inkTilt, inkSheen, inkRipple)
    measureOrbAnchors()
    // updateOrbTravel() - Removed to fix scroll issues
    updateActiveSection()
    setupScrollReveals()
    syncFeaturesScrollFromProgress()
  })

  lastScrollY = window.scrollY || 0
  window.addEventListener('scroll', onScroll, { passive: true })
  window.addEventListener('resize', onResize, { passive: true })
  if (!prefersReducedMotion.value) {
    inkRafId = window.requestAnimationFrame(animateInkSurface)
  }

  anchorRefreshTimeout = window.setTimeout(() => {
    measureOrbAnchors()
    // updateOrbTravel() - Removed to fix scroll issues
    updateActiveSection()
    setupScrollReveals()
  }, 720)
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
  if (revealObserver) {
    revealObserver.disconnect()
    revealObserver = null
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
          <OrbRenderer :version="landingVersion" size="100%" state="idle" :audio-reactive="false" :tuning="landingTuning" :state-tuning="landingStateTuning" />
        </div>
      </div>
    </div>

    <!-- Desktop Timeline Navigation -->
    <aside class="fixed left-1 top-1/2 -translate-y-1/2 z-40 hidden xl:block">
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
    <nav class="fixed safe-top-offset left-1/2 -translate-x-1/2 z-50 glass w-[calc(100%_-_1.5rem)] max-w-6xl rounded-full px-4 md:px-6 py-2.5 flex items-center justify-between transition-all duration-300">
      <div class="flex items-center gap-3">
        <div ref="logoOrbAnchorRef" class="logo-orb-slot">
          <span class="logo-fallback">O</span>
        </div>
        <div class="leading-tight">
          <span class="font-black text-lg md:text-xl tracking-tight">Ogni</span>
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

      <div v-if="user" class="flex items-center gap-3">
        <DropdownMenu>
          <DropdownMenuTrigger>
            <Avatar class="h-9 w-9 cursor-pointer hover:ring-2 hover:ring-slate-200 transition-all hover:scale-110 active:scale-90 hover:shadow-lg">
              <AvatarImage :src="profileAvatar" />
              <AvatarFallback>{{ profileInitials }}</AvatarFallback>
            </Avatar>
          </DropdownMenuTrigger>
          <DropdownMenuContent align="end" class="w-56 rounded-2xl p-2 bg-white/95 backdrop-blur-xl border-slate-100 shadow-xl">
            <DropdownMenuLabel class="font-bold text-slate-900">Minha Conta</DropdownMenuLabel>
            <DropdownMenuSeparator class="bg-slate-100" />
            <DropdownMenuItem @select.prevent="goToPanel" class="rounded-xl cursor-pointer focus:bg-slate-50">
              <LayoutDashboard class="mr-2 h-4 w-4" />
              <span>Painel</span>
            </DropdownMenuItem>
            <DropdownMenuItem @select.prevent="router.push('/settings')" class="rounded-xl cursor-pointer focus:bg-slate-50">
              <Settings class="mr-2 h-4 w-4" />
              <span>Configurações</span>
            </DropdownMenuItem>
            <DropdownMenuSeparator class="bg-slate-100" />
            <DropdownMenuItem @select.prevent="handleLogout" class="rounded-xl cursor-pointer focus:bg-red-50 focus:text-red-600">
              <LogOut class="mr-2 h-4 w-4" />
              <span>Sair</span>
            </DropdownMenuItem>
          </DropdownMenuContent>
        </DropdownMenu>
      </div>

      <button
        v-else
        @click="navigateToLogin"
        class="ink-button px-5 md:px-6 py-2 rounded-full text-sm font-bold tap-bounce transition-all duration-300"
      >
        Entrar
      </button>
    </nav>

    <div class="relative z-10 xl:pl-6">
    <!-- Hero Section (Split Layout) -->
    <header id="hero" class="max-w-7xl mx-auto px-6 pt-20 md:pt-32 pb-16 md:pb-24 flex flex-col md:flex-row items-center gap-12 lg:gap-16">
      <!-- Left: Content -->
      <div class="flex-1 text-center md:text-left animate-fade-in-up">
        <div class="inline-flex items-center gap-2 px-4 py-1.5 rounded-full bg-slate-900/5 border border-slate-900/10 mb-8 backdrop-blur-sm">
          <span class="w-2 h-2 rounded-full bg-emerald-500 animate-pulse"></span>
          <span class="text-xs font-bold uppercase tracking-widest text-slate-600">O copiloto da sua rotina clínica</span>
        </div>

        <h1 class="text-5xl md:text-6xl lg:text-8xl font-black tracking-tight mb-8 leading-[1.05] text-slate-900">
          Chega de ser a assistente <br class="hidden lg:block" /><span class="italic text-slate-400 font-serif">da sua própria clínica.</span>
        </h1>

        <p class="text-lg md:text-2xl text-slate-500 mb-10 leading-relaxed max-w-2xl mx-auto md:mx-0">
          Você se formou para cuidar de pessoas, não para brigar com planilhas ou cobrar pacientes no WhatsApp às 22h. Recupere o fôlego e o foco no que realmente importa.
        </p>

        <div class="flex flex-col sm:flex-row items-center md:items-start gap-4 mb-12">
          <button
            @click="navigateToLogin"
            class="ink-button px-8 md:px-10 py-4.5 rounded-2xl text-lg font-black flex items-center gap-3 group tap-bounce transition-all shadow-xl shadow-slate-200"
          >
            Começar Agora (Grátis)
            <ArrowRight class="w-6 h-6 group-hover:translate-x-1 transition-transform" />
          </button>

          <button 
            @click="openDemoModal"
            class="px-8 py-4.5 rounded-2xl text-lg font-bold text-slate-600 hover:text-slate-900 transition-colors flex items-center gap-3 bg-white/50 border border-white"
          >
            <div class="w-10 h-10 rounded-full bg-white flex items-center justify-center shadow-sm">
              <div class="w-0 h-0 border-t-4 border-t-transparent border-l-8 border-l-slate-900 border-b-4 border-b-transparent ml-1"></div>
            </div>
            Ver a {{ officialName }} em ação
          </button>
        </div>

        <!-- trustPillars removed -->
      </div>

      <!-- Right: Real Person Photo + Orb Integration -->
      <div
        class="flex-1 relative w-full aspect-square md:aspect-auto md:h-[600px] animate-fade-in-up"
        style="animation-delay: 0.2s"
        @animationend="measureOrbAnchors"
      >
        <div class="relative h-full w-full rounded-[4rem] overflow-hidden group shadow-2xl">
          <!-- Main Hero Image (Placeholder for real person) -->
          <img 
            src="https://images.unsplash.com/photo-1573496359142-b8d87734a5a2?q=80&w=2576&auto=format&fit=crop" 
            alt="Psicóloga Clínica utilizando a Ogni" 
            class="w-full h-full object-cover transition-transform duration-700 group-hover:scale-105"
          />
          
          <!-- Glass Overlay for Texture -->
          <div class="absolute inset-0 bg-gradient-to-tr from-slate-900/20 via-transparent to-white/10 pointer-events-none"></div>
          
          <!-- Quote Box replacing Floating UI -->
          <div class="absolute inset-x-8 bottom-8 glass p-8 rounded-[2.5rem] shadow-2xl border border-white/40 animate-float">
             <div class="relative">
                <span class="absolute -top-6 -left-2 text-6xl text-slate-200 font-serif leading-none italic select-none">“</span>
                <p class="text-slate-700 text-lg md:text-xl font-medium leading-relaxed italic relative z-10">
                   Você se formou para cuidar de pessoas, não para brigar com planilhas ou cobrar pacientes no WhatsApp às 22h. Recupere o fôlego e o foco no que realmente importa.
                </p>
                <div class="mt-4 flex items-center gap-3">
                   <div class="h-px w-8 bg-slate-200"></div>
                   <span class="text-[10px] font-black uppercase tracking-widest text-slate-400">Missão Ogni</span>
                </div>
             </div>
          </div>
        </div>

        <!-- Orb Anchor removed as it's now locked to logo -->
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

    <!-- Mobile Sticky CTA -->
    <transition
      enter-active-class="transition duration-300 ease-out"
      enter-from-class="opacity-0 translate-y-4"
      enter-to-class="opacity-100 translate-y-0"
      leave-active-class="transition duration-200 ease-in"
      leave-from-class="opacity-100 translate-y-0"
      leave-to-class="opacity-0 translate-y-4"
    >
      <div v-if="showMobileStickyCta" class="md:hidden fixed bottom-4 left-4 right-[5.5rem] z-[55]">
        <div class="glass rounded-3xl px-4 py-3 flex items-center gap-3 shadow-xl">
          <button
            @click="navigateToLogin"
            class="ink-button flex-1 px-5 py-3 rounded-2xl text-sm font-black tap-bounce"
          >
            Quero minha rotina fluida
          </button>
          <button
            @click="dismissMobileStickyCta"
            class="w-10 h-10 rounded-2xl bg-white/60 border border-white/40 text-slate-900 font-black"
            aria-label="Fechar"
          >
            ×
          </button>
        </div>
      </div>
    </transition>

    <!-- Agitation -->
    <section class="max-w-6xl mx-auto px-6 pb-10 md:pb-12">
      <div data-reveal class="reveal neu-flat rounded-[3rem] p-8 md:p-12">
        <h2 class="text-3xl md:text-4xl font-black tracking-tight mb-6 text-slate-900">
          A sessão termina, mas o seu trabalho não.
        </h2>
        <p class="text-slate-600 text-lg leading-relaxed max-w-3xl">
          Entre um atendimento e outro, você precisa conferir o extrato, confirmar o horário de amanhã, lidar com aquele cancelamento de última hora e — o mais exaustivo — transcrever a evolução do prontuário.
        </p>
        <p class="mt-6 text-slate-800 font-bold text-lg leading-relaxed max-w-3xl">
          Essa saturação administrativa rouba a sua humanidade e a sua excelência clínica.
        </p>
        <p class="mt-6 text-slate-600 text-lg leading-relaxed max-w-3xl">
          A Ogni nasceu para que você volte a ser apenas terapeuta.
        </p>
      </div>
    </section>

    <!-- Ogni Ally -->
    <section class="max-w-7xl mx-auto px-6 pb-12 md:pb-16">
      <div data-reveal class="reveal text-center mb-10 md:mb-12">
        <h2 class="text-3xl md:text-5xl font-black tracking-tight mb-4">
          Conheça a {{ officialName }}: inteligência de bastidor para quem olha nos olhos.
        </h2>
        <p class="text-slate-500 text-lg max-w-3xl mx-auto leading-relaxed">
          A {{ officialName }} não substitui você; ela limpa o caminho. Ela organiza o caos operacional para que a sua decisão clínica seja sempre a protagonista.
        </p>
      </div>
      <div class="grid grid-cols-1 md:grid-cols-3 gap-5 md:gap-6">
        <article
          v-for="(item, i) in ogniAllyFeatures"
          :key="item.title"
          data-reveal
          class="reveal neu-flat neu-card-lift rounded-[2rem] p-7 md:p-8"
          :style="{ '--reveal-delay': `${i * 90}ms` }"
        >
          <div class="w-12 h-12 rounded-2xl bg-paper flex items-center justify-center text-slate-800 mb-5">
            <component :is="item.icon" class="w-6 h-6" />
          </div>
          <h3 class="text-xl font-black text-slate-900 mb-2">{{ item.title }}</h3>
          <p class="text-slate-600 leading-relaxed">{{ item.description }}</p>
        </article>
      </div>
    </section>

    <!-- Timeline: Um Dia de Clínica (Dark Theme Img 1 Style) -->
    <section id="how-it-works" class="scroll-mt-24 py-24 md:py-32 bg-slate-900 text-white overflow-hidden relative">
      <!-- Background subtle decor -->
      <div class="absolute inset-0 bg-[radial-gradient(circle_at_30%_30%,rgba(30,41,59,0.5),transparent)] pointer-events-none"></div>

      <div class="max-w-7xl mx-auto px-6 relative z-10">
        <div data-reveal class="reveal text-center mb-16 md:mb-24">
          <div class="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-white/5 border border-white/10 mb-6 backdrop-blur-sm">
            <span class="text-[10px] font-black uppercase tracking-widest text-slate-400">O Fluxo Ogni</span>
          </div>
          <h2 class="text-4xl md:text-5xl lg:text-6xl font-black tracking-tight mb-6">Um dia de clínica em três tempos</h2>
          <p class="text-slate-400 text-lg max-w-2xl mx-auto">Pré-sessão, durante e pós-sessão — com o operacional fora do seu colo.</p>
        </div>

        <div class="grid grid-cols-1 md:grid-cols-3 gap-12 lg:gap-16">
          <div
            v-for="(step, i) in steps"
            :key="i"
            data-reveal
            class="reveal group flex flex-col items-center md:items-start text-center md:text-left"
            :style="{ '--reveal-delay': `${i * 120}ms` }"
          >
            <!-- Timeline Icon Container -->
            <div class="relative mb-8">
               <div class="w-20 h-20 rounded-[2.5rem] bg-slate-800 border border-white/10 flex items-center justify-center text-white transition-transform duration-500 group-hover:scale-110 group-hover:bg-slate-700 shadow-2xl">
                  <component :is="step.icon" class="w-10 h-10" />
               </div>
               <!-- Animated ring behind -->
               <div class="absolute inset-0 rounded-[2.5rem] border border-white/5 scale-125 opacity-0 group-hover:opacity-100 transition-all duration-500"></div>
            </div>

            <div class="flex items-center gap-3 mb-4">
              <span class="text-slate-500 font-mono text-sm">0{{ i + 1 }}</span>
              <div class="h-px w-8 bg-slate-700"></div>
              <h3 class="text-2xl font-black">{{ step.title }}</h3>
            </div>
            
            <p class="text-slate-400 leading-relaxed text-lg">{{ step.description }}</p>
          </div>
        </div>
      </div>
    </section>

    <!-- Functionalities: Alternating Layout (Img 3 Style) -->
    <section id="features" class="scroll-mt-24 py-24 md:py-40 bg-paper relative overflow-hidden">
       <!-- Subtle Background Accents -->
       <div class="absolute top-0 right-0 w-1/3 h-1/3 bg-slate-100/50 blur-[120px] rounded-full -translate-y-1/2 translate-x-1/2"></div>
       <div class="absolute bottom-0 left-0 w-1/3 h-1/3 bg-slate-100/50 blur-[120px] rounded-full translate-y-1/2 -translate-x-1/2"></div>

       <div class="max-w-7xl mx-auto px-6 relative z-10">
          <div data-reveal class="reveal text-center mb-24 md:mb-32">
             <div class="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-slate-100 border border-slate-200 mb-6">
                <span class="text-[10px] font-black uppercase tracking-widest text-slate-500">Módulos Inteligentes</span>
             </div>
             <h2 class="text-4xl md:text-6xl font-black tracking-tight mb-6">Inteligência de bastidor <br />para quem olha nos olhos</h2>
             <p class="text-slate-500 text-xl max-w-2xl mx-auto leading-relaxed">
                Cada detalhe da Ogni foi desenhado para remover barreiras administrativas, permitindo que sua presença clínica seja total.
             </p>
          </div>

          <div class="space-y-32 md:space-y-56">
             <div 
               v-for="(feature, i) in featuresList" 
               :key="i"
               data-reveal
               class="reveal flex flex-col items-center gap-12 lg:gap-24"
               :class="i % 2 === 0 ? 'md:flex-row' : 'md:flex-row-reverse'"
               :style="{ '--reveal-delay': '100ms' }"
             >
                <!-- Text Content -->
                <div class="flex-1 text-center md:text-left">
                   <div class="inline-flex items-center gap-2 text-emerald-600 font-bold text-sm tracking-wide mb-6">
                      <div class="w-8 h-px bg-emerald-200"></div>
                      {{ feature.highlight }}
                   </div>
                   <h3 class="text-3xl md:text-5xl font-black text-slate-900 mb-8 leading-tight">
                      {{ feature.title }}
                   </h3>
                   <p class="text-lg md:text-xl text-slate-500 leading-relaxed mb-10">
                      {{ feature.description }}
                   </p>
                   <button 
                     @click="openDemoModal"
                     class="group inline-flex items-center gap-3 text-slate-900 font-black text-lg hover:gap-5 transition-all"
                   >
                      Ver este módulo em ação
                      <ArrowRight class="w-6 h-6 text-slate-400 group-hover:text-slate-900" />
                   </button>
                </div>

                <!-- Visual Content (Image Placeholders) -->
                <div class="flex-1 w-full relative">
                   <div class="aspect-[4/3] rounded-[3.5rem] bg-paper-darker overflow-hidden shadow-2xl border border-white relative group">
                      <img 
                        :src="feature.image" 
                        :alt="feature.title" 
                        class="w-full h-full object-cover transition-transform duration-1000 group-hover:scale-110"
                      />
                      <!-- Glass Overlay -->
                      <div class="absolute inset-0 bg-gradient-to-tr from-slate-900/10 to-transparent"></div>
                      
                      <!-- Floating Icon Badge -->
                      <div class="absolute -top-8 -left-8 w-24 h-24 rounded-[2rem] bg-white shadow-2xl flex items-center justify-center text-slate-900 transition-all duration-500 group-hover:scale-110 group-hover:rotate-6 z-20">
                         <div class="w-16 h-16 rounded-2xl bg-slate-50 flex items-center justify-center">
                            <component :is="feature.icon" class="w-8 h-8 md:w-10 md:h-10" />
                         </div>
                      </div>
                      <!-- Glass Overlay -->
                   </div>
                   
                   <!-- Decorative element under the image -->
                   <div 
                     class="absolute -bottom-8 -right-8 w-full h-full border-2 border-slate-200 rounded-[3.5rem] -z-10 transition-transform duration-500 group-hover:translate-x-4 group-hover:translate-y-4"
                     :class="i % 2 === 0 ? '-right-8' : '-left-8'"
                   ></div>
                </div>
             </div>
          </div>
       </div>
    </section>

    <!-- Full-screen Mocked System Demo Modal -->
    <Teleport to="body">
      <transition 
        enter-active-class="transition duration-500 ease-out"
        enter-from-class="opacity-0 backdrop-blur-0"
        enter-to-class="opacity-100 backdrop-blur-md"
        leave-active-class="transition duration-300 ease-in"
        leave-from-class="opacity-100 backdrop-blur-md"
        leave-to-class="opacity-0 backdrop-blur-0"
      >
        <div v-if="isDemoModalOpen" class="fixed inset-0 z-[100] bg-slate-900/40 flex items-center justify-center p-4 md:p-8">
          <div 
            class="bg-paper w-full max-w-6xl h-full max-h-[90vh] rounded-[3rem] shadow-2xl overflow-hidden relative flex flex-col md:flex-row border border-white/40"
            @click.stop
          >
            <!-- Close Button -->
            <button 
              @click="closeDemoModal"
              class="absolute top-6 right-6 w-12 h-12 rounded-full bg-white/80 backdrop-blur shadow-sm flex items-center justify-center z-50 hover:bg-white transition-colors"
            >
              <div class="relative w-6 h-6">
                <div class="absolute inset-0 bg-slate-900 w-full h-0.5 rounded-full rotate-45 top-1/2 -translate-y-1/2"></div>
                <div class="absolute inset-0 bg-slate-900 w-full h-0.5 rounded-full -rotate-45 top-1/2 -translate-y-1/2"></div>
              </div>
            </button>

            <!-- Dashboard Simulation -->
            <div class="flex-1 p-8 md:p-10 overflow-hidden flex flex-col">
              <div class="flex items-center justify-between mb-8">
                <div>
                  <h3 class="text-2xl font-black text-slate-900">Dashboard Ogni</h3>
                  <p class="text-slate-500 text-sm">Visão geral do consultório em tempo real</p>
                </div>
              </div>

              <div class="grid grid-cols-1 md:grid-cols-2 gap-6 flex-1 overflow-hidden">
                <!-- Log Column -->
                <div class="flex flex-col gap-4 overflow-hidden">
                  <h4 class="text-xs font-black uppercase tracking-widest text-slate-400">Atividade Recente</h4>
                  <div class="flex-1 bg-paper-darker/50 rounded-3xl p-6 overflow-y-auto space-y-4 shadow-inner border border-white/50">
                    <div 
                      v-for="log in demoLog" 
                      :key="log.id"
                      class="flex gap-3 text-sm animate-fade-in-up"
                    >
                      <div :class="[
                        log.tone === 'ok' ? 'bg-emerald-500' : log.tone === 'warn' ? 'bg-orange-500' : 'bg-slate-400',
                        'w-1.5 h-1.5 rounded-full mt-1.5 shrink-0'
                      ]"></div>
                      <p class="text-slate-600">{{ log.text }}</p>
                    </div>
                  </div>
                </div>

                <!-- Appointments Column -->
                <div class="flex flex-col gap-4 overflow-hidden">
                  <h4 class="text-xs font-black uppercase tracking-widest text-slate-400">Agenda Hoje</h4>
                  <div class="flex-1 space-y-3 overflow-y-auto pr-2">
                    <div 
                      v-for="appt in demoAppointments" 
                      :key="appt.id"
                      class="bg-white p-5 rounded-2xl flex items-center justify-between shadow-sm border border-slate-100 animate-fade-in-up"
                    >
                      <div>
                        <span class="block text-[10px] font-black uppercase text-slate-400 mb-1">{{ appt.timeLabel }}</span>
                        <span class="font-bold text-slate-900">{{ appt.patient }}</span>
                      </div>
                      <div :class="demoStatusPillClass(appt.status)" class="px-3 py-1 rounded-full text-[10px] font-black uppercase tracking-wider">
                        {{ demoStatusLabel(appt.status) }}
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            </div>

            <!-- WhatsApp Simulation Side -->
            <div class="w-full md:w-80 bg-slate-900 p-8 flex flex-col">
              <div class="flex items-center gap-3 mb-8">
                <OrbRenderer :version="landingVersion" :size="32" state="speaking" :audio-reactive="false" :tuning="landingTuning" :state-tuning="landingStateTuning" />
                <div class="text-paper">
                  <span class="block text-xs font-black uppercase tracking-widest opacity-50">Atendimento IA</span>
                  <span class="font-bold">WhatsApp Business</span>
                </div>
              </div>

              <div class="flex-1 bg-slate-800/50 rounded-[2rem] p-4 overflow-hidden flex flex-col">
                <div class="flex-1 overflow-y-auto space-y-3 pr-1 scrollbar-hide">
                  <div 
                    v-for="msg in demoChat" 
                    :key="msg.id"
                    :class="msg.sender === 'ai' ? 'bg-white/10 text-paper' : 'bg-white text-slate-900 self-end ml-auto'"
                    class="p-3 rounded-2xl text-xs max-w-[85%] animate-fade-in-up"
                  >
                    {{ msg.text }}
                  </div>
                </div>
                <div class="mt-4 p-3 bg-white/5 rounded-xl border border-white/10 text-[10px] text-paper/40 italic text-center">
                  Simulando interação do paciente...
                </div>
              </div>
            </div>
          </div>
        </div>
      </transition>
    </Teleport>

    <!-- Trust -->
    <section id="trust" class="scroll-mt-24 md:scroll-mt-28 max-w-7xl mx-auto px-6 pb-6 md:pb-10">
      <div data-reveal class="reveal neu-flat rounded-[2.8rem] p-8 md:p-10">
        <div class="text-center mb-8 md:mb-10">
          <h2 class="text-3xl md:text-4xl font-black tracking-tight mb-4">Segurança e governança da IA</h2>
          <p class="text-slate-500">
            Automação operacional com limites explícitos: a autoria e a validação final são sempre do profissional.
          </p>
        </div>
        <div class="flex flex-wrap justify-center gap-2 md:gap-3 mb-8">
          <div
            v-for="badge in securityBadges"
            :key="badge.label"
            class="inline-flex items-center gap-2 px-3 py-2 rounded-2xl bg-paper border border-white/40 text-slate-700 text-[11px] font-black uppercase tracking-widest shadow-sm"
          >
            <component :is="badge.icon" class="w-4 h-4" />
            <span>{{ badge.label }}</span>
          </div>
        </div>
        <div class="grid grid-cols-1 md:grid-cols-3 gap-4 md:gap-5">
          <article
            v-for="(item, i) in governanceItems"
            :key="item.title"
            data-reveal
            class="reveal neu-flat neu-card-lift rounded-2xl p-6"
            :style="{ '--reveal-delay': `${i * 90}ms` }"
          >
            <div class="w-11 h-11 rounded-xl bg-paper flex items-center justify-center text-slate-700 mb-4">
              <component :is="item.icon" class="w-5 h-5" />
            </div>
            <h3 class="font-black text-slate-900 mb-2">{{ item.title }}</h3>
            <p class="text-sm text-slate-600 leading-relaxed">{{ item.description }}</p>
          </article>
        </div>
      </div>
    </section>

    <!-- Phase 2: Testimonials (Img 4 Style) -->
    <section class="max-w-7xl mx-auto px-6 py-24 md:py-32">
      <div data-reveal class="reveal text-center mb-16 md:mb-24">
        <h2 class="text-3xl md:text-5xl font-black tracking-tight mb-6">Quem usa sente a diferença na rotina</h2>
        <p class="text-slate-500 text-lg max-w-2xl mx-auto">Tempo operacional reduzido e mais atenção no que importa: o cuidado clínico.</p>
      </div>

      <div class="grid grid-cols-1 md:grid-cols-3 gap-8">
        <div 
          v-for="(test, i) in testimonials" 
          :key="i" 
          data-reveal 
          class="reveal p-8 rounded-[3rem] bg-paper-darker/30 backdrop-blur-sm shadow-xl border border-white/40 flex flex-col group hover:bg-white transition-all duration-500" 
          :style="{ '--reveal-delay': `${i * 110}ms` }"
        >
           <div class="flex gap-1 mb-6 opacity-40 group-hover:opacity-100 transition-opacity">
             <Star v-for="s in 5" :key="s" class="w-4 h-4 fill-emerald-500 text-emerald-500" />
           </div>
           
           <p class="text-xl italic text-slate-800 mb-10 leading-relaxed flex-1">"{{ test.content }}"</p>
           
           <div class="flex items-center gap-4 border-t border-slate-200/50 pt-8">
              <div class="relative">
                <img :src="test.avatar" class="w-14 h-14 rounded-full object-cover border-2 border-white shadow-md grayscale group-hover:grayscale-0 transition-all duration-500" />
                <div class="absolute -bottom-1 -right-1 w-5 h-5 bg-emerald-500 rounded-full border-2 border-white flex items-center justify-center">
                  <Check class="w-3 h-3 text-white" />
                </div>
              </div>
              <div>
                <span class="block font-black text-slate-900 group-hover:text-emerald-700 transition-colors">{{ test.name }}</span>
                <span class="text-xs font-bold text-slate-400 uppercase tracking-widest">{{ test.role }}</span>
              </div>
           </div>
        </div>
      </div>
    </section>

    <!-- Pricing Section (Alternative View Img 2) -->
    <section id="pricing" class="scroll-mt-24 max-w-7xl mx-auto px-6 pt-24 pb-32 bg-paper-darker/50 rounded-[4rem] relative z-10 border border-white/50">
      <div data-reveal class="reveal text-center mb-16">
        <div class="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-slate-100 border border-slate-200 mb-6">
          <span class="text-[10px] font-black uppercase tracking-widest text-slate-500">Planos e Valores</span>
        </div>
        <h2 class="text-4xl md:text-6xl font-black tracking-tight mb-6">Pronta para decolar sua clínica?</h2>
        <p class="text-slate-500 text-xl max-w-2xl mx-auto mb-12">
          Escolha o nível de suporte que faz sentido para o seu momento.
        </p>
        
        <!-- Toggle Monthly/Yearly -->
        <div class="flex items-center justify-center gap-5 mb-12">
          <span :class="!isYearly ? 'text-slate-900' : 'text-slate-400'" class="text-lg font-bold">Mensal</span>
          <button 
            @click="isYearly = !isYearly"
            class="w-16 h-8 bg-paper rounded-full relative p-1.5 neu-pressed transition-all duration-300"
          >
            <div 
              class="w-5 h-5 bg-slate-900 rounded-full transition-all duration-300 transform"
              :class="isYearly ? 'translate-x-8' : 'translate-x-0'"
            ></div>
          </button>
          <span :class="isYearly ? 'text-slate-900' : 'text-slate-400'" class="text-lg font-bold">Anual</span>
          <span class="bg-emerald-100 text-emerald-700 text-xs font-black px-3 py-1 rounded-full animate-bounce">20% OFF</span>
        </div>
      </div>

      <!-- Pricing Cards View -->
      <div v-if="!showComparisonTable" class="grid grid-cols-1 md:grid-cols-3 gap-8">
        <div 
          v-for="(plan, i) in plans" 
          :key="plan.name"
          data-reveal
          class="reveal relative p-10 rounded-[3.5rem] transition-all duration-500 flex flex-col group bg-white shadow-xl hover:shadow-2xl border border-white"
          :class="{ 'ring-4 ring-slate-900 ring-offset-4': plan.highlight }"
          :style="{ '--reveal-delay': `${i * 90}ms` }"
        >
          <div v-if="plan.highlight" class="absolute -top-5 left-1/2 -translate-x-1/2 bg-slate-900 text-white text-[10px] font-black uppercase tracking-widest px-6 py-2 rounded-full shadow-xl">
            {{ plan.badge }}
          </div>

          <div class="mb-8">
            <h3 class="text-2xl font-black mb-3">{{ plan.name }}</h3>
            <p class="text-slate-500 text-sm leading-relaxed">{{ plan.description }}</p>
          </div>

          <div class="mb-10">
            <span class="text-5xl font-black tracking-tighter text-slate-900">R$ {{ plan.price }}</span>
            <span class="text-slate-400 text-lg">/mês</span>
          </div>

          <ul class="space-y-5 mb-12 flex-1">
            <li v-for="feat in plan.features" :key="feat" class="flex items-center gap-4 text-slate-600 font-medium">
              <div class="w-6 h-6 rounded-full bg-emerald-50 flex items-center justify-center">
                 <Check class="w-4 h-4 text-emerald-600" />
              </div>
              {{ feat }}
            </li>
          </ul>

          <button
            @click="navigateToLogin"
            class="w-full py-5 rounded-[2rem] font-black transition-all tap-bounce duration-300 text-lg shadow-lg"
            :class="plan.highlight ? 'bg-slate-900 text-white hover:bg-slate-800' : 'bg-slate-100 text-slate-900 hover:bg-slate-200'"
          >
            {{ plan.buttonText }}
          </button>
        </div>
      </div>

      <!-- Comparison Table View (Img 2 Style) -->
      <div v-else data-reveal class="reveal overflow-hidden bg-white rounded-[4rem] shadow-2xl border border-white">
         <div class="overflow-x-auto">
            <table class="w-full text-left border-collapse">
               <thead>
                  <tr class="border-b border-slate-100">
                     <th class="p-8 text-slate-400 font-bold uppercase tracking-widest text-[10px] bg-slate-50/50">Recursos</th>
                     <th class="p-8 text-center bg-slate-50/50">
                        <span class="block text-xl font-black">Essência</span>
                        <span class="text-slate-400 text-xs font-bold">R$ 0</span>
                     </th>
                     <th class="p-8 text-center bg-slate-900 text-white relative">
                        <div class="absolute -top-3 left-1/2 -translate-x-1/2 bg-emerald-500 text-white text-[9px] font-black px-3 py-1 rounded-full uppercase">Favorito</div>
                        <span class="block text-xl font-black">Jornada</span>
                        <span class="text-slate-400 text-xs font-bold">R$ {{ isYearly ? '71' : '89' }}</span>
                     </th>
                     <th class="p-8 text-center bg-slate-50/50">
                        <span class="block text-xl font-black">Plenitude</span>
                        <span class="text-slate-400 text-xs font-bold">R$ {{ isYearly ? '199' : '249' }}</span>
                     </th>
                  </tr>
               </thead>
               <tbody>
                  <tr v-for="row in comparisonFeatures" :key="row.name" class="border-b border-slate-50 hover:bg-slate-50/30 transition-colors">
                     <td class="p-8 font-bold text-slate-900">{{ row.name }}</td>
                     <td class="p-8 text-center">
                        <Check v-if="row.essencia === true" class="w-5 h-5 text-slate-300 mx-auto" />
                        <span v-else-if="row.essencia" class="text-sm font-bold text-slate-500">{{ row.essencia }}</span>
                        <span v-else class="text-slate-200">—</span>
                     </td>
                     <td class="p-8 text-center bg-slate-900/5">
                        <CheckCircle2 v-if="row.jornada === true" class="w-6 h-6 text-emerald-500 mx-auto" />
                        <span v-else-if="row.jornada" class="text-sm font-black text-slate-900">{{ row.jornada }}</span>
                     </td>
                     <td class="p-8 text-center">
                        <CheckCircle2 v-if="row.plenitude === true" class="w-6 h-6 text-slate-600 mx-auto" />
                        <span v-else-if="row.plenitude" class="text-sm font-bold text-slate-700">{{ row.plenitude }}</span>
                     </td>
                  </tr>
               </tbody>
               <tfoot>
                  <tr>
                     <td class="p-8"></td>
                     <td class="p-8 text-center"><button @click="navigateToLogin" class="text-sm font-black text-slate-400">Começar</button></td>
                     <td class="p-8 text-center bg-slate-900/5"><button @click="navigateToLogin" class="ink-button px-6 py-3 rounded-2xl text-sm font-black">Escolher</button></td>
                     <td class="p-8 text-center"><button @click="navigateToLogin" class="text-sm font-black text-slate-900">Falar com Vendas</button></td>
                  </tr>
               </tfoot>
            </table>
         </div>
      </div>

      <!-- Comparison Toggle Button -->
      <div class="mt-16 text-center">
         <button 
           @click="showComparisonTable = !showComparisonTable"
           class="inline-flex items-center gap-3 px-8 py-4 rounded-2xl bg-white border border-slate-200 text-slate-600 font-bold hover:text-slate-900 hover:border-slate-900 transition-all shadow-sm"
         >
            <component :is="showComparisonTable ? ChevronUp : ChevronDown" class="w-5 h-5" />
            {{ showComparisonTable ? 'Ver resumo dos planos' : 'Ver comparação detalhada de recursos' }}
         </button>
      </div>
    </section>

    <!-- FAQ Section -->
    <section id="faq" class="scroll-mt-24 md:scroll-mt-28 max-w-3xl mx-auto px-6 py-16 md:py-20">
      <h2 data-reveal class="reveal text-3xl font-black tracking-tight mb-10 text-center text-slate-900">Perguntas Frequentes</h2>
      <div class="space-y-3">
        <div 
          v-for="(faq, index) in faqs" 
          :key="index"
          data-reveal
          class="reveal neu-flat neu-card-lift rounded-2xl overflow-hidden transition-all duration-300"
          :style="{ '--reveal-delay': `${index * 70}ms` }"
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
      <section class="max-w-7xl mx-auto px-6 py-10 md:py-14 mb-4">
        <div data-reveal class="reveal bg-slate-900 rounded-[3rem] p-9 md:p-12 text-center text-paper relative overflow-hidden group">
          <!-- Cube Texture Overlay -->
          <div class="absolute inset-0 bg-[url('https://www.transparenttextures.com/patterns/cubes.png')] opacity-10 pointer-events-none"></div>
          
          <div class="relative z-10 animate-fade-in-up">
            <h2 class="text-4xl md:text-5xl font-black tracking-tight mb-8 text-paper">
              Pronto para transformar sua clínica em um refúgio, e não em uma empresa de dados?
            </h2>
            <p class="text-slate-300 text-lg max-w-2xl mx-auto mb-12">
              Recupere tempo, fôlego e presença clínica com uma rotina administrativa que flui no seu ritmo.
            </p>
            <button
              @click="navigateToLogin"
              class="bg-paper text-slate-900 px-10 py-5 rounded-[1.5rem] text-xl font-black hover:scale-105 transition-all duration-300 tap-bounce shadow-2xl"
            >
              Começar Agora (Grátis por 7 dias)
            </button>
          </div>
          <!-- Decorative blobs -->
          <div class="absolute -right-20 -top-20 w-96 h-96 bg-emerald-500/10 rounded-full blur-[100px] group-hover:bg-emerald-500/20 transition-colors duration-1000"></div>
          <div class="absolute -left-20 -bottom-20 w-96 h-96 bg-blue-500/10 rounded-full blur-[100px] group-hover:bg-blue-500/20 transition-colors duration-1000"></div>
        </div>
      </section>

    <!-- Footer -->
    <footer class="max-w-7xl mx-auto px-6 pb-12 text-slate-400">
      <div class="flex flex-col md:flex-row justify-between items-center gap-8 pt-12 border-t border-slate-200">
        <div class="flex items-center gap-2">
           <div class="w-6 h-6 bg-slate-400 rounded-lg flex items-center justify-center">
            <span class="text-white font-black text-sm italic">O</span>
          </div>
          <span class="font-bold tracking-tight text-slate-600">Ogni</span>
        </div>
        
        <div class="flex gap-8 text-sm">
          <router-link to="/docs/overview" class="hover:text-slate-900 transition-colors">Termos</router-link>
          <router-link to="/docs/ai-assistant" class="hover:text-slate-900 transition-colors">Privacidade</router-link>
          <router-link to="/docs" class="hover:text-slate-900 transition-colors">Contato</router-link>
          <router-link to="/orb-test" class="hover:text-slate-900 transition-colors">Orb Explorer</router-link>
        </div>

        <p class="text-sm">© {{ currentYear }} Ogni. Todos os direitos reservados.</p>
      </div>
    </footer>
    </div>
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
  left: 0.62rem;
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
  padding: 0.08rem 0.12rem;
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
  position: absolute;
  left: 2.35rem;
  top: 50%;
  font-size: 0.62rem;
  font-weight: 800;
  letter-spacing: 0.12em;
  text-transform: uppercase;
  padding: 0.28rem 0.54rem;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.52);
  border: 1px solid rgba(129, 100, 60, 0.12);
  white-space: nowrap;
  opacity: 0;
  pointer-events: none;
  transform: translateY(-50%) translateX(-6px);
  transition: opacity 0.18s ease, transform 0.18s ease, background-color 0.25s ease;
}

.timeline-float-item:hover .timeline-float-label,
.timeline-float-item:focus-visible .timeline-float-label {
  opacity: 0.92;
  pointer-events: auto;
  transform: translateY(-50%) translateX(0);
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
  /* Keep labels hidden by default to avoid overlapping content. */
  background: rgba(255, 255, 255, 0.82);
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

.reveal {
  opacity: 0;
  transform: translate3d(0, 12px, 0);
  filter: blur(2px);
  transition:
    opacity 0.6s ease,
    transform 0.6s cubic-bezier(0.22, 1, 0.36, 1),
    filter 0.8s ease;
  transition-delay: var(--reveal-delay, 0ms);
  will-change: transform, opacity, filter;
}

.reveal.is-inview {
  opacity: 1;
  transform: translate3d(0, 0, 0);
  filter: none;
}

.modules-progress-indicator {
  position: relative;
  width: 3.35rem;
  height: 3.35rem;
  border-radius: 999px;
  display: grid;
  place-items: center;
  background: rgba(252, 246, 233, 0.9);
  border: 1px solid rgba(124, 96, 60, 0.2);
  box-shadow:
    0 8px 18px rgba(72, 55, 29, 0.18),
    inset 0 1px 0 rgba(255, 255, 255, 0.48);
  backdrop-filter: blur(4px);
}

.modules-progress-indicator.is-complete {
  box-shadow:
    0 10px 20px rgba(64, 48, 24, 0.22),
    inset 0 1px 0 rgba(255, 255, 255, 0.5);
}

.modules-progress-ring {
  width: 100%;
  height: 100%;
  transform: rotate(-90deg);
}

.modules-progress-track {
  fill: none;
  stroke: rgba(122, 95, 60, 0.22);
  stroke-width: 3;
}

.modules-progress-fill {
  fill: none;
  stroke: rgba(28, 21, 12, 0.94);
  stroke-linecap: round;
  stroke-width: 3;
  transition: stroke-dashoffset 0.12s linear;
}

.modules-progress-label {
  position: absolute;
  font-size: 0.61rem;
  line-height: 1;
  font-weight: 900;
  letter-spacing: 0.08em;
  color: rgba(46, 32, 16, 0.8);
  transition: opacity 0.22s ease;
}

.modules-progress-arrow {
  position: absolute;
  width: 1rem;
  height: 1rem;
  color: rgba(30, 21, 11, 0.95);
  transition: opacity 0.22s ease, transform 0.22s ease, color 0.22s ease;
}

.modules-progress-arrow-down {
  color: rgba(30, 21, 11, 0.96);
}

.modules-progress-arrow.is-ready {
  animation: modules-arrow-pulse 1.8s ease-in-out infinite;
}

@keyframes modules-arrow-pulse {
  0%,
  100% {
    transform: translateY(0) scale(1);
    opacity: 1;
  }
  50% {
    transform: translateY(2px) scale(1.04);
    opacity: 0.78;
  }
}

.mobile-orbit-backdrop-enter-active,
.mobile-orbit-backdrop-leave-active {
  transition: opacity 0.2s ease;
}

.modules-scroll-area {
  scrollbar-width: none;
  -ms-overflow-style: none;
}

.modules-scroll-area::-webkit-scrollbar {
  width: 0;
  height: 0;
  display: none;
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
  .ink-button,
  .reveal,
  .modules-progress-fill,
  .modules-progress-label,
  .modules-progress-arrow {
    transition: none !important;
  }

  .modules-progress-arrow.is-ready {
    animation: none !important;
  }

  .reveal {
    opacity: 1;
    transform: none;
    filter: none;
  }
}
</style>
