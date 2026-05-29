<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { api } from '@/services/api'
import { toast } from '@/components/ui/sonner'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Textarea } from '@/components/ui/textarea'
import SupervisionProfileForm from '@/components/supervision/SupervisionProfileForm.vue'
import SupervisorCatalog from '@/components/supervision/SupervisorCatalog.vue'
import RequestsBoard from '@/components/supervision/RequestsBoard.vue'

const activeTab = ref<'catalog' | 'requests'>('catalog')

const profile = ref<Record<string, any> | null>(null)
const supervisors = ref<Array<Record<string, any>>>([])
const requests = ref<Array<Record<string, any>>>([])

const selectedSupervisor = ref<Record<string, any> | null>(null)
const selectedRequestId = ref('')
const selectedRequest = ref<Record<string, any> | null>(null)
const messages = ref<Array<Record<string, any>>>([])

const isLoadingProfile = ref(false)
const isSavingProfile = ref(false)
const isPrefillingProfile = ref(false)
const isLoadingSupervisors = ref(false)
const isLoadingRequests = ref(false)
const isSubmittingRequest = ref(false)
const isSendingMessage = ref(false)
const isUpdatingRequest = ref(false)
const showCancelConfirm = ref(false)
const cancelStatusTarget = ref('')

const newRequestForm = ref({
  requested_modality: 'online',
  urgency: 'normal',
  tags_csv: 'caso-clinico',
  presenting_context: '',
  supervision_goal: '',
  hypotheses_csv: '',
  questions_csv: '',
  interventions_csv: '',
  consent_confirmed: false,
})

const newMessage = ref('')
const slotDate = ref('')
const slotTime = ref('')
const unlockReason = ref('')
const meetingLink = ref('')

const myPsychologistId = computed(() => String(profile.value?.psychologist_id || profile.value?.id || ''))
const isSelectedRequestSupervisor = computed(() => {
  if (!selectedRequest.value) return false
  return String(selectedRequest.value.supervisor_id || '') === myPsychologistId.value
})

const selectedRequestSessionId = computed(() => String(selectedRequest.value?.session_id || ''))

const parseCsv = (value: string) => {
  return String(value || '')
    .split(',')
    .map((item) => item.trim())
    .filter(Boolean)
}

const toIsoFromDateTime = () => {
  if (!slotDate.value || !slotTime.value) return null
  const value = new Date(`${slotDate.value}T${slotTime.value}:00`)
  if (Number.isNaN(value.getTime())) return null
  return value.toISOString()
}

const humanDate = (value: string | null | undefined) => {
  if (!value) return '---'
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return value
  return date.toLocaleString('pt-BR')
}

const loadProfile = async () => {
  try {
    isLoadingProfile.value = true
    profile.value = await api.get('/supervision/profile/me')
  } catch (error: any) {
    console.error('Failed to load supervision profile:', error)
    toast.error(error?.message || 'Algo deu errado. Tente novamente ou contate o suporte se o problema persistir.')
  } finally {
    isLoadingProfile.value = false
  }
}

const saveProfile = async (payload: Record<string, any>) => {
  try {
    isSavingProfile.value = true
    profile.value = await api.post('/supervision/profile/me', payload)
    toast.success('Perfil de supervisão salvo com sucesso.')
    await loadSupervisors()
  } catch (error: any) {
    console.error('Failed to save supervision profile:', error)
    toast.error(error?.message || 'Algo deu errado. Tente novamente ou contate o suporte se o problema persistir.')
  } finally {
    isSavingProfile.value = false
  }
}

const prefillProfile = async () => {
  try {
    isPrefillingProfile.value = true
    const response: any = await api.post('/supervision/profile/me/prefill', {})
    if (response?.prefill) {
      profile.value = {
        ...(profile.value || {}),
        ...response.prefill,
      }
      toast.success('Pré-preenchimento aplicado. Revise antes de salvar.')
    }
  } catch (error: any) {
    console.error('Failed to prefill supervision profile:', error)
    toast.error(error?.message || 'Algo deu errado. Tente novamente ou contate o suporte se o problema persistir.')
  } finally {
    isPrefillingProfile.value = false
  }
}

const loadSupervisors = async () => {
  try {
    isLoadingSupervisors.value = true
    const response: any = await api.get('/supervision/supervisors', { params: { limit: 80 } })
    supervisors.value = Array.isArray(response?.items) ? response.items : []
  } catch (error: any) {
    console.error('Failed to load supervisors:', error)
    toast.error(error?.message || 'Algo deu errado. Tente novamente ou contate o suporte se o problema persistir.')
  } finally {
    isLoadingSupervisors.value = false
  }
}

const dedupeById = (items: Array<Record<string, any>>) => {
  const map = new Map<string, Record<string, any>>()
  for (const item of items) {
    const id = String(item.id || '')
    if (!id) continue
    map.set(id, item)
  }
  return Array.from(map.values())
}

const loadRequests = async () => {
  try {
    isLoadingRequests.value = true
    const [mine, supervising]: [Array<Record<string, any>>, Array<Record<string, any>>] = await Promise.all([
      api.get('/supervision/requests', { params: { role: 'requester', limit: 100 } }),
      api.get('/supervision/requests', { params: { role: 'supervisor', limit: 100 } }),
    ])
    requests.value = dedupeById([...(mine || []), ...(supervising || [])])
  } catch (error: any) {
    console.error('Failed to load requests:', error)
    toast.error(error?.message || 'Algo deu errado. Tente novamente ou contate o suporte se o problema persistir.')
  } finally {
    isLoadingRequests.value = false
  }
}

const loadMessages = async (requestId: string) => {
  try {
    messages.value = await api.get(`/supervision/requests/${requestId}/messages`, { params: { limit: 300 } })
  } catch (error: any) {
    console.error('Failed to load supervision messages:', error)
    toast.error(error?.message || 'Algo deu errado. Tente novamente ou contate o suporte se o problema persistir.')
  }
}

const selectRequest = async (requestId: string) => {
  selectedRequestId.value = requestId
  try {
    selectedRequest.value = await api.get(`/supervision/requests/${requestId}`)
    meetingLink.value = String(selectedRequest.value?.meeting_link || '')
    await loadMessages(requestId)
  } catch (error: any) {
    console.error('Failed to load supervision request:', error)
    toast.error(error?.message || 'Algo deu errado. Tente novamente ou contate o suporte se o problema persistir.')
  }
}

const requestSupervision = (supervisor: Record<string, any>) => {
  selectedSupervisor.value = supervisor
  activeTab.value = 'catalog'
}

const submitSupervisionRequest = async () => {
  if (!selectedSupervisor.value?.id) {
    toast.error('Selecione um supervisor no catálogo para continuar.')
    return
  }
  if (!newRequestForm.value.presenting_context.trim() || !newRequestForm.value.supervision_goal.trim()) {
    toast.error('Preencha contexto e objetivo da supervisão.')
    return
  }
  if (!newRequestForm.value.consent_confirmed) {
    toast.error('Confirme o termo de anonimização para enviar.')
    return
  }

  try {
    isSubmittingRequest.value = true
    await api.post('/supervision/requests', {
      supervisor_id: selectedSupervisor.value.id,
      requested_modality: newRequestForm.value.requested_modality,
      urgency: newRequestForm.value.urgency,
      tags: parseCsv(newRequestForm.value.tags_csv),
      consent_confirmed: newRequestForm.value.consent_confirmed,
      case_brief_structured: {
        presenting_context: newRequestForm.value.presenting_context,
        supervision_goal: newRequestForm.value.supervision_goal,
        hypotheses: parseCsv(newRequestForm.value.hypotheses_csv),
        questions: parseCsv(newRequestForm.value.questions_csv),
        interventions_tried: parseCsv(newRequestForm.value.interventions_csv),
        urgency: newRequestForm.value.urgency,
      },
      proposed_slots: [],
    })

    toast.success('Solicitação de supervisão enviada.')
    newRequestForm.value.presenting_context = ''
    newRequestForm.value.supervision_goal = ''
    newRequestForm.value.hypotheses_csv = ''
    newRequestForm.value.questions_csv = ''
    newRequestForm.value.interventions_csv = ''
    newRequestForm.value.tags_csv = 'caso-clinico'
    newRequestForm.value.consent_confirmed = false
    await loadRequests()
    activeTab.value = 'requests'
  } catch (error: any) {
    console.error('Failed to submit supervision request:', error)
    toast.error(error?.message || 'Algo deu errado. Tente novamente ou contate o suporte se o problema persistir.')
  } finally {
    isSubmittingRequest.value = false
  }
}

const sendMessage = async () => {
  const requestId = selectedRequestId.value
  const text = newMessage.value.trim()
  if (!requestId || !text) return

  try {
    isSendingMessage.value = true
    await api.post(`/supervision/requests/${requestId}/messages`, { message: text })
    newMessage.value = ''
    await loadMessages(requestId)
    await loadRequests()
  } catch (error: any) {
    console.error('Failed to send supervision message:', error)
    toast.error(error?.message || 'Algo deu errado. Tente novamente ou contate o suporte se o problema persistir.')
  } finally {
    isSendingMessage.value = false
  }
}

const proposeSlot = async () => {
  const requestId = selectedRequestId.value
  const slotIso = toIsoFromDateTime()
  if (!requestId || !slotIso) {
    toast.error('Selecione data e horário válidos para propor.')
    return
  }

  try {
    await api.post(`/supervision/requests/${requestId}/propose-slot`, { slot_time: slotIso })
    toast.success('Horário proposto com sucesso.')
    await selectRequest(requestId)
    await loadRequests()
  } catch (error: any) {
    console.error('Failed to propose slot:', error)
    toast.error(error?.message || 'Algo deu errado. Tente novamente ou contate o suporte se o problema persistir.')
  }
}

const unlockBlockedSlot = async () => {
  const requestId = selectedRequestId.value
  const slotIso = toIsoFromDateTime()
  if (!requestId || !slotIso) {
    toast.error('Selecione data e horário para liberar o bloqueio.')
    return
  }

  try {
    await api.post(`/supervision/requests/${requestId}/unlock-blocked-slot`, {
      slot_time: slotIso,
      reason: unlockReason.value,
      expires_hours: 48,
    })
    toast.success('Horário bloqueado liberado para esta solicitação.')
    await selectRequest(requestId)
  } catch (error: any) {
    console.error('Failed to unlock blocked slot:', error)
    toast.error(error?.message || 'Algo deu errado. Tente novamente ou contate o suporte se o problema persistir.')
  }
}

const confirmSlot = async () => {
  const requestId = selectedRequestId.value
  const slotIso = toIsoFromDateTime()
  if (!requestId || !slotIso) {
    toast.error('Selecione data e horário válidos para confirmar.')
    return
  }

  try {
    const response: any = await api.post(`/supervision/requests/${requestId}/confirm-slot`, {
      slot_time: slotIso,
      duration_minutes: 50,
      modality: selectedRequest.value?.requested_modality || 'online',
      external_meeting_link: meetingLink.value || null,
    })
    if (response?.dispatch) {
      toast.success('Sessão confirmada e notificação disparada.')
    } else {
      toast.success('Sessão confirmada.')
    }
    await selectRequest(requestId)
    await loadRequests()
  } catch (error: any) {
    console.error('Failed to confirm slot:', error)
    toast.error(error?.message || 'Algo deu errado. Tente novamente ou contate o suporte se o problema persistir.')
  }
}

const updateRequestStatus = async (status: string) => {
  if (!selectedRequestId.value) return

  if (status === 'canceled') {
    showCancelConfirm.value = true
    cancelStatusTarget.value = status
    return
  }

  try {
    isUpdatingRequest.value = true
    await api.patch(`/supervision/requests/${selectedRequestId.value}/status`, { status })
    toast.success('Status da solicitação atualizado.')
    await selectRequest(selectedRequestId.value)
    await loadRequests()
  } catch (error: any) {
    console.error('Failed to update request status:', error)
    toast.error(error?.message || 'Algo deu errado. Tente novamente ou contate o suporte se o problema persistir.')
  } finally {
    isUpdatingRequest.value = false
  }
}

const confirmCancel = async () => {
  if (!selectedRequestId.value || !cancelStatusTarget.value) return

  try {
    isUpdatingRequest.value = true
    await api.patch(`/supervision/requests/${selectedRequestId.value}/status`, { status: cancelStatusTarget.value })
    toast.success('Solicitação cancelada. O supervisor será notificado.')
    showCancelConfirm.value = false
    cancelStatusTarget.value = ''
    await selectRequest(selectedRequestId.value)
    await loadRequests()
  } catch (error: any) {
    console.error('Failed to cancel request:', error)
    toast.error(error?.message || 'Algo deu errado. Tente novamente ou contate o suporte se o problema persistir.')
  } finally {
    isUpdatingRequest.value = false
  }
}

const sendWhatsappNow = async () => {
  if (!selectedRequestSessionId.value) {
    toast.error('Esta solicitação ainda não possui sessão confirmada.')
    return
  }
  try {
    await api.post(`/supervision/sessions/${selectedRequestSessionId.value}/whatsapp-notify`, { trigger: 'manual' })
    toast.success('Notificação enviada (WhatsApp + fallback in-app).')
  } catch (error: any) {
    console.error('Failed to send supervision whatsapp notification:', error)
    toast.error(error?.message || 'Algo deu errado. Tente novamente ou contate o suporte se o problema persistir.')
  }
}

const refreshAll = async () => {
  await Promise.all([loadProfile(), loadSupervisors(), loadRequests()])
}

onMounted(async () => {
  await refreshAll()
})
</script>

<template>
  <main class="min-h-screen bg-slate-50">
    <section class="max-w-7xl mx-auto px-4 md:px-6 py-6 space-y-4">
      <header class="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 class="text-2xl font-bold text-slate-900">Supervisão Clínica</h1>
          <p class="text-sm text-slate-500">Rede interna entre psicólogos da plataforma para consulta e supervisão.</p>
        </div>
        <div class="flex gap-2">
          <Button :variant="activeTab === 'catalog' ? 'default' : 'outline'" @click="activeTab = 'catalog'">Encontrar Supervisores</Button>
          <Button :variant="activeTab === 'requests' ? 'default' : 'outline'" @click="activeTab = 'requests'">Minhas Solicitações</Button>
        </div>
      </header>

      <div class="grid lg:grid-cols-[380px_minmax(0,1fr)] gap-4 items-start">
        <SupervisionProfileForm
          :initial-profile="profile"
          :is-loading="isLoadingProfile"
          :is-saving="isSavingProfile"
          :is-prefilling="isPrefillingProfile"
          @save="saveProfile"
          @prefill="prefillProfile"
        />

        <div class="space-y-4">
          <template v-if="activeTab === 'catalog'">
            <SupervisorCatalog
              :supervisors="supervisors"
              :is-loading="isLoadingSupervisors"
              @request="requestSupervision"
            />

            <Card class="rounded-3xl border-none shadow-sm bg-white">
              <CardHeader>
                <CardTitle>Nova solicitação</CardTitle>
                <CardDescription>
                  <template v-if="selectedSupervisor">
                    Enviando para: <strong>{{ selectedSupervisor.display_name }}</strong>
                  </template>
                  <template v-else>
                    Selecione um supervisor no catálogo para iniciar.
                  </template>
                </CardDescription>
              </CardHeader>
              <CardContent class="space-y-4">
                <div class="grid md:grid-cols-2 gap-3">
                  <div class="space-y-2">
                    <Label>Modalidade</Label>
                    <Input v-model="newRequestForm.requested_modality" placeholder="online" />
                  </div>
                  <div class="space-y-2">
                    <Label>Urgência</Label>
                    <Input v-model="newRequestForm.urgency" placeholder="normal" />
                  </div>
                </div>

                <div class="space-y-2">
                  <Label>Tags (vírgula)</Label>
                  <Input v-model="newRequestForm.tags_csv" placeholder="ansiedade, manejo, intervenção" />
                </div>

                <div class="space-y-2">
                  <Label>Contexto do caso (anônimo)</Label>
                  <Textarea v-model="newRequestForm.presenting_context" class="min-h-24" />
                </div>

                <div class="space-y-2">
                  <Label>Objetivo da supervisão</Label>
                  <Textarea v-model="newRequestForm.supervision_goal" class="min-h-20" />
                </div>

                <div class="grid md:grid-cols-3 gap-3">
                  <div class="space-y-2">
                    <Label>Hipóteses (vírgula)</Label>
                    <Input v-model="newRequestForm.hypotheses_csv" />
                  </div>
                  <div class="space-y-2">
                    <Label>Perguntas (vírgula)</Label>
                    <Input v-model="newRequestForm.questions_csv" />
                  </div>
                  <div class="space-y-2">
                    <Label>Intervenções testadas (vírgula)</Label>
                    <Input v-model="newRequestForm.interventions_csv" />
                  </div>
                </div>

                <label class="flex items-start gap-2 text-sm text-slate-700">
                  <input v-model="newRequestForm.consent_confirmed" type="checkbox" class="mt-1" />
                  <span>Confirmo que removi dados identificáveis e que o caso está anonimizado.</span>
                </label>

                <Button :disabled="isSubmittingRequest" @click="submitSupervisionRequest">
                  {{ isSubmittingRequest ? 'Enviando...' : 'Nova Solicitacao' }}
                </Button>
              </CardContent>
            </Card>
          </template>

          <template v-else>
            <div class="grid xl:grid-cols-[340px_minmax(0,1fr)] gap-4 items-start">
              <RequestsBoard
                :requests="requests"
                :selected-id="selectedRequestId"
                :is-loading="isLoadingRequests"
                @select="selectRequest"
                @refresh="loadRequests"
              />

              <Card class="rounded-3xl border-none shadow-sm bg-white min-h-[360px]">
                <CardHeader>
                  <CardTitle>Detalhes da solicitação</CardTitle>
                  <CardDescription v-if="selectedRequest">ID: {{ selectedRequest.id }}</CardDescription>
                </CardHeader>
                <CardContent class="space-y-4">
                  <div v-if="!selectedRequest" class="text-sm text-slate-500">Selecione uma solicitação para ver detalhes, chat e agendamento.</div>

                  <template v-else>
                    <div class="rounded-2xl border border-slate-200 p-3 text-sm">
                      <p><strong>Status:</strong> {{ selectedRequest.status }}</p>
                      <p><strong>Modalidade:</strong> {{ selectedRequest.requested_modality }}</p>
                      <p><strong>Urgência:</strong> {{ selectedRequest.urgency }}</p>
                      <p><strong>Sessão:</strong> {{ selectedRequest.session_id || 'não confirmada' }}</p>
                      <p><strong>Slot selecionado:</strong> {{ humanDate(selectedRequest.selected_slot) }}</p>
                    </div>

                    <div class="space-y-2">
                      <Label>Link externo da sessão</Label>
                      <Input v-model="meetingLink" placeholder="https://meet.google.com/..." />
                    </div>

                    <div class="grid md:grid-cols-2 gap-3">
                      <div class="space-y-2">
                        <Label>Data</Label>
                        <Input v-model="slotDate" type="date" />
                      </div>
                      <div class="space-y-2">
                        <Label>Hora</Label>
                        <Input v-model="slotTime" type="time" />
                      </div>
                    </div>

                    <div class="flex flex-wrap gap-2">
                      <Button type="button" variant="outline" @click="proposeSlot">Propor horário</Button>
                      <Button type="button" variant="outline" :disabled="!isSelectedRequestSupervisor" @click="unlockBlockedSlot">
                        Liberar horário bloqueado
                      </Button>
                      <Button type="button" @click="confirmSlot">Confirmar sessão</Button>
                    </div>

                    <div class="space-y-2">
                      <Label>Motivo da liberação manual (opcional)</Label>
                      <Input v-model="unlockReason" placeholder="Ex.: excepcionalmente disponível" />
                    </div>

                    <div class="rounded-2xl border border-slate-200 p-3">
                      <p class="text-sm font-semibold text-slate-800 mb-2">Horários propostos</p>
                      <ul class="text-sm text-slate-600 list-disc ml-5 space-y-1">
                        <li v-for="slot in selectedRequest.proposed_slots || []" :key="slot">{{ humanDate(slot) }}</li>
                        <li v-if="!(selectedRequest.proposed_slots || []).length" class="list-none ml-0 text-slate-500">Nenhum horário proposto.</li>
                      </ul>
                    </div>

                    <div class="flex flex-wrap gap-2">
                      <Button type="button" variant="outline" :disabled="isUpdatingRequest" @click="updateRequestStatus('accepted')">Marcar como aceita</Button>
                      <Button type="button" variant="outline" :disabled="isUpdatingRequest" @click="updateRequestStatus('rejected')">Recusar</Button>
                      <Button type="button" variant="outline" :disabled="isUpdatingRequest" @click="updateRequestStatus('completed')">Concluir</Button>
                      <Button type="button" variant="outline" :disabled="isUpdatingRequest" @click="updateRequestStatus('canceled')">Cancelar</Button>
                      <Button type="button" variant="outline" @click="sendWhatsappNow">Enviar WhatsApp agora</Button>
                    </div>

                    <div class="rounded-2xl border border-slate-200 p-3 space-y-3">
                      <p class="text-sm font-semibold text-slate-800">Chat da solicitação</p>
                      <div class="max-h-72 overflow-auto space-y-2">
                        <div
                          v-for="msg in messages"
                          :key="msg.id"
                          class="rounded-xl border border-slate-200 px-3 py-2 text-sm"
                        >
                          <p class="text-xs text-slate-500">{{ msg.author_role }} • {{ humanDate(msg.created_at) }}</p>
                          <p class="text-slate-800 whitespace-pre-wrap">{{ msg.message }}</p>
                        </div>
                        <p v-if="messages.length === 0" class="text-sm text-slate-500">Sem mensagens ainda.</p>
                      </div>

                      <div class="flex gap-2">
                        <Input v-model="newMessage" placeholder="Escreva uma mensagem..." @keyup.enter="sendMessage" />
                        <Button :disabled="isSendingMessage || !newMessage.trim()" @click="sendMessage">
                          {{ isSendingMessage ? 'Enviando...' : 'Enviar' }}
                        </Button>
                      </div>
                    </div>
                  </template>
                </CardContent>
              </Card>
            </div>
          </template>
        </div>
      </div>
    </section>
  </main>

  <!-- Cancel confirmation dialog -->
  <div v-if="showCancelConfirm" class="fixed inset-0 z-50 flex items-center justify-center bg-black/40" @click.self="showCancelConfirm = false">
    <div class="bg-white rounded-2xl shadow-xl max-w-sm w-full mx-4 p-6 space-y-4">
      <h3 class="text-lg font-semibold text-slate-900">Cancelar Solicitacao</h3>
      <p class="text-sm text-slate-600">A solicitacao de supervisao sera cancelada e notificara o supervisor.</p>
      <div class="flex justify-end gap-3">
        <Button type="button" variant="outline" @click="showCancelConfirm = false">Voltar</Button>
        <Button type="button" variant="destructive" :disabled="isUpdatingRequest" @click="confirmCancel">
          {{ isUpdatingRequest ? 'Cancelando...' : 'Confirmar Cancelamento' }}
        </Button>
      </div>
    </div>
  </div>
</template>
