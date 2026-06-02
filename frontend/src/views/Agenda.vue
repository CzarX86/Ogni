<script setup lang="ts">
import AgendaCalendar from '@/components/agenda/AgendaCalendar.vue'
import TodaySummary from '@/components/agenda/TodaySummary.vue'
</script>

<template>
  <div class="p-4 md:p-6 max-w-7xl mx-auto">
    <div class="flex items-center justify-between mb-4">
      <h1 class="text-2xl font-bold text-gray-900">Agenda</h1>
    </div>
    <TodaySummary class="mb-4" />
    <AgendaCalendar />
  </div>
</template>
