<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { Card, CardContent, CardHeader } from '@/components/ui/card'
import { Spinner } from '@/components/ui/spinner'
import { Button } from '@/components/ui/button'
import { CalendarDays, Clock3, CircleCheck, CalendarX2, Circle } from 'lucide-vue-next'
import { api } from '@/services/api'

type AgendaItem = {
  id: string
  patient_name?: string
  start_time?: string
  status?: string
  type?: string
}

const isLoading = ref(true)
const loadError = ref('')
const items = ref<AgendaItem[]>([])

const statusLabel = (value?: string) => {
  const normalized = String(value || '').toLowerCase()
  if (normalized === 'confirmed' || normalized === 'confirmado') return 'Confirmada'
  if (normalized === 'pending_confirmation') return 'Aguardando confirmação'
  if (normalized === 'completed') return 'Concluída'
  if (normalized === 'canceled' || normalized === 'cancelado') return 'Cancelada'
  if (normalized === 'noshow' || normalized === 'faltou') return 'Não compareceu'
  return 'Agendada'
}

const statusClass = (value?: string) => {
  const normalized = String(value || '').toLowerCase()
  if (normalized === 'confirmed' || normalized === 'confirmado') return 'text-emerald-700 bg-emerald-50 border-emerald-100'
  if (normalized === 'canceled' || normalized === 'cancelado') return 'text-rose-700 bg-rose-50 border-rose-100'
  if (normalized === 'completed') return 'text-blue-700 bg-blue-50 border-blue-100'
  return 'text-amber-700 bg-amber-50 border-amber-100'
}

const statusIcon = (value?: string) => {
  const normalized = String(value || '').toLowerCase()
  if (normalized === 'confirmed' || normalized === 'confirmado') return CircleCheck
  if (normalized === 'canceled' || normalized === 'cancelado') return CalendarX2
  return Circle
}

const formatDate = (raw?: string) => {
  const date = raw ? new Date(raw) : null
  if (!date || Number.isNaN(date.getTime())) return '--'
  return date.toLocaleDateString('pt-BR', { day: '2-digit', month: '2-digit', year: 'numeric' })
}

const formatTime = (raw?: string) => {
  const date = raw ? new Date(raw) : null
  if (!date || Number.isNaN(date.getTime())) return '--:--'
  return date.toLocaleTimeString('pt-BR', { hour: '2-digit', minute: '2-digit' })
}

const upcomingItems = computed(() => {
  const now = Date.now()
  return items.value
    .filter((item) => {
      if (!item.start_time) return false
      const ts = new Date(item.start_time).getTime()
      return Number.isFinite(ts) && ts >= now
    })
    .sort((a, b) => new Date(a.start_time || '').getTime() - new Date(b.start_time || '').getTime())
})

const fetchAgenda = async () => {
  try {
    isLoading.value = true
    loadError.value = ''
    const today = new Date()
    const until = new Date()
    until.setMonth(until.getMonth() + 3)
    const data = await api.get('/appointments', {
      params: {
        start_date: today.toISOString().slice(0, 10),
        end_date: until.toISOString().slice(0, 10),
      },
    })
    items.value = Array.isArray(data) ? data : []
  } catch (error: any) {
    console.error('Failed to load patient agenda:', error)
    loadError.value = error?.response?.data?.detail || 'Não foi possível carregar a agenda no momento.'
  } finally {
    isLoading.value = false
  }
}

onMounted(fetchAgenda)
</script>

<template>
  <div class="flex flex-col gap-6 w-full max-w-5xl mx-auto pb-12">
    <header class="animate-fade-in-up">
      <div class="flex items-center gap-3">
        <div class="w-10 h-10 rounded-xl bg-slate-900 text-white flex items-center justify-center">
          <CalendarDays class="w-5 h-5" />
        </div>
        <div>
          <h2 class="text-3xl font-bold text-slate-800 tracking-tight">Minha Agenda</h2>
          <p class="text-slate-500 text-sm mt-1">Próximas sessões e status de confirmação.</p>
        </div>
      </div>
    </header>

    <Card class="rounded-[2rem] border-none shadow-none neu-card bg-paper overflow-hidden">
      <CardHeader class="border-b border-slate-200/20 pb-5 flex flex-row items-center justify-between">
        <p class="text-xs font-black uppercase tracking-widest text-slate-400">Próximos atendimentos</p>
        <Button variant="outline" class="rounded-full" @click="fetchAgenda">Atualizar</Button>
      </CardHeader>
      <CardContent class="pt-6">
        <div v-if="isLoading" class="flex justify-center py-16">
          <Spinner class="w-9 h-9 text-slate-900" />
        </div>

        <div v-else-if="loadError" class="rounded-2xl border border-amber-100 bg-amber-50 p-4">
          <p class="text-sm font-semibold text-amber-800">Falha ao carregar agenda</p>
          <p class="text-xs text-amber-700 mt-1">{{ loadError }}</p>
        </div>

        <div v-else-if="upcomingItems.length === 0" class="text-center py-16">
          <p class="text-lg font-bold text-slate-800">Nenhum atendimento agendado</p>
          <p class="text-sm text-slate-500 mt-1">Quando houver novas sessões, elas aparecerão aqui.</p>
        </div>

        <div v-else class="flex flex-col gap-3">
          <article
            v-for="item in upcomingItems"
            :key="item.id"
            class="rounded-2xl border border-slate-100 bg-white px-5 py-4 flex items-center justify-between gap-4"
          >
            <div class="space-y-1">
              <p class="text-sm font-bold text-slate-900">{{ formatDate(item.start_time) }}</p>
              <p class="text-xs text-slate-500 flex items-center gap-1.5">
                <Clock3 class="w-3.5 h-3.5" />
                {{ formatTime(item.start_time) }} • {{ item.type || 'Sessão' }}
              </p>
            </div>
            <div :class="['text-[11px] font-bold border rounded-full px-3 py-1 inline-flex items-center gap-1.5', statusClass(item.status)]">
              <component :is="statusIcon(item.status)" class="w-3.5 h-3.5" />
              {{ statusLabel(item.status) }}
            </div>
          </article>
        </div>
      </CardContent>
    </Card>
  </div>
</template>
