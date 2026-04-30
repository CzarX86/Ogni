import { ref } from 'vue'
import { api } from '@/services/api'

export type OrbVersionId = 'classic' | 'premium' | 'rorschach'
export type OrbFineTuningState = 'idle' | 'listening' | 'thinking' | 'speaking' | 'success' | 'error'

export interface OrbFocusPoint {
  x: number
  y: number
}

export interface OrbStateTuning {
  color_hex: string
  motion_speed: number
  flow_direction: number
  warp: number
  threshold: number
  edge_softness: number
  response_intensity: number
  reaction_speed: number
  focus_points: OrbFocusPoint[]
  radial_speed: number
}

export interface OrbVersionTuning {
  scale: number
  brightness: number
  contrast: number
  saturation: number
  hue_rotate: number
  blur: number
  glow: number
  motion_speed: number
  flow_direction: number
  response_intensity: number
  reaction_speed: number
}

export interface OrbVersionSavedDefault {
  display_name: string
  tagline: string
  tuning: OrbVersionTuning
  state_tuning: Record<OrbFineTuningState, OrbStateTuning>
  saved_at?: string | null
}

export interface OrbVersionConfig {
  display_name: string
  tagline: string
  tuning: OrbVersionTuning
  state_tuning: Record<OrbFineTuningState, OrbStateTuning>
  saved_default?: OrbVersionSavedDefault | null
}

export interface OrbBrandingConfig {
  official_name: string
  official_version: OrbVersionId
  landing_version: OrbVersionId
  versions: Record<OrbVersionId, OrbVersionConfig>
  updated_at?: string | null
}

const ORB_VERSION_IDS: OrbVersionId[] = ['classic', 'premium', 'rorschach']
const ORB_FINE_TUNING_STATES: OrbFineTuningState[] = ['idle', 'listening', 'thinking', 'speaking', 'success', 'error']

const DEFAULT_TUNING: OrbVersionTuning = {
  scale: 1,
  brightness: 100,
  contrast: 100,
  saturation: 100,
  hue_rotate: 0,
  blur: 0,
  glow: 30,
  motion_speed: 1,
  flow_direction: 1,
  response_intensity: 1,
  reaction_speed: 1,
}

const cloneFocusPoints = (points: OrbFocusPoint[]) => points.map((point) => ({ ...point }))

const createBaseStateTuning = (): Record<OrbFineTuningState, OrbStateTuning> => ({
  idle: {
    color_hex: '#000000',
    motion_speed: 0.05,
    flow_direction: 1,
    warp: 0.45,
    threshold: 0.52,
    edge_softness: 0.06,
    response_intensity: 1,
    reaction_speed: 1,
    focus_points: [{ x: 0.5, y: 0.5 }],
    radial_speed: 0,
  },
  listening: {
    color_hex: '#000000',
    motion_speed: 0.1,
    flow_direction: 1,
    warp: 0.55,
    threshold: 0.5,
    edge_softness: 0.06,
    response_intensity: 1,
    reaction_speed: 1,
    focus_points: [{ x: 0.5, y: 0.5 }],
    radial_speed: 0,
  },
  thinking: {
    color_hex: '#000000',
    motion_speed: 0.14,
    flow_direction: 1,
    warp: 0.85,
    threshold: 0.53,
    edge_softness: 0.06,
    response_intensity: 1,
    reaction_speed: 1,
    focus_points: [{ x: 0.5, y: 0.5 }],
    radial_speed: 0,
  },
  speaking: {
    color_hex: '#000000',
    motion_speed: 0.12,
    flow_direction: 1,
    warp: 0.65,
    threshold: 0.5,
    edge_softness: 0.06,
    response_intensity: 1,
    reaction_speed: 1,
    focus_points: [{ x: 0.5, y: 0.5 }],
    radial_speed: 0,
  },
  success: {
    color_hex: '#0f7a2c',
    motion_speed: 0.06,
    flow_direction: 1,
    warp: 0.35,
    threshold: 0.48,
    edge_softness: 0.06,
    response_intensity: 1,
    reaction_speed: 1,
    focus_points: [{ x: 0.5, y: 0.5 }],
    radial_speed: 0,
  },
  error: {
    color_hex: '#a51616',
    motion_speed: 0.11,
    flow_direction: 1,
    warp: 0.75,
    threshold: 0.58,
    edge_softness: 0.06,
    response_intensity: 1,
    reaction_speed: 1,
    focus_points: [{ x: 0.5, y: 0.5 }],
    radial_speed: 0,
  },
})

const createStateTuning = (version: OrbVersionId): Record<OrbFineTuningState, OrbStateTuning> => {
  const base = createBaseStateTuning()
  if (version !== 'rorschach') return base

  return {
    idle: {
      ...base.idle,
      color_hex: '#080808',
      motion_speed: 0.02,
      threshold: 0.56,
    },
    listening: {
      ...base.listening,
      motion_speed: 0.12,
      warp: 0.75,
      threshold: 0.52,
      radial_speed: 0.5,
    },
    thinking: {
      ...base.thinking,
      color_hex: '#1a1a1a',
      motion_speed: 0.15,
      warp: 0.95,
      threshold: 0.58,
      radial_speed: 0.2,
    },
    speaking: {
      ...base.speaking,
      motion_speed: 0.14,
      flow_direction: -1,
      warp: 0.85,
      threshold: 0.53,
      radial_speed: 0.8,
    },
    success: {
      ...base.success,
      motion_speed: 0.05,
      warp: 0.4,
      threshold: 0.5,
    },
    error: {
      ...base.error,
      color_hex: '#8a0000',
      motion_speed: 0.2,
      warp: 1.2,
      threshold: 0.6,
      radial_speed: 2,
    },
  }
}

const DEFAULT_CONFIG: OrbBrandingConfig = {
  official_name: 'Rorschach',
  official_version: 'rorschach',
  landing_version: 'rorschach',
  versions: {
    classic: {
      display_name: 'Classic Neumorphic',
      tagline: 'Primeira geração orgânica.',
      tuning: { ...DEFAULT_TUNING, glow: 20 },
      state_tuning: createStateTuning('classic'),
      saved_default: null,
    },
    premium: {
      display_name: 'Premium Glass',
      tagline: 'Reflexos e fluidez de nova geração.',
      tuning: { ...DEFAULT_TUNING, glow: 28 },
      state_tuning: createStateTuning('premium'),
      saved_default: null,
    },
    rorschach: {
      display_name: 'Rorschach Fabric',
      tagline: 'Textura simbólica e identidade oficial.',
      tuning: { ...DEFAULT_TUNING, glow: 34 },
      state_tuning: createStateTuning('rorschach'),
      saved_default: null,
    },
  },
  updated_at: null,
}

const state = ref<OrbBrandingConfig>({
  official_name: DEFAULT_CONFIG.official_name,
  official_version: DEFAULT_CONFIG.official_version,
  landing_version: DEFAULT_CONFIG.landing_version,
  versions: {
    classic: {
      ...DEFAULT_CONFIG.versions.classic,
      tuning: { ...DEFAULT_CONFIG.versions.classic.tuning },
      state_tuning: createStateTuning('classic'),
      saved_default: null,
    },
    premium: {
      ...DEFAULT_CONFIG.versions.premium,
      tuning: { ...DEFAULT_CONFIG.versions.premium.tuning },
      state_tuning: createStateTuning('premium'),
      saved_default: null,
    },
    rorschach: {
      ...DEFAULT_CONFIG.versions.rorschach,
      tuning: { ...DEFAULT_CONFIG.versions.rorschach.tuning },
      state_tuning: createStateTuning('rorschach'),
      saved_default: null,
    },
  },
  updated_at: null,
})
const isLoaded = ref(false)

const clamp = (value: any, min: number, max: number, fallback: number) => {
  const parsed = Number(value)
  if (Number.isNaN(parsed)) return fallback
  return Math.max(min, Math.min(max, parsed))
}

const normalizeColorHex = (value: any, fallback: string) => {
  const raw = String(value || '').trim()
  if (/^#[0-9a-fA-F]{6}$/.test(raw)) return raw.toLowerCase()
  return fallback.toLowerCase()
}

const normalizeFocusPoints = (value: any, fallback: OrbFocusPoint[]) => {
  const source = Array.isArray(value) ? value : []
  const parsed = source
    .slice(0, 2)
    .map((point) => ({
      x: clamp(point?.x, 0, 1, 0.5),
      y: clamp(point?.y, 0, 1, 0.5),
    }))

  if (parsed.length > 0) return parsed
  return cloneFocusPoints(fallback)
}

const normalizeTuning = (sourceTuning: any, baseTuning: OrbVersionTuning): OrbVersionTuning => ({
  scale: clamp(sourceTuning?.scale, 0.6, 1.6, baseTuning.scale),
  brightness: clamp(sourceTuning?.brightness, 40, 180, baseTuning.brightness),
  contrast: clamp(sourceTuning?.contrast, 50, 180, baseTuning.contrast),
  saturation: clamp(sourceTuning?.saturation, 20, 220, baseTuning.saturation),
  hue_rotate: clamp(sourceTuning?.hue_rotate, -180, 180, baseTuning.hue_rotate),
  blur: clamp(sourceTuning?.blur, 0, 8, baseTuning.blur),
  glow: clamp(sourceTuning?.glow, 0, 100, baseTuning.glow),
  motion_speed: clamp(sourceTuning?.motion_speed, 0.2, 2.2, baseTuning.motion_speed),
  flow_direction: clamp(sourceTuning?.flow_direction, -1, 1, baseTuning.flow_direction),
  response_intensity: clamp(sourceTuning?.response_intensity, 0, 2, baseTuning.response_intensity),
  reaction_speed: clamp(sourceTuning?.reaction_speed, 0.4, 2, baseTuning.reaction_speed),
})

const normalizeStateTuning = (
  sourceStateTuning: any,
  baseStateTuning: Record<OrbFineTuningState, OrbStateTuning>,
): Record<OrbFineTuningState, OrbStateTuning> => {
  const normalized = {} as Record<OrbFineTuningState, OrbStateTuning>

  for (const stateId of ORB_FINE_TUNING_STATES) {
    const sourceState = sourceStateTuning?.[stateId] || {}
    const baseState = baseStateTuning[stateId]

    normalized[stateId] = {
      color_hex: normalizeColorHex(sourceState.color_hex, baseState.color_hex),
      motion_speed: clamp(sourceState.motion_speed, 0, 0.4, baseState.motion_speed),
      flow_direction: clamp(sourceState.flow_direction, -1, 1, baseState.flow_direction),
      warp: clamp(sourceState.warp, 0.1, 1.8, baseState.warp),
      threshold: clamp(sourceState.threshold, 0.35, 0.8, baseState.threshold),
      edge_softness: clamp(sourceState.edge_softness, 0.01, 0.2, baseState.edge_softness),
      response_intensity: clamp(sourceState.response_intensity, 0, 2, baseState.response_intensity),
      reaction_speed: clamp(sourceState.reaction_speed, 0.4, 2, baseState.reaction_speed),
      focus_points: normalizeFocusPoints(sourceState.focus_points, baseState.focus_points),
      radial_speed: clamp(sourceState.radial_speed, -3, 3, baseState.radial_speed),
    }
  }

  return normalized
}

const normalizeSavedDefault = (sourceSavedDefault: any, baseVersion: OrbVersionConfig): OrbVersionSavedDefault | null => {
  if (!sourceSavedDefault || typeof sourceSavedDefault !== 'object') return null

  return {
    display_name: String(sourceSavedDefault.display_name || baseVersion.display_name).slice(0, 48),
    tagline: String(sourceSavedDefault.tagline || baseVersion.tagline).slice(0, 120),
    tuning: normalizeTuning(sourceSavedDefault.tuning || {}, baseVersion.tuning),
    state_tuning: normalizeStateTuning(sourceSavedDefault.state_tuning || {}, baseVersion.state_tuning),
    saved_at: sourceSavedDefault.saved_at ? String(sourceSavedDefault.saved_at).slice(0, 80) : null,
  }
}

const normalize = (raw: any): OrbBrandingConfig => {
  const cfg = raw || {}
  const officialVersion: OrbVersionId = ORB_VERSION_IDS.includes(cfg.official_version) ? cfg.official_version : 'rorschach'
  const landingVersion: OrbVersionId = ORB_VERSION_IDS.includes(cfg.landing_version) ? cfg.landing_version : officialVersion

  const normalizedVersions = {} as Record<OrbVersionId, OrbVersionConfig>
  for (const version of ORB_VERSION_IDS) {
    const sourceVersion = cfg?.versions?.[version] || {}
    const base = DEFAULT_CONFIG.versions[version]

    normalizedVersions[version] = {
      display_name: String(sourceVersion.display_name || base.display_name).slice(0, 48),
      tagline: String(sourceVersion.tagline || base.tagline).slice(0, 120),
      tuning: normalizeTuning(sourceVersion.tuning || {}, base.tuning),
      state_tuning: normalizeStateTuning(sourceVersion.state_tuning || {}, base.state_tuning),
      saved_default: normalizeSavedDefault(sourceVersion.saved_default, base),
    }
  }

  return {
    official_name: String(cfg.official_name || DEFAULT_CONFIG.official_name).slice(0, 50),
    official_version: officialVersion,
    landing_version: landingVersion,
    versions: normalizedVersions,
    updated_at: cfg.updated_at || null,
  }
}

const fetchPublicOrbBranding = async () => {
  try {
    const data = await api.get('/ai/orb-config')
    state.value = normalize(data)
  } catch (err) {
    console.error('Failed to load public orb branding, using defaults:', err)
  } finally {
    isLoaded.value = true
  }
  return state.value
}

const fetchAdminOrbBranding = async () => {
  try {
    const data = await api.get('/admin/orb-config')
    state.value = normalize(data)
  } catch (err) {
    console.error('Failed to load admin orb branding, using defaults:', err)
  } finally {
    isLoaded.value = true
  }
  return state.value
}

const saveAdminOrbBranding = async (config: OrbBrandingConfig) => {
  const normalized = normalize(config)
  const data = await api.post('/admin/orb-config', normalized)
  state.value = normalize(data)
  isLoaded.value = true
  return state.value
}

const tuningToStyle = (tuning: OrbVersionTuning) => {
  const filter = [
    `brightness(${tuning.brightness}%)`,
    `contrast(${tuning.contrast}%)`,
    `saturate(${tuning.saturation}%)`,
    `hue-rotate(${tuning.hue_rotate}deg)`,
    `blur(${tuning.blur}px)`,
    `drop-shadow(0 0 ${Math.max(0, tuning.glow)}px rgba(15, 23, 42, 0.35))`,
  ].join(' ')

  return {
    transform: `scale(${tuning.scale})`,
    filter,
  }
}

export const useOrbBranding = () => {
  return {
    orbBranding: state,
    isOrbBrandingLoaded: isLoaded,
    defaultOrbBranding: DEFAULT_CONFIG,
    orbVersionIds: ORB_VERSION_IDS,
    orbFineTuningStates: ORB_FINE_TUNING_STATES,
    fetchPublicOrbBranding,
    fetchAdminOrbBranding,
    saveAdminOrbBranding,
    normalizeOrbBranding: normalize,
    tuningToStyle,
  }
}
