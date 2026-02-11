import { ref } from 'vue'

export type AssistantSheetChannel = 'chat' | 'tasks'

type OpenAssistantSheetOptions = {
  channel?: AssistantSheetChannel
  taskId?: string | null
}

const isOpen = ref(false)
const activeChannel = ref<AssistantSheetChannel>('chat')
const focusedTaskId = ref<string | null>(null)

const open = (options: OpenAssistantSheetOptions = {}) => {
  activeChannel.value = options.channel || 'chat'
  focusedTaskId.value = options.taskId || null
  isOpen.value = true
}

const close = () => {
  isOpen.value = false
}

const clearFocusedTask = () => {
  focusedTaskId.value = null
}

export function useAssistantSheet() {
  return {
    isOpen,
    activeChannel,
    focusedTaskId,
    open,
    close,
    clearFocusedTask,
  }
}
