<script setup lang="ts">
import { ref, onMounted, onUnmounted, computed } from 'vue'
import { whatsappService, type WhatsappStatus } from '@/services/whatsapp'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { 
  MessageSquare, 
  QrCode, 
  RefreshCw, 
  CheckCircle2, 
  LogOut,
  HelpCircle
} from 'lucide-vue-next'
import { toast } from '@/components/ui/sonner'

const status = ref<WhatsappStatus | null>(null)
const qrCode = ref<string | null>(null)
const isLoading = ref(false)
const isConnecting = ref(false)
const pollingInterval = ref<any>(null)

// Magnetic Tooltip Logic
const showTooltip = ref(false)
const tooltipText = ref('')
const tooltipX = ref(0)
const tooltipY = ref(0)

const updateTooltipPos = (e: MouseEvent) => {
  tooltipX.value = e.clientX + 15
  tooltipY.value = e.clientY + 15
}

const handleMouseEnter = (text: string) => {
  tooltipText.value = text
  showTooltip.value = true
  window.addEventListener('mousemove', updateTooltipPos)
}

const handleMouseLeave = () => {
  showTooltip.value = false
  window.removeEventListener('mousemove', updateTooltipPos)
}

const checkStatus = async () => {
  try {
    const res = await whatsappService.getStatus()
    status.value = res
  } catch (err) {
    console.error('Failed to get WhatsApp status:', err)
  }
}

const startConnection = async () => {
  try {
    isConnecting.value = true
    const res = await whatsappService.connect()
    if (res.base64) {
      qrCode.value = res.base64
      toast.info('QR Code gerado. Escaneie com seu WhatsApp.')
    } else if (res.code) {
      toast.info(`Use o código de pareamento: ${res.code}`)
    } else if (res.pairingCode) {
      toast.info(`Use o código de pareamento: ${res.pairingCode}`)
    } else if (res.status === 'connected') {
      toast.success('WhatsApp já está conectado!')
      await checkStatus()
    } else {
      const rawDetail = (res as any)?.raw ? JSON.stringify((res as any).raw).slice(0, 180) : ''
      toast.error(rawDetail ? `QR indisponível agora. Detalhe: ${rawDetail}` : 'Não foi possível gerar o QR Code agora.')
    }
  } catch (err: any) {
    const message = err?.response?.data?.detail || err?.message || 'Erro ao iniciar conexão WhatsApp'
    toast.error(message)
  } finally {
    isConnecting.value = false
  }
}

const disconnect = async () => {
  try {
    isLoading.value = true
    await whatsappService.disconnect()
    status.value = null
    qrCode.value = null
    toast.success('WhatsApp desconectado com sucesso.')
    await checkStatus()
  } catch (err) {
    toast.error('Erro ao desconectar WhatsApp')
  } finally {
    isLoading.value = false
  }
}

onMounted(() => {
  checkStatus()
  pollingInterval.value = setInterval(checkStatus, 15000) // Poll status every 15s
})

onUnmounted(() => {
  if (pollingInterval.value) clearInterval(pollingInterval.value)
  window.removeEventListener('mousemove', updateTooltipPos)
})

const isConnected = computed(() => status.value?.instance?.state === 'open')
</script>

<template>
  <div class="space-y-6 animate-fade-in-up">
    <Card class="app-card-soft flex flex-col hover:shadow-md transition-all duration-500">
      <CardHeader class="border-b border-slate-200/20 pb-6 bg-paper-darker/50">
        <div class="flex items-center justify-between">
          <div class="flex items-center gap-4">
            <div class="w-12 h-12 rounded-[1.25rem] bg-emerald-500 text-white flex items-center justify-center shadow-lg shadow-emerald-500/20">
              <MessageSquare class="w-6 h-6" />
            </div>
            <div>
              <CardTitle class="text-xl font-bold text-slate-800">WhatsApp Evolution</CardTitle>
              <CardDescription class="text-slate-500 text-xs">Conecte sua conta para permitir que a IA envie mensagens.</CardDescription>
            </div>
          </div>
          <div :class="[
            'rounded-full px-4 py-1.5 text-[9px] font-black uppercase tracking-widest border transition-all duration-300 shadow-sm',
            isConnected 
              ? 'bg-emerald-500/10 text-emerald-600 border-emerald-200/50' 
              : 'bg-slate-100 text-slate-400 border-slate-200/50'
          ]">
            {{ isConnected ? 'Conectado' : 'Desconectado' }}
          </div>
        </div>
      </CardHeader>
      
      <CardContent class="p-8">
        <div class="flex flex-col md:flex-row gap-8 items-center">
          <!-- QR Code Section -->
          <div v-if="!isConnected" class="app-square-panel bg-paper-darker/60 flex items-center justify-center border-2 border-dashed border-slate-200/80 rounded-[1.5rem] relative overflow-hidden shadow-inner shrink-0">
            <div v-if="qrCode" class="w-full h-full p-4 bg-white flex items-center justify-center">
              <img :src="qrCode" alt="WhatsApp QR Code" class="max-w-full max-h-full rounded-lg" />
            </div>
            <div v-else class="flex flex-col items-center gap-3 text-slate-400">
              <div class="w-12 h-12 rounded-full bg-slate-100/50 flex items-center justify-center border border-slate-200/30">
                <QrCode class="w-6 h-6 text-slate-400" />
              </div>
              <p class="text-[9px] font-black uppercase tracking-widest text-center px-4">Aguardando Conexão</p>
            </div>

            <div v-if="isConnecting" class="absolute inset-0 bg-white/80 backdrop-blur-sm flex items-center justify-center">
              <RefreshCw class="w-8 h-8 text-slate-800 animate-spin" />
            </div>
          </div>

          <!-- Connected State -->
          <div v-else class="app-square-panel bg-slate-900 text-white flex flex-col items-center justify-center border-slate-900 shadow-lg shadow-slate-900/10 rounded-[1.5rem] shrink-0">
            <div class="w-16 h-16 rounded-full bg-emerald-500/20 text-emerald-400 flex items-center justify-center mb-3 animate-pulse">
              <CheckCircle2 class="w-8 h-8" />
            </div>
            <p class="font-bold text-sm">Pronto para Uso</p>
            <p class="text-[9px] uppercase tracking-widest text-emerald-400 font-black mt-1">Sincronizado</p>
          </div>

          <!-- Actions & Info -->
          <div class="flex-1 space-y-4 w-full">
            <div class="bg-paper-darker/50 border border-slate-200/20 p-5 rounded-[1.25rem] space-y-3">
              <h4 class="text-xs font-black uppercase tracking-widest text-slate-700 flex items-center gap-2 font-ios">
                <HelpCircle 
                  class="w-4 h-4 text-slate-400 cursor-help" 
                  @mouseenter="handleMouseEnter('A Evolution API permite que sua IA se comunique nativamente como se fosse você.')"
                  @mouseleave="handleMouseLeave"
                />
                Como funciona?
              </h4>
              <ul class="text-xs text-slate-500 space-y-2 list-disc list-inside leading-relaxed">
                <li>Abra o WhatsApp no seu celular</li>
                <li>Toque em <span class="font-bold">Dispositivos Conectados</span></li>
                <li>Escaneie o QR Code ao lado</li>
                <li>A IA agora poderá enviar confirmações automáticas</li>
              </ul>
            </div>

            <div class="flex gap-3">
              <Button 
                v-if="!isConnected" 
                @click="startConnection" 
                :disabled="isConnecting"
                variant="neu"
                class="flex-1 rounded-full h-12 text-slate-800 hover:text-indigo-600 font-bold shadow-sm"
                @mouseenter="handleMouseEnter('Gerar um novo QR Code para pareamento.')"
                @mouseleave="handleMouseLeave"
              >
                <QrCode v-if="!isConnecting" class="w-4 h-4 mr-2 text-indigo-500" />
                {{ qrCode ? 'Recarregar QR' : 'Conectar WhatsApp' }}
              </Button>
              
              <Button 
                v-if="isConnected" 
                @click="disconnect" 
                :disabled="isLoading"
                variant="outline"
                class="flex-1 rounded-full h-12 border-rose-200 text-rose-600 hover:bg-rose-50 transition-all font-bold"
                @mouseenter="handleMouseEnter('Encerrar a sessão do WhatsApp no Ogni.')"
                @mouseleave="handleMouseLeave"
              >
                <LogOut class="w-4 h-4 mr-2" />
                Desconectar
              </Button>

              <Button 
                @click="checkStatus" 
                variant="neu" 
                class="w-12 h-12 rounded-full flex items-center justify-center text-slate-500 hover:text-indigo-600 shrink-0"
                @mouseenter="handleMouseEnter('Atualizar status manualmente.')"
                @mouseleave="handleMouseLeave"
              >
                <RefreshCw class="w-4 h-4" :class="{'animate-spin': isLoading}" />
              </Button>
            </div>
          </div>
        </div>
      </CardContent>
    </Card>

    <!-- Magnetic Tooltip -->
    <Teleport to="body">
      <div 
        v-if="showTooltip" 
        class="fixed z-[9999] pointer-events-none px-3 py-2 bg-slate-900/90 backdrop-blur text-white text-[10px] font-bold rounded-lg shadow-xl animate-in fade-in zoom-in duration-200"
        :style="{ left: `${tooltipX}px`, top: `${tooltipY}px` }"
      >
        {{ tooltipText }}
      </div>
    </Teleport>
  </div>
</template>
