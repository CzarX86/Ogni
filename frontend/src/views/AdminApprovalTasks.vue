<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { api } from '@/services/api'
import { toast } from '@/components/ui/sonner'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Label } from '@/components/ui/label'
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from '@/components/ui/dialog'
import Badge from '@/components/ui/badge.vue'
import { Spinner } from '@/components/ui/spinner'
import { CheckCircle2, Clock3, Download, RefreshCcw, Search, XCircle } from 'lucide-vue-next'

interface ApprovalTask {
  id: string
  tenant_id: string
  requester_id: string
  approval_type: string
  status: 'pending' | 'approved' | 'rejected' | 'expired'
  source_agent?: string | null
  context_type?: string | null
  context_id?: string | null
  payload?: Record<string, any>
  reason?: string | null
  decision_by?: string | null
  decision_note?: string | null
  decided_at?: string | null
  expires_at?: string | null
  created_at?: string | null
  updated_at?: string | null
}

const isLoading = ref(true)
const isRefreshing = ref(false)
const isDeciding = ref(false)
const isExpiring = ref(false)

const tasks = ref<ApprovalTask[]>([])
const search = ref('')
const statusFilter = ref<'all' | 'pending' | 'approved' | 'rejected' | 'expired'>('pending')
const tenantFilter = ref('')
const pageSize = ref('50')
const cursorStack = ref<string[]>([''])
const nextCursor = ref<string | null>(null)
const hasMore = ref(false)

const isDecisionDialogOpen = ref(false)
const decisionAction = ref<'approved' | 'rejected'>('approved')
const decisionNote = ref('')
const selectedTask = ref<ApprovalTask | null>(null)

const statusMeta = (status: string) => {
  const normalized = String(status || '').toLowerCase()
  if (normalized === 'approved') return { label: 'Aprovada', variant: 'default' as const }
  if (normalized === 'rejected') return { label: 'Rejeitada', variant: 'destructive' as const }
  if (normalized === 'expired') return { label: 'Expirada', variant: 'outline' as const }
  return { label: 'Pendente', variant: 'secondary' as const }
}

const formatDateTime = (value?: string | null) => {
  if (!value) return '-'
  const parsed = new Date(value)
  if (Number.isNaN(parsed.getTime())) return '-'
  return parsed.toLocaleString('pt-BR', {
    day: '2-digit',
    month: '2-digit',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  })
}

const loadTasks = async (refresh = false) => {
  try {
    if (refresh) isRefreshing.value = true
    else isLoading.value = true

    const currentCursor = cursorStack.value[cursorStack.value.length - 1] || ''
    const params: Record<string, any> = { page_size: Number(pageSize.value || '50') }
    if (statusFilter.value !== 'all') params.status = statusFilter.value
    if (tenantFilter.value.trim()) params.tenant_id = tenantFilter.value.trim()
    if (currentCursor) params.cursor = currentCursor

    const data = await api.get('/admin/approvals', { params })
    tasks.value = Array.isArray(data?.items) ? data.items : []
    hasMore.value = Boolean(data?.has_more)
    nextCursor.value = typeof data?.next_cursor === 'string' ? data.next_cursor : null
  } catch (error: any) {
    console.error('Failed to load approval tasks:', error)
    toast.error(error?.message || 'Não foi possível carregar aprovações.')
  } finally {
    isLoading.value = false
    isRefreshing.value = false
  }
}

const openDecisionDialog = (task: ApprovalTask, action: 'approved' | 'rejected') => {
  selectedTask.value = task
  decisionAction.value = action
  decisionNote.value = ''
  isDecisionDialogOpen.value = true
}

const submitDecision = async () => {
  if (!selectedTask.value) return
  try {
    isDeciding.value = true
    await api.post(`/admin/approvals/${selectedTask.value.id}/decision`, {
      decision: decisionAction.value,
      decision_note: decisionNote.value.trim() || undefined,
    })
    toast.success(`Solicitação ${decisionAction.value === 'approved' ? 'aprovada' : 'rejeitada'} com sucesso.`)
    isDecisionDialogOpen.value = false
    await loadTasks(true)
  } catch (error: any) {
    console.error('Failed to decide approval task:', error)
    toast.error(error?.message || 'Não foi possível registrar a decisão.')
  } finally {
    isDeciding.value = false
  }
}

const expirePending = async () => {
  try {
    isExpiring.value = true
    const response = await api.post('/admin/approvals/expire-pending', {})
    toast.success(`Rotina executada. ${response?.expired || 0} tarefa(s) expirada(s).`)
    await loadTasks(true)
  } catch (error: any) {
    console.error('Failed to expire pending tasks:', error)
    toast.error(error?.message || 'Falha ao executar expiração de pendências.')
  } finally {
    isExpiring.value = false
  }
}

const filteredTasks = computed(() => {
  const term = search.value.trim().toLowerCase()
  return tasks.value.filter((item) => {
    if (!term) return true
    return [
      item.id,
      item.tenant_id,
      item.requester_id,
      item.approval_type,
      item.source_agent || '',
      item.context_type || '',
      item.context_id || '',
      item.reason || '',
      item.decision_note || '',
    ]
      .join(' ')
      .toLowerCase()
      .includes(term)
  })
})

const currentPage = computed(() => Math.max(1, cursorStack.value.length))

const exportCsv = () => {
  const rows = filteredTasks.value.map((item) => ({
    id: item.id,
    tenant_id: item.tenant_id,
    requester_id: item.requester_id,
    approval_type: item.approval_type,
    status: item.status,
    source_agent: item.source_agent || '',
    context_type: item.context_type || '',
    context_id: item.context_id || '',
    reason: (item.reason || '').replace(/\n/g, ' '),
    decision_by: item.decision_by || '',
    decision_note: (item.decision_note || '').replace(/\n/g, ' '),
    created_at: item.created_at || '',
    decided_at: item.decided_at || '',
  }))

  const headers = Object.keys(rows[0] || {
    id: '',
    tenant_id: '',
    requester_id: '',
    approval_type: '',
    status: '',
    source_agent: '',
    context_type: '',
    context_id: '',
    reason: '',
    decision_by: '',
    decision_note: '',
    created_at: '',
    decided_at: '',
  })

  const csvLines = [headers.join(',')]
  for (const row of rows) {
    const line = headers
      .map((header) => {
        const raw = String((row as any)[header] ?? '')
        return `"${raw.replace(/"/g, '""')}"`
      })
      .join(',')
    csvLines.push(line)
  }

  const blob = new Blob([csvLines.join('\n')], { type: 'text/csv;charset=utf-8;' })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.setAttribute('download', `admin_approvals_${new Date().toISOString().slice(0, 10)}.csv`)
  document.body.appendChild(link)
  link.click()
  document.body.removeChild(link)
  URL.revokeObjectURL(url)
}

watch([statusFilter, tenantFilter, pageSize], async () => {
  cursorStack.value = ['']
  nextCursor.value = null
  hasMore.value = false
  await loadTasks(true)
})

const goToNextPage = async () => {
  if (!nextCursor.value || !hasMore.value) return
  cursorStack.value.push(nextCursor.value)
  await loadTasks(true)
}

const goToPreviousPage = async () => {
  if (cursorStack.value.length <= 1) return
  cursorStack.value.pop()
  await loadTasks(true)
}

const stats = computed(() => {
  const summary = { total: tasks.value.length, pending: 0, approved: 0, rejected: 0, expired: 0 }
  for (const task of tasks.value) {
    const normalized = String(task.status || '').toLowerCase()
    if (normalized === 'approved') summary.approved += 1
    else if (normalized === 'rejected') summary.rejected += 1
    else if (normalized === 'expired') summary.expired += 1
    else summary.pending += 1
  }
  return summary
})

onMounted(() => {
  void loadTasks()
})
</script>

<template>
  <main class="flex-1 flex flex-col gap-6 w-full">
    <header class="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
      <div>
        <h2 class="text-3xl font-bold text-slate-900 tracking-tight">Aprovações Human-in-the-Loop</h2>
        <p class="text-slate-500 text-sm mt-1">Fila de decisões de aprovação/rejeição para ações sensíveis da IA.</p>
      </div>

      <div class="flex items-center gap-2">
        <Button variant="outline" class="rounded-full" @click="exportCsv">
          <Download class="w-4 h-4 mr-2" />
          Exportar CSV
        </Button>
        <Button variant="outline" class="rounded-full" :disabled="isRefreshing" @click="loadTasks(true)">
          <RefreshCcw class="w-4 h-4 mr-2" :class="{ 'animate-spin': isRefreshing }" />
          Atualizar
        </Button>
        <Button variant="outline" class="rounded-full" :disabled="isExpiring" @click="expirePending">
          <Clock3 class="w-4 h-4 mr-2" :class="{ 'animate-spin': isExpiring }" />
          Expirar pendentes
        </Button>
      </div>
    </header>

    <section class="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
      <Card class="rounded-3xl border-none shadow-sm"><CardContent class="p-5"><p class="text-xs text-slate-500">Total</p><p class="text-2xl font-black text-slate-900">{{ stats.total }}</p></CardContent></Card>
      <Card class="rounded-3xl border-none shadow-sm"><CardContent class="p-5"><p class="text-xs text-slate-500">Pendentes</p><p class="text-2xl font-black text-amber-700">{{ stats.pending }}</p></CardContent></Card>
      <Card class="rounded-3xl border-none shadow-sm"><CardContent class="p-5"><p class="text-xs text-slate-500">Aprovadas</p><p class="text-2xl font-black text-emerald-700">{{ stats.approved }}</p></CardContent></Card>
      <Card class="rounded-3xl border-none shadow-sm"><CardContent class="p-5"><p class="text-xs text-slate-500">Rejeitadas/Expiradas</p><p class="text-2xl font-black text-rose-700">{{ stats.rejected + stats.expired }}</p></CardContent></Card>
    </section>

    <Card class="rounded-3xl border-none shadow-sm">
      <CardHeader>
        <CardTitle class="text-xl">Filtros</CardTitle>
        <CardDescription>Refine por status, tenant e texto livre.</CardDescription>
      </CardHeader>
      <CardContent class="grid grid-cols-1 md:grid-cols-4 gap-3">
        <div class="md:col-span-2 space-y-2">
          <Label>Busca</Label>
          <div class="relative">
            <Search class="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
            <Input v-model="search" class="pl-9 rounded-xl" placeholder="ID, requester, tipo, contexto..." />
          </div>
        </div>

        <div class="space-y-2">
          <Label>Status</Label>
          <Select v-model="statusFilter">
            <SelectTrigger class="rounded-xl bg-white"><SelectValue /></SelectTrigger>
            <SelectContent>
              <SelectItem value="all">Todos</SelectItem>
              <SelectItem value="pending">Pendentes</SelectItem>
              <SelectItem value="approved">Aprovadas</SelectItem>
              <SelectItem value="rejected">Rejeitadas</SelectItem>
              <SelectItem value="expired">Expiradas</SelectItem>
            </SelectContent>
          </Select>
        </div>

        <div class="space-y-2">
          <Label>Tenant (opcional)</Label>
          <Input v-model="tenantFilter" class="rounded-xl" placeholder="psychologist_id" />
        </div>
      </CardContent>
    </Card>

    <div v-if="isLoading" class="py-20 flex justify-center"><Spinner class="w-8 h-8" /></div>

    <section v-else class="space-y-3">
      <Card v-for="task in filteredTasks" :key="task.id" class="rounded-3xl border-none shadow-sm">
        <CardContent class="p-5 space-y-3">
          <div class="flex flex-col md:flex-row md:items-center md:justify-between gap-2">
            <div>
              <p class="text-sm font-black text-slate-900">{{ task.approval_type || 'approval' }}</p>
              <p class="text-xs text-slate-500 mt-1">{{ task.id }} • tenant: {{ task.tenant_id }} • requester: {{ task.requester_id }}</p>
            </div>
            <Badge :variant="statusMeta(task.status).variant">{{ statusMeta(task.status).label }}</Badge>
          </div>

          <div class="grid grid-cols-1 md:grid-cols-3 gap-3 text-xs text-slate-600">
            <p><strong>Agente:</strong> {{ task.source_agent || '-' }}</p>
            <p><strong>Contexto:</strong> {{ task.context_type || '-' }} / {{ task.context_id || '-' }}</p>
            <p><strong>Criada em:</strong> {{ formatDateTime(task.created_at) }}</p>
          </div>

          <p v-if="task.reason" class="text-xs text-slate-700 rounded-xl border border-slate-100 bg-slate-50 p-3">
            <strong>Motivo:</strong> {{ task.reason }}
          </p>

          <p v-if="task.decision_note" class="text-xs text-slate-700 rounded-xl border border-slate-100 bg-slate-50 p-3">
            <strong>Nota da decisão:</strong> {{ task.decision_note }}
          </p>

          <div class="flex flex-wrap items-center gap-2 pt-1">
            <Button
              class="rounded-full bg-emerald-600 text-white hover:bg-emerald-700"
              :disabled="task.status !== 'pending'"
              @click="openDecisionDialog(task, 'approved')"
            >
              <CheckCircle2 class="w-4 h-4 mr-2" /> Aprovar
            </Button>
            <Button
              variant="destructive"
              class="rounded-full"
              :disabled="task.status !== 'pending'"
              @click="openDecisionDialog(task, 'rejected')"
            >
              <XCircle class="w-4 h-4 mr-2" /> Rejeitar
            </Button>
          </div>
        </CardContent>
      </Card>

      <Card v-if="filteredTasks.length === 0" class="rounded-3xl border-none shadow-sm">
        <CardContent class="p-8 text-sm text-slate-500">Nenhuma tarefa encontrada para os filtros selecionados.</CardContent>
      </Card>

      <Card v-else class="rounded-3xl border-none shadow-sm">
        <CardContent class="p-4 flex flex-col md:flex-row md:items-center md:justify-between gap-3">
          <div class="flex items-center gap-2 text-sm text-slate-600">
            <span>Página</span>
            <strong>{{ currentPage }}</strong>
            <span>•</span>
            <span>{{ tasks.length }} registro(s) nesta página</span>
          </div>

          <div class="flex items-center gap-2">
            <Select v-model="pageSize">
              <SelectTrigger class="w-28 rounded-xl bg-white"><SelectValue /></SelectTrigger>
              <SelectContent>
                <SelectItem value="50">50 / pág</SelectItem>
                <SelectItem value="100">100 / pág</SelectItem>
                <SelectItem value="200">200 / pág</SelectItem>
              </SelectContent>
            </Select>

            <Button variant="outline" class="rounded-full" :disabled="cursorStack.length <= 1 || isRefreshing" @click="goToPreviousPage">Anterior</Button>
            <Button variant="outline" class="rounded-full" :disabled="!hasMore || !nextCursor || isRefreshing" @click="goToNextPage">Próxima</Button>
          </div>
        </CardContent>
      </Card>
    </section>

    <Dialog v-model:open="isDecisionDialogOpen">
      <DialogContent class="sm:max-w-[560px] rounded-3xl">
        <DialogHeader>
          <DialogTitle>{{ decisionAction === 'approved' ? 'Aprovar solicitação' : 'Rejeitar solicitação' }}</DialogTitle>
          <DialogDescription>
            {{ selectedTask?.id }} • {{ selectedTask?.approval_type }}
          </DialogDescription>
        </DialogHeader>

        <div class="space-y-2">
          <Label>Nota da decisão (opcional)</Label>
          <textarea
            v-model="decisionNote"
            class="w-full min-h-24 rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm text-slate-800"
            placeholder="Motivo/resumo para auditoria"
          />
        </div>

        <DialogFooter>
          <Button variant="outline" class="rounded-full" @click="isDecisionDialogOpen = false">Cancelar</Button>
          <Button :variant="decisionAction === 'approved' ? 'default' : 'destructive'" class="rounded-full" :disabled="isDeciding" @click="submitDecision">
            <Spinner v-if="isDeciding" class="w-4 h-4 mr-2" />
            Confirmar
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  </main>
</template>
