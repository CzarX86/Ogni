<script setup lang="ts">
import { ref, onMounted, computed } from 'vue'
import { api } from '../services/api'
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Spinner } from '@/components/ui/spinner'
import { toast } from '@/components/ui/sonner'
import { Sparkles, CalendarRange, Filter, Eye, EyeOff } from 'lucide-vue-next'

const items = ref<any[]>([])
const isLoading = ref(false)
const expanded = ref<Record<string, boolean>>({})

const filters = ref({
  start_date: '',
  end_date: '',
  call_type: 'all'
})

const callTypeLabel = (type: string | null) => {
  switch ((type || '').toLowerCase()) {
    case 'chat': return 'Chat'
    case 'user_automation': return 'Automação do usuário'
    case 'background': return 'Background'
    default: return 'Outro'
  }
}

const formatDateTime = (dateStr: string) => {
  if (!dateStr) return ''
  const d = new Date(dateStr)
  return d.toLocaleString('pt-BR', { day: '2-digit', month: '2-digit', year: 'numeric', hour: '2-digit', minute: '2-digit' })
}

const formatUsd = (value: number) => {
  return new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD' }).format(value ?? 0)
}

const fetchStatement = async () => {
  try {
    isLoading.value = true
    const params: Record<string, any> = {}
    if (filters.value.start_date) params.start_date = filters.value.start_date
    if (filters.value.end_date) params.end_date = filters.value.end_date
    if (filters.value.call_type !== 'all') params.call_type = filters.value.call_type
    const response = await api.get('/usage/statement', { params })
    items.value = response.items || []
  } catch (error) {
    console.error('Failed to fetch usage statement:', error)
    const message = String((error as any)?.message || '')
    if (message.includes('Invalid API response format')) {
      toast.error('Falha ao conectar no backend. Verifique VITE_API_URL (prod) ou rewrites do Hosting para /usage/*.')
    } else {
      toast.error(message || 'Falha ao carregar extrato de IA.')
    }
  } finally {
    isLoading.value = false
  }
}

const totalTokens = computed(() => items.value.reduce((sum, i) => sum + (i.total_tokens || 0), 0))
const totalCostUsd = computed(() => items.value.reduce((sum, i) => sum + (i.estimated_cost_usd || 0), 0))

const toggleExpanded = (id: string) => {
  expanded.value[id] = !expanded.value[id]
}

onMounted(fetchStatement)
</script>

<template>
  <div class="app-page">
    <header class="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
      <div class="flex items-center gap-3">
        <div class="w-12 h-12 rounded-2xl bg-slate-900 text-white flex items-center justify-center shadow-lg">
          <Sparkles class="w-6 h-6" />
        </div>
        <div>
          <h2 class="app-title">Extrato de IA</h2>
          <p class="app-subtitle mt-0">Transparência do consumo e valor entregue pela automação</p>
        </div>
      </div>
      <div class="flex items-center gap-3">
        <Card class="rounded-full bg-emerald-50/60 border-emerald-200/50 px-4 py-2">
          <div class="text-[10px] uppercase font-black tracking-widest text-emerald-600">Total</div>
          <div class="font-black text-emerald-800">{{ totalTokens.toLocaleString() }} tokens • {{ formatUsd(totalCostUsd) }}</div>
        </Card>
      </div>
    </header>

    <Card class="app-card">
      <CardHeader class="pb-4">
        <CardTitle class="text-xl font-bold text-slate-800">Filtros</CardTitle>
        <CardDescription>Refine por período e tipo de chamada</CardDescription>
      </CardHeader>
      <CardContent class="flex flex-col md:flex-row gap-4">
        <div class="flex items-center gap-2 w-full">
          <CalendarRange class="w-4 h-4 text-slate-400" />
          <Input type="date" v-model="filters.start_date" />
          <Input type="date" v-model="filters.end_date" />
        </div>
        <div class="flex items-center gap-2 w-full md:w-64">
          <Filter class="w-4 h-4 text-slate-400" />
          <Select v-model="filters.call_type">
            <SelectTrigger class="w-full">
              <SelectValue placeholder="Tipo de chamada" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">Todos</SelectItem>
              <SelectItem value="chat">Chat</SelectItem>
              <SelectItem value="user_automation">Automação do usuário</SelectItem>
              <SelectItem value="background">Background</SelectItem>
            </SelectContent>
          </Select>
        </div>
        <Button class="rounded-full" @click="fetchStatement">Aplicar</Button>
      </CardContent>
    </Card>

    <div v-if="isLoading" class="flex justify-center py-20">
      <Spinner class="w-10 h-10 text-slate-900" />
    </div>

    <div v-else class="space-y-4">
      <div v-if="items.length === 0" class="text-center py-16 text-slate-400">
        Nenhuma chamada encontrada para os filtros atuais.
      </div>

      <Card v-for="item in items" :key="item.id" class="app-card bg-white/60">
        <CardContent class="p-6 space-y-4">
          <div class="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
            <div>
              <div class="text-[10px] uppercase font-black tracking-widest text-slate-400">{{ callTypeLabel(item.call_type) }}</div>
              <div class="text-lg font-bold text-slate-900">{{ item.agent_name }} • {{ item.function_name }}</div>
              <div class="text-xs text-slate-500">{{ formatDateTime(item.timestamp) }} • {{ item.model }}</div>
            </div>
            <div class="text-right">
              <div class="text-[10px] uppercase font-black tracking-widest text-slate-400">Consumo</div>
              <div class="text-sm font-bold text-slate-900">{{ item.total_tokens?.toLocaleString() || 0 }} tokens</div>
              <div class="text-sm font-black text-emerald-700">{{ formatUsd(item.estimated_cost_usd) }}</div>
            </div>
          </div>

          <div class="rounded-2xl bg-slate-50/80 p-4 border border-slate-100">
            <div class="text-[10px] uppercase font-black tracking-widest text-slate-400 mb-2">O que foi feito</div>
            <p class="text-sm text-slate-700">{{ item.output_preview || item.input_preview || 'Detalhes indisponíveis.' }}</p>
          </div>

          <div class="flex justify-end">
            <Button variant="ghost" class="rounded-full" @click="toggleExpanded(item.id)">
              <component :is="expanded[item.id] ? EyeOff : Eye" class="w-4 h-4 mr-2" />
              {{ expanded[item.id] ? 'Ocultar detalhes' : 'Ver detalhes' }}
            </Button>
          </div>

          <div v-if="expanded[item.id]" class="grid md:grid-cols-2 gap-4">
            <div class="rounded-2xl bg-white/80 p-4 border border-slate-100">
              <div class="text-[10px] uppercase font-black tracking-widest text-slate-400 mb-2">Entrada</div>
              <pre class="whitespace-pre-wrap text-xs text-slate-700">{{ item.input_text || item.input_preview || 'Sem dados' }}</pre>
            </div>
            <div class="rounded-2xl bg-white/80 p-4 border border-slate-100">
              <div class="text-[10px] uppercase font-black tracking-widest text-slate-400 mb-2">Saída</div>
              <pre class="whitespace-pre-wrap text-xs text-slate-700">{{ item.output_text || item.output_preview || 'Sem dados' }}</pre>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  </div>
</template>
