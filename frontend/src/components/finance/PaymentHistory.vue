<script setup lang="ts">
import { computed } from 'vue'
import Badge from '@/components/ui/badge.vue'
import { Spinner } from '@/components/ui/spinner'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import type { FinancialRecord } from '@/composables/useFinance'

defineProps<{
  records: FinancialRecord[]
  isLoading?: boolean
}>()

function formatDate(dateStr: string): string {
  if (!dateStr) return '-'
  try {
    return new Date(dateStr).toLocaleDateString('pt-BR', {
      day: '2-digit',
      month: '2-digit',
      year: 'numeric',
    })
  } catch {
    return dateStr
  }
}

function statusVariant(status: string): 'default' | 'secondary' | 'destructive' | 'outline' {
  switch (status) {
    case 'paid':
      return 'default'
    case 'pending':
      return 'secondary'
    case 'overdue':
      return 'destructive'
    case 'confirmed':
      return 'outline'
    default:
      return 'secondary'
  }
}

function statusLabel(status: string): string {
  const labels: Record<string, string> = {
    pending: 'Pendente',
    confirmed: 'Confirmado',
    paid: 'Pago',
    overdue: 'Vencido',
    refunded: 'Reembolsado',
    cancelled: 'Cancelado',
  }
  return labels[status] || status
}
</script>

<template>
  <div>
    <h3 class="text-lg font-semibold mb-3">Historico de Pagamentos</h3>
    <div v-if="isLoading" class="flex justify-center py-6">
      <Spinner class="h-6 w-6 text-blue-600" />
    </div>
    <div v-else-if="records.length === 0" class="text-center py-6 text-gray-400 text-sm">
      Nenhum registro financeiro encontrado.
    </div>
    <Table v-else>
      <TableHeader>
        <TableRow>
          <TableHead>Data</TableHead>
          <TableHead>Descricao</TableHead>
          <TableHead>Valor</TableHead>
          <TableHead>Status</TableHead>
          <TableHead>Pagamento</TableHead>
        </TableRow>
      </TableHeader>
      <TableBody>
        <TableRow v-for="record in records" :key="record.id">
          <TableCell class="text-sm">{{ formatDate(record.due_date) }}</TableCell>
          <TableCell class="text-sm">{{ record.description || '-' }}</TableCell>
          <TableCell class="text-sm font-medium">
            R$ {{ Number(record.value).toFixed(2) }}
          </TableCell>
          <TableCell>
            <Badge :variant="statusVariant(record.status)">
              {{ statusLabel(record.status) }}
            </Badge>
          </TableCell>
          <TableCell class="text-sm">
            <span v-if="record.payment_method">{{ record.payment_method }}</span>
            <span v-else class="text-gray-400">-</span>
          </TableCell>
        </TableRow>
      </TableBody>
    </Table>
  </div>
</template>
