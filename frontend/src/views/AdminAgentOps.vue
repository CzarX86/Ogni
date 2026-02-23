<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { api } from '@/services/api'

interface AgentOsTokenResponse {
  token: string
  expires_at?: string
  base_url?: string
}

const loading = ref(true)
const error = ref<string | null>(null)
const token = ref<string | null>(null)
const baseUrl = ref<string | null>(null)

const loadToken = async () => {
  loading.value = true
  error.value = null
  try {
    const res: AgentOsTokenResponse = await api.post('/admin/agentos/token')
    token.value = res.token
    baseUrl.value = res.base_url || import.meta.env.VITE_AGENTOS_BASE_URL || ''
  } catch (err: any) {
    error.value = err?.message || 'Falha ao carregar token do AgentOS'
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  loadToken()
})
</script>

<template>
  <div class="max-w-7xl mx-auto px-4 md:px-8 py-8 space-y-4">
    <div class="flex items-center justify-between">
      <div>
        <p class="text-xs font-semibold uppercase tracking-[0.2em] text-slate-500">AI Ops</p>
        <h1 class="text-2xl font-bold text-slate-900">Console AgentOS</h1>
        <p class="text-sm text-slate-600">Console operacional de agentes IA (owner-only).</p>
      </div>
      <button
        class="rounded-full px-4 py-2 text-sm font-semibold bg-slate-900 text-white shadow-sm hover:bg-slate-800"
        @click="loadToken"
        :disabled="loading"
      >
        {{ loading ? 'Carregando...' : 'Recarregar token' }}
      </button>
    </div>

    <div v-if="error" class="rounded-xl border border-red-200 bg-red-50 text-red-700 px-4 py-3 text-sm">
      {{ error }}
    </div>

    <div v-else-if="loading" class="rounded-xl border border-slate-200 bg-white shadow-sm px-4 py-6 text-sm text-slate-600">
      Gerando token seguro para acesso ao console...
    </div>

    <div v-else-if="!token" class="rounded-xl border border-amber-200 bg-amber-50 text-amber-800 px-4 py-3 text-sm">
      Não foi possível obter o token de acesso. Tente novamente ou contate o suporte.
    </div>

    <div v-else class="rounded-2xl border border-slate-200 bg-white overflow-hidden shadow-md">
      <iframe
        v-if="baseUrl"
        :src="`${baseUrl}?token=${encodeURIComponent(token)}`"
        class="w-full min-h-[70vh] border-0"
        sandbox="allow-scripts allow-same-origin allow-forms allow-popups"
      />
      <div v-else class="p-6 text-sm text-slate-600">
        Configure `VITE_AGENTOS_BASE_URL` ou o backend para retornar `base_url`.
      </div>
    </div>
  </div>
</template>
