<script setup lang="ts">
import { computed } from 'vue'
import { usePerspective } from '@/composables/usePerspective'
import AdminDashboard from '@/views/AdminDashboard.vue'
import PsychologistDashboard from '@/views/PsychologistDashboard.vue'
import AccountantDashboard from '@/views/AccountantDashboard.vue'

const { perspective, isActualOwner } = usePerspective()

const isOwnerDashboard = computed(() => isActualOwner.value && perspective.value === 'owner')
const isAccountantDashboard = computed(() => perspective.value === 'accountant')
</script>

<template>
  <AdminDashboard v-if="isOwnerDashboard" />
  <AccountantDashboard v-else-if="isAccountantDashboard" />
  <PsychologistDashboard v-else />
</template>
