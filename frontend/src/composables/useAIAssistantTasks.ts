import { computed, ref } from 'vue'
import { api } from '@/services/api'
import { APP_STORAGE_KEYS } from '@/services/clientStorage'

export type AssistantTaskStatus = 'queued' | 'in_progress' | 'completed' | 'failed' | 'canceled'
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

const MAX_TASKS = 40
const MAX_TASK_HISTORY = 80
const SYNC_DEBOUNCE_MS = 650
const TASK_REQUEST_TIMEOUT_MS = 90_000

const tasks = ref<AssistantTask[]>([])
const hydrated = ref(false)
let hydratingPromise: Promise<void> | null = null
let syncTimer: ReturnType<typeof setTimeout> | null = null
let syncInFlight = false
let syncPending = false
let localRevision = 0
const inFlightRequests = new Map<string, AbortController>()
const inFlightTimeouts = new Map<string, ReturnType<typeof setTimeout>>()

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
  canceled: {
    label: 'Cancelada',
    chipClass: 'border-[#b8bdcb] bg-[#2f3440] text-[#e4e8f4]',
    dotClass: 'border-[#bec4d2] bg-[#6f7b95] shadow-[0_0_10px_rgba(111,123,149,0.45)]',
  },
} as const

const isStatus = (value: string): value is AssistantTaskStatus => {
  return value === 'queued' || value === 'in_progress' || value === 'completed' || value === 'failed' || value === 'canceled'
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
  return normalized.slice(-MAX_TASK_HISTORY)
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

const setTasks = (next: AssistantTask[]) => {
  const clone = next.slice(0, MAX_TASKS)
  sortByMostRecent(clone)
  tasks.value = clone
}

const loadLegacyLocalTasks = (): AssistantTask[] => {
  if (typeof window === 'undefined') return []
  try {
    const raw = window.localStorage.getItem(APP_STORAGE_KEYS.assistantTasks)
    if (!raw) return []
    const parsed = JSON.parse(raw)
    if (!Array.isArray(parsed)) return []
    const normalized = parsed
      .map((entry: any) => normalizeTask(entry))
      .filter((entry: AssistantTask | null): entry is AssistantTask => Boolean(entry))
    return normalized
  } catch {
    return []
  } finally {
    try {
      window.localStorage.removeItem(APP_STORAGE_KEYS.assistantTasks)
    } catch {
      // Ignore cleanup failures.
    }
  }
}

const mergeTasks = (remote: AssistantTask[], local: AssistantTask[]) => {
  const byId = new Map<string, AssistantTask>()
  for (const task of remote) {
    byId.set(task.id, task)
  }
  for (const task of local) {
    const current = byId.get(task.id)
    if (!current) {
      byId.set(task.id, task)
      continue
    }
    const currentTs = toTimestamp(current.updatedAt || current.createdAt)
    const taskTs = toTimestamp(task.updatedAt || task.createdAt)
    if (taskTs >= currentTs) {
      byId.set(task.id, task)
    }
  }
  return Array.from(byId.values())
}

const hydrateFromBackend = async (force = false) => {
  if (hydrated.value && !force) return
  if (hydratingPromise) {
    await hydratingPromise
    return
  }

  const revisionAtStart = localRevision
  hydratingPromise = (async () => {
    const legacyLocal = loadLegacyLocalTasks()
    if (legacyLocal.length > 0) {
      const mergedLegacy = mergeTasks(tasks.value, legacyLocal)
      setTasks(mergedLegacy)
      localRevision += 1
      syncPending = true
    }

    try {
      const payload: any = await api.get('/psychologists/me/assistant-tasks')
      const remoteRaw = Array.isArray(payload?.tasks) ? payload.tasks : []
      const remoteNormalized = remoteRaw
        .map((entry: any) => normalizeTask(entry))
        .filter((entry: AssistantTask | null): entry is AssistantTask => Boolean(entry))

      if (localRevision !== revisionAtStart) {
        const merged = mergeTasks(remoteNormalized, tasks.value)
        setTasks(merged)
      } else {
        setTasks(mergeTasks(remoteNormalized, legacyLocal))
      }
    } catch (error) {
      console.warn('[useAIAssistantTasks] Failed to load tasks from backend:', error)
      if (legacyLocal.length > 0 && tasks.value.length === 0) {
        setTasks(legacyLocal)
      }
    } finally {
      hydrated.value = true
      hydratingPromise = null
      if (syncPending) {
        scheduleSync()
      }
    }
  })()
  await hydratingPromise
}

const normalizeForSync = (task: AssistantTask): AssistantTask => {
  return {
    ...task,
    history: Array.isArray(task.history) ? task.history.slice(-MAX_TASK_HISTORY) : [],
  }
}

const flushSync = async () => {
  if (!hydrated.value) return
  if (syncInFlight) {
    syncPending = true
    return
  }

  syncInFlight = true
  syncPending = false
  try {
    const snapshot = tasks.value.slice(0, MAX_TASKS).map((task) => normalizeForSync(task))
    await api.post('/psychologists/me/assistant-tasks', { tasks: snapshot })
  } catch (error) {
    console.error('[useAIAssistantTasks] Failed to sync tasks to backend:', error)
  } finally {
    syncInFlight = false
    if (syncPending) {
      void flushSync()
    }
  }
}

const scheduleSync = () => {
  if (syncTimer) {
    clearTimeout(syncTimer)
  }
  syncTimer = setTimeout(() => {
    syncTimer = null
    void flushSync()
  }, SYNC_DEBOUNCE_MS)
}

const markDirtyAndSync = () => {
  localRevision += 1
  syncPending = true
  if (!hydrated.value) {
    return
  }
  scheduleSync()
}

const clearTaskRequest = (taskId: string) => {
  const timeout = inFlightTimeouts.get(taskId)
  if (timeout) {
    clearTimeout(timeout)
    inFlightTimeouts.delete(taskId)
  }
  inFlightRequests.delete(taskId)
}

const registerTaskRequest = (taskId: string, controller: AbortController) => {
  clearTaskRequest(taskId)
  inFlightRequests.set(taskId, controller)
  const timeout = setTimeout(() => {
    const current = inFlightRequests.get(taskId)
    if (current !== controller) return
    current.abort('Task timeout')
    clearTaskRequest(taskId)
    updateTask(taskId, {
      status: 'failed',
      latestUpdate: 'Nao foi possivel executar a tarefa dentro do prazo.',
      summary: 'A execucao atingiu o deadline configurado e foi interrompida automaticamente.',
    })
  }, TASK_REQUEST_TIMEOUT_MS)
  inFlightTimeouts.set(taskId, timeout)
}

const ensureHydrated = () => {
  if (!hydrated.value && !hydratingPromise) {
    void hydrateFromBackend()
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
  setTasks([task, ...tasks.value])
  markDirtyAndSync()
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
  setTasks(clone)
  markDirtyAndSync()
}

const clearAllTasks = () => {
  ensureHydrated()
  for (const taskId of inFlightRequests.keys()) {
    const controller = inFlightRequests.get(taskId)
    controller?.abort('Tasks cleared')
    clearTaskRequest(taskId)
  }
  tasks.value = []
  markDirtyAndSync()
}

const canCancelTask = (taskId: string) => {
  const task = tasks.value.find((entry) => entry.id === taskId)
  if (!task) return false
  return task.status === 'queued' || task.status === 'in_progress'
}

const cancelTask = (taskId: string, reason?: string) => {
  ensureHydrated()
  const task = tasks.value.find((entry) => entry.id === taskId)
  if (!task) return false
  if (task.status !== 'queued' && task.status !== 'in_progress') return false

  const controller = inFlightRequests.get(taskId)
  if (controller) {
    controller.abort('Task canceled by user')
    clearTaskRequest(taskId)
  }

  updateTask(taskId, {
    status: 'canceled',
    latestUpdate: reason || 'Ação cancelada manualmente.',
    summary: reason || task.summary || 'A execução foi interrompida manualmente no painel da Orb.',
  })
  return true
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
    cancelTask,
    canCancelTask,
    registerTaskRequest,
    clearTaskRequest,
    getStatusMeta,
    refreshFromBackend: () => hydrateFromBackend(true),
  }
}
