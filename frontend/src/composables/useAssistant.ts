import { ref, readonly } from 'vue'

export type AssistantState = 'idle' | 'listening' | 'thinking' | 'speaking' | 'success' | 'error' | 'disabled' | 'analyzing' | 'alert'

const currentState = ref<AssistantState>('idle')
const lastMessage = ref<string | null>(null)

export function useAssistant() {
  
  const setState = (state: AssistantState) => {
    currentState.value = state
  }

  const setSpeaking = (text?: string) => {
    if (text) lastMessage.value = text
    setState('speaking')
  }

  const setThinking = () => setState('thinking')
  const setIdle = () => setState('idle')
  const setListening = () => setState('listening')
  const setSuccess = () => {
    setState('success')
    setTimeout(() => setIdle(), 2000)
  }
  const setError = () => {
    setState('error')
    setTimeout(() => setIdle(), 3000)
  }

  const setAnalyzing = () => setState('analyzing')
  const setAlert = () => setState('alert')

  return {
    state: readonly(currentState),
    lastMessage: readonly(lastMessage),
    setState,
    setSpeaking,
    setThinking,
    setAnalyzing,
    setAlert,
    setIdle,
    setListening,
    setSuccess,
    setError
  }
}
