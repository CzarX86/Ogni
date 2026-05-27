<script setup lang="ts">
import { onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { useFinance } from '@/composables/useFinance'
import PaymentHistory from '@/components/finance/PaymentHistory.vue'

const route = useRoute()
const patientId = route.params.patientId as string
const { records, isLoading, fetchRecords } = useFinance()

onMounted(() => {
  if (patientId) {
    fetchRecords(patientId)
  }
})
</script>

<template>
  <div class="max-w-4xl mx-auto px-4 py-8">
    <PaymentHistory :records="records" :is-loading="isLoading" />
  </div>
</template>
