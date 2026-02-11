<script setup lang="ts">
import { ref, onMounted, computed } from 'vue'
import { Card, CardContent, CardHeader } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Button } from '@/components/ui/button'
import { FileText, Search, Sparkles } from 'lucide-vue-next'
import { api } from '../services/api'
import { Spinner } from '@/components/ui/spinner'

const searchQuery = ref('')
const records = ref<any[]>([])
const isLoading = ref(true)

const fetchRecords = async () => {
  try {
    isLoading.value = true
    records.value = await api.get('/patients/evolution-notes/all')
  } catch (error) {
    console.error('Failed to fetch global records:', error)
  } finally {
    isLoading.value = false
  }
}

const filteredRecords = computed(() => {
  if (!searchQuery.value) return records.value
  const q = searchQuery.value.toLowerCase()
  return records.value.filter(r => 
    r.content.toLowerCase().includes(q) || 
    r.patient_name?.toLowerCase().includes(q)
  )
})

const formatDate = (dateStr: string) => {
  return new Date(dateStr).toLocaleDateString('pt-BR', {
    day: '2-digit', month: '2-digit', year: 'numeric'
  })
}

onMounted(fetchRecords)
</script>

<template>
  <div class="flex flex-col gap-8 w-full max-w-5xl mx-auto pb-12">
    <header class="flex flex-col gap-4 sm:flex-row sm:justify-between sm:items-center animate-fade-in-up">
      <div>
        <h2 class="text-3xl font-bold text-slate-800 tracking-tight">Prontuário</h2>
        <p class="text-slate-500 text-sm mt-1">Busque e gerencie históricos clínicos globais.</p>
      </div>
      <Button variant="neu" class="rounded-full px-6 w-full sm:w-auto bg-slate-900 text-white hover:scale-105 active:scale-95 transition-all duration-300 shadow-lg" @click="() => {}">Exportar Todos</Button>
    </header>

    <Card class="rounded-[2rem] border-none shadow-none neu-card bg-paper overflow-hidden animate-fade-in-up delay-75">
      <CardHeader class="border-b border-slate-200/20 pb-6">
        <div class="relative">
          <Search class="absolute left-4 top-1/2 -translate-y-1/2 text-slate-400 w-5 h-5" />
          <Input v-model="searchQuery" class="pl-12 rounded-2xl border-none neu-input h-12 transition-all focus:bg-paper" placeholder="Buscar evolução por palavra-chave..." />
        </div>
      </CardHeader>
      <CardContent class="pt-6">
        <div v-if="isLoading" class="flex justify-center py-20">
          <Spinner class="w-10 h-10 text-slate-900" />
        </div>
        
        <div v-else-if="filteredRecords.length === 0" class="pt-20 pb-24 text-center">
          <div class="w-20 h-20 bg-slate-900/5 rounded-3xl flex items-center justify-center mx-auto mb-6 animate-subtle-float">
            <FileText class="w-10 h-10 text-slate-300" />
          </div>
          <h3 class="text-xl font-bold text-slate-800 tracking-tight">Nenhum registro encontrado</h3>
          <p class="text-slate-500 text-sm max-w-sm mx-auto mt-2 mb-8">
            {{ searchQuery ? 'A busca não retornou resultados.' : 'Você ainda não possui evoluções registradas.' }}
          </p>
        </div>

        <div v-else class="flex flex-col gap-3 py-4">
          <div v-for="record in filteredRecords" :key="record.id" class="p-6 rounded-[2rem] bg-paper neu-card-sm border-none hover:bg-white/80 transition-all group shadow-none hover:shadow-none cursor-pointer">
            <div class="flex justify-between items-start mb-3">
              <div class="flex items-center gap-2">
                <div class="w-2 h-2 rounded-full bg-slate-900"></div>
                <p class="text-[10px] font-black uppercase tracking-widest text-slate-400">{{ formatDate(record.date) }}</p>
              </div>
              <p v-if="record.patient_name" class="text-[10px] font-bold text-slate-500 bg-slate-100 px-2 py-0.5 rounded-full">{{ record.patient_name }}</p>
            </div>
            <p class="text-sm text-slate-700 line-clamp-3 leading-relaxed">{{ record.content }}</p>
          </div>
        </div>

        <div v-if="!isLoading && records.length > 0" class="mt-8 flex items-center justify-center gap-2 text-emerald-600 bg-emerald-50 w-fit mx-auto px-4 py-2 rounded-full border border-emerald-100/50">
          <Sparkles class="w-4 h-4" />
          <span class="text-xs font-bold uppercase tracking-widest">IA-Powered Search disponível via Assistente</span>
        </div>
      </CardContent>
    </Card>

    <div class="grid grid-cols-1 md:grid-cols-3 gap-6 animate-fade-in-up delay-150">
      <Card class="rounded-[2rem] border-none shadow-none neu-card bg-paper p-6 hover:shadow-xl transition-all group">
        <p class="text-[10px] font-black uppercase tracking-widest text-slate-400 mb-1">Evoluções totais</p>
        <p class="text-3xl font-black text-slate-900">{{ records.length }}</p>
      </Card>
      <Card class="rounded-[2rem] border-none shadow-none neu-card bg-paper p-6 hover:shadow-xl transition-all group">
        <p class="text-[10px] font-black uppercase tracking-widest text-slate-400 mb-1">Pacientes com histórico</p>
        <p class="text-3xl font-black text-slate-900">{{ new Set(records.map(r => r.patient_id)).size }}</p>
      </Card>
      <Card class="rounded-[2rem] border-none shadow-none neu-card bg-paper p-6 hover:shadow-xl transition-all group">
        <p class="text-[10px] font-black uppercase tracking-widest text-slate-400 mb-1">Status do Prontuário</p>
        <p class="text-xl font-bold text-emerald-600 mt-2">Sincronizado</p>
      </Card>
    </div>
  </div>
</template>
