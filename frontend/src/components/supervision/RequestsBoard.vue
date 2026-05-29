<script setup lang="ts">
import { computed } from 'vue'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'

const props = defineProps<{
  requests: Array<Record<string, any>>
  selectedId?: string
  isLoading?: boolean
}>()

const emit = defineEmits<{
  (e: 'select', requestId: string): void
  (e: 'refresh'): void
}>()

const statusLabel = (status: string) => {
  const normalized = String(status || '').toLowerCase()
  if (normalized === 'pending') return 'Pendente'
  if (normalized === 'accepted') return 'Aceita'
  if (normalized === 'rejected') return 'Recusada'
  if (normalized === 'scheduled') return 'Agendada'
  if (normalized === 'completed') return 'Concluída'
  if (normalized === 'canceled') return 'Cancelada'
  return status || '---'
}

const sorted = computed(() => {
  return [...props.requests].sort((a, b) => String(b.updated_at || '').localeCompare(String(a.updated_at || '')))
})
</script>

<template>
  <Card class="rounded-3xl border-none shadow-sm bg-white">
    <CardHeader class="flex flex-row items-start justify-between gap-3">
      <div>
        <CardTitle>Minhas solicitações</CardTitle>
        <CardDescription>Histórico e acompanhamento do fluxo de supervisão.</CardDescription>
      </div>
      <Button type="button" variant="outline" @click="emit('refresh')">Atualizar</Button>
    </CardHeader>
    <CardContent>
      <div v-if="isLoading" class="text-sm text-slate-500">Carregando solicitações...</div>
      <div v-else-if="sorted.length === 0" class="text-sm text-slate-500">
        <p class="font-medium text-slate-700">Nenhuma solicitacao de supervisao</p>
        <p class="text-slate-400 mt-1">Crie sua primeira solicitacao para encontrar um supervisor ou responder a pedidos recebidos.</p>
      </div>

      <div v-else class="space-y-2">
        <button
          v-for="item in sorted"
          :key="item.id"
          type="button"
          class="w-full text-left rounded-2xl border px-4 py-3 transition-colors"
          :class="item.id === selectedId ? 'border-slate-900 bg-slate-50' : 'border-slate-200 hover:bg-slate-50'"
          @click="emit('select', item.id)"
        >
          <div class="flex items-center justify-between gap-2">
            <p class="font-medium text-slate-900">#{{ item.id?.slice(0, 8) }}</p>
            <span class="text-xs rounded-full px-2 py-0.5 bg-white border border-slate-200">{{ statusLabel(item.status) }}</span>
          </div>
          <p class="text-xs text-slate-500 mt-1">
            Modalidade: {{ item.requested_modality || 'online' }} • Urgência: {{ item.urgency || 'normal' }}
          </p>
          <p class="text-xs text-slate-500 mt-1">Atualizado em: {{ item.updated_at || item.created_at }}</p>
        </button>
      </div>
    </CardContent>
  </Card>
</template>
