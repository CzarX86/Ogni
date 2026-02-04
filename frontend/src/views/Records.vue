<script setup lang="ts">
import { ref } from 'vue'
import { Card, CardContent, CardHeader } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Button } from '@/components/ui/button'
import { FileText, Search, Sparkles } from 'lucide-vue-next'

const searchQuery = ref('')
</script>

<template>
  <div class="flex flex-col gap-8 w-full max-w-5xl mx-auto pb-12">
    <header class="flex justify-between items-center animate-fade-in-up">
      <div>
        <h2 class="text-3xl font-bold text-slate-800 tracking-tight">Prontuário</h2>
        <p class="text-slate-500 text-sm mt-1">Busque e gerencie históricos clínicos globais.</p>
      </div>
      <Button variant="neu" class="rounded-full px-6 bg-slate-900 text-white hover:scale-105 active:scale-95 transition-all duration-300 shadow-lg">Exportar Todos</Button>
    </header>

    <Card class="rounded-[2.5rem] border-none shadow-sm glass overflow-hidden animate-fade-in-up delay-75">
      <CardHeader class="border-b border-slate-200/20 pb-6">
        <div class="relative">
          <Search class="absolute left-4 top-1/2 -translate-y-1/2 text-slate-400 w-5 h-5" />
          <Input v-model="searchQuery" class="pl-12 rounded-2xl bg-white/40 border-none h-12" placeholder="Buscar evolução por palavra-chave..." />
        </div>
      </CardHeader>
      <CardContent class="pt-20 pb-24 text-center">
        <div class="w-20 h-20 bg-slate-900/5 rounded-3xl flex items-center justify-center mx-auto mb-6 animate-subtle-float">
          <FileText class="w-10 h-10 text-slate-300" />
        </div>
        <h3 class="text-xl font-bold text-slate-800 tracking-tight">Central de Documentos</h3>
        <p class="text-slate-500 text-sm max-w-sm mx-auto mt-2 mb-8">
          Utilize a busca acima para localizar evoluções, anamneses ou contratos em toda a sua base de pacientes.
        </p>
        <div class="flex items-center justify-center gap-2 text-emerald-600 bg-emerald-50 w-fit mx-auto px-4 py-2 rounded-full border border-emerald-100/50">
          <Sparkles class="w-4 h-4" />
          <span class="text-xs font-bold uppercase tracking-widest">IA-Powered Search em breve</span>
        </div>
      </CardContent>
    </Card>

    <div class="grid grid-cols-1 md:grid-cols-3 gap-6 animate-fade-in-up delay-150">
      <Card class="rounded-[2rem] border-none shadow-sm glass p-6 hover:shadow-xl transition-all group">
        <p class="text-[10px] font-black uppercase tracking-widest text-slate-400 mb-1">Evoluções totais</p>
        <p class="text-3xl font-black text-slate-900">1,248</p>
      </Card>
      <Card class="rounded-[2rem] border-none shadow-sm glass p-6 hover:shadow-xl transition-all group">
        <p class="text-[10px] font-black uppercase tracking-widest text-slate-400 mb-1">Anexos seguros</p>
        <p class="text-3xl font-black text-slate-900">412</p>
      </Card>
      <Card class="rounded-[2rem] border-none shadow-sm glass p-6 hover:shadow-xl transition-all group">
        <p class="text-[10px] font-black uppercase tracking-widest text-slate-400 mb-1">Última Auditoria</p>
        <p class="text-xl font-bold text-slate-800 mt-2">Hoje, 09:41</p>
      </Card>
    </div>
  </div>
</template>
