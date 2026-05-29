<script setup lang="ts">
import { ref, onMounted, onUnmounted, watch, nextTick } from 'vue'
import { useChat } from '@/composables/useChat'
import { Button } from '@/components/ui/button'
import { Textarea } from '@/components/ui/textarea'
import { Spinner } from '@/components/ui/spinner'
import { Check, CheckCheck, XCircle, Send, MessageSquare } from 'lucide-vue-next'
import { toast } from '@/components/ui/sonner'

const props = defineProps<{
  patientId: string
  patientName: string
}>()

const { messages, isLoading, error, hasMore, fetchMessages, sendMessage, startPolling, stopPolling, loadOlder } = useChat(props.patientId)

const newMessage = ref('')
const isSending = ref(false)
const connectionLost = ref(false)
const messageContainer = ref<HTMLElement | null>(null)
const isScrollingToOld = ref(false)

function formatTime(iso: string) {
  const date = new Date(iso)
  const now = new Date()
  const isToday = date.toDateString() === now.toDateString()

  const time = date.toLocaleTimeString('pt-BR', { hour: '2-digit', minute: '2-digit' })
  if (isToday) return time

  const day = date.toLocaleDateString('pt-BR', { day: '2-digit', month: '2-digit' })
  return `${day} ${time}`
}

async function handleSend() {
  const body = newMessage.value.trim()
  if (!body || isSending.value) return

  isSending.value = true
  try {
    await sendMessage(body)
    newMessage.value = ''
    await nextTick()
    scrollToBottom()
    toast.success('Mensagem enviada')
  } catch {
    toast.error('Erro ao enviar mensagem. Tente novamente.')
  } finally {
    isSending.value = false
  }
}

function scrollToBottom() {
  if (messageContainer.value) {
    messageContainer.value.scrollTop = messageContainer.value.scrollHeight
  }
}

function onScroll() {
  if (!messageContainer.value || isScrollingToOld.value) return
  if (messageContainer.value.scrollTop === 0 && hasMore.value && !isLoading.value) {
    isScrollingToOld.value = true
    const oldScrollHeight = messageContainer.value.scrollHeight
    loadOlder().finally(() => {
      nextTick(() => {
        if (messageContainer.value) {
          messageContainer.value.scrollTop = messageContainer.value.scrollHeight - oldScrollHeight
        }
        isScrollingToOld.value = false
      })
    })
  }
}

// Auto-scroll to bottom on new messages (not pagination)
watch(() => messages.value.length, async (_newCount, _oldCount) => {
  if (isScrollingToOld.value) return
  await nextTick()
  scrollToBottom()
})

onMounted(() => {
  fetchMessages()
  startPolling()
})

onUnmounted(() => {
  stopPolling()
})
</script>

<template>
  <div class="flex flex-col h-full">
    <!-- Loading state -->
    <div v-if="isLoading && messages.length === 0" class="flex-1 flex items-center justify-center">
      <div class="flex flex-col items-center gap-2 text-muted-foreground">
        <Spinner class="w-8 h-8 text-slate-900" />
        <p class="text-sm font-medium">Carregando mensagens...</p>
      </div>
    </div>

    <!-- Error state (no messages loaded) -->
    <div v-else-if="error && messages.length === 0" class="flex-1 flex flex-col items-center justify-center px-4">
      <XCircle class="w-10 h-10 text-destructive mb-2" />
      <p class="text-sm font-bold text-foreground mb-1">Erro ao carregar mensagens</p>
      <p class="text-xs text-muted-foreground mb-4 text-center">Verifique sua conexao com o WhatsApp e tente novamente.</p>
      <Button variant="outline" size="sm" class="rounded-full" @click="fetchMessages()">
        Tentar novamente
      </Button>
    </div>

    <!-- Empty state -->
    <div v-else-if="messages.length === 0 && !isLoading" class="flex-1 flex flex-col items-center justify-center px-4">
      <MessageSquare class="w-10 h-10 text-muted-foreground/50 mb-2" />
      <p class="text-sm font-bold text-foreground mb-1">Nenhuma mensagem ainda</p>
      <p class="text-xs text-muted-foreground text-center leading-relaxed">
        Envie uma mensagem para iniciar a conversa com {{ patientName }}.
      </p>
    </div>

    <!-- Message list (core) -->
    <div
      v-else
      ref="messageContainer"
      class="flex-1 overflow-y-auto px-4 py-4 space-y-3 scroll-smooth"
      @scroll="onScroll"
    >
      <!-- "Carregar mais" indicator -->
      <div v-if="hasMore && !isLoading" class="text-center py-1">
        <Button variant="ghost" size="sm" class="rounded-full text-xs" @click="onScroll">
          Carregar mais
        </Button>
      </div>

      <!-- Messages -->
      <div
        v-for="msg in messages"
        :key="msg.id"
        :class="['flex', msg.direction === 'outbound' ? 'justify-end' : 'justify-start']"
      >
        <div
          :class="[
            'max-w-[75%] rounded-2xl px-4 py-2.5 shadow-sm',
            msg.direction === 'outbound'
              ? 'rounded-br-md' : 'rounded-bl-md'
          ]"
          :style="{
            background: msg.direction === 'outbound'
              ? 'oklch(0.96 0.03 145)'
              : 'var(--color-paper-darker, #f5eed9)'
          }"
        >
          <!-- Message content -->
          <p class="text-sm text-foreground whitespace-pre-wrap break-words">{{ msg.body }}</p>
          <!-- Timestamp + status -->
          <div class="flex items-center gap-1 mt-1">
            <span class="text-[10px] opacity-60 text-muted-foreground">{{ formatTime(msg.created_at) }}</span>
            <span v-if="msg.direction === 'outbound'" class="inline-flex">
              <Check v-if="msg.status === 'sent'" class="w-3 h-3 text-muted-foreground/40" />
              <CheckCheck v-if="msg.status === 'delivered'" class="w-3 h-3 text-muted-foreground/60" />
              <CheckCheck v-if="msg.status === 'read'" class="w-3 h-3 text-blue-500" />
              <XCircle v-if="msg.status === 'failed'" class="w-3 h-3 text-destructive" />
            </span>
          </div>
        </div>
      </div>
    </div>

    <!-- Connection lost banner -->
    <div v-if="connectionLost" class="px-4 py-2 bg-amber-50 text-amber-800 text-xs font-medium">
      Conexao com WhatsApp perdida. As mensagens podem estar desatualizadas.
    </div>

    <!-- Input area -->
    <div class="border-t border-border p-4 bg-background">
      <div class="flex gap-2 items-end">
        <Textarea
          v-model="newMessage"
          placeholder="Digite sua mensagem..."
          class="min-h-[44px] max-h-[120px] resize-none"
          @keydown.enter.exact.prevent="handleSend"
          @keydown.shift.enter.prevent
        />
        <Button
          @click="handleSend"
          :disabled="!newMessage.trim() || isSending"
          class="h-[44px] w-[44px] rounded-full shrink-0"
        >
          <Send class="w-4 h-4" />
        </Button>
      </div>
    </div>
  </div>
</template>
