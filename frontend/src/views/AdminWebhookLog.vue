<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { api } from '@/services/api'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Spinner } from '@/components/ui/spinner'
import Badge from '@/components/ui/badge'
import {
  ArrowDownLeft,
  ArrowUpRight,
  ChevronDown,
  ChevronRight,
  Loader2,
  Pause,
  Play,
  RefreshCcw,
} from 'lucide-vue-next'

interface WebhookEvent {
  id: string
  psychologist_id: string
  patient_id: string
  direction: 'inbound' | 'outbound'
  body: string
  status: string
  whatsapp_message_id: string | null
  created_at: string
}

const events = ref<WebhookEvent[]>([])
const isLoading = ref(true)
const error = ref<string | null>(null)
const directionFilter = ref<'all' | 'inbound' | 'outbound'>('all')
const autoRefresh = ref(false)
const expandedId = ref<string | null>(null)
let refreshTimer: ReturnType<typeof setInterval> | null = null

const formatDate = (iso: string) => {
  const d = new Date(iso)
  return d.toLocaleString('pt-BR', {
    day: '2-digit',
    month: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
  })
}

const truncate = (text: string, max: number = 80) => {
  if (!text) return ''
  return text.length > max ? text.slice(0, max) + '…' : text
}

const directionBadge = (dir: string) => {
  if (dir === 'inbound') return { label: 'Entrada', class: 'bg-blue-100 text-blue-800' }
  return { label: 'Saída', class: 'bg-emerald-100 text-emerald-800' }
}

const statusBadge = (status: string) => {
  const map: Record<string, string> = {
    received: 'bg-slate-100 text-slate-700',
    sent: 'bg-sky-100 text-sky-700',
    delivered: 'bg-violet-100 text-violet-700',
    read: 'bg-emerald-100 text-emerald-700',
    failed: 'bg-red-100 text-red-700',
  }
  return map[status] || 'bg-slate-100 text-slate-700'
}

const fetchEvents = async (loadMore = false) => {
  if (loadMore) {
    error.value = null
  } else {
    isLoading.value = true
    error.value = null
  }

  try {
    const params: Record<string, string | number> = { limit: 50 }
    if (directionFilter.value !== 'all') {
      params.direction = directionFilter.value
    }
    if (loadMore && events.value.length > 0) {
      const oldest = events.value[events.value.length - 1]
      params.before = oldest.created_at
    }

    const res: any = await api.get('/admin/whatsapp/webhook-events', { params })
    if (loadMore) {
      events.value.push(...(res?.events || []))
    } else {
      events.value = res?.events || []
    }
  } catch (e: any) {
    error.value = e?.message || 'Erro ao carregar eventos'
  } finally {
    isLoading.value = false
  }
}

const toggleAutoRefresh = () => {
  autoRefresh.value = !autoRefresh.value
  if (autoRefresh.value) {
    refreshTimer = setInterval(() => fetchEvents(), 10000)
  } else if (refreshTimer) {
    clearInterval(refreshTimer)
    refreshTimer = null
  }
}

const toggleExpand = (id: string) => {
  expandedId.value = expandedId.value === id ? null : id
}

const onFilterChange = () => {
  fetchEvents()
}

onMounted(() => fetchEvents())
onUnmounted(() => {
  if (refreshTimer) clearInterval(refreshTimer)
})
</script>

<template>
  <div class="space-y-6">
    <div class="flex items-center justify-between">
      <div>
        <h1 class="text-2xl font-bold tracking-tight">Webhook Log</h1>
        <p class="text-muted-foreground text-sm">
          Eventos recebidos do WhatsApp em tempo real
        </p>
      </div>
      <div class="flex items-center gap-2">
        <select
          v-model="directionFilter"
          @change="onFilterChange"
          class="border rounded-md px-3 py-1.5 text-sm bg-background"
        >
          <option value="all">Todas direções</option>
          <option value="inbound">Entrada</option>
          <option value="outbound">Saída</option>
        </select>
        <Button
          variant="outline"
          size="sm"
          @click="toggleAutoRefresh"
        >
          <Pause v-if="autoRefresh" class="h-4 w-4 mr-1" />
          <Play v-else class="h-4 w-4 mr-1" />
          {{ autoRefresh ? 'Pausar' : 'Auto-refresh' }}
        </Button>
        <Button
          variant="outline"
          size="sm"
          :disabled="isLoading"
          @click="fetchEvents()"
        >
          <RefreshCcw class="h-4 w-4" :class="{ 'animate-spin': isLoading }" />
        </Button>
      </div>
    </div>

    <Card>
      <CardContent class="p-0">
        <div v-if="isLoading && events.length === 0" class="flex justify-center py-12">
          <Spinner />
        </div>

        <div v-else-if="error" class="p-6 text-center text-red-600">
          {{ error }}
          <Button variant="outline" size="sm" class="ml-2" @click="fetchEvents()">
            Tentar novamente
          </Button>
        </div>

        <div v-else-if="events.length === 0" class="p-12 text-center text-muted-foreground text-sm">
          Nenhum evento registrado ainda
        </div>

        <div v-else class="overflow-x-auto">
          <table class="w-full text-sm">
            <thead>
              <tr class="border-b bg-muted/50">
                <th class="text-left px-4 py-3 font-medium w-36">Timestamp</th>
                <th class="text-left px-4 py-3 font-medium w-24">Direção</th>
                <th class="text-left px-4 py-3 font-medium w-28">Status</th>
                <th class="text-left px-4 py-3 font-medium">Mensagem</th>
              </tr>
            </thead>
            <tbody>
              <template v-for="event in events" :key="event.id">
                <tr
                  class="border-b hover:bg-muted/30 cursor-pointer transition-colors"
                  :class="{ 'bg-muted/20': expandedId === event.id }"
                  @click="toggleExpand(event.id)"
                >
                  <td class="px-4 py-2.5 text-muted-foreground whitespace-nowrap font-mono text-xs">
                    {{ formatDate(event.created_at) }}
                  </td>
                  <td class="px-4 py-2.5">
                    <span
                      class="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium"
                      :class="directionBadge(event.direction).class"
                    >
                      <ArrowDownLeft v-if="event.direction === 'inbound'" class="h-3 w-3" />
                      <ArrowUpRight v-else class="h-3 w-3" />
                      {{ directionBadge(event.direction).label }}
                    </span>
                  </td>
                  <td class="px-4 py-2.5">
                    <span
                      class="inline-flex px-2 py-0.5 rounded-full text-xs font-medium"
                      :class="statusBadge(event.status)"
                    >
                      {{ event.status }}
                    </span>
                  </td>
                  <td class="px-4 py-2.5 max-w-md">
                    <span class="text-muted-foreground">
                      {{ truncate(event.body) }}
                    </span>
                  </td>
                </tr>
                <tr v-if="expandedId === event.id">
                  <td colspan="4" class="px-4 py-3 bg-muted/10">
                    <div class="space-y-1 text-sm">
                      <div class="text-muted-foreground">
                        <span class="font-medium">WhatsApp ID:</span>
                        {{ event.whatsapp_message_id || '—' }}
                      </div>
                      <div class="text-muted-foreground">
                        <span class="font-medium">Psychologist:</span>
                        {{ event.psychologist_id }}
                      </div>
                      <div class="text-muted-foreground">
                        <span class="font-medium">Patient:</span>
                        {{ event.patient_id }}
                      </div>
                      <div class="mt-2 p-3 bg-muted/30 rounded-md whitespace-pre-wrap text-foreground">
                        {{ event.body }}
                      </div>
                    </div>
                  </td>
                </tr>
              </template>
            </tbody>
          </table>
        </div>

        <div
          v-if="events.length > 0"
          class="flex justify-center py-4 border-t"
        >
          <Button
            variant="ghost"
            size="sm"
            :disabled="isLoading"
            @click="fetchEvents(true)"
          >
            <Loader2 v-if="isLoading" class="h-4 w-4 mr-1 animate-spin" />
            Carregar mais
          </Button>
        </div>
      </CardContent>
    </Card>
  </div>
</template>
