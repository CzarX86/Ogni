<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { Card, CardContent, CardHeader } from '@/components/ui/card'
import { FileText, ShieldCheck, BookCheck, NotebookPen, ListChecks } from 'lucide-vue-next'
import { api } from '@/services/api'
import { Spinner } from '@/components/ui/spinner'

type ContractSection = {
  title: string
  content: string
}

const isLoading = ref(true)
const loadError = ref('')
const therapeuticSections = ref<ContractSection[]>([])

const legalSections: ContractSection[] = [
  {
    title: 'Privacidade e LGPD',
    content:
      'Seus dados pessoais e clínicos são tratados com sigilo profissional e proteção de privacidade, respeitando as bases legais aplicáveis.',
  },
  {
    title: 'Consentimento Informado',
    content:
      'Ao utilizar o aplicativo, você confirma ciência sobre o uso dos dados para gestão do atendimento e comunicação entre profissional e paciente.',
  },
  {
    title: 'Uso do Aplicativo',
    content:
      'Funcionalidades digitais, como contratos, agenda, diário e trackers, fazem parte do suporte terapêutico e administrativo da jornada de cuidado.',
  },
]

const fetchContracts = async () => {
  try {
    isLoading.value = true
    loadError.value = ''
    const settings = await api.get('/psychologists/settings')
    const sections = Array.isArray(settings?.base_contract) ? settings.base_contract : []
    therapeuticSections.value = sections.filter((item: any) => item?.title && item?.content)
  } catch (error: any) {
    console.error('Failed to load contract sections:', error)
    loadError.value = error?.response?.data?.detail || 'Não foi possível carregar os contratos.'
  } finally {
    isLoading.value = false
  }
}

onMounted(fetchContracts)
</script>

<template>
  <div class="flex flex-col gap-6 w-full max-w-5xl mx-auto pb-12">
    <header class="animate-fade-in-up">
      <div class="flex items-center gap-3">
        <div class="w-10 h-10 rounded-xl bg-slate-900 text-white flex items-center justify-center">
          <FileText class="w-5 h-5" />
        </div>
        <div>
          <h2 class="text-3xl font-bold text-slate-800 tracking-tight">Contratos & Termos</h2>
          <p class="text-slate-500 text-sm mt-1">Contrato terapêutico e cláusulas legais do atendimento.</p>
        </div>
      </div>
    </header>

    <div class="grid grid-cols-1 lg:grid-cols-2 gap-6">
      <Card class="rounded-[2rem] border-none shadow-none neu-card bg-paper overflow-hidden">
        <CardHeader class="border-b border-slate-200/20 pb-5">
          <p class="text-xs font-black uppercase tracking-widest text-slate-400 flex items-center gap-2">
            <BookCheck class="w-4 h-4" />
            Contrato Terapêutico
          </p>
        </CardHeader>
        <CardContent class="pt-6">
          <div v-if="isLoading" class="flex justify-center py-12">
            <Spinner class="w-8 h-8 text-slate-900" />
          </div>

          <div v-else-if="loadError" class="rounded-2xl border border-amber-100 bg-amber-50 p-4">
            <p class="text-sm font-semibold text-amber-800">Falha ao carregar</p>
            <p class="text-xs text-amber-700 mt-1">{{ loadError }}</p>
          </div>

          <div v-else-if="therapeuticSections.length === 0" class="rounded-2xl border border-slate-100 bg-white p-4">
            <p class="text-sm text-slate-700">O contrato terapêutico ainda não foi configurado.</p>
          </div>

          <div v-else class="space-y-3">
            <article
              v-for="section in therapeuticSections"
              :key="section.title"
              class="rounded-2xl border border-slate-100 bg-white p-4"
            >
              <h3 class="text-sm font-bold text-slate-900">{{ section.title }}</h3>
              <p class="text-xs text-slate-600 mt-2 leading-relaxed whitespace-pre-line">{{ section.content }}</p>
            </article>
          </div>
        </CardContent>
      </Card>

      <Card class="rounded-[2rem] border-none shadow-none neu-card bg-paper overflow-hidden">
        <CardHeader class="border-b border-slate-200/20 pb-5">
          <p class="text-xs font-black uppercase tracking-widest text-slate-400 flex items-center gap-2">
            <ShieldCheck class="w-4 h-4" />
            Parte Legal
          </p>
        </CardHeader>
        <CardContent class="pt-6 space-y-3">
          <article
            v-for="section in legalSections"
            :key="section.title"
            class="rounded-2xl border border-slate-100 bg-white p-4"
          >
            <h3 class="text-sm font-bold text-slate-900">{{ section.title }}</h3>
            <p class="text-xs text-slate-600 mt-2 leading-relaxed">{{ section.content }}</p>
          </article>
        </CardContent>
      </Card>
    </div>

    <Card class="rounded-[2rem] border-none shadow-none neu-card bg-paper">
      <CardContent class="pt-6">
        <p class="text-xs font-black uppercase tracking-widest text-slate-400 mb-4">Interações no Aplicativo</p>
        <div class="grid grid-cols-1 md:grid-cols-3 gap-3">
          <div class="rounded-2xl border border-slate-100 bg-white p-4">
            <p class="text-sm font-bold text-slate-900 flex items-center gap-2">
              <NotebookPen class="w-4 h-4" />
              Diário Terapêutico
            </p>
            <p class="text-xs text-slate-600 mt-2">Registro de reflexões e evolução entre sessões.</p>
          </div>
          <div class="rounded-2xl border border-slate-100 bg-white p-4">
            <p class="text-sm font-bold text-slate-900 flex items-center gap-2">
              <ListChecks class="w-4 h-4" />
              Tracker de Hábitos
            </p>
            <p class="text-xs text-slate-600 mt-2">Acompanhamento de metas e rotinas do plano terapêutico.</p>
          </div>
          <div class="rounded-2xl border border-slate-100 bg-white p-4">
            <p class="text-sm font-bold text-slate-900 flex items-center gap-2">
              <FileText class="w-4 h-4" />
              Contratos Digitais
            </p>
            <p class="text-xs text-slate-600 mt-2">Assinatura e histórico de versões no próprio app.</p>
          </div>
        </div>
      </CardContent>
    </Card>
  </div>
</template>
