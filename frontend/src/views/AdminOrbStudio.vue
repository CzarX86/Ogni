<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { toast } from '@/components/ui/sonner'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import Badge from '@/components/ui/badge.vue'
import { Spinner } from '@/components/ui/spinner'
import OrbRenderer from '@/components/assistant/orb/OrbRenderer.vue'
import {
  useOrbBranding,
  type OrbBrandingConfig,
  type OrbFineTuningState,
  type OrbVersionId,
  type OrbVersionSavedDefault,
} from '@/composables/useOrbBranding'
import { Palette, Sparkles, Save, RefreshCcw } from 'lucide-vue-next'

const {
  orbVersionIds,
  orbFineTuningStates,
  defaultOrbBranding,
  fetchAdminOrbBranding,
  saveAdminOrbBranding,
  normalizeOrbBranding,
} = useOrbBranding()

const isLoading = ref(true)
const isSaving = ref(false)
const isRefreshing = ref(false)
const activeVersion = ref<OrbVersionId>('rorschach')
const previewState = ref<OrbFineTuningState>('idle')
const selectedTuningState = ref<OrbFineTuningState>('idle')
const selectedFocusPointIndex = ref(0)

const draft = ref<OrbBrandingConfig>(normalizeOrbBranding(defaultOrbBranding))

const states = orbFineTuningStates

const activeVersionConfig = computed(() => draft.value.versions[activeVersion.value])
const activeStateTuning = computed(() => activeVersionConfig.value.state_tuning[selectedTuningState.value])
const focusPoints = computed(() => activeStateTuning.value.focus_points)
const activeSavedDefaultLabel = computed(() => {
  const savedAt = activeVersionConfig.value.saved_default?.saved_at
  return savedAt ? new Date(savedAt).toLocaleString('pt-BR') : ''
})

const deepClone = <T>(value: T): T => JSON.parse(JSON.stringify(value))

const formatStateLabel = (state: OrbFineTuningState) => state.charAt(0).toUpperCase() + state.slice(1)

const setTuningState = (state: OrbFineTuningState) => {
  selectedTuningState.value = state
  previewState.value = state
  selectedFocusPointIndex.value = 0
}

const ensureFocusPointCount = (count: 1 | 2) => {
  const points = deepClone(activeStateTuning.value.focus_points || [])
  if (count === 1) {
    activeStateTuning.value.focus_points = [points[0] || { x: 0.5, y: 0.5 }]
    selectedFocusPointIndex.value = 0
    return
  }

  const pointA = points[0] || { x: 0.35, y: 0.5 }
  const pointB = points[1] || { x: 0.65, y: 0.5 }
  activeStateTuning.value.focus_points = [pointA, pointB]
  selectedFocusPointIndex.value = Math.min(selectedFocusPointIndex.value, 1)
}

const mirrorSecondFocusPoint = () => {
  ensureFocusPointCount(2)
  const pointA = activeStateTuning.value.focus_points[0] || { x: 0.5, y: 0.5 }
  activeStateTuning.value.focus_points[1] = {
    x: Number((1 - pointA.x).toFixed(4)),
    y: Number(pointA.y.toFixed(4)),
  }
}

const centralizeFocusPoints = () => {
  if ((activeStateTuning.value.focus_points || []).length > 1) {
    activeStateTuning.value.focus_points = [{ x: 0.35, y: 0.5 }, { x: 0.65, y: 0.5 }]
    return
  }
  activeStateTuning.value.focus_points = [{ x: 0.5, y: 0.5 }]
}

const setFocusPointFromEvent = (event: MouseEvent) => {
  const target = event.currentTarget as HTMLElement | null
  if (!target) return
  const rect = target.getBoundingClientRect()
  const x = Math.max(0, Math.min(1, (event.clientX - rect.left) / rect.width))
  const y = Math.max(0, Math.min(1, (event.clientY - rect.top) / rect.height))

  const points = deepClone(activeStateTuning.value.focus_points || [{ x: 0.5, y: 0.5 }])
  const targetIndex = Math.max(0, Math.min(selectedFocusPointIndex.value, points.length - 1))
  points[targetIndex] = { x, y }
  activeStateTuning.value.focus_points = points
}

const applyVersionSavedDefault = (savedDefault: OrbVersionSavedDefault) => {
  activeVersionConfig.value.display_name = savedDefault.display_name
  activeVersionConfig.value.tagline = savedDefault.tagline
  activeVersionConfig.value.tuning = deepClone(savedDefault.tuning)
  activeVersionConfig.value.state_tuning = deepClone(savedDefault.state_tuning)
}

const saveActiveVersionAsSavedDefault = () => {
  const snapshot: OrbVersionSavedDefault = {
    display_name: activeVersionConfig.value.display_name,
    tagline: activeVersionConfig.value.tagline,
    tuning: deepClone(activeVersionConfig.value.tuning),
    state_tuning: deepClone(activeVersionConfig.value.state_tuning),
    saved_at: new Date().toISOString(),
  }
  activeVersionConfig.value.saved_default = snapshot
  toast.success('Padrão salvo da versão atualizado. Lembre de clicar em "Salvar Configuração".')
}

const restoreActiveVersionFromSavedDefault = () => {
  const savedDefault = activeVersionConfig.value.saved_default
  if (!savedDefault) {
    toast.error('Esta versão ainda não possui padrão salvo.')
    return
  }
  applyVersionSavedDefault(savedDefault)
  toast.success('Versão restaurada para o padrão salvo.')
}

const loadConfig = async (refresh = false) => {
  try {
    if (refresh) isRefreshing.value = true
    else isLoading.value = true

    const config = await fetchAdminOrbBranding()
    draft.value = normalizeOrbBranding(config)
  } catch (error: any) {
    console.error('Failed to load orb branding:', error)
    toast.error(error?.message || 'Erro ao carregar configuração da Orb.')
  } finally {
    isLoading.value = false
    isRefreshing.value = false
  }
}

const saveConfig = async () => {
  try {
    isSaving.value = true
    const payload = normalizeOrbBranding(draft.value)
    const saved = await saveAdminOrbBranding(payload)
    draft.value = normalizeOrbBranding(saved)
    toast.success('Configuração oficial da Orb salva com sucesso.')
  } catch (error: any) {
    console.error('Failed to save orb branding:', error)
    toast.error(error?.message || 'Erro ao salvar configuração da Orb.')
  } finally {
    isSaving.value = false
  }
}

const resetActiveVersion = () => {
  const defaults = normalizeOrbBranding(defaultOrbBranding)
  const savedDefault = deepClone(activeVersionConfig.value.saved_default || null)
  draft.value.versions[activeVersion.value] = deepClone(defaults.versions[activeVersion.value])
  draft.value.versions[activeVersion.value].saved_default = savedDefault
  toast.success('Versão resetada para o padrão de fábrica.')
}

watch(() => activeVersion.value, () => {
  selectedFocusPointIndex.value = 0
})

onMounted(() => {
  loadConfig()
})
</script>

<template>
  <main class="flex-1 flex flex-col gap-6 w-full">
    <header class="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
      <div>
        <div class="flex items-center gap-3 mb-1">
          <div class="w-10 h-10 rounded-2xl bg-slate-900 text-white flex items-center justify-center">
            <Palette class="w-5 h-5" />
          </div>
          <h2 class="text-3xl font-bold text-slate-900 tracking-tight">Orb Studio</h2>
        </div>
        <p class="text-slate-500 text-sm">Controle central da identidade visual da Orb, versões e exibição na landing.</p>
      </div>

      <div class="flex items-center gap-3">
        <Button variant="outline" class="rounded-full" :disabled="isRefreshing" @click="loadConfig(true)">
          <RefreshCcw class="w-4 h-4 mr-2" :class="{ 'animate-spin': isRefreshing }" />
          Atualizar
        </Button>
        <Button class="rounded-full bg-slate-900 text-white" :disabled="isSaving" @click="saveConfig">
          <Save class="w-4 h-4 mr-2" />
          {{ isSaving ? 'Salvando...' : 'Salvar Configuração' }}
        </Button>
      </div>
    </header>

    <div v-if="isLoading" class="py-20 flex justify-center">
      <Spinner class="w-8 h-8" />
    </div>

    <template v-else>
      <section class="grid grid-cols-1 xl:grid-cols-3 gap-6">
        <div class="xl:col-span-2 space-y-6">
          <Card class="rounded-3xl border-none shadow-sm">
            <CardHeader>
              <CardTitle class="text-xl">Catálogo de Versões</CardTitle>
              <CardDescription>Selecione a versão que deseja editar e veja os estados em tempo real.</CardDescription>
            </CardHeader>
            <CardContent>
              <div class="grid grid-cols-1 md:grid-cols-3 gap-3">
                <div v-for="version in orbVersionIds" :key="version" class="p-4 rounded-2xl border border-slate-100 bg-slate-50/70">
                  <div class="flex items-center justify-between gap-2 mb-3">
                    <p class="text-sm font-bold text-slate-900">{{ draft.versions[version].display_name }}</p>
                    <Badge v-if="draft.official_version === version" variant="default">Oficial</Badge>
                  </div>

                  <div class="h-44 flex items-center justify-center rounded-2xl bg-white border border-slate-100">
                    <OrbRenderer
                      :version="version"
                      :size="120"
                      :state="previewState"
                      :audio-reactive="false"
                      :tuning="draft.versions[version].tuning"
                      :state-tuning="draft.versions[version].state_tuning"
                    />
                  </div>

                  <div class="mt-3 flex items-center justify-between text-xs">
                    <Badge v-if="draft.landing_version === version" variant="secondary">Landing</Badge>
                    <button class="font-semibold text-slate-600 hover:text-slate-900" @click="activeVersion = version">
                      Editar versão
                    </button>
                  </div>
                </div>
              </div>
            </CardContent>
          </Card>

          <Card class="rounded-3xl border-none shadow-sm">
            <CardHeader>
              <CardTitle class="text-xl">Identidade Oficial e Publicação</CardTitle>
              <CardDescription>Esses campos são globais da Orb e independem do card de versões.</CardDescription>
            </CardHeader>
            <CardContent>
              <div class="grid grid-cols-1 md:grid-cols-3 gap-4">
                <div class="space-y-2">
                  <label class="text-xs uppercase tracking-widest font-bold text-slate-500">Nome Oficial da Orb</label>
                  <Input v-model="draft.official_name" maxlength="50" class="rounded-xl" />
                </div>

                <div class="space-y-2">
                  <label class="text-xs uppercase tracking-widest font-bold text-slate-500">Versão Oficial</label>
                  <select v-model="draft.official_version" class="w-full h-10 rounded-xl border border-slate-200 bg-white px-3 text-sm">
                    <option v-for="version in orbVersionIds" :key="`official-${version}`" :value="version">
                      {{ draft.versions[version].display_name }}
                    </option>
                  </select>
                </div>

                <div class="space-y-2">
                  <label class="text-xs uppercase tracking-widest font-bold text-slate-500">Versão na Landing</label>
                  <select v-model="draft.landing_version" class="w-full h-10 rounded-xl border border-slate-200 bg-white px-3 text-sm">
                    <option v-for="version in orbVersionIds" :key="`landing-${version}`" :value="version">
                      {{ draft.versions[version].display_name }}
                    </option>
                  </select>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>

        <Card class="rounded-3xl border-none shadow-sm h-fit">
          <CardHeader>
            <CardTitle class="text-xl">Preview Rápido</CardTitle>
            <CardDescription>Teste os estados da versão oficial, incluindo sucesso e erro.</CardDescription>
          </CardHeader>
          <CardContent class="space-y-4">
            <div class="h-56 rounded-3xl bg-slate-50 border border-slate-100 flex items-center justify-center">
              <OrbRenderer
                :version="draft.official_version"
                :size="160"
                :state="previewState"
                :audio-reactive="false"
                :tuning="draft.versions[draft.official_version].tuning"
                :state-tuning="draft.versions[draft.official_version].state_tuning"
              />
            </div>
            <div class="flex flex-wrap gap-2">
              <Button
                v-for="state in states"
                :key="`quick-${state}`"
                variant="ghost"
                class="rounded-full"
                :class="{ 'bg-slate-100 font-semibold': previewState === state }"
                @click="previewState = state"
              >
                {{ formatStateLabel(state) }}
              </Button>
            </div>
            <div class="p-4 rounded-2xl bg-emerald-50 text-emerald-700 text-xs leading-relaxed border border-emerald-100">
              <Sparkles class="w-4 h-4 mb-1" />
              A landing pública usa a versão configurada em <strong>Versão na Landing</strong>.
            </div>
          </CardContent>
        </Card>
      </section>

      <section class="grid grid-cols-1 xl:grid-cols-3 gap-6">
        <Card class="rounded-3xl border-none shadow-sm h-fit">
          <CardHeader>
            <CardTitle class="text-xl">Dados da Versão Ativa</CardTitle>
            <CardDescription>Nome e texto comercial da versão selecionada no catálogo.</CardDescription>
          </CardHeader>
          <CardContent class="space-y-4">
            <div class="space-y-2">
              <label class="text-xs uppercase tracking-widest font-bold text-slate-500">Nome da Versão</label>
              <Input v-model="activeVersionConfig.display_name" maxlength="48" class="rounded-xl" />
            </div>
            <div class="space-y-2">
              <label class="text-xs uppercase tracking-widest font-bold text-slate-500">Tagline</label>
              <Input v-model="activeVersionConfig.tagline" maxlength="120" class="rounded-xl" />
            </div>
            <div class="rounded-2xl border border-slate-100 bg-slate-50 p-3 text-xs text-slate-600">
              Versão ativa para edição: <strong class="uppercase">{{ activeVersion }}</strong>
            </div>
          </CardContent>
        </Card>

        <Card class="xl:col-span-2 rounded-3xl border-none shadow-sm">
          <CardHeader>
            <CardTitle class="text-xl">Fine Tuning por Estado: {{ activeVersionConfig.display_name }}</CardTitle>
            <CardDescription>
              Ajuste estado por estado (cor, dinâmica e ponto de convergência). Clique na orb para posicionar o foco.
            </CardDescription>
          </CardHeader>
          <CardContent class="space-y-6">
            <div class="flex flex-wrap gap-2">
              <Button
                v-for="state in states"
                :key="`edit-${state}`"
                variant="ghost"
                class="rounded-full"
                :class="{ 'bg-slate-100 font-semibold': selectedTuningState === state }"
                @click="setTuningState(state)"
              >
                {{ formatStateLabel(state) }}
              </Button>
            </div>

            <div class="grid grid-cols-1 md:grid-cols-2 gap-6">
              <div class="space-y-2">
                <label class="text-xs font-bold uppercase tracking-widest text-slate-500">
                  Cor da Mancha ({{ activeStateTuning.color_hex }})
                </label>
                <div class="h-10 rounded-xl border border-slate-200 bg-white px-2 flex items-center">
                  <input v-model="activeStateTuning.color_hex" type="color" class="h-7 w-full cursor-pointer border-0 bg-transparent" />
                </div>
              </div>

              <div class="space-y-2">
                <label class="text-xs font-bold uppercase tracking-widest text-slate-500">
                  Velocidade Base ({{ activeStateTuning.motion_speed.toFixed(3) }})
                </label>
                <input v-model.number="activeStateTuning.motion_speed" type="range" min="0" max="0.4" step="0.001" class="w-full" />
              </div>

              <div class="space-y-2">
                <label class="text-xs font-bold uppercase tracking-widest text-slate-500">
                  Direção do Fluxo ({{ activeStateTuning.flow_direction.toFixed(2) }})
                </label>
                <input v-model.number="activeStateTuning.flow_direction" type="range" min="-1" max="1" step="0.01" class="w-full" />
                <p class="text-xs text-slate-500">
                  {{ activeStateTuning.flow_direction < -0.15 ? 'Reverso' : activeStateTuning.flow_direction > 0.15 ? 'Frente' : 'Quase estático' }}
                </p>
              </div>

              <div class="space-y-2">
                <label class="text-xs font-bold uppercase tracking-widest text-slate-500">
                  Força da Mancha (Warp: {{ activeStateTuning.warp.toFixed(2) }})
                </label>
                <input v-model.number="activeStateTuning.warp" type="range" min="0.1" max="1.8" step="0.01" class="w-full" />
              </div>

              <div class="space-y-2">
                <label class="text-xs font-bold uppercase tracking-widest text-slate-500">
                  Limiar da Mancha ({{ activeStateTuning.threshold.toFixed(2) }})
                </label>
                <input v-model.number="activeStateTuning.threshold" type="range" min="0.35" max="0.8" step="0.01" class="w-full" />
              </div>

              <div class="space-y-2">
                <label class="text-xs font-bold uppercase tracking-widest text-slate-500">
                  Suavidade de Borda ({{ activeStateTuning.edge_softness.toFixed(3) }})
                </label>
                <input v-model.number="activeStateTuning.edge_softness" type="range" min="0.01" max="0.2" step="0.001" class="w-full" />
              </div>

              <div class="space-y-2">
                <label class="text-xs font-bold uppercase tracking-widest text-slate-500">
                  Resposta a Estímulos ({{ activeStateTuning.response_intensity.toFixed(2) }})
                </label>
                <input v-model.number="activeStateTuning.response_intensity" type="range" min="0" max="2" step="0.01" class="w-full" />
              </div>

              <div class="space-y-2">
                <label class="text-xs font-bold uppercase tracking-widest text-slate-500">
                  Agilidade de Reação ({{ activeStateTuning.reaction_speed.toFixed(2) }})
                </label>
                <input v-model.number="activeStateTuning.reaction_speed" type="range" min="0.4" max="2" step="0.01" class="w-full" />
              </div>

              <div v-if="activeVersion === 'rorschach'" class="space-y-2">
                <label class="text-xs font-bold uppercase tracking-widest text-slate-500">
                  Pulso Radial ({{ activeStateTuning.radial_speed.toFixed(2) }})
                </label>
                <input v-model.number="activeStateTuning.radial_speed" type="range" min="-3" max="3" step="0.01" class="w-full" />
              </div>
            </div>

            <div class="rounded-2xl border border-slate-100 bg-slate-50/80 p-4 space-y-4">
              <div class="flex flex-wrap items-center gap-2">
                <Button
                  variant="outline"
                  class="rounded-full"
                  :class="{ 'bg-slate-100 font-semibold': focusPoints.length === 1 }"
                  @click="ensureFocusPointCount(1)"
                >
                  1 ponto
                </Button>
                <Button
                  variant="outline"
                  class="rounded-full"
                  :class="{ 'bg-slate-100 font-semibold': focusPoints.length === 2 }"
                  @click="ensureFocusPointCount(2)"
                >
                  2 pontos
                </Button>
                <Button
                  v-if="focusPoints.length === 2"
                  variant="outline"
                  class="rounded-full"
                  @click="mirrorSecondFocusPoint"
                >
                  Espelhar ponto 2
                </Button>
                <Button variant="outline" class="rounded-full" @click="centralizeFocusPoints">
                  Centralizar
                </Button>
              </div>

              <div v-if="focusPoints.length === 2" class="flex gap-2">
                <Button
                  variant="outline"
                  class="rounded-full"
                  :class="{ 'bg-slate-100 font-semibold': selectedFocusPointIndex === 0 }"
                  @click="selectedFocusPointIndex = 0"
                >
                  Editar Ponto 1
                </Button>
                <Button
                  variant="outline"
                  class="rounded-full"
                  :class="{ 'bg-slate-100 font-semibold': selectedFocusPointIndex === 1 }"
                  @click="selectedFocusPointIndex = 1"
                >
                  Editar Ponto 2
                </Button>
              </div>

              <p class="text-xs text-slate-500">
                Clique na área da orb para posicionar o ponto selecionado. O ajuste é salvo no estado atual.
              </p>

              <div
                class="relative h-56 rounded-2xl bg-white border border-slate-100 flex items-center justify-center cursor-crosshair"
                @click="setFocusPointFromEvent"
              >
                <OrbRenderer
                  :version="activeVersion"
                  :size="168"
                  :state="selectedTuningState"
                  :audio-reactive="false"
                  :tuning="activeVersionConfig.tuning"
                  :state-tuning="activeVersionConfig.state_tuning"
                />

                <button
                  v-for="(point, index) in focusPoints"
                  :key="`focus-${index}`"
                  type="button"
                  class="absolute h-6 w-6 -translate-x-1/2 -translate-y-1/2 rounded-full border-2 text-[10px] font-bold text-white shadow-sm"
                  :class="selectedFocusPointIndex === index ? 'bg-slate-900 border-white' : 'bg-slate-500/80 border-white/90'"
                  :style="{ left: `${point.x * 100}%`, top: `${point.y * 100}%` }"
                  @click.stop="selectedFocusPointIndex = index"
                >
                  {{ index + 1 }}
                </button>
              </div>
            </div>

            <div class="flex flex-wrap items-center gap-2 justify-end">
              <Button variant="outline" class="rounded-full" @click="saveActiveVersionAsSavedDefault">
                Definir atual como padrão salvo
              </Button>
              <Button
                variant="outline"
                class="rounded-full"
                :disabled="!activeVersionConfig.saved_default"
                @click="restoreActiveVersionFromSavedDefault"
              >
                Voltar para padrão salvo
              </Button>
              <Button variant="outline" class="rounded-full" @click="resetActiveVersion">
                Resetar para factory
              </Button>
            </div>

            <p v-if="activeSavedDefaultLabel" class="text-xs text-slate-500 text-right">
              Padrão salvo em: {{ activeSavedDefaultLabel }}
            </p>
          </CardContent>
        </Card>
      </section>
    </template>
  </main>
</template>
