<script setup lang="ts">
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { api } from '@/services/api'
import { Spinner } from '@/components/ui/spinner'
import { toast } from '@/components/ui/sonner'

const router = useRouter()
const isSubmitting = ref(false)
const index = ref(0)

const slides = [
  {
    title: 'Bem-vindo(a) ao app do paciente',
    body: 'Aqui você acompanha sua agenda, contratos e informações importantes do seu atendimento.',
  },
  {
    title: 'Privacidade em primeiro lugar',
    body: 'Seus dados são tratados com sigilo profissional e você controla o que compartilhar.',
  },
  {
    title: 'Organize sua jornada',
    body: 'Use o app para manter combinados, lembretes e acompanhar sua evolução.',
  },
]

const completeOnboarding = async () => {
  try {
    isSubmitting.value = true
    await api.post('/patient/onboarding/complete', {})
    toast.success('Tudo pronto!')
    router.push('/patient/agenda')
  } catch (error: any) {
    console.error('Failed to complete onboarding:', error)
    toast.error(error?.response?.data?.detail || 'Não foi possível concluir o onboarding.')
  } finally {
    isSubmitting.value = false
  }
}

const deferOnboarding = async () => {
  try {
    isSubmitting.value = true
    await api.post('/patient/onboarding/defer', {})
    router.push('/patient/agenda')
  } catch (error: any) {
    console.error('Failed to defer onboarding:', error)
    toast.error(error?.response?.data?.detail || 'Não foi possível pular o onboarding.')
  } finally {
    isSubmitting.value = false
  }
}

const next = async () => {
  if (index.value < slides.length - 1) {
    index.value += 1
    return
  }
  await completeOnboarding()
}
</script>

<template>
  <div class="min-h-screen bg-slate-50 flex items-center justify-center p-4">
    <Card class="max-w-xl w-full rounded-[2.5rem] border-none shadow-2xl glass p-8 md:p-12">
      <CardHeader class="p-0 mb-8">
        <CardTitle class="text-3xl font-black text-slate-900 tracking-tight">Onboarding</CardTitle>
        <p class="text-xs text-slate-400 uppercase font-black tracking-widest mt-3">Passo {{ index + 1 }} de {{ slides.length }}</p>
      </CardHeader>
      <CardContent class="p-0 space-y-6">
        <div class="rounded-[2rem] border border-slate-100 bg-white p-6">
          <h3 class="text-xl font-black text-slate-900">{{ slides[index]?.title }}</h3>
          <p class="text-sm text-slate-600 mt-3 leading-relaxed">{{ slides[index]?.body }}</p>
        </div>
        <div class="flex flex-col sm:flex-row gap-2">
          <Button type="button" variant="outline" class="rounded-full h-12" :disabled="isSubmitting" @click="deferOnboarding">
            Pular por enquanto
          </Button>
          <Button type="button" class="rounded-full h-12 bg-slate-900 flex-1" :disabled="isSubmitting" @click="next">
            <Spinner v-if="isSubmitting" class="w-4 h-4 mr-2" />
            {{ index < slides.length - 1 ? 'Continuar' : 'Concluir' }}
          </Button>
        </div>
      </CardContent>
    </Card>
  </div>
</template>

<style scoped>
.glass {
  background: rgba(255, 255, 255, 0.7);
  backdrop-filter: blur(20px) saturate(180%);
  -webkit-backdrop-filter: blur(20px) saturate(180%);
}
</style>

