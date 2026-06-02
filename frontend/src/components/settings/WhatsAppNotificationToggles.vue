<script setup lang="ts">
import { onMounted } from 'vue'
import { useWhatsAppSettings } from '@/composables/useWhatsAppSettings'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Switch } from '@/components/ui/switch'
import { Label } from '@/components/ui/label'
import { Separator } from '@/components/ui/separator'
import { Bell } from 'lucide-vue-next'
import { Spinner } from '@/components/ui/spinner'
import { toast } from '@/components/ui/sonner'

const {
  settings,
  isLoading,
  error,
  isSaving,
  fetchSettings,
  updateSetting,
} = useWhatsAppSettings()

async function handleToggle(key: 'confirmations_enabled' | 'reminders_24h_enabled' | 'reminders_1h_enabled', value: boolean) {
  try {
    await updateSetting(key, value)
    toast.success('Configurações salvas com sucesso!')
  } catch {
    toast.error('Erro ao salvar as configurações.')
  }
}

async function handleTriggerMoment(value: string) {
  try {
    await updateSetting('trigger_moment', value as 'agendamento' | 'confirmacao' | 'ambos')
    toast.success('Configurações salvas com sucesso!')
  } catch {
    toast.error('Erro ao salvar as configurações.')
  }
}

onMounted(() => {
  fetchSettings()
})
</script>

<template>
  <div class="space-y-6 animate-fade-in-up">
    <!-- Loading state -->
    <div v-if="isLoading && !settings" class="flex items-center justify-center py-12">
      <div class="flex flex-col items-center gap-2 text-muted-foreground">
        <Spinner class="w-6 h-6 text-slate-900" />
        <p class="text-sm text-slate-500">Carregando configurações...</p>
      </div>
    </div>

    <!-- Error state -->
    <div v-else-if="error && !settings" class="flex flex-col items-center justify-center py-12 text-center">
      <p class="text-sm font-bold text-slate-800 mb-1">Erro ao carregar as configurações</p>
      <p class="text-xs text-muted-foreground mb-4">{{ error }}</p>
    </div>

    <!-- Settings card -->
    <Card v-else class="app-card-soft flex flex-col hover:shadow-md transition-all duration-500">
      <CardHeader class="border-b border-slate-200/20 pb-6 bg-paper-darker/50">
        <div class="flex items-center gap-4">
          <div class="w-12 h-12 rounded-[1.25rem] bg-slate-900 text-white flex items-center justify-center shadow-lg shadow-slate-900/20">
            <Bell class="w-6 h-6" />
          </div>
          <div>
            <CardTitle class="text-xl font-bold text-slate-800">Configurações de Notificação</CardTitle>
            <CardDescription class="text-slate-500 text-xs">Configure o disparo de alertas e lembretes automáticos via WhatsApp.</CardDescription>
          </div>
        </div>
      </CardHeader>
      
      <CardContent class="p-8 space-y-6">
        <!-- Toggle: Confirmações Automáticas -->
        <div class="flex items-center justify-between gap-4">
          <div class="space-y-1">
            <Label class="text-sm font-bold text-slate-700 cursor-pointer">Confirmações Automáticas</Label>
            <p class="text-xs text-slate-500 leading-relaxed">
              Envia a confirmação de consulta automaticamente quando o paciente for agendado ou confirmado.
            </p>
          </div>
          <Switch
            :checked="settings.confirmations_enabled"
            @update:checked="(val: boolean) => handleToggle('confirmations_enabled', val)"
            :disabled="isSaving"
            class="shrink-0"
          />
        </div>

        <Separator class="opacity-30" />

        <!-- Trigger moment select -->
        <div class="grid gap-3">
          <Label class="text-[10px] text-slate-500 font-black uppercase tracking-widest ml-1">Disparar Confirmação Ao:</Label>
          <div class="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <button 
              v-for="opt in [
                { id: 'agendamento', name: 'Agendar Paciente', desc: 'Ao criar um novo agendamento.' },
                { id: 'confirmacao', name: 'Confirmar Consulta', desc: 'Ao marcar consulta como confirmada.' },
                { id: 'ambos', name: 'Ambos os Eventos', desc: 'Em qualquer uma das duas ações.' }
              ]"
              :key="opt.id"
              type="button"
              @click="handleTriggerMoment(opt.id)"
              :disabled="isSaving"
              :class="[
                'flex flex-col items-start gap-2 p-4 rounded-[1.25rem] text-left border transition-all duration-300 cursor-pointer hover:scale-[1.02] active:scale-95',
                settings.trigger_moment === opt.id
                  ? 'bg-slate-900 border-slate-900 text-white shadow-md shadow-slate-900/10'
                  : 'bg-white/60 border-slate-100 hover:border-slate-300 hover:bg-white text-slate-800 shadow-sm'
              ]"
            >
              <span class="font-bold text-xs">{{ opt.name }}</span>
              <span :class="['text-[10px] leading-tight', settings.trigger_moment === opt.id ? 'text-slate-400' : 'text-slate-500']">{{ opt.desc }}</span>
            </button>
          </div>
        </div>

        <Separator class="opacity-30" />

        <!-- Toggle: Lembretes 24h -->
        <div class="flex items-center justify-between gap-4">
          <div class="space-y-1">
            <Label class="text-sm font-bold text-slate-700 cursor-pointer">Lembretes 24h</Label>
            <p class="text-xs text-slate-500 leading-relaxed">
              Envia lembrete 24 horas antes do horário agendado da consulta.
            </p>
          </div>
          <Switch
            :checked="settings.reminders_24h_enabled"
            @update:checked="(val: boolean) => handleToggle('reminders_24h_enabled', val)"
            :disabled="isSaving"
            class="shrink-0"
          />
        </div>

        <Separator class="opacity-30" />

        <!-- Toggle: Lembretes 1h -->
        <div class="flex items-center justify-between gap-4">
          <div class="space-y-1">
            <Label class="text-sm font-bold text-slate-700 cursor-pointer">Lembretes 1h</Label>
            <p class="text-xs text-slate-500 leading-relaxed">
              Envia lembrete de última hora 1 hora antes do início do atendimento.
            </p>
          </div>
          <Switch
            :checked="settings.reminders_1h_enabled"
            @update:checked="(val: boolean) => handleToggle('reminders_1h_enabled', val)"
            :disabled="isSaving"
            class="shrink-0"
          />
        </div>

        <!-- Saving indicator -->
        <div v-if="isSaving" class="flex items-center gap-2 text-xs text-slate-400">
          <Spinner class="w-3 h-3 text-slate-400" />
          <span>Salvando configurações...</span>
        </div>
      </CardContent>
    </Card>
  </div>
</template>
