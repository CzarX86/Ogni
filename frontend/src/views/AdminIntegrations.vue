<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { api } from '@/services/api'
import { toast } from '@/components/ui/sonner'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Spinner } from '@/components/ui/spinner'
import Badge from '@/components/ui/badge'
import {
  CheckCircle2,
  LogOut,
  MessageSquare,
  QrCode,
  RefreshCcw,
  Server,
} from 'lucide-vue-next'

interface AdminAuthWhatsappStatus {
  configured: boolean
  connected: boolean
  state: string
  instance_name?: string | null
  exists?: boolean
}

interface SystemHealth {
  evolution_api: {
    status: string
    last_check: any
    error?: string
    last_tests?: Array<{
      status?: string
      checked_at?: any
      error?: string
      details?: string
    }>
  }
  database?: {
    status?: string
    error?: string
  }
  apis?: {
    status?: string
    error?: string
  }
  health_checks?: {
    passed?: number
    total?: number
  }
}

type HealthPointStatus = 'success' | 'warning' | 'error'

const isLoading = ref(true)
const isRefreshing = ref(false)
const isAuthWhatsappBusy = ref(false)
const systemHealth = ref<SystemHealth | null>(null)
const authWhatsappStatus = ref<AdminAuthWhatsappStatus | null>(null)
const authWhatsappQrCode = ref<string | null>(null)
const authWhatsappPairingCode = ref<string | null>(null)
const authWhatsappPhoneNumber = ref('')
const connectMode = ref<'qr' | 'pairing'>('qr')
const hoveredWhatsappTestId = ref<string | null>(null)

const parseDateLike = (value: any): Date | null => {
  if (!value) return null
  if (typeof value === 'object' && typeof value.seconds === 'number') {
    const parsed = new Date(value.seconds * 1000)
    return Number.isNaN(parsed.getTime()) ? null : parsed
  }
  const parsed = new Date(value)
  return Number.isNaN(parsed.getTime()) ? null : parsed
}

const formatDateCompact = (value: Date | null) => {
  if (!value) return 'Sem registro'
  return value.toLocaleString('pt-BR', {
    day: '2-digit',
    month: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
  })
}

const normalizeHealthPointStatus = (value: string | undefined): HealthPointStatus => {
  const normalized = String(value || '').trim().toLowerCase()
  if (normalized === 'up' || normalized === 'healthy' || normalized === 'success' || normalized === 'ok') return 'success'
  if (normalized === 'warning' || normalized === 'degraded' || normalized === 'attention') return 'warning'
  return 'error'
}

const healthPointClass = (value: HealthPointStatus) => {
  if (value === 'success') return 'bg-emerald-500 border-emerald-600'
  if (value === 'warning') return 'bg-amber-500 border-amber-600'
  return 'bg-red-500 border-red-600'
}

const whatsappHealthTests = computed(() => {
  const rawTests = systemHealth.value?.evolution_api?.last_tests
  if (!Array.isArray(rawTests)) return []
  return rawTests.slice(-5).map((item, index) => ({
    id: `whatsapp-test-${index}`,
    status: normalizeHealthPointStatus(item?.status),
    checkedAt: parseDateLike(item?.checked_at),
    detail: item?.error || item?.details || 'Teste automatico executado.',
  }))
})

const hoveredWhatsappTest = computed(() => {
  return whatsappHealthTests.value.find((item) => item.id === hoveredWhatsappTestId.value) || null
})

const isAuthWhatsappConfigured = computed(() => authWhatsappStatus.value?.configured === true)
const isAuthWhatsappConnected = computed(() => authWhatsappStatus.value?.connected === true)
const authWhatsappStateLabel = computed(() => {
  if (!authWhatsappStatus.value) return 'Carregando'
  if (!authWhatsappStatus.value.configured) return 'Nao configurado'
  if (authWhatsappStatus.value.connected) return 'Conectado'
  return 'Desconectado'
})

const fetchAuthWhatsappStatus = async () => {
  authWhatsappStatus.value = await api.get('/admin/whatsapp/auth-instance/status')
}

const fetchSystemHealth = async () => {
  systemHealth.value = await api.get('/admin/system-health')
}

const fetchData = async (refresh = false) => {
  try {
    if (refresh) isRefreshing.value = true
    else isLoading.value = true
    await Promise.all([fetchAuthWhatsappStatus(), fetchSystemHealth()])
  } catch (error: any) {
    console.error('Failed to load admin integrations:', error)
    toast.error(error?.message || 'Falha ao carregar status das integracoes.')
  } finally {
    isLoading.value = false
    isRefreshing.value = false
  }
}

const connectAuthWhatsapp = async (mode: 'qr' | 'pairing' = 'qr') => {
  try {
    isAuthWhatsappBusy.value = true
    connectMode.value = mode
    const body: Record<string, any> = {}
    if (mode === 'pairing' && authWhatsappPhoneNumber.value) {
      body.phone_number = authWhatsappPhoneNumber.value.replace(/\D/g, '')
    }
    const res: any = await api.post('/admin/whatsapp/auth-instance/connect', body)
    authWhatsappQrCode.value = res?.base64 || null
    authWhatsappPairingCode.value = res?.pairingCode || res?.code || null
    await fetchAuthWhatsappStatus()
    if (res?.connected) {
      toast.success('WhatsApp de autenticacao ja conectado.')
    } else if (res?.pairingCode || res?.code) {
      toast.info('Codigo de pareamento gerado. Digite-o no WhatsApp.')
    } else if (res?.base64) {
      toast.info('QR Code gerado para conexao.')
    } else {
      toast.info('Conexao iniciada sem QR imediato.')
    }
  } catch (error: any) {
    console.error('Failed to connect auth WhatsApp:', error)
    toast.error(error?.response?.data?.detail || error?.message || 'Falha ao conectar WhatsApp de autenticacao.')
  } finally {
    isAuthWhatsappBusy.value = false
  }
}

const disconnectAuthWhatsapp = async () => {
  try {
    isAuthWhatsappBusy.value = true
    await api.post('/admin/whatsapp/auth-instance/disconnect', {})
    authWhatsappQrCode.value = null
    authWhatsappPairingCode.value = null
    authWhatsappPhoneNumber.value = ''
    await fetchAuthWhatsappStatus()
    toast.success('WhatsApp de autenticacao desconectado.')
  } catch (error: any) {
    console.error('Failed to disconnect auth WhatsApp:', error)
    toast.error(error?.message || 'Falha ao desconectar WhatsApp de autenticacao.')
  } finally {
    isAuthWhatsappBusy.value = false
  }
}

const refreshAuthWhatsapp = async () => {
  try {
    isAuthWhatsappBusy.value = true
    await Promise.all([fetchAuthWhatsappStatus(), fetchSystemHealth()])
    toast.success('Status atualizado com sucesso.')
  } catch (error: any) {
    console.error('Failed to refresh auth WhatsApp status:', error)
    toast.error(error?.message || 'Falha ao atualizar status do WhatsApp.')
  } finally {
    isAuthWhatsappBusy.value = false
  }
}

onMounted(() => {
  void fetchData()
})
</script>

<template>
  <main class="admin-page flex-1 flex flex-col gap-5 w-full">
    <header class="flex flex-col md:flex-row md:items-center md:justify-between gap-3">
      <div>
        <h2 class="text-2xl font-black text-slate-900 tracking-tight">Integracoes</h2>
        <p class="text-slate-500 text-sm mt-1">Monitoramento de conectividade, saude de APIs e instancia de autenticacao.</p>
      </div>
      <Button class="rounded-full bg-slate-800 text-white shadow-md hover:bg-slate-700 hover:shadow-lg hover:-translate-y-px active:scale-95 transition-all duration-300" :disabled="isRefreshing" @click="fetchData(true)">
        <RefreshCcw class="w-4 h-4 mr-2" :class="{ 'animate-spin': isRefreshing }" />
        Atualizar
      </Button>
    </header>

    <div v-if="isLoading" class="py-16 flex justify-center">
      <Spinner class="w-8 h-8" />
    </div>

    <template v-else>
      <section class="grid grid-cols-1 xl:grid-cols-2 gap-4">
        <Card class="rounded-2xl border-none shadow-sm">
          <CardHeader>
            <CardTitle class="text-lg">Saude do sistema</CardTitle>
            <CardDescription>Disponibilidade da Evolution API e checks criticos.</CardDescription>
          </CardHeader>
          <CardContent class="space-y-3">
            <div class="rounded-xl border border-slate-100 bg-slate-50 p-3">
              <div class="flex items-center justify-between">
                <p class="text-sm font-semibold text-slate-900">Evolution API</p>
                <Badge :variant="normalizeHealthPointStatus(systemHealth?.evolution_api?.status) === 'success' ? 'default' : 'secondary'">
                  {{ systemHealth?.evolution_api?.status || 'unknown' }}
                </Badge>
              </div>
              <p class="text-xs text-slate-500 mt-1">Ultimo check: {{ formatDateCompact(parseDateLike(systemHealth?.evolution_api?.last_check)) }}</p>
              <p v-if="systemHealth?.evolution_api?.error" class="text-xs text-red-600 mt-1">{{ systemHealth.evolution_api.error }}</p>
            </div>
            <div class="rounded-xl border border-slate-100 bg-slate-50 p-3">
              <div class="flex items-center gap-2">
                <Server class="w-4 h-4 text-slate-600" />
                <p class="text-sm font-semibold text-slate-900">Health checks</p>
              </div>
              <p class="text-xl font-black text-slate-900 mt-1">
                {{ systemHealth?.health_checks?.passed || 0 }}/{{ systemHealth?.health_checks?.total || 0 }}
              </p>
            </div>
          </CardContent>
        </Card>

        <Card class="rounded-2xl border-none shadow-sm">
          <CardHeader>
            <div class="flex items-center justify-between gap-3">
              <div>
                <CardTitle class="text-lg">WhatsApp de autenticacao (OTP)</CardTitle>
                <CardDescription>Instancia usada para envio de codigos de login/cadastro.</CardDescription>
              </div>
              <Badge :variant="isAuthWhatsappConnected ? 'default' : 'secondary'">{{ authWhatsappStateLabel }}</Badge>
            </div>
          </CardHeader>
          <CardContent class="grid grid-cols-1 md:grid-cols-[220px_1fr] gap-4">
            <div class="rounded-xl border border-slate-100 bg-slate-50 min-h-[180px] flex items-center justify-center">
              <div v-if="isAuthWhatsappConnected" class="text-center text-emerald-700">
                <CheckCircle2 class="w-12 h-12 mx-auto mb-2" />
                <p class="font-bold text-sm">Instancia conectada</p>
              </div>
              <div v-else-if="authWhatsappQrCode" class="p-3 bg-white rounded-xl border border-slate-100">
                <img :src="authWhatsappQrCode" alt="QR Code WhatsApp Auth" class="w-40 h-40 object-contain" />
              </div>
              <div v-else class="text-center text-slate-500">
                <QrCode class="w-10 h-10 mx-auto mb-2" />
                <p class="text-sm font-semibold">QR indisponivel</p>
              </div>
            </div>

            <div class="space-y-3">
              <div class="rounded-xl border border-slate-100 p-3 bg-white">
                <p class="text-[11px] uppercase tracking-widest font-bold text-slate-500">Ultimos 5 testes da API WhatsApp</p>
                <div v-if="whatsappHealthTests.length > 0" class="relative mt-3">
                  <div class="absolute left-0 right-0 top-1/2 -translate-y-1/2 h-px bg-slate-200"></div>
                  <div class="relative flex items-center justify-between">
                    <button
                      v-for="test in whatsappHealthTests"
                      :key="test.id"
                      type="button"
                      :title="`${formatDateCompact(test.checkedAt)} • ${test.detail}`"
                      :class="['h-4 w-4 rounded-full border-2 transition-transform hover:scale-110', healthPointClass(test.status)]"
                      @mouseenter="hoveredWhatsappTestId = test.id"
                      @mouseleave="hoveredWhatsappTestId = null"
                    >
                      <span class="sr-only">Teste WhatsApp</span>
                    </button>
                  </div>
                </div>
                <div v-else class="mt-3 rounded-xl border border-slate-100 bg-slate-50 p-3 text-xs text-slate-500">
                  Sem historico de testes recentes disponivel.
                </div>
                <div v-if="hoveredWhatsappTest" class="mt-3 rounded-xl border border-slate-100 bg-slate-50 p-3">
                  <p class="text-xs font-semibold text-slate-800">{{ formatDateCompact(hoveredWhatsappTest.checkedAt) }}</p>
                  <p class="text-xs text-slate-600 mt-1">{{ hoveredWhatsappTest.detail }}</p>
                </div>
              </div>

              <div v-if="isAuthWhatsappConfigured && !isAuthWhatsappConnected" class="space-y-2">
                <div class="rounded-xl border border-slate-200 bg-white p-3">
                  <p class="text-[11px] uppercase tracking-widest font-bold text-slate-500 mb-2">Conectar com numero</p>
                  <div class="flex gap-2">
                    <input
                      v-model="authWhatsappPhoneNumber"
                      type="tel"
                      placeholder="DDI + DDD + Numero (ex: 5511999999999)"
                      class="flex-1 rounded-lg border border-slate-200 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"
                      :disabled="isAuthWhatsappBusy"
                    />
                    <Button
                      variant="outline"
                      class="rounded-full border-indigo-200 text-indigo-700 hover:bg-indigo-50 whitespace-nowrap"
                      :disabled="isAuthWhatsappBusy || !authWhatsappPhoneNumber"
                      @click="connectAuthWhatsapp('pairing')"
                    >
                      <span v-if="isAuthWhatsappBusy && connectMode === 'pairing'" class="flex items-center gap-1">
                        <Spinner class="w-3 h-3" />
                        Gerando...
                      </span>
                      <span v-else>Gerar codigo</span>
                    </Button>
                  </div>
                </div>
              </div>

              <div v-if="authWhatsappPairingCode" class="rounded-xl border border-indigo-100 bg-indigo-50 p-3">
                <p class="text-[11px] uppercase tracking-widest font-bold text-indigo-700">Codigo de pareamento</p>
                <p class="mt-1 text-2xl font-black tracking-[0.3em] text-indigo-900">{{ authWhatsappPairingCode }}</p>
                <p class="mt-1 text-xs text-indigo-600">No WhatsApp: Aparelhos conectados &rarr; Conectar com numero</p>
              </div>

              <div class="flex flex-wrap gap-2">
                <Button v-if="isAuthWhatsappConfigured && !isAuthWhatsappConnected" class="rounded-full" :disabled="isAuthWhatsappBusy" @click="connectAuthWhatsapp('qr')">
                  <QrCode class="w-4 h-4 mr-2" />
                  <span v-if="isAuthWhatsappBusy && connectMode === 'qr'" class="flex items-center gap-1">
                    <Spinner class="w-3 h-3" />
                    Gerando...
                  </span>
                  <span v-else>{{ authWhatsappQrCode ? 'Gerar novo QR' : 'Conectar com QR code' }}</span>
                </Button>
                <Button
                  v-if="isAuthWhatsappConfigured && isAuthWhatsappConnected"
                  variant="outline"
                  class="rounded-full border-red-200 text-red-700 hover:bg-red-50"
                  :disabled="isAuthWhatsappBusy"
                  @click="disconnectAuthWhatsapp"
                >
                  <LogOut class="w-4 h-4 mr-2" />
                  Desconectar
                </Button>
                <Button variant="ghost" class="rounded-full" :disabled="isAuthWhatsappBusy" @click="refreshAuthWhatsapp">
                  <RefreshCcw class="w-4 h-4 mr-2" :class="{ 'animate-spin': isAuthWhatsappBusy }" />
                  Atualizar status
                </Button>
              </div>
            </div>
          </CardContent>
        </Card>
      </section>
    </template>
  </main>
</template>
