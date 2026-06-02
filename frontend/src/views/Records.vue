<script setup lang="ts">
import { onMounted } from 'vue'
import { Card, CardContent, CardHeader } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Button } from '@/components/ui/button'
import { FileText, Search, Sparkles, X, Plus } from 'lucide-vue-next'
import { Spinner } from '@/components/ui/spinner'
import { useRecords } from '@/composables/useRecords'

const {
  searchQuery,
  results,
  isLoading,
  isSearching,
  debouncedSearch,
  clearSearch,
  fetchAllNotes,
  formatDate,
  getBodyContent,
  formatTypeLabel,
} = useRecords()

onMounted(fetchAllNotes)
</script>

<template>
  <div class="app-page gap-8">
    <header class="app-header">
      <div>
        <h2 class="app-title">Prontuario</h2>
        <p class="app-subtitle">Busque e gerencie historicos clinicos.</p>
      </div>
      <Button
        class="rounded-full px-6 w-full sm:w-auto bg-slate-800 text-white hover:bg-slate-700 hover:shadow-lg hover:-translate-y-px hover:scale-105 active:scale-95 transition-all duration-300 shadow-md"
      >
        <Plus class="w-4 h-4 mr-2" />
        Nova Nota de Evolucao
      </Button>
    </header>

    <Card class="app-card animate-fade-in-up delay-75">
      <CardHeader class="app-card-header">
        <div class="relative">
          <Search class="absolute left-4 top-1/2 -translate-y-1/2 text-slate-400 w-5 h-5" />
          <Input
            v-model="searchQuery"
            class="pl-12 pr-12 rounded-2xl border-none neu-input h-12 transition-all focus:bg-paper bg-paper-darker"
            placeholder="Buscar em notas clinicas..."
            @input="debouncedSearch(($event.target as HTMLInputElement).value)"
          />
          <button
            v-if="searchQuery"
            class="absolute right-4 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-600 transition-colors"
            aria-label="Limpar busca"
            @click="clearSearch"
          >
            <X class="w-4 h-4" />
          </button>
        </div>
      </CardHeader>
      <CardContent class="pt-6">
        <div v-if="isLoading" class="flex justify-center py-20">
          <Spinner class="w-10 h-10 text-slate-900" />
        </div>

        <div v-else-if="isSearching" class="flex justify-center py-20">
          <div class="flex flex-col items-center gap-3">
            <Spinner class="w-8 h-8 text-slate-900" />
            <p class="text-sm text-slate-400">Buscando em notas clinicas...</p>
          </div>
        </div>

        <div v-else-if="results.length === 0 && !searchQuery" class="pt-20 pb-24 text-center">
          <div class="w-20 h-20 bg-slate-900/5 rounded-3xl flex items-center justify-center mx-auto mb-6 animate-subtle-float">
            <FileText class="w-10 h-10 text-slate-300" />
          </div>
          <h3 class="text-xl font-bold text-slate-800 tracking-tight">Nenhuma nota de evolucao encontrada</h3>
          <p class="text-slate-500 text-sm max-w-sm mx-auto mt-2 mb-8">
            As notas clinicas aparecerao aqui apos o registro de sessoes. Use a busca semantica para encontrar informacoes especificas rapidamente.
          </p>
        </div>

        <div v-else-if="results.length === 0 && searchQuery" class="pt-20 pb-24 text-center">
          <div class="w-20 h-20 bg-slate-900/5 rounded-3xl flex items-center justify-center mx-auto mb-6 animate-subtle-float">
            <Search class="w-10 h-10 text-slate-300" />
          </div>
          <h3 class="text-xl font-bold text-slate-800 tracking-tight">Nenhuma nota encontrada</h3>
          <p class="text-slate-500 text-sm max-w-sm mx-auto mt-2 mb-8">
            Nenhum resultado para "{{ searchQuery }}". Tente outros termos ou busque em todas as notas.
          </p>
        </div>

        <div v-else class="flex flex-col gap-4 py-4">
          <div
            v-for="record in results"
            :key="record.id"
            class="p-6 rounded-[2rem] bg-paper neu-card-sm border-none hover:bg-white/80 transition-all group cursor-pointer"
          >
            <div class="flex justify-between items-start mb-3">
              <div class="flex items-center gap-2">
                <div class="w-2 h-2 rounded-full bg-slate-900"></div>
                <p class="text-[10px] font-black uppercase tracking-widest text-slate-400">
                  {{ formatDate(record.created_at) }}
                </p>
              </div>
              <div class="flex items-center gap-2">
                <span
                  class="text-[10px] font-bold text-slate-500 bg-slate-100 px-2 py-0.5 rounded-full"
                >
                  {{ formatTypeLabel(record.type) }}
                </span>
                <span
                  v-if="record.patient_name"
                  class="text-[10px] font-bold text-slate-500 bg-slate-100 px-2 py-0.5 rounded-full"
                >
                  {{ record.patient_name }}
                </span>
                <span
                  v-if="record.similarity"
                  class="text-[10px] font-bold bg-emerald-50 text-emerald-700 border border-emerald-200 px-2 py-0.5 rounded-full"
                >
                  {{ record.similarity }}% relevante
                </span>
              </div>
            </div>
            <p class="text-sm text-slate-700 line-clamp-3 leading-relaxed text-[14px] font-normal leading-[1.4]">
              {{ getBodyContent(record.body) }}
            </p>
          </div>
        </div>

        <div
          v-if="!isLoading && results.length > 0"
          class="mt-8 flex items-center justify-center gap-2 text-emerald-600 bg-emerald-50 w-fit mx-auto px-4 py-2 rounded-full border border-emerald-100/50"
        >
          <Sparkles class="w-4 h-4" />
          <span class="text-xs font-bold uppercase tracking-widest">IA-Powered Search disponivel via Assistente</span>
        </div>
      </CardContent>
    </Card>

    <div class="grid grid-cols-1 md:grid-cols-3 gap-6 animate-fade-in-up delay-150">
      <Card class="rounded-[2rem] border-none shadow-none neu-card bg-paper p-6 hover:shadow-xl transition-all group">
        <p class="text-[10px] font-black uppercase tracking-widest text-slate-400 mb-1">Notas clinicas</p>
        <p class="text-3xl font-black text-slate-900">{{ results.length }}</p>
      </Card>
      <Card class="rounded-[2rem] border-none shadow-none neu-card bg-paper p-6 hover:shadow-xl transition-all group">
        <p class="text-[10px] font-black uppercase tracking-widest text-slate-400 mb-1">Pacientes com historico</p>
        <p class="text-3xl font-black text-slate-900">{{ new Set(results.map(r => r.patient_id)).size }}</p>
      </Card>
      <Card class="rounded-[2rem] border-none shadow-none neu-card bg-paper p-6 hover:shadow-xl transition-all group">
        <p class="text-[10px] font-black uppercase tracking-widest text-slate-400 mb-1">Status do Prontuario</p>
        <p class="text-xl font-bold text-emerald-600 mt-2">Sincronizado</p>
      </Card>
    </div>
  </div>
</template>
