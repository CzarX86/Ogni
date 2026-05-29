<script setup lang="ts">
import { onMounted } from 'vue'
import { useWhatsAppSettings } from '@/composables/useWhatsAppSettings'
import { Card, CardContent } from '@/components/ui/card'
import { Switch } from '@/components/ui/switch'
import { Label } from '@/components/ui/label'
import { Separator } from '@/components/ui/separator'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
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
    toast.success('Configuracoes salvas')
  } catch {
    toast.error('Erro ao salvar configuracoes')
  }
}

async function handleTriggerMoment(value: string) {
  try {
    await updateSetting('trigger_moment', value as 'agendamento' | 'confirmacao' | 'ambos')
    toast.success('Configuracoes salvas')
  } catch {
    toast.error('Erro ao salvar configuracoes')
  }
}

onMounted(() => {
  fetchSettings()
})
</script>

<template>
  <div class="space-y-6 animate-fade-in-up">
    <h3 class="text-xl font-bold text-slate-800">Configuracoes de Notificacao</h3>

    <!-- Loading state -->
    <div v-if="isLoading && !settings" class="flex items-center justify-center py-12">
      <div class="flex flex-col items-center gap-2 text-muted-foreground">
        <Spinner class="w-6 h-6 text-slate-900" />
        <p class="text-sm text-slate-500">Carregando configuracoes...</p>
      </div>
    </div>

    <!-- Error state -->
    <div v-else-if="error && !settings" class="flex flex-col items-center justify-center py-12 text-center">
      <p class="text-sm font-bold text-foreground mb-1">Erro ao carregar configuracoes</p>
      <p class="text-xs text-muted-foreground mb-4">{{ error }}</p>
    </div>

    <!-- Settings card -->
    <Card v-else class="app-card-soft shadow-sm">
      <CardContent class="p-6 space-y-6">
        <!-- Toggle: Confirmacoes automaticas -->
        <div class="flex items-center justify-between gap-4">
          <div class="space-y-1">
            <Label class="text-sm font-bold text-slate-700 cursor-pointer">Confirmacoes automaticas</Label>
            <p class="text-xs text-slate-500 leading-relaxed">
              Envia confirmacao de consulta automaticamente quando o paciente for agendado ou confirmado.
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
        <div class="grid gap-2">
          <Label class="text-xs text-slate-500 font-bold uppercase tracking-widest">Disparar confirmacao ao:</Label>
          <Select
            :model-value="settings.trigger_moment"
            @update:model-value="handleTriggerMoment"
            :disabled="isSaving"
          >
            <SelectTrigger class="rounded-2xl bg-white border-slate-100 h-11 max-w-xs shadow-sm">
              <SelectValue />
            </SelectTrigger>
            <SelectContent class="rounded-2xl border-slate-200 shadow-xl">
              <SelectItem value="agendamento">Agendar paciente</SelectItem>
              <SelectItem value="confirmacao">Confirmar consulta</SelectItem>
              <SelectItem value="ambos">Ambos</SelectItem>
            </SelectContent>
          </Select>
        </div>

        <Separator class="opacity-30" />

        <!-- Toggle: Lembretes 24h -->
        <div class="flex items-center justify-between gap-4">
          <div class="space-y-1">
            <Label class="text-sm font-bold text-slate-700 cursor-pointer">Lembretes 24h</Label>
            <p class="text-xs text-slate-500 leading-relaxed">
              Envia lembrete 24 horas antes da consulta.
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
              Envia lembrete 1 hora antes da consulta.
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
          <span>Salvando...</span>
        </div>
      </CardContent>
    </Card>
  </div>
</template>
