<script setup lang="ts">
import { computed, ref } from 'vue'
import { api } from '@/services/api'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Textarea } from '@/components/ui/textarea'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { BadgeCheck, FileBarChart2, Handshake, ShieldCheck, Send, Coins, FolderOpenDot } from 'lucide-vue-next'

const isSubmitting = ref(false)
const submitSuccess = ref(false)
const submitError = ref('')

const form = ref({
  name: '',
  email: '',
  phone: '',
  office_name: '',
  city: '',
  pricing_model: 'por_psicologo',
  price_per_psychologist: undefined as number | undefined,
  monthly_capacity: undefined as number | undefined,
  services_csv: 'Fechamento mensal, Livro caixa, Imposto de renda, Emissão de guias',
  notes: '',
  referral_source: 'convite_admin_psicosecretary',
})

const serviceItems = computed(() =>
  form.value.services_csv
    .split(',')
    .map((item) => item.trim())
    .filter(Boolean)
)

const canSubmit = computed(() => {
  return (
    !isSubmitting.value &&
    form.value.name.trim().length >= 2 &&
    /\S+@\S+\.\S+/.test(form.value.email.trim())
  )
})

const submitLead = async () => {
  if (!canSubmit.value) return

  try {
    isSubmitting.value = true
    submitError.value = ''
    submitSuccess.value = false

    await api.post('/public/accountants/lead', {
      name: form.value.name.trim(),
      email: form.value.email.trim().toLowerCase(),
      phone: form.value.phone.trim() || undefined,
      office_name: form.value.office_name.trim() || undefined,
      city: form.value.city.trim() || undefined,
      pricing_model: form.value.pricing_model,
      price_per_psychologist: form.value.price_per_psychologist,
      monthly_capacity: form.value.monthly_capacity,
      services: serviceItems.value,
      notes: form.value.notes.trim() || undefined,
      referral_source: form.value.referral_source,
    })

    submitSuccess.value = true
    form.value.notes = ''
  } catch (error: any) {
    submitError.value = error?.message || 'Não foi possível enviar sua proposta agora.'
  } finally {
    isSubmitting.value = false
  }
}
</script>

<template>
  <main class="min-h-screen bg-[radial-gradient(circle_at_15%_20%,rgba(16,185,129,0.18),transparent_40%),radial-gradient(circle_at_85%_10%,rgba(30,64,175,0.14),transparent_35%),#f8fafc] text-slate-900">
    <section class="max-w-6xl mx-auto px-6 md:px-8 pt-14 pb-16 space-y-10">
      <header class="grid md:grid-cols-[1.2fr_1fr] gap-8 items-start">
        <div class="space-y-5">
          <div class="inline-flex items-center gap-2 rounded-full bg-white/80 border border-slate-200 px-4 py-2 text-xs font-black uppercase tracking-[0.2em] text-slate-600">
            <Handshake class="w-4 h-4 text-emerald-600" />
            Convite para contadores parceiros
          </div>
          <h1 class="text-4xl md:text-6xl font-black leading-[1.05] tracking-tight">
            Parceria contábil para a rede PsicoSecretary
          </h1>
          <p class="text-slate-600 text-lg leading-relaxed max-w-2xl">
            Estamos formando uma rede de contadores especializados no atendimento de psicólogos. Aqui você pode conhecer o projeto, entender o papel do parceiro contábil e enviar sua proposta de preço por psicólogo atendido.
          </p>
        </div>

        <Card class="rounded-3xl border-none shadow-xl bg-white/85 backdrop-blur">
          <CardHeader>
            <CardTitle class="text-xl">Resumo da parceria</CardTitle>
            <CardDescription>O que já está pronto na plataforma</CardDescription>
          </CardHeader>
          <CardContent class="space-y-3 text-sm">
            <div class="flex gap-3">
              <FileBarChart2 class="w-4 h-4 mt-0.5 text-emerald-600" />
              <p>Portal exclusivo para contador com visão financeira anonimizadas por psicólogo.</p>
            </div>
            <div class="flex gap-3">
              <FolderOpenDot class="w-4 h-4 mt-0.5 text-emerald-600" />
              <p>Acesso apenas a documentos e rotinas fiscais, sem exposição de prontuários clínicos.</p>
            </div>
            <div class="flex gap-3">
              <ShieldCheck class="w-4 h-4 mt-0.5 text-emerald-600" />
              <p>Vínculo por tenant feito pelo admin com claims automáticas no Firebase Auth.</p>
            </div>
          </CardContent>
        </Card>
      </header>

      <section class="grid lg:grid-cols-3 gap-6">
        <Card class="rounded-3xl border-none shadow-sm bg-white/85 backdrop-blur">
          <CardHeader>
            <CardTitle class="text-lg flex items-center gap-2"><BadgeCheck class="w-5 h-5 text-emerald-600" /> O que esperamos do parceiro</CardTitle>
          </CardHeader>
          <CardContent class="text-sm text-slate-600 space-y-2">
            <p>Padronizar fechamento mensal por psicólogo.</p>
            <p>Garantir conferência de lançamentos e pendências.</p>
            <p>Apoiar emissão/organização de documentos fiscais.</p>
            <p>Responder dentro do SLA combinado com a clínica.</p>
          </CardContent>
        </Card>

        <Card class="rounded-3xl border-none shadow-sm bg-white/85 backdrop-blur">
          <CardHeader>
            <CardTitle class="text-lg flex items-center gap-2"><Coins class="w-5 h-5 text-emerald-600" /> Modelo comercial</CardTitle>
          </CardHeader>
          <CardContent class="text-sm text-slate-600 space-y-2">
            <p>Você propõe seu custo por psicólogo ativo.</p>
            <p>Pode combinar serviços extras com valor adicional.</p>
            <p>A indicação será feita conforme perfil/região e proposta.</p>
            <p>Você mantém autonomia de precificação e escopo.</p>
          </CardContent>
        </Card>

        <Card class="rounded-3xl border-none shadow-sm bg-white/85 backdrop-blur">
          <CardHeader>
            <CardTitle class="text-lg flex items-center gap-2"><ShieldCheck class="w-5 h-5 text-emerald-600" /> Segurança e acesso</CardTitle>
          </CardHeader>
          <CardContent class="text-sm text-slate-600 space-y-2">
            <p>Permissões estritamente financeiras por tenant.</p>
            <p>Admin define e revoga vínculos contador-psicólogo.</p>
            <p>Dados sensíveis clínicos permanecem isolados.</p>
            <p>Auditoria de ações administrativas no backend.</p>
          </CardContent>
        </Card>
      </section>

      <Card class="rounded-3xl border-none shadow-xl bg-white">
        <CardHeader>
          <CardTitle class="text-2xl">Onboarding do contador parceiro</CardTitle>
          <CardDescription>Envie sua proposta para entrarmos no processo de afiliação.</CardDescription>
        </CardHeader>
        <CardContent class="space-y-5">
          <div class="grid md:grid-cols-2 gap-4">
            <div class="space-y-2">
              <Label>Nome completo</Label>
              <Input v-model="form.name" placeholder="Seu nome" />
            </div>
            <div class="space-y-2">
              <Label>E-mail profissional</Label>
              <Input v-model="form.email" type="email" placeholder="voce@escritorio.com.br" />
            </div>
            <div class="space-y-2">
              <Label>Telefone / WhatsApp</Label>
              <Input v-model="form.phone" placeholder="(11) 99999-0000" />
            </div>
            <div class="space-y-2">
              <Label>Escritório / Marca</Label>
              <Input v-model="form.office_name" placeholder="Nome do escritório" />
            </div>
            <div class="space-y-2">
              <Label>Cidade/UF</Label>
              <Input v-model="form.city" placeholder="São Paulo/SP" />
            </div>
            <div class="space-y-2">
              <Label>Capacidade mensal (psicólogos)</Label>
              <Input v-model.number="form.monthly_capacity" type="number" min="0" placeholder="Ex: 40" />
            </div>
            <div class="space-y-2">
              <Label>Modelo de preço</Label>
              <Input v-model="form.pricing_model" placeholder="por_psicologo" />
            </div>
            <div class="space-y-2">
              <Label>Preço por psicólogo (R$)</Label>
              <Input v-model.number="form.price_per_psychologist" type="number" min="0" step="0.01" placeholder="Ex: 129.90" />
            </div>
          </div>

          <div class="space-y-2">
            <Label>Serviços incluídos (separados por vírgula)</Label>
            <Input v-model="form.services_csv" />
          </div>

          <div class="space-y-2">
            <Label>Observações da proposta</Label>
            <Textarea v-model="form.notes" class="min-h-28" placeholder="Descreva diferenciais, prazos, escopo e condições comerciais." />
          </div>

          <div class="flex flex-wrap items-center gap-3">
            <Button class="rounded-full bg-slate-900 text-white" :disabled="!canSubmit" @click="submitLead">
              <Send class="w-4 h-4 mr-2" />
              {{ isSubmitting ? 'Enviando...' : 'Enviar proposta de parceria' }}
            </Button>
            <p v-if="submitSuccess" class="text-sm text-emerald-700 font-medium">
              Proposta enviada. Nosso time fará contato com você.
            </p>
            <p v-if="submitError" class="text-sm text-red-600 font-medium">
              {{ submitError }}
            </p>
          </div>
        </CardContent>
      </Card>
    </section>
  </main>
</template>
