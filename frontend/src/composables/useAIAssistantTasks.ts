import { computed, ref, watch } from 'vue'

export type AssistantTaskStatus = 'queued' | 'in_progress' | 'completed' | 'failed'
export type AssistantTaskType = 'reschedule_negotiation' | 'cancel_now_reschedule_later' | 'generic'
export type AssistantTaskHistoryType = 'created' | 'status' | 'update' | 'summary' | 'title'

export interface AssistantTaskHistoryEntry {
  id: string
  type: AssistantTaskHistoryType
  message: string
  status?: AssistantTaskStatus
  at: string
}

export interface AssistantTask {
  id: string
  type: AssistantTaskType
  title: string
  status: AssistantTaskStatus
  isUnread: boolean
  patientName?: string
  appointmentId?: string
  latestUpdate: string
  summary?: string
  history: AssistantTaskHistoryEntry[]
  createdAt: string
  updatedAt: string
}

type CreateAssistantTaskInput = {
  title: string
  type?: AssistantTaskType
  isUnread?: boolean
  patientName?: string
  appointmentId?: string
  latestUpdate?: string
  summary?: string
}

type UpdateAssistantTaskInput = Partial<Pick<AssistantTask, 'title' | 'status' | 'latestUpdate' | 'summary' | 'isUnread'>>

const STORAGE_KEY = 'psico_ai_assistant_tasks_v1'
const MAX_TASKS = 40

const tasks = ref<AssistantTask[]>([])
const hydrated = ref(false)
let persistWatcherInitialized = false

const statusMeta = {
  queued: {
    label: 'Designada',
    chipClass: 'border-[#f4cc82] bg-[#3d321f] text-[#ffdca0]',
    dotClass: 'border-[#f5ce87] bg-[#de9f2a] shadow-[0_0_10px_rgba(222,159,42,0.45)]',
  },
  in_progress: {
    label: 'Em andamento',
    chipClass: 'border-[#7dd6b6] bg-[#1d3b35] text-[#9ef3d5]',
    dotClass: 'border-[#8bdcbf] bg-[#26a47a] shadow-[0_0_10px_rgba(38,164,122,0.45)]',
  },
  completed: {
    label: 'Concluida',
    chipClass: 'border-[#8fd0f6] bg-[#1b3245] text-[#b2e3ff]',
    dotClass: 'border-[#91d1f7] bg-[#2f9dd7] shadow-[0_0_10px_rgba(47,157,215,0.45)]',
  },
  failed: {
    label: 'Falha',
    chipClass: 'border-[#f3a7a7] bg-[#452323] text-[#ffd0d0]',
    dotClass: 'border-[#f3aaaa] bg-[#d26464] shadow-[0_0_10px_rgba(210,100,100,0.45)]',
  },
} as const

const isStatus = (value: string): value is AssistantTaskStatus => {
  return value === 'queued' || value === 'in_progress' || value === 'completed' || value === 'failed'
}

const toTimestamp = (iso: string) => {
  const ts = Date.parse(iso)
  return Number.isFinite(ts) ? ts : 0
}

const sortByMostRecent = (items: AssistantTask[]) => {
  items.sort((a, b) => toTimestamp(b.updatedAt) - toTimestamp(a.updatedAt))
}

const createHistoryEntry = (
  type: AssistantTaskHistoryType,
  message: string,
  at: string,
  status?: AssistantTaskStatus,
): AssistantTaskHistoryEntry => {
  return {
    id: `hist_${Date.now()}_${Math.random().toString(36).slice(2, 8)}`,
    type,
    message,
    status,
    at,
  }
}

const normalizeHistory = (raw: unknown): AssistantTaskHistoryEntry[] => {
  if (!Array.isArray(raw)) return []
  const normalized = raw
    .map((entry: any): AssistantTaskHistoryEntry | null => {
      if (!entry || typeof entry !== 'object') return null
      const type = String(entry.type || 'update') as AssistantTaskHistoryType
      const message = String(entry.message || '').trim()
      if (!message) return null
      const at = typeof entry.at === 'string' ? entry.at : new Date().toISOString()
      const status = isStatus(String(entry.status)) ? (String(entry.status) as AssistantTaskStatus) : undefined
      return {
        id: typeof entry.id === 'string' ? entry.id : `hist_${Date.now()}_${Math.random().toString(36).slice(2, 8)}`,
        type,
        message,
        status,
        at,
      }
    })
    .filter((entry): entry is AssistantTaskHistoryEntry => Boolean(entry))
  normalized.sort((a, b) => toTimestamp(a.at) - toTimestamp(b.at))
  return normalized
}

const normalizeTask = (raw: any): AssistantTask | null => {
  if (!raw || typeof raw !== 'object' || typeof raw.id !== 'string' || typeof raw.title !== 'string') return null

  const status = isStatus(String(raw.status)) ? String(raw.status) as AssistantTaskStatus : 'queued'
  const type = String(raw.type) as AssistantTaskType
  const createdAt = typeof raw.createdAt === 'string' ? raw.createdAt : new Date().toISOString()
  const updatedAt = typeof raw.updatedAt === 'string' ? raw.updatedAt : createdAt
  const latestUpdate = typeof raw.latestUpdate === 'string' && raw.latestUpdate.trim().length > 0
    ? raw.latestUpdate
    : 'Tarefa designada para a assistente.'
  const summary = typeof raw.summary === 'string' ? raw.summary : undefined
  const normalizedHistory = normalizeHistory(raw.history)
  const history = normalizedHistory.length > 0
    ? normalizedHistory
    : [
        createHistoryEntry('created', latestUpdate, createdAt, status),
        ...(summary && summary !== latestUpdate
          ? [createHistoryEntry('summary', summary, updatedAt, status)]
          : []),
      ]

  return {
    id: raw.id,
    type: type || 'generic',
    title: raw.title,
    status,
    isUnread: raw.isUnread === true,
    patientName: typeof raw.patientName === 'string' ? raw.patientName : undefined,
    appointmentId: typeof raw.appointmentId === 'string' ? raw.appointmentId : undefined,
    latestUpdate,
    summary,
    history,
    createdAt,
    updatedAt,
  }
}

const loadFromStorage = () => {
  if (typeof window === 'undefined') return
  try {
    const serialized = localStorage.getItem(STORAGE_KEY)
    if (!serialized) {
      tasks.value = []
      return
    }
    const parsed = JSON.parse(serialized)
    if (!Array.isArray(parsed)) {
      tasks.value = []
      return
    }
    const normalized = parsed
      .map((entry) => normalizeTask(entry))
      .filter((entry): entry is AssistantTask => Boolean(entry))
    sortByMostRecent(normalized)
    tasks.value = normalized.slice(0, MAX_TASKS)
  } catch {
    tasks.value = []
  }
}

const persistToStorage = () => {
  if (typeof window === 'undefined') return
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(tasks.value.slice(0, MAX_TASKS)))
  } catch (error) {
    console.error('Failed to persist assistant tasks', error)
  }
}

const ensureHydrated = () => {
  if (!hydrated.value) {
    loadFromStorage()
    hydrated.value = true
  }
  if (!persistWatcherInitialized) {
    watch(tasks, persistToStorage, { deep: true })
    persistWatcherInitialized = true
  }
}

const createTask = (input: CreateAssistantTaskInput): AssistantTask => {
  ensureHydrated()
  const now = new Date().toISOString()
  const task: AssistantTask = {
    id: `task_${Date.now()}_${Math.random().toString(36).slice(2, 8)}`,
    type: input.type || 'generic',
    title: input.title,
    status: 'queued',
    isUnread: input.isUnread !== false,
    patientName: input.patientName,
    appointmentId: input.appointmentId,
    latestUpdate: input.latestUpdate || 'Tarefa designada para a assistente.',
    summary: input.summary,
    history: [],
    createdAt: now,
    updatedAt: now,
  }
  task.history = [createHistoryEntry('created', task.latestUpdate, now, task.status)]
  if (task.summary && task.summary !== task.latestUpdate) {
    task.history.push(createHistoryEntry('summary', task.summary, now, task.status))
  }
  tasks.value = [task, ...tasks.value].slice(0, MAX_TASKS)
  return task
}

const updateTask = (taskId: string, patch: UpdateAssistantTaskInput) => {
  ensureHydrated()
  const idx = tasks.value.findIndex((item) => item.id === taskId)
  if (idx < 0) return

  const base = tasks.value[idx]
  if (!base) return
  const nextStatus = patch.status && isStatus(patch.status) ? patch.status : base.status
  const hasContentUpdate = patch.title !== undefined || patch.status !== undefined || patch.latestUpdate !== undefined || patch.summary !== undefined
  const nextUnread = patch.isUnread !== undefined ? patch.isUnread : (hasContentUpdate ? true : base.isUnread)
  const now = new Date().toISOString()
  const nextHistory = Array.isArray(base.history) ? base.history.slice() : []

  if (patch.title && patch.title !== base.title) {
    nextHistory.push(createHistoryEntry('title', `Título atualizado para: ${patch.title}`, now, nextStatus))
  }
  if (patch.status && patch.status !== base.status) {
    nextHistory.push(createHistoryEntry('status', `Status atualizado para ${statusMeta[nextStatus].label}.`, now, nextStatus))
  }
  if (typeof patch.latestUpdate === 'string' && patch.latestUpdate.trim().length > 0 && patch.latestUpdate !== base.latestUpdate) {
    nextHistory.push(createHistoryEntry('update', patch.latestUpdate, now, nextStatus))
  }
  if (typeof patch.summary === 'string' && patch.summary.trim().length > 0 && patch.summary !== base.summary) {
    nextHistory.push(createHistoryEntry('summary', patch.summary, now, nextStatus))
  }

  const updatedTask: AssistantTask = {
    id: base.id,
    type: base.type,
    title: patch.title ?? base.title,
    status: nextStatus,
    isUnread: nextUnread,
    patientName: base.patientName,
    appointmentId: base.appointmentId,
    latestUpdate: patch.latestUpdate ?? base.latestUpdate,
    summary: patch.summary ?? base.summary,
    history: nextHistory,
    createdAt: base.createdAt,
    updatedAt: now,
  }

  const clone = tasks.value.slice()
  clone[idx] = updatedTask
  sortByMostRecent(clone)
  tasks.value = clone.slice(0, MAX_TASKS)
}

const clearAllTasks = () => {
  ensureHydrated()
  tasks.value = []
}

const markTaskAsRead = (taskId: string) => {
  updateTask(taskId, { isUnread: false })
}

const getStatusMeta = (status: AssistantTaskStatus) => {
  return statusMeta[status] || statusMeta.queued
}

const recentTasks = computed(() => tasks.value.slice())
const activeTasksCount = computed(() => tasks.value.filter((task) => task.status === 'queued' || task.status === 'in_progress').length)

export function useAIAssistantTasks() {
  ensureHydrated()
  return {
    tasks: computed(() => tasks.value),
    recentTasks,
    activeTasksCount,
    createTask,
    updateTask,
    markTaskAsRead,
    clearAllTasks,
    getStatusMeta,
  }
}
