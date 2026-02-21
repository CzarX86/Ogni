<script setup lang="ts">
import { ref, nextTick, computed, watch, onMounted, onUnmounted } from 'vue'
import { useRoute } from 'vue-router'
import { api } from '@/services/api'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Sheet, SheetContent, SheetHeader, SheetTitle } from '@/components/ui/sheet'
import { Spinner } from '@/components/ui/spinner'
import VoiceDictationInput from '@/components/ui/VoiceDictationInput.vue'
import {
  Send,
  MessageSquare,
  X,
  ThumbsUp,
  ThumbsDown,
  CheckCircle2,
  AlertTriangle,
  Clock3,
  Loader2,
  ListTodo,
  ChevronDown,
  Ban,
  Trash2,
  Pin,
} from 'lucide-vue-next'
import { useAssistant } from '@/composables/useAssistant'
import { useUIPreferences } from '@/composables/useUIPreferences'
import { useAssistantSheet } from '@/composables/useAssistantSheet'
import AssistantOrb from '@/components/assistant/orb/AssistantOrb.vue'
import { toast } from '@/components/ui/sonner'
import { useDOMScout } from '@/composables/useDOMScout'
import { useAIDispatcher } from '@/composables/useAIDispatcher'
import {
  useAIAssistantTasks,
  type AssistantTask,
  type AssistantTaskHistoryEntry,
} from '@/composables/useAIAssistantTasks'
import AIAuthorizationModal from '@/components/assistant/AIAuthorizationModal.vue'

const { getSemanticContext } = useDOMScout()
const { dispatchAction, showAuthModal, pendingAction, resolvePendingAction, initializePermissions } = useAIDispatcher()

const { preferences, setOrbFloatingDesktopPinned, savePreferencesNow } = useUIPreferences()
const { isOpen, activeChannel, focusedTaskId, open, clearFocusedTask } = useAssistantSheet()
const { state: assistantState, setSpeaking, setSuccess, setError, setAnalyzing } = useAssistant()
const route = useRoute()

const channelTabs = [
  { id: 'chat', icon: MessageSquare, label: 'Chat' },
  { id: 'tasks', icon: ListTodo, label: 'Tarefas' },
] as const

type OnboardingHelpEntry = {
  title: string
  guidance: string
  items: Array<{
    id: string
    question: string
    answer: string
    aliases?: string[]
  }>
}

const onboardingHelpByStep: Record<number, OnboardingHelpEntry> = {
  1: {
    title: 'Boas-vindas',
    guidance: 'Explique o objetivo do onboarding, duração e o que pode ser ajustado depois.',
    items: [
      {
        id: 'fallback-1-1',
        question: 'O que vou configurar neste onboarding?',
        answer: 'Você vai configurar perfil profissional, agenda/disponibilidade, modelo de IA e integração com WhatsApp.'
      },
      {
        id: 'fallback-1-2',
        question: 'Posso pular etapas e ajustar depois?',
        answer: 'Sim. Você pode concluir e ajustar tudo depois em Configurações, sem perder o que já foi preenchido.'
      },
      {
        id: 'fallback-1-3',
        question: 'Quanto tempo leva para concluir tudo?',
        answer: 'Em geral, entre 3 e 8 minutos, dependendo do nível de detalhe que você quiser preencher agora.'
      }
    ]
  },
  2: {
    title: 'Perfil Profissional',
    guidance: 'Ajude a preencher nome, WhatsApp, CRP e bio com exemplos práticos e linguagem simples.',
    items: [
      {
        id: 'fallback-2-1',
        question: 'Qual formato correto do CRP?',
        answer: 'Use apenas números. O sistema aplica máscara automaticamente no padrão 00/0000000.'
      },
      {
        id: 'fallback-2-2',
        question: 'Como melhorar minha bio para pacientes?',
        answer: 'Foque em abordagem, público atendido, especialidades e linguagem acolhedora, com frases curtas e objetivas.'
      },
      {
        id: 'fallback-2-3',
        question: 'Meu WhatsApp deveria vir pré-preenchido?',
        answer: 'Sim. Quando validado por código no login, o número deve aparecer pré-preenchido no onboarding.'
      }
    ]
  },
  3: {
    title: 'Disponibilidade da Agenda',
    guidance: 'Explique a diferença entre status dos slots e como usar cabeçalho de dia, linha de horário e célula individual.',
    items: [
      {
        id: 'fallback-3-1',
        question: 'Qual a diferença entre Livre, Bloqueado, Flexível e Inativo?',
        answer: 'Livre: disponível para agendar. Bloqueado: indisponível. Flexível: não livre por padrão, mas negociável. Inativo: fora da rotina, usado quando não configurado.'
      },
      {
        id: 'fallback-3-2',
        question: 'Como bloquear um dia inteiro de uma vez?',
        answer: 'Clique no cabeçalho do dia (Seg, Ter...) para selecionar a coluna inteira e depois aplique o status desejado.'
      },
      {
        id: 'fallback-3-3',
        question: 'O que acontece se eu deixar horários vazios?',
        answer: 'Slots não configurados permanecem como Inativo e não serão sugeridos automaticamente pela IA para agendamento.'
      }
    ]
  },
  4: {
    title: 'Modelo de IA',
    guidance: 'Oriente como escolher o modelo inicial e quando trocar depois.',
    items: [
      {
        id: 'fallback-4-1',
        question: 'Qual modelo de IA devo escolher para começar?',
        answer: 'Se busca equilíbrio entre qualidade e custo, comece com o modelo rápido padrão. Você pode trocar depois sem problemas.'
      },
      {
        id: 'fallback-4-2',
        question: 'Posso trocar de modelo depois sem perder dados?',
        answer: 'Sim. A troca de modelo não apaga seus dados de perfil, agenda ou histórico.'
      },
      {
        id: 'fallback-4-3',
        question: 'Quando vale usar um modelo mais avançado?',
        answer: 'Quando você precisa de respostas mais elaboradas, maior nuance de linguagem e cenários com maior complexidade.'
      }
    ]
  },
  5: {
    title: 'Conexão com WhatsApp',
    guidance: 'Esclareça o que muda ao conectar agora vs depois e os benefícios práticos.',
    items: [
      {
        id: 'fallback-5-1',
        question: 'Preciso conectar o WhatsApp agora?',
        answer: 'Não é obrigatório. Você pode concluir o onboarding e conectar depois em Configurações.'
      },
      {
        id: 'fallback-5-2',
        question: 'Posso conectar depois sem perder nada?',
        answer: 'Sim. Conectar depois não remove o que você já configurou.'
      },
      {
        id: 'fallback-5-3',
        question: 'Quais benefícios imediatos dessa conexão?',
        answer: 'Permite mensagens operacionais mais rápidas e habilita fluxos automatizados de contato e lembretes.'
      }
    ]
  }
}
const defaultOnboardingHelp = onboardingHelpByStep[1] as OnboardingHelpEntry
const onboardingHelpCache = ref<Record<number, OnboardingHelpEntry>>({})

// AI Chat State
const message = ref('')
const messages = ref<{id?: string, role: 'user' | 'assistant', content: string, feedback?: 'like' | 'dislike'}[]>([])
const quickReplies = ref<string[]>([])
const isLoading = ref(false)
const chatContainer = ref<HTMLElement | null>(null)
const floatingOrbRef = ref<InstanceType<typeof AssistantOrb> | null>(null)
const dictationInputRef = ref<InstanceType<typeof VoiceDictationInput> | null>(null)
const expandedTaskId = ref<string | null>(null)
const hoveredOrbTaskId = ref<string | null>(null)
const showAllTasks = ref(false)
const TASK_PANEL_VISIBLE_LIMIT = 8
const CHAT_REQUEST_TIMEOUT_MS = 95_000
const {
  recentTasks,
  activeTasksCount,
  getStatusMeta,
  markTaskAsRead,
  clearAllTasks,
  cancelTask,
  canCancelTask,
} = useAIAssistantTasks()

type RectBox = { left: number; right: number; top: number; bottom: number }

const ORB_TRIGGER_SIZE_PX = 72
const DRAG_THRESHOLD_PX = 8
const EXCLUSION_PADDING_PX = 24
const PIN_VISIBLE_MS = 10_000
const AUTO_RETURN_IDLE_MS = 15_000
const AUTO_RETURN_OUTSIDE_INTERACTIONS = 2
const AUTO_RETURN_SCROLL_DELTA_PX = 140
const EXCLUSION_GRACE_MS = 10_000
const SCROLL_IGNORE_AFTER_EXCLUSION_MS = 4_000

const orbTriggerRootRef = ref<HTMLElement | null>(null)
const orbPointerActive = ref(false)
const orbIsDragging = ref(false)
const orbSuppressClick = ref(false)
const orbTempMoved = ref(false)
const orbPinVisible = ref(false)
const orbOutsideInteractions = ref(0)
const orbScrollDelta = ref(0)
const orbLastScrollY = ref(0)
const orbLastExclusionInteractionAt = ref(0)
const orbViewport = ref({ w: 0, h: 0 })
const orbExclusionRect = ref<RectBox | null>(null)
const orbDragBaselineRect = ref<DOMRect | null>(null)
const orbDragStart = ref({ x: 0, y: 0 })
const orbDragStartOffset = ref({ x: 0, y: 0 })
const orbOffset = ref({ x: 0, y: 0 })

let orbPinTimer: ReturnType<typeof setTimeout> | null = null
let orbIdleTimer: ReturnType<typeof setTimeout> | null = null
let orbAutoReturnListenersEnabled = false

const isDragCapableDesktop = () => {
  if (typeof window === 'undefined') return false
  if (window.innerWidth < 768) return false
  return window.matchMedia?.('(pointer:fine)').matches === true
}

const clamp = (value: number, min: number, max: number) => {
  return Math.min(max, Math.max(min, value))
}

const inflateRect = (rect: DOMRect, pad: number): RectBox => {
  return {
    left: rect.left - pad,
    right: rect.right + pad,
    top: rect.top - pad,
    bottom: rect.bottom + pad,
  }
}

const pointInRect = (x: number, y: number, rect: RectBox) => {
  return x >= rect.left && x <= rect.right && y >= rect.top && y <= rect.bottom
}

const isOrbPinned = computed(() => {
  if (preferences.value.orbPosition !== 'bottom-right') return false
  return Boolean(preferences.value.orbFloatingDesktop && isDragCapableDesktop())
})

const orbPinnedStyle = computed(() => {
  if (!isOrbPinned.value) return null
  const pinned = preferences.value.orbFloatingDesktop
  if (!pinned) return null
  const viewportH = orbViewport.value.h || (typeof window !== 'undefined' ? window.innerHeight : 0)
  const viewportW = orbViewport.value.w || (typeof window !== 'undefined' ? window.innerWidth : 0)
  if (!viewportH || !viewportW) return null

  const topInset = 72
  const bottomInset = 96
  const centerY = clamp(pinned.offsetY, 0, 1) * viewportH
  const minTop = topInset
  const maxTop = Math.max(minTop, viewportH - ORB_TRIGGER_SIZE_PX - bottomInset)
  const top = clamp(centerY - ORB_TRIGGER_SIZE_PX / 2, minTop, maxTop)

  return {
    top: `${top}px`,
    left: pinned.edge === 'left' ? '1rem' : undefined,
    right: pinned.edge === 'right' ? '1rem' : undefined,
    bottom: undefined,
  } as Record<string, string | undefined>
})

const orbTriggerWrapperClass = computed(() => {
  const classes = [
    'fixed z-[200] transition-all duration-700 cubic-bezier(0.16, 1, 0.3, 1)',
    isOpen.value ? 'opacity-0 translate-y-20 pointer-events-none scale-0' : 'opacity-100 translate-y-0 pointer-events-auto scale-100',
  ]
  if (!isOrbPinned.value) {
    classes.push('right-4 bottom-[max(5rem,calc(4rem+env(safe-area-inset-bottom)))]')
  }
  if (orbIsDragging.value) {
    classes.push('!duration-0 !transition-none')
  }
  return classes
})

const orbTriggerWrapperStyle = computed(() => {
  const style: Record<string, string> = {}
  if (orbPinnedStyle.value) {
    Object.assign(style, orbPinnedStyle.value)
  }
  if (orbOffset.value.x !== 0 || orbOffset.value.y !== 0) {
    style.translate = `${orbOffset.value.x}px ${orbOffset.value.y}px`
  }
  return style
})

const clearOrbTimers = () => {
  if (orbPinTimer) {
    clearTimeout(orbPinTimer)
    orbPinTimer = null
  }
  if (orbIdleTimer) {
    clearTimeout(orbIdleTimer)
    orbIdleTimer = null
  }
}

const disableOrbAutoReturnListeners = () => {
  if (!orbAutoReturnListenersEnabled || typeof window === 'undefined') return
  window.removeEventListener('pointerdown', onWindowPointerDownCapture, true)
  window.removeEventListener('scroll', onWindowScroll, true)
  orbAutoReturnListenersEnabled = false
}

const returnOrbToBaseline = () => {
  orbTempMoved.value = false
  orbPinVisible.value = false
  orbOutsideInteractions.value = 0
  orbScrollDelta.value = 0
  orbLastExclusionInteractionAt.value = 0
  orbExclusionRect.value = null
  orbDragBaselineRect.value = null
  orbOffset.value = { x: 0, y: 0 }
  clearOrbTimers()
  disableOrbAutoReturnListeners()
}

const scheduleOrbIdleReturn = () => {
  if (!orbTempMoved.value) return
  if (orbIdleTimer) clearTimeout(orbIdleTimer)
  orbIdleTimer = setTimeout(() => {
    if (!orbTempMoved.value) return
    const lastExclusion = orbLastExclusionInteractionAt.value
    if (lastExclusion && Date.now() - lastExclusion < EXCLUSION_GRACE_MS) {
      scheduleOrbIdleReturn()
      return
    }
    returnOrbToBaseline()
  }, AUTO_RETURN_IDLE_MS)
}

function onWindowPointerDownCapture(e: PointerEvent) {
  if (!orbTempMoved.value) return
  const root = orbTriggerRootRef.value
  if (root && e.target instanceof Node && root.contains(e.target)) return

  const rect = orbExclusionRect.value
  if (rect && pointInRect(e.clientX, e.clientY, rect)) {
    orbLastExclusionInteractionAt.value = Date.now()
    scheduleOrbIdleReturn()
    return
  }

  orbOutsideInteractions.value += 1
  if (orbOutsideInteractions.value >= AUTO_RETURN_OUTSIDE_INTERACTIONS) {
    returnOrbToBaseline()
    return
  }
  scheduleOrbIdleReturn()
}

function onWindowScroll() {
  if (!orbTempMoved.value) return
  if (typeof window === 'undefined') return

  const currentY = window.scrollY
  const delta = Math.abs(currentY - orbLastScrollY.value)
  orbLastScrollY.value = currentY
  orbScrollDelta.value += delta

  const lastExclusion = orbLastExclusionInteractionAt.value
  if (lastExclusion && Date.now() - lastExclusion < SCROLL_IGNORE_AFTER_EXCLUSION_MS) {
    scheduleOrbIdleReturn()
    return
  }

  if (orbScrollDelta.value >= AUTO_RETURN_SCROLL_DELTA_PX) {
    returnOrbToBaseline()
    return
  }
  scheduleOrbIdleReturn()
}

const enableOrbAutoReturnListeners = () => {
  if (orbAutoReturnListenersEnabled || typeof window === 'undefined') return
  window.addEventListener('pointerdown', onWindowPointerDownCapture, true)
  window.addEventListener('scroll', onWindowScroll, true)
  orbAutoReturnListenersEnabled = true
}

const clampOrbOffset = (x: number, y: number) => {
  const baseline = orbDragBaselineRect.value
  if (!baseline || typeof window === 'undefined') return { x, y }
  const viewportW = orbViewport.value.w || window.innerWidth
  const viewportH = orbViewport.value.h || window.innerHeight
  const margin = 8

  const minX = margin - baseline.left
  const maxX = (viewportW - margin) - baseline.right
  const minY = margin - baseline.top
  const maxY = (viewportH - margin) - baseline.bottom

  return {
    x: clamp(x, minX, maxX),
    y: clamp(y, minY, maxY),
  }
}

const armOrbTempMode = () => {
  if (orbOffset.value.x === 0 && orbOffset.value.y === 0) return
  orbTempMoved.value = true
  orbPinVisible.value = true
  orbOutsideInteractions.value = 0
  orbScrollDelta.value = 0
  orbLastScrollY.value = typeof window !== 'undefined' ? window.scrollY : 0
  orbLastExclusionInteractionAt.value = 0
  enableOrbAutoReturnListeners()
  scheduleOrbIdleReturn()

  if (orbPinTimer) clearTimeout(orbPinTimer)
  orbPinTimer = setTimeout(() => {
    orbPinVisible.value = false
  }, PIN_VISIBLE_MS)
}

const onOrbPointerDown = (e: PointerEvent) => {
  if (!showOrbTrigger.value) return
  if (preferences.value.orbPosition !== 'bottom-right') return
  if (!isDragCapableDesktop()) return
  if (e.button !== 0) return

  const target = e.target as HTMLElement | null
  if (target?.closest?.('[data-orb-dot="true"]')) return

  const root = orbTriggerRootRef.value
  if (!root) return

  orbPointerActive.value = true
  orbIsDragging.value = false
  orbSuppressClick.value = false
  orbDragStart.value = { x: e.clientX, y: e.clientY }
  orbDragStartOffset.value = { x: orbOffset.value.x, y: orbOffset.value.y }

  orbDragBaselineRect.value = root.getBoundingClientRect()
  orbExclusionRect.value = inflateRect(orbDragBaselineRect.value, EXCLUSION_PADDING_PX)
}

const onOrbPointerMove = (e: PointerEvent) => {
  if (!orbPointerActive.value) return
  if (!isDragCapableDesktop()) return

  const dx = e.clientX - orbDragStart.value.x
  const dy = e.clientY - orbDragStart.value.y
  if (!orbIsDragging.value) {
    if (Math.hypot(dx, dy) < DRAG_THRESHOLD_PX) return
    orbIsDragging.value = true
    orbSuppressClick.value = true
    orbTempMoved.value = false
    orbPinVisible.value = false
    disableOrbAutoReturnListeners()
    clearOrbTimers()
    const root = orbTriggerRootRef.value
    if (root) {
      try {
        root.setPointerCapture(e.pointerId)
      } catch {
        // Ignore pointer-capture failures.
      }
    }
  }

  const next = clampOrbOffset(orbDragStartOffset.value.x + dx, orbDragStartOffset.value.y + dy)
  orbOffset.value = next
}

const onOrbPointerUp = (e: PointerEvent) => {
  if (!orbPointerActive.value) return
  orbPointerActive.value = false

  const root = orbTriggerRootRef.value
  try {
    root?.releasePointerCapture(e.pointerId)
  } catch {
    // Ignore.
  }

  if (!orbIsDragging.value) return
  orbIsDragging.value = false
  armOrbTempMode()

  setTimeout(() => {
    orbSuppressClick.value = false
  }, 0)
}

const onOrbActivate = () => {
  if (orbSuppressClick.value || orbIsDragging.value) return
  open({ channel: 'chat' })
}

const onOrbPin = async () => {
  if (!orbTempMoved.value) return
  if (!isDragCapableDesktop()) return
  if (preferences.value.orbPosition !== 'bottom-right') return

  const root = orbTriggerRootRef.value
  if (!root || typeof window === 'undefined') return
  const rect = root.getBoundingClientRect()
  const viewportW = orbViewport.value.w || window.innerWidth
  const viewportH = orbViewport.value.h || window.innerHeight

  const centerX = rect.left + rect.width / 2
  const centerY = rect.top + rect.height / 2
  const edge = centerX < viewportW / 2 ? 'left' : 'right'
  const offsetY = clamp(centerY / viewportH, 0, 1)
  const previousPinned = preferences.value.orbFloatingDesktop
    ? { ...preferences.value.orbFloatingDesktop }
    : null
  setOrbFloatingDesktopPinned({ edge, offsetY })
  try {
    await savePreferencesNow()
    toast.success('Posição da Orb fixada.')
  } catch (error) {
    setOrbFloatingDesktopPinned(previousPinned)
    console.error('Failed to persist orb floating position', error)
    toast.error('Não foi possível fixar a posição agora.')
  } finally {
    returnOrbToBaseline()
  }
}

const updateOrbViewport = () => {
  if (typeof window === 'undefined') return
  orbViewport.value = { w: window.innerWidth, h: window.innerHeight }
}

const orbDotOffsets: Array<Record<string, string>> = [
  { top: '2px', left: '2px' },
  { top: '14px', left: '-3px' },
  { bottom: '10px', left: '-3px' },
  { bottom: '2px', left: '6px' },
  { top: '20px', left: '-2px' },
]

const orbTaskDots = computed(() => {
  return recentTasks.value
    .filter((task) => task.isUnread)
    .slice(0, orbDotOffsets.length)
    .map((task, index) => ({
      task,
      style: orbDotOffsets[index] || {},
    }))
})

const unreadTasksCount = computed(() => orbTaskDots.value.length)

const allTaskCards = computed<AssistantTask[]>(() => {
  const seen = new Set<string>()
  return recentTasks.value.filter((task) => {
    if (seen.has(task.id)) return false
    seen.add(task.id)
    return true
  })
})

const hiddenTaskCount = computed(() => {
  const count = allTaskCards.value.length - TASK_PANEL_VISIBLE_LIMIT
  return count > 0 ? count : 0
})

const taskCards = computed<AssistantTask[]>(() => {
  if (showAllTasks.value) return allTaskCards.value
  return allTaskCards.value.slice(0, TASK_PANEL_VISIBLE_LIMIT)
})

const hoveredOrbTask = computed<AssistantTask | null>(() => {
  if (!hoveredOrbTaskId.value) return null
  return recentTasks.value.find((task) => task.id === hoveredOrbTaskId.value) || null
})

const formatTaskTimestamp = (isoDate: string) => {
  const date = new Date(isoDate)
  if (Number.isNaN(date.getTime())) return ''
  return date.toLocaleString('pt-BR', {
    day: '2-digit',
    month: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
  })
}

const compactTaskUpdate = (text: string) => {
  const value = String(text || '').trim()
  if (value.length <= 68) return value
  return `${value.slice(0, 65)}...`
}

const getTaskTypeLabel = (type: AssistantTask['type']) => {
  if (type === 'reschedule_negotiation') return 'Reagendamento'
  if (type === 'cancel_now_reschedule_later') return 'Cancelamento'
  return 'Tarefa IA'
}

const getTaskStatusIcon = (status: AssistantTask['status']) => {
  if (status === 'completed') return CheckCircle2
  if (status === 'canceled') return Ban
  if (status === 'failed') return AlertTriangle
  if (status === 'in_progress') return Loader2
  return Clock3
}

const getTaskStatusIconClass = (status: AssistantTask['status']) => {
  if (status === 'completed') return 'text-emerald-300'
  if (status === 'canceled') return 'text-slate-300'
  if (status === 'failed') return 'text-rose-300'
  if (status === 'in_progress') return 'text-sky-300 animate-spin'
  return 'text-amber-300'
}

const getHistoryLabel = (type: AssistantTaskHistoryEntry['type']) => {
  if (type === 'created') return 'Criada'
  if (type === 'status') return 'Status'
  if (type === 'summary') return 'Resumo'
  if (type === 'title') return 'Título'
  return 'Atualização'
}

const clearChatMessages = () => {
  messages.value = []
  quickReplies.value = []
  message.value = ''
}

const clearTaskPanel = () => {
  const confirmed = window.confirm('Limpar todas as tarefas do painel da Orb?')
  if (!confirmed) return
  clearAllTasks()
  expandedTaskId.value = null
  hoveredOrbTaskId.value = null
}

const requestTaskCancel = (taskId: string) => {
  const confirmed = window.confirm('Cancelar esta ação pendente?')
  if (!confirmed) return
  const canceled = cancelTask(taskId, 'Ação cancelada manualmente no painel da Orb.')
  if (!canceled) {
    toast.info('Essa tarefa não está mais pendente.')
    return
  }
  toast.success('Ação pendente cancelada.')
}

const getTaskHistory = (task: AssistantTask): AssistantTaskHistoryEntry[] => {
  if (Array.isArray(task.history) && task.history.length > 0) {
    return task.history.slice().sort((a, b) => Date.parse(b.at) - Date.parse(a.at))
  }
  return [{
    id: `fallback_${task.id}`,
    type: 'update',
    message: task.latestUpdate,
    status: task.status,
    at: task.updatedAt,
  }]
}

const toggleTaskCard = (taskId: string) => {
  const shouldExpand = expandedTaskId.value !== taskId
  expandedTaskId.value = shouldExpand ? taskId : null
  if (shouldExpand) {
    markTaskAsRead(taskId)
  }
}

const openTaskDetailFromOrb = (taskId: string) => {
  open({ channel: 'tasks', taskId })
}

const isOnboardingRoute = computed(() => route.path === '/onboarding')
const onboardingStep = computed(() => {
  if (!isOnboardingRoute.value) return 1
  const raw = Array.isArray(route.query.step) ? route.query.step[0] : route.query.step
  const parsed = Number.parseInt(String(raw ?? ''), 10)
  if (!Number.isFinite(parsed)) return 1
  if (parsed < 1) return 1
  if (parsed > 5) return 5
  return parsed
})

const normalizeFaqText = (value: string): string => {
  return (value || '')
    .toLowerCase()
    .replace(/[^\p{L}\p{N}\s]/gu, ' ')
    .replace(/\s+/g, ' ')
    .trim()
}

const mapFaqPayload = (data: any): OnboardingHelpEntry | null => {
  const title = String(data?.title || '').trim()
  const guidance = String(data?.guidance || '').trim()
  const rawItems = Array.isArray(data?.items) ? data.items : []
  const items = rawItems
    .map((item: any, index: number) => ({
      id: String(item?.id || `faq-${index + 1}`),
      question: String(item?.question || '').trim(),
      answer: String(item?.answer || '').trim(),
      aliases: Array.isArray(item?.aliases) ? item.aliases.map((alias: any) => String(alias || '').trim()).filter(Boolean) : [],
    }))
    .filter((item: any) => item.question && item.answer)

  if (!title || !guidance || items.length === 0) return null
  return { title, guidance, items }
}

const fetchOnboardingHelp = async (step: number) => {
  if (onboardingHelpCache.value[step]) return
  try {
    const data: any = await api.get('/chat/onboarding-faq', { params: { step } })
    const mapped = mapFaqPayload(data)
    if (mapped) {
      onboardingHelpCache.value = {
        ...onboardingHelpCache.value,
        [step]: mapped,
      }
    }
  } catch (error) {
    console.error('Failed to load onboarding help:', error)
  }
}

const matchLocalFaqAnswer = (question: string, help: OnboardingHelpEntry): string | null => {
  const normalizedQuestion = normalizeFaqText(question)
  if (!normalizedQuestion) return null

  for (const item of help.items) {
    const candidates = [item.question, ...(item.aliases || [])]
    for (const candidate of candidates) {
      const normalizedCandidate = normalizeFaqText(candidate)
      if (!normalizedCandidate) continue
      if (normalizedQuestion === normalizedCandidate) return item.answer
      if (normalizedCandidate.length >= 6 && (
        normalizedQuestion.includes(normalizedCandidate) ||
        normalizedCandidate.includes(normalizedQuestion)
      )) {
        return item.answer
      }
    }
  }
  return null
}

const resolveOnboardingFaqAnswer = async (question: string): Promise<string | null> => {
  if (!isOnboardingRoute.value) return null
  const step = onboardingStep.value

  try {
    const resolved: any = await api.post('/chat/onboarding-faq/resolve', { question, step })
    if (resolved?.matched && resolved?.answer) {
      return String(resolved.answer)
    }
  } catch (error) {
    console.error('Failed to resolve onboarding help via backend:', error)
  }

  const help = onboardingHelpCache.value[step] || onboardingHelpByStep[step] || defaultOnboardingHelp
  return matchLocalFaqAnswer(question, help)
}

const onboardingHelp = computed<OnboardingHelpEntry>(() => {
  return onboardingHelpCache.value[onboardingStep.value] || onboardingHelpByStep[onboardingStep.value] || defaultOnboardingHelp
})
const onboardingQuickReplies = computed(() => {
  if (!isOnboardingRoute.value) return []
  return onboardingHelp.value.items.map((item) => item.question)
})

const pageContext = computed(() => {
  const path = route.path
  if (path === '/onboarding') return `Onboarding - Etapa ${onboardingStep.value}: ${onboardingHelp.value.title}`
  if (path === '/') return 'Agenda/Calendário'
  if (path.startsWith('/patients/')) return 'Detalhes do Paciente'
  if (path === '/patients') return 'Lista de Pacientes'
  if (path === '/finance') return 'Financeiro'
  if (path === '/accountant') return 'Portal do Contador'
  return 'Navegação Geral'
})

const buildDomContext = () => {
  const semanticContext = getSemanticContext()
  if (!isOnboardingRoute.value) return semanticContext

  const faqBlock = onboardingHelp.value.items.map((item) => `- ${item.question}`).join('\n')
  return `${semanticContext}

Guia da etapa atual do onboarding:
etapa=${onboardingStep.value}
titulo=${onboardingHelp.value.title}
orientacao=${onboardingHelp.value.guidance}
faq:
${faqBlock}`
}

const isAbortError = (error: unknown) => {
  if (!error || typeof error !== 'object') return false
  const name = String((error as any)?.name || '')
  const message = String((error as any)?.message || '').toLowerCase()
  return name === 'AbortError' || message.includes('abort') || message.includes('timeout')
}

const resolveChatErrorMessage = (error: unknown) => {
  if (isAbortError(error)) {
    return 'Nao foi possivel executar sua solicitacao no prazo. Tente novamente.'
  }
  const detail = (error as any)?.response?.data?.detail || (error as any)?.message
  if (typeof detail === 'string' && detail.trim().length > 0) {
    return detail.trim()
  }
  return 'Erro ao processar mensagem.'
}

const scrollToBottom = async () => {
  await nextTick()
  if (chatContainer.value) {
    chatContainer.value.scrollTop = chatContainer.value.scrollHeight
  }
}

const flushPendingDictation = async () => {
  if (dictationInputRef.value?.isSessionActive()) {
    await dictationInputRef.value.sendDictation()
  }
}

const sendMessage = async () => {
  if (isLoading.value) return
  await flushPendingDictation()
  const userMsg = message.value.trim()
  if (!userMsg) return
  messages.value.push({ role: 'user', content: userMsg })
  message.value = ''
  quickReplies.value = []
  isLoading.value = true
  setAnalyzing()
  scrollToBottom()
  try {
    const faqAnswer = await resolveOnboardingFaqAnswer(userMsg)
    if (faqAnswer) {
      messages.value.push({
        id: `faq_${Date.now()}`,
        role: 'assistant',
        content: faqAnswer,
      })
      setSpeaking(faqAnswer)
      setSuccess()
      return
    }

    const controller = new AbortController()
    const timeoutId = window.setTimeout(() => {
      controller.abort('Chat request timeout')
    }, CHAT_REQUEST_TIMEOUT_MS)
    let response: any
    try {
      response = await api.post('/chat/', {
        message: userMsg,
        context: {
          page: pageContext.value,
          path: route.path,
          onboarding_step: isOnboardingRoute.value ? onboardingStep.value : undefined,
          dom_context: buildDomContext(),
        },
      }, {
        signal: controller.signal,
      })
    } finally {
      window.clearTimeout(timeoutId)
    }

    messages.value.push({
      id: response.message_id || Math.random().toString(36).substring(7),
      role: 'assistant',
      content: response.response,
    })

    if (response.actions && response.actions.length > 0) {
      for (const action of response.actions) {
        if (action?.type === 'quick_replies') {
          const options = action?.data?.options
          if (Array.isArray(options)) {
            quickReplies.value = options.map((option: any) => String(option)).filter(Boolean).slice(0, 6)
          }
          continue
        }
        await dispatchAction(action)
      }
    }
    setSpeaking(response.response)
    setSuccess()
  } catch (error) {
    const failureMessage = resolveChatErrorMessage(error)
    messages.value.push({ role: 'assistant', content: failureMessage })
    toast.error(failureMessage)
    setError()
  } finally {
    isLoading.value = false
    scrollToBottom()
  }
}

const sendQuickReply = async (reply: string) => {
  if (!reply || isLoading.value) return
  message.value = reply
  await sendMessage()
}

const submitFeedback = async (msgIdx: number, rating: 'like' | 'dislike') => {
  const msg = messages.value[msgIdx]
  if (!msg || !msg.id || msg.role !== 'assistant') return

  try {
    msg.feedback = rating

    await api.post('/feedback/', {
      message_id: msg.id,
      content: msg.content,
      rating,
      path: route.path,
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

const showOrbTrigger = computed(() => {
  if (isOnboardingRoute.value) return true
  return preferences.value.orbPosition === 'bottom-right'
})

watch(showOrbTrigger, (visible) => {
  if (!visible) {
    returnOrbToBaseline()
  }
}, { immediate: true })

watch(() => preferences.value.orbPosition, () => {
  returnOrbToBaseline()
})

watch([isOnboardingRoute, onboardingStep], ([isOnboarding, step]) => {
  if (!isOnboarding) return
  fetchOnboardingHelp(step)
}, { immediate: true })

watch(isOpen, (newVal, oldVal) => {
  if (!newVal) {
    dictationInputRef.value?.cancelDictation()
  }
  if (oldVal === true && newVal === false) {
    setTimeout(() => {
      floatingOrbRef.value?.checkHoverState()
    }, 100)
  }
})

watch(recentTasks, (tasks) => {
  if (tasks.length === 0) {
    expandedTaskId.value = null
    hoveredOrbTaskId.value = null
    return
  }
  if (expandedTaskId.value && !tasks.some((task) => task.id === expandedTaskId.value)) {
    expandedTaskId.value = null
  }
  if (hoveredOrbTaskId.value && !tasks.some((task) => task.id === hoveredOrbTaskId.value)) {
    hoveredOrbTaskId.value = null
  }
}, { immediate: true })

watch(focusedTaskId, (taskId) => {
  if (!taskId) return
  expandedTaskId.value = taskId
  markTaskAsRead(taskId)
  clearFocusedTask()
})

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

onMounted(() => {
  updateOrbViewport()
  if (typeof window !== 'undefined') {
    window.addEventListener('resize', updateOrbViewport)
  }
})

onUnmounted(() => {
  clearOrbTimers()
  disableOrbAutoReturnListeners()
  if (typeof window !== 'undefined') {
    window.removeEventListener('resize', updateOrbViewport)
  }
})
</script>

<template>
  <Sheet v-model:open="isOpen">
    <div
      v-if="showOrbTrigger"
      ref="orbTriggerRootRef"
      :class="orbTriggerWrapperClass"
      :style="orbTriggerWrapperStyle"
      @pointerdown="onOrbPointerDown"
      @pointermove="onOrbPointerMove"
      @pointerup="onOrbPointerUp"
      @pointercancel="onOrbPointerUp"
    >
      <div class="group/orb relative pointer-events-auto">
        <button
          type="button"
          class="rounded-full bg-transparent border-none p-0 cursor-pointer select-none"
          @click="onOrbActivate"
        >
          <AssistantOrb
            ref="floatingOrbRef"
            :size="72"
            :state="assistantState"
            :audio-reactive="true"
            class="shadow-[0_0_50px_rgba(16,185,129,0.2)] border-none hover:shadow-[0_0_80px_rgba(16,185,129,0.4)] transition-shadow duration-500"
          />
        </button>

        <button
          v-if="orbTempMoved && orbPinVisible && preferences.orbPosition === 'bottom-right'"
          type="button"
          data-orb-dot="true"
          class="absolute -top-2 -left-2 h-7 w-7 rounded-full border border-emerald-300/50 bg-slate-950/90 text-emerald-200 shadow-2xl flex items-center justify-center pointer-events-auto hover:bg-slate-900"
          title="Fixar nova posição"
          @click.stop="onOrbPin"
        >
          <Pin class="w-4 h-4" />
        </button>
        <div class="absolute -inset-4 pointer-events-none">
          <button
            v-for="dot in orbTaskDots"
            :key="dot.task.id"
            type="button"
            data-orb-dot="true"
            :style="dot.style"
            :class="[
              'absolute h-3 w-3 rounded-full border transition-all duration-300 pointer-events-auto',
              getStatusMeta(dot.task.status).dotClass,
              hoveredOrbTaskId === dot.task.id
                ? 'opacity-100 scale-110 ring-2 ring-emerald-200/70'
                : 'opacity-20 scale-90 group-hover/orb:opacity-85 group-hover/orb:scale-105 group-hover/orb:animate-orb-dot-pulse'
            ]"
            @mouseenter="hoveredOrbTaskId = dot.task.id"
            @mouseleave="hoveredOrbTaskId = null"
            @click.stop="openTaskDetailFromOrb(dot.task.id)"
          >
            <span class="sr-only">{{ dot.task.title }}</span>
          </button>
          <div
            v-if="hoveredOrbTask"
            class="absolute bottom-full right-0 mb-4 w-[252px] rounded-2xl border border-slate-700/80 bg-slate-950/95 px-3 py-2.5 shadow-2xl pointer-events-none"
          >
            <div class="flex items-center justify-between gap-2">
              <div class="inline-flex items-center gap-1.5">
                <component :is="getTaskStatusIcon(hoveredOrbTask.status)" :class="['w-3.5 h-3.5', getTaskStatusIconClass(hoveredOrbTask.status)]" />
                <span class="text-[10px] font-black uppercase tracking-[0.12em] text-slate-200">{{ getTaskTypeLabel(hoveredOrbTask.type) }}</span>
              </div>
              <span :class="['rounded-full border px-2 py-0.5 text-[10px] font-bold', getStatusMeta(hoveredOrbTask.status).chipClass]">
                {{ getStatusMeta(hoveredOrbTask.status).label }}
              </span>
            </div>
            <p class="mt-1 text-[11px] font-semibold text-slate-100 truncate">{{ hoveredOrbTask.title }}</p>
            <p class="mt-1 text-[10px] text-slate-300 leading-tight">{{ compactTaskUpdate(hoveredOrbTask.latestUpdate) }}</p>
            <p class="mt-1 text-[9px] text-slate-400">{{ formatTaskTimestamp(hoveredOrbTask.updatedAt) }}</p>
          </div>
        </div>
        <div class="absolute -top-1 -right-1 flex h-5 w-5 pointer-events-none">
          <span class="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75"></span>
          <span class="relative inline-flex rounded-full h-5 w-5 bg-emerald-500 border-2 border-white/20 shadow-[0_0_10px_rgba(16,185,129,0.5)]"></span>
        </div>

        <div class="absolute top-full right-0 mt-3 opacity-0 group-hover/orb:opacity-100 translate-y-2 group-hover/orb:translate-y-0 transition-all duration-300 pointer-events-none">
          <div class="px-3 py-1.5 rounded-xl border border-emerald-500/35 bg-slate-950/90 text-[10px] font-bold text-emerald-300 uppercase tracking-widest whitespace-nowrap shadow-2xl">
            {{ unreadTasksCount > 0 ? `${unreadTasksCount} novidade(s)` : (activeTasksCount > 0 ? `${activeTasksCount} tarefa(s) ativa(s)` : 'Falar com Assistente') }}
          </div>
        </div>
      </div>
    </div>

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

      <div class="absolute inset-0 pointer-events-none overflow-hidden opacity-40">
        <div class="absolute -top-[10%] -right-[10%] w-[60%] h-[40%] bg-emerald-500/10 blur-[120px] rounded-full"></div>
        <div class="absolute bottom-[20%] -left-[10%] w-[50%] h-[30%] bg-emerald-500/10 blur-[100px] rounded-full"></div>
      </div>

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
          <Button variant="ghost" size="icon" class="text-slate-300 hover:text-white hover:bg-white/10 rounded-full transition-colors" @click="isOpen = false">
            <X class="w-5 h-5" />
          </Button>
        </SheetTitle>

        <div class="flex bg-slate-900/65 p-1 rounded-2xl mt-8 border border-slate-700/70">
          <button
            v-for="tab in channelTabs"
            :key="tab.id"
            type="button"
            @click="activeChannel = tab.id"
            :class="[
              'flex-1 flex items-center justify-center gap-2 py-2.5 rounded-xl text-[10px] font-bold uppercase tracking-wider transition-all duration-400',
              activeChannel === tab.id ? 'bg-slate-800/90 text-white border border-slate-500/60 shadow-lg' : 'text-slate-300 hover:text-white'
            ]"
          >
            <component :is="tab.icon" class="w-3.5 h-3.5" :class="activeChannel === tab.id ? 'text-emerald-400' : ''" />
            {{ tab.label }}
          </button>
        </div>
      </SheetHeader>

      <div class="flex-1 flex flex-col overflow-hidden relative z-10">
        <div v-show="activeChannel === 'chat'" class="flex-1 flex flex-col h-full overflow-hidden">
          <div class="px-4 md:px-6 pt-2 shrink-0">
            <div class="px-1 flex items-center justify-between">
              <span class="text-[10px] font-bold text-slate-300 uppercase tracking-widest">{{ pageContext }}</span>
              <div class="flex items-center gap-2">
                <span class="text-[10px] text-slate-400 italic">Contexto atual</span>
                <Button
                  type="button"
                  variant="ghost"
                  size="sm"
                  class="h-7 rounded-lg px-2 text-[10px] text-slate-300 hover:text-white hover:bg-slate-800/80"
                  @click="clearChatMessages"
                >
                  <Trash2 class="w-3 h-3 mr-1" />
                  Limpar chat
                </Button>
              </div>
            </div>
          </div>

          <div ref="chatContainer" class="flex-1 p-6 overflow-y-auto space-y-6 scrollbar-hide">
            <div v-if="isOnboardingRoute" class="rounded-2xl border border-emerald-400/30 bg-emerald-500/10 p-4 space-y-3">
              <div>
                <p class="text-[10px] font-black uppercase tracking-[0.14em] text-emerald-300">Ajuda de Onboarding</p>
                <p class="mt-1 text-sm font-semibold text-slate-100">Etapa {{ onboardingStep }}: {{ onboardingHelp.title }}</p>
                <p class="mt-1 text-xs text-slate-200 leading-relaxed">{{ onboardingHelp.guidance }}</p>
              </div>
              <div class="flex flex-wrap gap-2">
                <Button
                  v-for="reply in onboardingQuickReplies"
                  :key="`onboarding-${reply}`"
                  type="button"
                  variant="outline"
                  class="h-8 rounded-full text-[10px] font-black uppercase tracking-wider border-emerald-400/40 bg-slate-900/60 text-emerald-100 hover:bg-slate-800"
                  @click="sendQuickReply(reply)"
                >
                  {{ reply }}
                </Button>
              </div>
            </div>

            <div v-if="messages.length === 0" class="text-center py-20 flex flex-col items-center gap-6">
              <div class="w-20 h-20 rounded-3xl bg-slate-900/70 border border-slate-700/80 flex items-center justify-center text-slate-400 relative group">
                <div class="absolute inset-0 bg-emerald-500/5 blur-2xl opacity-0 group-hover:opacity-100 transition-opacity"></div>
                <MessageSquare class="w-10 h-10 relative z-10" />
              </div>
              <div class="space-y-2">
                <p class="text-lg font-semibold text-slate-100">Olá! Como posso ser útil?</p>
                <p class="text-xs text-slate-300 max-w-[240px] mt-1 mx-auto leading-relaxed">
                  {{ isOnboardingRoute
                    ? 'Estou em modo FAQ do onboarding. Posso explicar esta etapa e orientar o próximo passo.'
                    : 'Consulte pacientes, verifique sua agenda ou preencha evoluções com linguagem natural.' }}
                </p>
              </div>
            </div>

            <div
              v-for="(msg, idx) in messages"
              :key="idx"
              :class="['flex', msg.role === 'user' ? 'justify-end' : 'justify-start']"
              class="animate-fade-in-up"
            >
              <div :class="[
                'max-w-[85%] rounded-[24px] px-5 py-3.5 text-sm transition-all duration-300',
                msg.role === 'user'
                  ? 'bg-gradient-to-br from-emerald-600 to-emerald-700 text-white rounded-tr-none shadow-[0_10px_30px_rgba(16,185,129,0.3)] border border-white/10'
                  : 'bg-slate-800/90 text-slate-100 border border-slate-600/80 rounded-tl-none backdrop-blur-md shadow-xl'
              ]">
                <div class="leading-relaxed">{{ msg.content }}</div>
                <div v-if="msg.role === 'assistant'" class="mt-2 pt-2 border-t border-slate-600/60 flex items-center justify-between">
                  <div class="flex items-center gap-2">
                    <button
                      @click="submitFeedback(idx, 'like')"
                      :class="['p-1 rounded-md transition-colors', msg.feedback === 'like' ? 'text-emerald-300 bg-emerald-400/15' : 'text-slate-300 hover:text-white']"
                    >
                      <ThumbsUp class="w-3 h-3" />
                    </button>
                    <button
                      @click="submitFeedback(idx, 'dislike')"
                      :class="['p-1 rounded-md transition-colors', msg.feedback === 'dislike' ? 'text-rose-300 bg-rose-400/15' : 'text-slate-300 hover:text-white']"
                    >
                      <ThumbsDown class="w-3 h-3" />
                    </button>
                  </div>
                  <div class="text-[9px] text-slate-300">Assistente</div>
                </div>
                <div v-else class="text-[9px] mt-1.5 text-emerald-100/90 flex justify-end">Você</div>
              </div>
            </div>

            <div v-if="isLoading" class="flex justify-start animate-fade-in-up">
              <div class="bg-slate-800/90 px-6 py-4 rounded-[24px] rounded-tl-none border border-slate-600/75 flex gap-2">
                <span class="w-1.5 h-1.5 rounded-full bg-emerald-500 animate-bounce [animation-delay:-0.3s]"></span>
                <span class="w-1.5 h-1.5 rounded-full bg-emerald-500 animate-bounce [animation-delay:-0.15s]"></span>
                <span class="w-1.5 h-1.5 rounded-full bg-emerald-500 animate-bounce"></span>
              </div>
            </div>

            <div v-if="quickReplies.length > 0 && !isLoading" class="flex flex-wrap gap-2 pt-1">
              <Button
                v-for="reply in quickReplies"
                :key="reply"
                type="button"
                variant="outline"
                class="h-8 rounded-full text-[10px] font-black uppercase tracking-wider border-slate-500/70 bg-slate-900/70 text-slate-100 hover:bg-slate-800"
                @click="sendQuickReply(reply)"
              >
                {{ reply }}
              </Button>
            </div>
          </div>

          <div class="p-4 md:p-6 pb-safe relative">
            <form @submit.prevent="sendMessage" class="relative group">
              <div class="absolute -inset-0.5 bg-gradient-to-r from-emerald-500/20 via-emerald-500/20 to-emerald-500/20 rounded-[24px] blur opacity-0 group-focus-within:opacity-100 transition duration-1000"></div>

              <div class="relative bg-slate-950/85 border border-slate-600/75 rounded-[24px] p-1.5 backdrop-blur-xl group-focus-within:border-emerald-400 transition-all shadow-2xl">
                <div class="flex items-center gap-2">
                  <Input
                    v-model="message"
                    placeholder="Comande sua clínica..."
                    class="flex-1 !bg-transparent border-none focus-visible:ring-0 !text-slate-100 !placeholder:text-slate-400 h-11 px-4 text-sm font-medium"
                  />

                  <Button
                    type="submit"
                    :disabled="isLoading || !message.trim()"
                    size="icon"
                    class="h-10 w-10 rounded-2xl bg-emerald-500 text-slate-950 hover:bg-emerald-400 transition-all duration-300 shadow-[0_10px_20px_rgba(16,185,129,0.35)] active:scale-90 disabled:opacity-45 disabled:bg-slate-700 disabled:text-slate-300"
                  >
                    <Spinner v-if="isLoading" class="w-4 h-4" />
                    <Send v-else class="w-4 h-4" />
                  </Button>
                </div>
                <VoiceDictationInput
                  ref="dictationInputRef"
                  v-model="message"
                  theme="dark"
                  preview-placeholder="Dite sua mensagem"
                  start-title="Iniciar ditado por voz"
                  :disabled="isLoading"
                />
              </div>
            </form>
          </div>
        </div>

        <div v-show="activeChannel === 'tasks'" class="flex-1 px-3 py-3 md:px-4 md:py-4 overflow-y-auto scrollbar-hide space-y-2.5">
          <div class="rounded-xl border border-slate-700/70 bg-slate-950/65 px-3 py-2.5">
            <div class="flex items-center justify-between gap-2">
              <div>
                <p class="text-[10px] font-black uppercase tracking-[0.16em] text-emerald-300">Tarefas Delegadas</p>
                <p class="mt-0.5 text-[10px] text-slate-300">Status, resumo e histórico em cards compactos.</p>
              </div>
              <div class="flex items-center gap-1.5">
                <span class="rounded-full border border-emerald-400/40 bg-emerald-500/15 px-1.5 py-0.5 text-[9px] font-bold text-emerald-200">
                  {{ activeTasksCount }} ativa(s)
                </span>
                <Button
                  type="button"
                  variant="ghost"
                  size="sm"
                  class="h-6 rounded-md px-1.5 text-[9px] text-slate-300 hover:text-white hover:bg-slate-800/80"
                  @click="clearTaskPanel"
                >
                  <Trash2 class="w-2.5 h-2.5 mr-1" />
                  Limpar
                </Button>
              </div>
            </div>
          </div>

          <div v-if="hiddenTaskCount > 0" class="rounded-lg border border-slate-700/70 bg-slate-900/55 px-2.5 py-2 text-[10px] text-slate-300 flex items-center justify-between gap-2">
            <span>
              Mostrando {{ taskCards.length }} de {{ allTaskCards.length }} tarefas.
            </span>
            <Button
              type="button"
              variant="ghost"
              size="sm"
              class="h-6 rounded-md px-1.5 text-[9px] text-slate-200 hover:bg-slate-800/80"
              @click="showAllTasks = !showAllTasks"
            >
              {{ showAllTasks ? 'Ocultar histórico' : `Ver +${hiddenTaskCount}` }}
            </Button>
          </div>

          <div v-if="taskCards.length === 0" class="rounded-lg border border-slate-700/70 bg-slate-900/50 px-2.5 py-2.5 text-[10px] text-slate-300">
            Nenhuma tarefa delegada ainda. Use as ações da timeline para começar.
          </div>

          <article
            v-for="task in taskCards"
            :key="task.id"
            :class="[
              'rounded-xl border p-2.5 transition-colors',
              expandedTaskId === task.id
                ? 'border-emerald-400/60 bg-slate-800/90'
                : 'border-slate-700/80 bg-slate-900/65 hover:bg-slate-800/80'
            ]"
          >
            <button type="button" class="w-full text-left" @click="toggleTaskCard(task.id)">
              <div class="flex items-start justify-between gap-2">
                <div class="min-w-0">
                  <div class="inline-flex items-center gap-1.5">
                    <component :is="getTaskStatusIcon(task.status)" :class="['w-3.5 h-3.5', getTaskStatusIconClass(task.status)]" />
                    <p class="text-[9px] font-black uppercase tracking-[0.1em] text-slate-300">{{ getTaskTypeLabel(task.type) }}</p>
                  </div>
                  <p class="mt-0.5 text-[13px] font-semibold text-slate-100 truncate">{{ task.title }}</p>
                </div>
                <div class="flex items-center gap-1">
                  <Button
                    v-if="canCancelTask(task.id)"
                    type="button"
                    variant="ghost"
                    size="sm"
                    class="h-6 rounded-md px-1.5 text-[9px] text-amber-200 hover:text-amber-100 hover:bg-amber-500/20"
                    @click.stop="requestTaskCancel(task.id)"
                  >
                    <Ban class="w-2.5 h-2.5 mr-1" />
                    Cancelar
                  </Button>
                  <span v-if="task.isUnread" class="h-2 w-2 rounded-full bg-emerald-400 animate-pulse"></span>
                  <span :class="['rounded-full border px-1.5 py-0 text-[9px] font-bold', getStatusMeta(task.status).chipClass]">
                    {{ getStatusMeta(task.status).label }}
                  </span>
                  <ChevronDown :class="['w-3.5 h-3.5 text-slate-400 transition-transform', expandedTaskId === task.id ? 'rotate-180' : '']" />
                </div>
              </div>

              <p class="mt-1.5 text-[10px] text-slate-300 leading-relaxed">{{ task.summary || compactTaskUpdate(task.latestUpdate) }}</p>
              <p class="mt-0.5 text-[9px] text-slate-400">Atualizada em {{ formatTaskTimestamp(task.updatedAt) }}</p>
            </button>

            <div v-if="expandedTaskId === task.id" class="mt-2.5 space-y-2">
              <div class="rounded-lg border border-slate-700/70 bg-slate-950/60 px-2.5 py-2">
                <p class="text-[9px] font-black uppercase tracking-[0.12em] text-slate-300">Resumo</p>
                <p class="mt-1 text-[11px] leading-relaxed text-slate-100">{{ task.summary || task.latestUpdate }}</p>
              </div>

              <div class="rounded-lg border border-slate-700/70 bg-slate-950/60 px-2.5 py-2">
                <p class="text-[9px] font-black uppercase tracking-[0.12em] text-slate-300">Histórico</p>
                <div class="mt-1.5 max-h-36 space-y-1.5 overflow-y-auto pr-0.5">
                  <div v-for="entry in getTaskHistory(task)" :key="entry.id" class="rounded-md border border-slate-700/70 bg-slate-900/70 px-2 py-1.5">
                    <div class="flex items-center justify-between gap-2">
                      <span class="text-[9px] font-bold uppercase tracking-wider text-slate-300">{{ getHistoryLabel(entry.type) }}</span>
                      <span class="text-[9px] text-slate-400">{{ formatTaskTimestamp(entry.at) }}</span>
                    </div>
                    <p class="mt-0.5 text-[10px] text-slate-100 leading-relaxed">{{ entry.message }}</p>
                  </div>
                </div>
              </div>
            </div>
          </article>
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

@keyframes orb-dot-pulse {
  0%, 100% {
    box-shadow: 0 0 0 0 rgba(16, 185, 129, 0);
  }
  50% {
    box-shadow: 0 0 0 5px rgba(16, 185, 129, 0.22);
  }
}

.animate-orb-dot-pulse {
  animation: orb-dot-pulse 1.4s ease-in-out infinite;
}
</style>
