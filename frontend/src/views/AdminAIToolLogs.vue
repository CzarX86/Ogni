<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { api } from '@/services/api'
import { toast } from '@/components/ui/sonner'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import Badge from '@/components/ui/badge.vue'
import { Spinner } from '@/components/ui/spinner'
import { Activity, AlertTriangle, Download, RefreshCcw, Search, Wrench } from 'lucide-vue-next'

interface ToolCallLog {
  id: string
  tenant_id: string
  user_id?: string | null
  agent_name: string
  tool_name: string
  tool_args_preview?: string | null
  result_preview?: string | null
  duration_ms?: number
  success: boolean
  error_message?: string | null
  trace_id?: string | null
  metadata?: Record<string, any> | null
  timestamp?: string | null
}

const isLoading = ref(true)
const isRefreshing = ref(false)

const logs = ref<ToolCallLog[]>([])
const expanded = ref<Record<string, boolean>>({})

const search = ref('')
const tenantId = ref('')
const agentFilter = ref('__all')
const toolFilter = ref('__all')
const successFilter = ref<'all' | 'success' | 'error'>('all')
const pageSize = ref('50')
const cursorStack = ref<string[]>([''])
const nextCursor = ref<string | null>(null)
const hasMore = ref(false)

const loadLogs = async (refresh = false) => {
  try {
    if (refresh) isRefreshing.value = true
    else isLoading.value = true

    const currentCursor = cursorStack.value[cursorStack.value.length - 1] || ''
    const params: Record<string, any> = {
      page_size: Number(pageSize.value || '50'),
    }
    if (tenantId.value.trim()) params.tenant_id = tenantId.value.trim()
    if (agentFilter.value !== '__all') params.agent_name = agentFilter.value
    if (toolFilter.value !== '__all') params.tool_name = toolFilter.value
    if (successFilter.value !== 'all') params.success = successFilter.value === 'success'
    if (currentCursor) params.cursor = currentCursor

    const data = await api.get('/admin/ai-tool-calls', { params })
    logs.value = Array.isArray(data?.items) ? data.items : []
    hasMore.value = Boolean(data?.has_more)
    nextCursor.value = typeof data?.next_cursor === 'string' ? data.next_cursor : null
  } catch (error: any) {
    console.error('Failed to load AI tool logs:', error)
    toast.error(error?.message || 'Não foi possível carregar logs de ferramentas de IA.')
  } finally {
    isLoading.value = false
    isRefreshing.value = false
  }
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
    second: '2-digit',
  })
}

const toggleExpanded = (id: string) => {
  expanded.value[id] = !expanded.value[id]
}

const filteredLogs = computed(() => {
  const term = search.value.trim().toLowerCase()
  return logs.value.filter((item) => {
    if (!term) return true
    return [
      item.id,
      item.tenant_id,
      item.user_id || '',
      item.agent_name,
      item.tool_name,
      item.error_message || '',
      item.trace_id || '',
      item.tool_args_preview || '',
      item.result_preview || '',
    ]
      .join(' ')
      .toLowerCase()
      .includes(term)
  })
})

const currentPage = computed(() => Math.max(1, cursorStack.value.length))

const exportCsv = () => {
  const rows = filteredLogs.value.map((item) => ({
    id: item.id,
    tenant_id: item.tenant_id,
    user_id: item.user_id || '',
    agent_name: item.agent_name,
    tool_name: item.tool_name,
    success: item.success,
    duration_ms: Number(item.duration_ms || 0).toFixed(2),
    error_message: (item.error_message || '').replace(/\n/g, ' '),
    trace_id: item.trace_id || '',
    timestamp: item.timestamp || '',
  }))

  const headers = Object.keys(rows[0] || {
    id: '',
    tenant_id: '',
    user_id: '',
    agent_name: '',
    tool_name: '',
    success: '',
    duration_ms: '',
    error_message: '',
    trace_id: '',
    timestamp: '',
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
  link.setAttribute('download', `admin_ai_tool_logs_${new Date().toISOString().slice(0, 10)}.csv`)
  document.body.appendChild(link)
  link.click()
  document.body.removeChild(link)
  URL.revokeObjectURL(url)
}

watch([tenantId, agentFilter, toolFilter, successFilter, pageSize], async () => {
  cursorStack.value = ['']
  nextCursor.value = null
  hasMore.value = false
  await loadLogs(true)
})

const goToNextPage = async () => {
  if (!nextCursor.value || !hasMore.value) return
  cursorStack.value.push(nextCursor.value)
  await loadLogs(true)
}

const goToPreviousPage = async () => {
  if (cursorStack.value.length <= 1) return
  cursorStack.value.pop()
  await loadLogs(true)
}

const availableAgents = computed(() => {
  const set = new Set<string>()
  for (const item of logs.value) {
    const value = String(item.agent_name || '').trim()
    if (value) set.add(value)
  }
  return Array.from(set).sort((a, b) => a.localeCompare(b))
})

const availableTools = computed(() => {
  const set = new Set<string>()
  for (const item of logs.value) {
    const value = String(item.tool_name || '').trim()
    if (value) set.add(value)
  }
  return Array.from(set).sort((a, b) => a.localeCompare(b))
})

const metrics = computed(() => {
  const total = logs.value.length
  const successCount = logs.value.filter((item) => item.success).length
  const errorCount = total - successCount
  const totalDuration = logs.value.reduce((sum, item) => sum + Number(item.duration_ms || 0), 0)
  const avgDuration = total > 0 ? totalDuration / total : 0
  const successRate = total > 0 ? (successCount / total) * 100 : 0

  return {
    total,
    successCount,
    errorCount,
    avgDuration,
    successRate,
  }
})

onMounted(() => {
  void loadLogs()
})
</script>

<template>
  <main class="flex-1 flex flex-col gap-6 w-full">
    <header class="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
      <div>
        <h2 class="text-3xl font-bold text-slate-900 tracking-tight">Logs de Tool Calling da IA</h2>
        <p class="text-slate-500 text-sm mt-1">Observabilidade das chamadas de ferramentas executadas pelos agentes.</p>
      </div>

      <Button variant="outline" class="rounded-full" :disabled="isRefreshing" @click="loadLogs(true)">
        <RefreshCcw class="w-4 h-4 mr-2" :class="{ 'animate-spin': isRefreshing }" />
        Atualizar
      </Button>
      <Button variant="outline" class="rounded-full" @click="exportCsv">
        <Download class="w-4 h-4 mr-2" />
        Exportar CSV
      </Button>
    </header>

    <section class="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
      <Card class="rounded-3xl border-none shadow-sm"><CardContent class="p-5"><p class="text-xs text-slate-500">Total de chamadas</p><p class="text-2xl font-black text-slate-900">{{ metrics.total }}</p></CardContent></Card>
      <Card class="rounded-3xl border-none shadow-sm"><CardContent class="p-5"><p class="text-xs text-slate-500">Taxa de sucesso</p><p class="text-2xl font-black text-emerald-700">{{ metrics.successRate.toFixed(1) }}%</p></CardContent></Card>
      <Card class="rounded-3xl border-none shadow-sm"><CardContent class="p-5"><p class="text-xs text-slate-500">Erros</p><p class="text-2xl font-black text-rose-700">{{ metrics.errorCount }}</p></CardContent></Card>
      <Card class="rounded-3xl border-none shadow-sm"><CardContent class="p-5"><p class="text-xs text-slate-500">Latência média</p><p class="text-2xl font-black text-slate-900">{{ metrics.avgDuration.toFixed(1) }}ms</p></CardContent></Card>
    </section>

    <Card class="rounded-3xl border-none shadow-sm">
      <CardHeader>
        <CardTitle class="text-xl">Filtros</CardTitle>
        <CardDescription>Refine por tenant, agente, ferramenta, status e texto.</CardDescription>
      </CardHeader>
      <CardContent class="grid grid-cols-1 md:grid-cols-6 gap-3">
        <div class="md:col-span-2 space-y-2">
          <Label>Busca</Label>
          <div class="relative">
            <Search class="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
            <Input v-model="search" class="pl-9 rounded-xl" placeholder="id, trace, erro, args..." />
          </div>
        </div>

        <div class="space-y-2">
          <Label>Tenant</Label>
          <Input v-model="tenantId" class="rounded-xl" placeholder="psychologist_id" />
        </div>

        <div class="space-y-2">
          <Label>Agente</Label>
          <Select v-model="agentFilter">
            <SelectTrigger class="rounded-xl bg-white"><SelectValue /></SelectTrigger>
            <SelectContent>
              <SelectItem value="__all">Todos</SelectItem>
              <SelectItem v-for="agent in availableAgents" :key="agent" :value="agent">{{ agent }}</SelectItem>
            </SelectContent>
          </Select>
        </div>

        <div class="space-y-2">
          <Label>Ferramenta</Label>
          <Select v-model="toolFilter">
            <SelectTrigger class="rounded-xl bg-white"><SelectValue /></SelectTrigger>
            <SelectContent>
              <SelectItem value="__all">Todas</SelectItem>
              <SelectItem v-for="tool in availableTools" :key="tool" :value="tool">{{ tool }}</SelectItem>
            </SelectContent>
          </Select>
        </div>

        <div class="space-y-2">
          <Label>Status</Label>
          <Select v-model="successFilter">
            <SelectTrigger class="rounded-xl bg-white"><SelectValue /></SelectTrigger>
            <SelectContent>
              <SelectItem value="all">Todos</SelectItem>
              <SelectItem value="success">Sucesso</SelectItem>
              <SelectItem value="error">Erro</SelectItem>
            </SelectContent>
          </Select>
        </div>

        <div class="space-y-2">
          <Label>Itens por página</Label>
          <Select v-model="pageSize">
            <SelectTrigger class="rounded-xl bg-white"><SelectValue /></SelectTrigger>
            <SelectContent>
              <SelectItem value="50">50</SelectItem>
              <SelectItem value="100">100</SelectItem>
              <SelectItem value="200">200</SelectItem>
            </SelectContent>
          </Select>
        </div>
      </CardContent>
    </Card>

    <div v-if="isLoading" class="py-20 flex justify-center"><Spinner class="w-8 h-8" /></div>

    <section v-else class="space-y-3">
      <Card v-for="item in filteredLogs" :key="item.id" class="rounded-3xl border-none shadow-sm">
        <CardContent class="p-5 space-y-3">
          <div class="flex flex-col md:flex-row md:items-center md:justify-between gap-2">
            <div>
              <p class="text-sm font-black text-slate-900 flex items-center gap-2">
                <Wrench class="w-4 h-4" /> {{ item.tool_name }}
              </p>
              <p class="text-xs text-slate-500 mt-1">{{ item.id }} • {{ item.agent_name }} • {{ item.tenant_id }}</p>
            </div>
            <div class="flex items-center gap-2">
              <Badge :variant="item.success ? 'default' : 'destructive'">{{ item.success ? 'Sucesso' : 'Erro' }}</Badge>
              <Badge variant="outline">{{ Number(item.duration_ms || 0).toFixed(1) }}ms</Badge>
            </div>
          </div>

          <div class="grid grid-cols-1 md:grid-cols-3 gap-3 text-xs text-slate-600">
            <p><strong>Timestamp:</strong> {{ formatDateTime(item.timestamp) }}</p>
            <p><strong>User:</strong> {{ item.user_id || '-' }}</p>
            <p><strong>Trace:</strong> {{ item.trace_id || '-' }}</p>
          </div>

          <p v-if="item.error_message" class="text-xs text-rose-700 rounded-xl border border-rose-100 bg-rose-50 p-3 flex items-start gap-2">
            <AlertTriangle class="w-4 h-4 mt-0.5 shrink-0" />
            <span><strong>Erro:</strong> {{ item.error_message }}</span>
          </p>

          <div class="flex flex-wrap items-center gap-2 pt-1">
            <Button variant="outline" class="rounded-full" @click="toggleExpanded(item.id)">
              <Activity class="w-4 h-4 mr-2" />
              {{ expanded[item.id] ? 'Ocultar detalhes' : 'Ver detalhes' }}
            </Button>
          </div>

          <div v-if="expanded[item.id]" class="grid grid-cols-1 md:grid-cols-2 gap-3">
            <div class="rounded-xl border border-slate-100 bg-slate-50 p-3">
              <p class="text-[11px] font-bold uppercase tracking-widest text-slate-500 mb-2">Args preview</p>
              <pre class="text-xs text-slate-700 whitespace-pre-wrap break-words">{{ item.tool_args_preview || '-' }}</pre>
            </div>
            <div class="rounded-xl border border-slate-100 bg-slate-50 p-3">
              <p class="text-[11px] font-bold uppercase tracking-widest text-slate-500 mb-2">Result preview</p>
              <pre class="text-xs text-slate-700 whitespace-pre-wrap break-words">{{ item.result_preview || '-' }}</pre>
            </div>
          </div>
        </CardContent>
      </Card>

      <Card v-if="filteredLogs.length === 0" class="rounded-3xl border-none shadow-sm">
        <CardContent class="p-8 text-sm text-slate-500">Nenhum log encontrado para os filtros selecionados.</CardContent>
      </Card>

      <Card v-else class="rounded-3xl border-none shadow-sm">
        <CardContent class="p-4 flex flex-col md:flex-row md:items-center md:justify-between gap-3">
          <div class="flex items-center gap-2 text-sm text-slate-600">
            <span>Página</span>
            <strong>{{ currentPage }}</strong>
            <span>•</span>
            <span>{{ logs.length }} registro(s) nesta página</span>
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
  </main>
</template>
