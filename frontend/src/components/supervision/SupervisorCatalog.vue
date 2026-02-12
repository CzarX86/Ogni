<script setup lang="ts">
import { computed, ref } from 'vue'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'

const props = defineProps<{
  supervisors: Array<Record<string, any>>
  isLoading?: boolean
}>()

const emit = defineEmits<{
  (e: 'request', supervisor: Record<string, any>): void
}>()

const search = ref('')

const filtered = computed(() => {
  const term = search.value.trim().toLowerCase()
  if (!term) return props.supervisors
  return props.supervisors.filter((item) => {
    const haystack = [
      item.display_name,
      item.bio_short,
      ...(Array.isArray(item.specialties) ? item.specialties : []),
      ...(Array.isArray(item.approaches) ? item.approaches : []),
    ]
      .join(' ')
      .toLowerCase()
    return haystack.includes(term)
  })
})
</script>

<template>
  <Card class="rounded-3xl border-none shadow-sm bg-white">
    <CardHeader>
      <CardTitle>Encontrar Supervisores</CardTitle>
      <CardDescription>Catálogo interno de psicólogos com perfil de supervisão ativo.</CardDescription>
      <Input v-model="search" placeholder="Buscar por nome, especialidade ou abordagem" />
    </CardHeader>
    <CardContent>
      <div v-if="isLoading" class="text-sm text-slate-500">Carregando supervisores...</div>
      <div v-else-if="filtered.length === 0" class="text-sm text-slate-500">Nenhum supervisor encontrado.</div>

      <div v-else class="grid md:grid-cols-2 gap-4">
        <article
          v-for="item in filtered"
          :key="item.id"
          class="rounded-2xl border border-slate-200 bg-slate-50 p-4 flex flex-col gap-3"
        >
          <div>
            <h3 class="font-semibold text-slate-900">{{ item.display_name }}</h3>
            <p class="text-xs text-slate-500">SLA {{ item.response_sla_hours || 24 }}h • {{ item.timezone || 'America/Sao_Paulo' }}</p>
          </div>

          <p class="text-sm text-slate-600 line-clamp-4">{{ item.bio_short || 'Sem bio informada.' }}</p>

          <div class="flex flex-wrap gap-2 text-xs">
            <span
              v-for="spec in (item.specialties || []).slice(0, 5)"
              :key="spec"
              class="rounded-full bg-white border border-slate-200 px-2 py-1"
            >
              {{ spec }}
            </span>
          </div>

          <div class="text-xs text-slate-500">
            <p>Abordagens: {{ (item.approaches || []).join(', ') || 'Não informado' }}</p>
            <p>Modalidades: {{ (item.modalities || []).join(', ') || 'Não informado' }}</p>
          </div>

          <div class="mt-auto pt-1">
            <Button type="button" class="w-full" @click="emit('request', item)">Solicitar supervisão</Button>
          </div>
        </article>
      </div>
    </CardContent>
  </Card>
</template>
