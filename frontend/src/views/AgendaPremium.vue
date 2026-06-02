<script setup lang="ts">
import AgendaCalendarPremium from '@/components/agenda/AgendaCalendarPremium.vue'
import TodaySummary from '@/components/agenda/TodaySummary.vue'
</script>

<template>
  <div class="p-4 md:p-6 max-w-7xl mx-auto space-y-6">
    <div class="flex items-center justify-between mb-2">
      <div>
        <h1 class="text-3xl font-black text-slate-900 tracking-tight">Agenda Premium</h1>
        <p class="text-sm text-slate-500 mt-1">Sua agenda clínica inteligente, otimizada com a barra de navegação responsiva Outlook-inspired.</p>
      </div>
    </div>
    
    <TodaySummary class="animate-fade-in-up" />
    
    <div class="bg-paper border border-slate-200/60 rounded-[2rem] shadow-sm overflow-hidden p-4 md:p-6 animate-fade-in-up delay-75">
      <AgendaCalendarPremium />
    </div>
  </div>
</template>
