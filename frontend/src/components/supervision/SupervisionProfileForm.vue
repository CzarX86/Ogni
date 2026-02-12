<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Textarea } from '@/components/ui/textarea'
import { Button } from '@/components/ui/button'

const props = defineProps<{
  initialProfile: Record<string, any> | null
  isLoading?: boolean
  isSaving?: boolean
  isPrefilling?: boolean
}>()

const emit = defineEmits<{
  (e: 'save', payload: Record<string, any>): void
  (e: 'prefill'): void
}>()

const form = ref({
  display_name: '',
  specialties_csv: '',
  approaches_csv: '',
  audiences_csv: '',
  languages_csv: 'pt-BR',
  education_csv: '',
  experiences_csv: '',
  modalities_csv: 'online',
  experience_years: '' as string | number,
  supervision_years: '' as string | number,
  timezone: 'America/Sao_Paulo',
  city: '',
  response_sla_hours: 24,
  bio_short: '',
  visibility_consent: false,
  is_active: false,
})

const profileCompletion = computed(() => {
  const checks = [
    form.value.display_name.trim().length > 2,
    form.value.specialties_csv.trim().length > 0,
    form.value.approaches_csv.trim().length > 0,
    form.value.education_csv.trim().length > 0,
    form.value.experiences_csv.trim().length > 0,
    form.value.bio_short.trim().length > 20,
    form.value.visibility_consent,
  ]
  return Math.round((checks.filter(Boolean).length / checks.length) * 100)
})

const toCsv = (input: unknown) => {
  if (!Array.isArray(input)) return ''
  return input
    .map((item) => String(item || '').trim())
    .filter(Boolean)
    .join(', ')
}

const parseCsv = (value: string) => {
  return value
    .split(',')
    .map((item) => item.trim())
    .filter(Boolean)
}

watch(
  () => props.initialProfile,
  (profile) => {
    if (!profile) return
    form.value.display_name = String(profile.display_name || '')
    form.value.specialties_csv = toCsv(profile.specialties)
    form.value.approaches_csv = toCsv(profile.approaches)
    form.value.audiences_csv = toCsv(profile.audiences)
    form.value.languages_csv = toCsv(profile.languages) || 'pt-BR'
    form.value.education_csv = toCsv(profile.education)
    form.value.experiences_csv = toCsv(profile.experiences)
    form.value.modalities_csv = toCsv(profile.modalities) || 'online'
    form.value.experience_years = profile.experience_years ?? ''
    form.value.supervision_years = profile.supervision_years ?? ''
    form.value.timezone = String(profile.timezone || 'America/Sao_Paulo')
    form.value.city = String(profile.city || '')
    form.value.response_sla_hours = Number(profile.response_sla_hours || 24)
    form.value.bio_short = String(profile.bio_short || '')
    form.value.visibility_consent = Boolean(profile.visibility_consent)
    form.value.is_active = Boolean(profile.is_active)
  },
  { immediate: true, deep: true }
)

const onSave = () => {
  emit('save', {
    display_name: form.value.display_name,
    specialties: parseCsv(form.value.specialties_csv),
    approaches: parseCsv(form.value.approaches_csv),
    audiences: parseCsv(form.value.audiences_csv),
    languages: parseCsv(form.value.languages_csv),
    education: parseCsv(form.value.education_csv),
    experiences: parseCsv(form.value.experiences_csv),
    modalities: parseCsv(form.value.modalities_csv),
    experience_years: form.value.experience_years === '' ? null : Number(form.value.experience_years),
    supervision_years: form.value.supervision_years === '' ? null : Number(form.value.supervision_years),
    timezone: form.value.timezone,
    city: form.value.city,
    response_sla_hours: Number(form.value.response_sla_hours || 24),
    bio_short: form.value.bio_short,
    visibility_consent: form.value.visibility_consent,
    is_active: form.value.is_active,
  })
}
</script>

<template>
  <Card class="rounded-3xl border-none shadow-sm bg-white">
    <CardHeader>
      <CardTitle>Perfil de Supervisor</CardTitle>
      <CardDescription>
        Autoativação com formulário detalhado. Seu perfil só fica público para outros psicólogos quando estiver ativo e com consentimento.
      </CardDescription>
    </CardHeader>
    <CardContent class="space-y-4">
      <div v-if="isLoading" class="text-sm text-slate-500">Carregando perfil...</div>

      <template v-else>
        <div class="grid md:grid-cols-2 gap-3">
          <div class="space-y-2">
            <Label>Nome de exibição</Label>
            <Input v-model="form.display_name" placeholder="Como seu perfil aparecerá" />
          </div>
          <div class="space-y-2">
            <Label>Time zone</Label>
            <Input v-model="form.timezone" placeholder="America/Sao_Paulo" />
          </div>
          <div class="space-y-2">
            <Label>Cidade</Label>
            <Input v-model="form.city" placeholder="São Paulo/SP" />
          </div>
          <div class="space-y-2">
            <Label>SLA resposta (horas)</Label>
            <Input v-model.number="form.response_sla_hours" type="number" min="1" max="168" />
          </div>
          <div class="space-y-2">
            <Label>Anos de experiência</Label>
            <Input v-model="form.experience_years" type="number" min="0" max="60" />
          </div>
          <div class="space-y-2">
            <Label>Anos supervisionando</Label>
            <Input v-model="form.supervision_years" type="number" min="0" max="60" />
          </div>
        </div>

        <div class="space-y-2">
          <Label>Especialidades (vírgula)</Label>
          <Input v-model="form.specialties_csv" placeholder="Ansiedade, Burnout, TDAH" />
        </div>
        <div class="space-y-2">
          <Label>Abordagens (vírgula)</Label>
          <Input v-model="form.approaches_csv" placeholder="TCC, Psicanálise" />
        </div>
        <div class="space-y-2">
          <Label>Públicos (vírgula)</Label>
          <Input v-model="form.audiences_csv" placeholder="Adultos, Casais" />
        </div>
        <div class="space-y-2">
          <Label>Idiomas (vírgula)</Label>
          <Input v-model="form.languages_csv" placeholder="pt-BR, en" />
        </div>
        <div class="space-y-2">
          <Label>Formação (vírgula)</Label>
          <Input v-model="form.education_csv" placeholder="Graduação em Psicologia, Especialização em ..." />
        </div>
        <div class="space-y-2">
          <Label>Experiências relevantes (vírgula)</Label>
          <Input v-model="form.experiences_csv" placeholder="Supervisão em clínica escola, ..." />
        </div>
        <div class="space-y-2">
          <Label>Modalidades (vírgula)</Label>
          <Input v-model="form.modalities_csv" placeholder="online, presencial" />
        </div>
        <div class="space-y-2">
          <Label>Bio de supervisão</Label>
          <Textarea v-model="form.bio_short" class="min-h-28" placeholder="Descreva como você conduz supervisões." />
        </div>

        <div class="rounded-2xl border border-slate-200 bg-slate-50 p-3 text-sm text-slate-600">
          Score de completude: <strong>{{ profileCompletion }}%</strong>
        </div>

        <label class="flex items-start gap-2 text-sm text-slate-700">
          <input v-model="form.visibility_consent" type="checkbox" class="mt-1" />
          <span>Estou ciente de que meu perfil será disponibilizado para outros psicólogos cadastrados na plataforma.</span>
        </label>

        <label class="flex items-start gap-2 text-sm text-slate-700">
          <input v-model="form.is_active" type="checkbox" class="mt-1" :disabled="!form.visibility_consent" />
          <span>Ativar perfil no catálogo de supervisão.</span>
        </label>

        <div class="flex flex-wrap gap-3">
          <Button type="button" variant="outline" :disabled="isPrefilling" @click="$emit('prefill')">
            {{ isPrefilling ? 'Gerando prefill...' : 'Pré-preencher com IA' }}
          </Button>
          <Button type="button" :disabled="isSaving" @click="onSave">
            {{ isSaving ? 'Salvando...' : 'Salvar perfil' }}
          </Button>
        </div>
      </template>
    </CardContent>
  </Card>
</template>
