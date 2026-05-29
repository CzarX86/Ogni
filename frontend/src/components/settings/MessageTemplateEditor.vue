<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useTemplates } from '@/composables/useTemplates'
import { Button } from '@/components/ui/button'
import { Card, CardContent } from '@/components/ui/card'
import { Textarea } from '@/components/ui/textarea'
import { Switch } from '@/components/ui/switch'
import { Badge } from '@/components/ui/badge'
import { Label } from '@/components/ui/label'
import { Separator } from '@/components/ui/separator'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import {
  Dialog,
  DialogClose,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from '@/components/ui/dialog'
import { Spinner } from '@/components/ui/spinner'
import { Plus, Copy, Trash2, Save, X, ChevronDown } from 'lucide-vue-next'
import { toast } from '@/components/ui/sonner'

const { templates, isLoading, error, fetchTemplates, saveTemplate, deleteTemplate, duplicateTemplate } = useTemplates()

const expandedId = ref<string | null>(null)
const editForm = ref<{
  id?: string
  event_type: string
  body: string
  is_active: boolean
}>({ event_type: 'custom', body: '', is_active: true })

const isNewTemplate = ref(false)
const isSaving = ref(false)
const deleteTargetId = ref<string | null>(null)
const deleteTargetName = ref('')

const defaultEventTypes = ['confirmacao', 'lembrete_24h', 'lembrete_1h', 'boas_vindas', 'lembrete_pagamento'] as const

const isDefaultTemplate = (eventType: string) => {
  return defaultEventTypes.includes(eventType as any)
}

const currentDate = computed(() => {
  const d = new Date()
  return d.toLocaleDateString('pt-BR', { day: '2-digit', month: '2-digit', year: 'numeric' })
})

const mockPreview = computed(() => {
  const body = editForm.value.body
  if (!body.trim()) return 'O preview sera exibido aqui com dados de exemplo.'

  return body
    .replace(/{paciente}/g, 'Maria Silva')
    .replace(/{data}/g, currentDate.value)
    .replace(/{hora}/g, '14:30')
    .replace(/{psicologa}/g, 'Dra. Ana')
    .replace(/{valor}/g, 'R$ 250,00')
    .replace(/{forma_pagamento}/g, 'Pix')
})

const bodyPreview = (body: string) => {
  if (body.length <= 100) return body
  return body.substring(0, 100) + '...'
}

function expandTemplate(t: any) {
  isNewTemplate.value = false
  expandedId.value = t.id
  editForm.value = {
    id: t.id,
    event_type: t.event_type,
    body: t.body,
    is_active: t.is_active,
  }
}

function startNewTemplate() {
  isNewTemplate.value = true
  expandedId.value = 'new'
  editForm.value = {
    event_type: 'custom',
    body: '',
    is_active: true,
  }
}

function cancelEdit() {
  expandedId.value = null
  isNewTemplate.value = false
  editForm.value = { event_type: 'custom', body: '', is_active: true }
}

async function handleSave() {
  if (!editForm.value.body.trim()) return
  isSaving.value = true
  try {
    const data = {
      ...(editForm.value.id ? { id: editForm.value.id } : {}),
      event_type: editForm.value.event_type,
      body: editForm.value.body.trim(),
      is_active: editForm.value.is_active,
    }
    await saveTemplate(data as any)
    expandedId.value = null
    isNewTemplate.value = false
    toast.success('Template salvo com sucesso')
  } catch {
    toast.error('Erro ao salvar template')
  } finally {
    isSaving.value = false
  }
}

async function handleDuplicate(id: string) {
  try {
    await duplicateTemplate(id)
    toast.success('Template duplicado com sucesso')
  } catch {
    toast.error('Erro ao duplicar template')
  }
}

async function handleDelete(id: string) {
  try {
    await deleteTemplate(id)
    deleteTargetId.value = null
    deleteTargetName.value = ''
    if (expandedId.value === id) {
      expandedId.value = null
    }
    toast.success('Template excluido com sucesso')
  } catch {
    toast.error('Erro ao excluir template')
  }
}

function confirmDelete(t: any) {
  deleteTargetId.value = t.id
  deleteTargetName.value = t.event_type
}

function isDeleting(id: string) {
  return deleteTargetId.value === id
}

onMounted(() => {
  fetchTemplates()
})
</script>

<template>
  <div class="space-y-6 animate-fade-in-up">
    <div class="flex items-center justify-between">
      <h3 class="text-xl font-bold text-slate-800">Templates de Mensagem</h3>
      <Button
        variant="outline"
        size="sm"
        class="rounded-full gap-2 bg-white border-slate-200 shadow-sm h-10 px-5 hover:scale-105 active:scale-95 transition-all"
        @click="startNewTemplate"
        :disabled="isNewTemplate"
      >
        <Plus class="w-4 h-4" />
        <span class="font-bold text-xs">Novo template</span>
      </Button>
    </div>

    <!-- Loading state -->
    <div v-if="isLoading && templates.length === 0" class="flex items-center justify-center py-16">
      <div class="flex flex-col items-center gap-2 text-muted-foreground">
        <Spinner class="w-6 h-6 text-slate-900" />
        <p class="text-sm text-slate-500">Carregando templates...</p>
      </div>
    </div>

    <!-- Error state -->
    <div v-else-if="error && templates.length === 0" class="flex flex-col items-center justify-center py-16 text-center">
      <p class="text-sm font-bold text-foreground mb-1">Erro ao carregar templates</p>
      <p class="text-xs text-muted-foreground mb-4">{{ error }}</p>
      <Button variant="outline" size="sm" class="rounded-full" @click="fetchTemplates()">
        Tentar novamente
      </Button>
    </div>

    <!-- Empty state -->
    <div v-else-if="templates.length === 0 && !isLoading" class="flex flex-col items-center justify-center py-16 text-center">
      <p class="text-sm text-slate-500">Nenhum template cadastrado.</p>
      <p class="text-xs text-slate-400 mt-1">Crie um template para comecar.</p>
    </div>

    <!-- Templates list -->
    <div v-else class="flex flex-col gap-3">
      <!-- New template form -->
      <Card v-if="isNewTemplate" class="app-card-soft border-emerald-200/50 shadow-sm">
        <CardContent class="p-5 space-y-4">
          <div class="flex items-center justify-between">
            <p class="text-sm font-bold text-slate-700">Novo template</p>
            <Button variant="ghost" size="icon" class="h-8 w-8 rounded-full text-slate-400 hover:text-slate-600" @click="cancelEdit">
              <X class="w-4 h-4" />
            </Button>
          </div>

          <div class="grid gap-2">
            <Label class="text-xs text-slate-500 font-bold uppercase tracking-widest">Tipo de evento</Label>
            <Select v-model="editForm.event_type">
              <SelectTrigger class="rounded-2xl bg-white border-slate-100 h-11">
                <SelectValue placeholder="Selecione o tipo" />
              </SelectTrigger>
              <SelectContent class="rounded-2xl border-slate-200 shadow-xl">
                <SelectItem value="custom">Personalizado</SelectItem>
                <SelectItem value="confirmacao">Confirmacao</SelectItem>
                <SelectItem value="lembrete_24h">Lembrete 24h</SelectItem>
                <SelectItem value="lembrete_1h">Lembrete 1h</SelectItem>
                <SelectItem value="boas_vindas">Boas-vindas</SelectItem>
                <SelectItem value="lembrete_pagamento">Lembrete pagamento</SelectItem>
              </SelectContent>
            </Select>
          </div>

          <div class="grid gap-2">
            <Label class="text-xs text-slate-500 font-bold uppercase tracking-widest">Corpo da mensagem</Label>
            <Textarea
              v-model="editForm.body"
              placeholder="Digite o texto do template. Use {paciente}, {data}, {hora}, {psicologa}, {valor}, {forma_pagamento} como placeholders."
              class="min-h-[120px] bg-white/50 border border-slate-100 rounded-[1.5rem] resize-none text-sm p-5 focus:ring-slate-300 transition-all"
            />
          </div>

          <div class="grid gap-2">
            <Label class="text-xs text-slate-500 font-bold uppercase tracking-widest">Preview</Label>
            <div class="p-4 rounded-2xl bg-slate-50 border border-slate-100 min-h-[60px]">
              <p class="text-sm text-slate-700 leading-relaxed whitespace-pre-wrap">{{ mockPreview }}</p>
            </div>
          </div>

          <div class="flex items-center gap-2 justify-end pt-2">
            <Button variant="outline" size="sm" class="rounded-full border-slate-200 h-9 px-5" @click="cancelEdit">
              Cancelar
            </Button>
            <Button
              size="sm"
              class="rounded-full bg-slate-900 text-white h-9 px-5 hover:scale-105 active:scale-95 transition-all"
              :disabled="!editForm.body.trim() || isSaving"
              @click="handleSave"
            >
              <Save v-if="!isSaving" class="w-3.5 h-3.5 mr-1.5" />
              {{ isSaving ? 'Salvando...' : 'Salvar' }}
            </Button>
          </div>
        </CardContent>
      </Card>

      <!-- Existing templates -->
      <Card
        v-for="t in templates"
        :key="t.id"
        class="app-card-soft shadow-sm hover:shadow-md transition-all duration-300"
      >
        <CardContent class="p-5">
          <!-- Collapsed view -->
          <div v-if="expandedId !== t.id" class="space-y-3">
            <div class="flex items-center justify-between">
              <div class="flex items-center gap-2">
                <Badge variant="outline" class="rounded-full text-[10px] font-bold uppercase tracking-widest border-slate-200">
                  {{ t.event_type }}
                </Badge>
                <span v-if="!t.is_active" class="text-[10px] text-slate-400 font-medium uppercase tracking-widest">(inativo)</span>
              </div>
              <div class="flex items-center gap-1">
                <Button
                  variant="ghost"
                  size="icon"
                  class="h-8 w-8 rounded-full text-slate-400 hover:text-blue-600"
                  :title="isDefaultTemplate(t.event_type) ? 'Template padrao — desative em vez de excluir' : 'Duplicar'"
                  @click="handleDuplicate(t.id)"
                >
                  <Copy class="w-3.5 h-3.5" />
                </Button>
                <div
                  v-if="isDefaultTemplate(t.event_type)"
                  :title="'Template padrao — desative em vez de excluir'"
                  class="inline-flex"
                >
                  <Button
                    variant="ghost"
                    size="icon"
                    class="h-8 w-8 rounded-full text-slate-300 cursor-not-allowed"
                    disabled
                  >
                    <Trash2 class="w-3.5 h-3.5" />
                  </Button>
                </div>
                <Button
                  v-else
                  variant="ghost"
                  size="icon"
                  class="h-8 w-8 rounded-full text-slate-400 hover:text-red-500"
                  @click="confirmDelete(t)"
                >
                  <Trash2 class="w-3.5 h-3.5" />
                </Button>
                <Button
                  variant="ghost"
                  size="icon"
                  class="h-8 w-8 rounded-full text-slate-400 hover:text-slate-600"
                  @click="expandTemplate(t)"
                >
                  <ChevronDown class="w-4 h-4" />
                </Button>
              </div>
            </div>
            <p class="text-sm text-slate-600 leading-relaxed">{{ bodyPreview(t.body) }}</p>
          </div>

          <!-- Expanded edit view -->
          <div v-else class="space-y-4">
            <div class="flex items-center justify-between">
              <p class="text-sm font-bold text-slate-700">
                {{ isDefaultTemplate(t.event_type) ? t.event_type : 'Editar template' }}
              </p>
              <div class="flex items-center gap-2">
                <div class="flex items-center gap-2">
                  <Label class="text-xs text-slate-500">Ativo</Label>
                  <Switch
                    :checked="editForm.is_active"
                    @update:checked="(val: boolean) => { editForm.is_active = val }"
                  />
                </div>
                <Button variant="ghost" size="icon" class="h-8 w-8 rounded-full text-slate-400 hover:text-slate-600" @click="cancelEdit">
                  <X class="w-4 h-4" />
                </Button>
              </div>
            </div>

            <div v-if="!isDefaultTemplate(editForm.event_type)" class="grid gap-2">
              <Label class="text-xs text-slate-500 font-bold uppercase tracking-widest">Tipo de evento</Label>
              <Select v-model="editForm.event_type">
                <SelectTrigger class="rounded-2xl bg-white border-slate-100 h-11">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent class="rounded-2xl border-slate-200 shadow-xl">
                  <SelectItem value="custom">Personalizado</SelectItem>
                  <SelectItem value="confirmacao">Confirmacao</SelectItem>
                  <SelectItem value="lembrete_24h">Lembrete 24h</SelectItem>
                  <SelectItem value="lembrete_1h">Lembrete 1h</SelectItem>
                  <SelectItem value="boas_vindas">Boas-vindas</SelectItem>
                  <SelectItem value="lembrete_pagamento">Lembrete pagamento</SelectItem>
                </SelectContent>
              </Select>
            </div>
            <div v-else class="grid gap-1">
              <Label class="text-xs text-slate-500 font-bold uppercase tracking-widest">Tipo de evento</Label>
              <p class="text-sm font-medium text-slate-700">{{ editForm.event_type }}</p>
            </div>

            <div class="grid gap-2">
              <Label class="text-xs text-slate-500 font-bold uppercase tracking-widest">Corpo da mensagem</Label>
              <Textarea
                v-model="editForm.body"
                placeholder="Digite o texto do template. Use {paciente}, {data}, {hora}, {psicologa}, {valor}, {forma_pagamento} como placeholders."
                class="min-h-[120px] bg-white/50 border border-slate-100 rounded-[1.5rem] resize-none text-sm p-5 focus:ring-slate-300 transition-all"
              />
            </div>

            <div class="grid gap-2">
              <Label class="text-xs text-slate-500 font-bold uppercase tracking-widest">Preview</Label>
              <div class="p-4 rounded-2xl bg-slate-50 border border-slate-100 min-h-[60px]">
                <p class="text-sm text-slate-700 leading-relaxed whitespace-pre-wrap">{{ mockPreview }}</p>
              </div>
            </div>

            <div class="flex items-center gap-2 justify-end pt-2">
              <Button variant="outline" size="sm" class="rounded-full border-slate-200 h-9 px-5" @click="cancelEdit">
                Cancelar
              </Button>
              <Button
                size="sm"
                class="rounded-full bg-slate-900 text-white h-9 px-5 hover:scale-105 active:scale-95 transition-all"
                :disabled="!editForm.body.trim() || isSaving"
                @click="handleSave"
              >
                <Save v-if="!isSaving" class="w-3.5 h-3.5 mr-1.5" />
                {{ isSaving ? 'Salvando...' : 'Salvar' }}
              </Button>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>

    <!-- Delete confirmation dialog -->
    <Dialog :open="!!deleteTargetId" @update:open="(val: boolean) => { if (!val) { deleteTargetId = null; deleteTargetName = '' } }">
      <DialogContent class="rounded-2xl max-w-md">
        <DialogHeader>
          <DialogTitle>Excluir template?</DialogTitle>
          <DialogDescription>
            Esta acao nao pode ser desfeita. O template "{{ deleteTargetName }}" sera excluido permanentemente.
          </DialogDescription>
        </DialogHeader>
        <DialogFooter class="gap-2 sm:gap-0">
          <DialogClose as-child>
            <Button variant="outline" class="rounded-full border-slate-200">
              Cancelar
            </Button>
          </DialogClose>
          <Button
            variant="destructive"
            class="rounded-full"
            :disabled="!deleteTargetId"
            @click="deleteTargetId && handleDelete(deleteTargetId)"
          >
            Sim, excluir
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  </div>
</template>
