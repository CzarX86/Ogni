<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import Badge from '@/components/ui/badge.vue'
import { 
  Palette, 
  Type, 
  Square, 
  Ruler, 
  Sparkles, 
  AlertTriangle, 
  CheckCircle2, 
  XCircle,
  BarChart3,
  Layers,
  Eye,
  Code2,
  RefreshCcw,
  TrendingUp,
  Wrench,
  FileText,
  Clock
} from 'lucide-vue-next'
import { 
  scanCodebase, 
  getLatestScan, 
  getTrends, 
  getTrendSummary,
  type ScanResult,
  type TrendData 
} from '@/services/designSystemScanner'

// Design System Tokens (Original Spec)
const designSystemSpec = {
  colors: {
    paper: '#FDF6E3',
    paperDarker: '#F5EED9',
    iosText: '#1C1C1E',
    muted: '#64748B',
  },
  radius: {
    default: '1.25rem',
    card: '2rem',
    large: '2.5rem',
  },
  typography: {
    fontFamily: '"SF Pro Display", "Inter", system-ui, sans-serif',
    weights: {
      header: 'Bold/Black',
      body: 'Medium',
      micro: 'Black',
    },
  },
  spacing: {
    cardPadding: 'p-6 or p-8',
    gridGap: 'gap-6 or gap-8',
    controlHeight: '2.75rem (44px)',
  },
}

// Dynamic scan data
const scanResult = ref<ScanResult | null>(null)
const trends = ref<TrendData[]>([])
const trendSummary = ref<{ change: number; direction: 'up' | 'down' | 'stable' } | null>(null)
const isScanning = ref(false)
const lastScanDate = ref<Date | null>(null)

// Discovered deviations from codebase analysis (fallback)
const deviations = ref({
  colors: [
    { 
      file: 'PsychologistDashboard.vue', 
      type: 'Hardcoded status colors', 
      values: ['#10b981', '#f59e0b', '#f87171', '#059669', '#94a3b8'],
      severity: 'high',
      count: 7
    },
    { 
      file: 'TimelineWidget.vue', 
      type: 'Custom timeline palette (30+ colors)', 
      values: ['#edf4e9', '#e7decd', '#f7ecd7', '#e8f2e4', '#fdf1dd'],
      severity: 'critical',
      count: 32
    },
    { 
      file: 'NeumorphicBento.vue', 
      type: 'Wrong neumorphic base (cool gray instead of warm)', 
      values: ['#f0f0f3', '#aeaec0', '#ffffff'],
      severity: 'high',
      count: 4
    },
    { 
      file: 'LandingPage.vue', 
      type: 'Custom gradients', 
      values: ['#f4e7d0', '#ead9bd', '#14181b', '#090b0d'],
      severity: 'medium',
      count: 10
    },
    { 
      file: 'Docs.vue', 
      type: 'Wrong page background', 
      values: ['#FDFCF9'],
      severity: 'low',
      count: 1
    },
  ],
  radius: [
    { 
      file: 'components/ui/button/index.ts', 
      type: 'Button uses rounded-md (6px)', 
      values: ['rounded-md'],
      severity: 'high',
      count: 1
    },
    { 
      file: 'Multiple views', 
      type: 'rounded-lg usage (8px)', 
      values: ['rounded-lg'],
      severity: 'medium',
      count: 25
    },
    { 
      file: 'Multiple views', 
      type: 'rounded-md usage (6px)', 
      values: ['rounded-md'],
      severity: 'medium',
      count: 10
    },
  ],
  typography: [
    { 
      file: 'Multiple views', 
      type: 'Custom text sizes', 
      values: ['text-[10px]', 'text-[11px]', 'text-[13px]', 'text-[14px]'],
      severity: 'medium',
      count: 90
    },
    { 
      file: 'components/ui/button/index.ts', 
      type: 'Button font-weight should be bold/black', 
      values: ['font-medium'],
      severity: 'low',
      count: 1
    },
  ],
  spacing: [
    { 
      file: 'components/ui/input/Input.vue', 
      type: 'Input height h-11 instead of h-12', 
      values: ['h-11'],
      severity: 'medium',
      count: 1
    },
    { 
      file: 'Multiple views', 
      type: 'Inconsistent control heights', 
      values: ['h-10', 'h-11', 'h-12', 'h-14', 'h-16'],
      severity: 'low',
      count: 230
    },
  ],
})

const complianceScores = ref({
  colors: 75,
  radius: 90,
  shadows: 70,
  typography: 85,
  spacing: 90,
  animations: 80,
  overall: 82,
})

const activeTab = ref<'overview' | 'colors' | 'typography' | 'shapes' | 'spacing' | 'fixplan'>('overview')

const severityColor = (severity: string) => {
  switch (severity) {
    case 'critical': return 'bg-red-500 text-white'
    case 'high': return 'bg-orange-500 text-white'
    case 'medium': return 'bg-amber-400 text-amber-900'
    case 'low': return 'bg-blue-400 text-blue-900'
    default: return 'bg-slate-200 text-slate-700'
  }
}

const totalDeviations = computed(() => {
  if (scanResult.value) return scanResult.value.stats.totalDeviations
  return [...deviations.value.colors, ...deviations.value.radius, ...deviations.value.typography, ...deviations.value.spacing]
    .reduce((sum, d) => sum + d.count, 0)
})

const criticalIssues = computed(() => {
  if (scanResult.value) return scanResult.value.stats.criticalIssues
  return [...deviations.value.colors, ...deviations.value.radius, ...deviations.value.typography, ...deviations.value.spacing]
    .filter(d => d.severity === 'critical' || d.severity === 'high').length
})

// Fix Plan data
const fixPlan = ref([
  {
    priority: 1,
    severity: 'critical',
    title: 'Create Semantic Color Tokens',
    description: 'Add design tokens for status colors to replace hardcoded values',
    files: ['style.css', 'TimelineWidget.vue', 'PsychologistDashboard.vue'],
    changes: [
      { file: 'style.css', type: 'add', code: '--color-status-confirmed: #10b981;' },
      { file: 'style.css', type: 'add', code: '--color-status-pending: #f59e0b;' },
      { file: 'style.css', type: 'add', code: '--color-status-canceled: #f87171;' },
      { file: 'style.css', type: 'add', code: '--color-status-paid: #059669;' },
    ],
    estimatedEffort: '2-3 hours',
  },
  {
    priority: 2,
    severity: 'high',
    title: 'Fix Button Component Radius',
    description: 'Update button from rounded-md (6px) to rounded-xl (12px) minimum',
    files: ['components/ui/button/index.ts'],
    changes: [
      { file: 'components/ui/button/index.ts', type: 'replace', code: 'rounded-md → rounded-xl' },
    ],
    estimatedEffort: '30 minutes',
  },
  {
    priority: 3,
    severity: 'medium',
    title: 'Fix Input Component Height',
    description: 'Standardize input height from h-11 (44px) to h-12 (48px)',
    files: ['components/ui/input/Input.vue'],
    changes: [
      { file: 'components/ui/input/Input.vue', type: 'replace', code: 'h-11 → h-12' },
    ],
    estimatedEffort: '30 minutes',
  },
  {
    priority: 4,
    severity: 'medium',
    title: 'Standardize Typography Scale',
    description: 'Map custom text sizes to standard Tailwind scale',
    files: ['Multiple views (90+ instances)'],
    changes: [
      { file: 'Various', type: 'replace', code: 'text-[10px] → text-xs + tracking-widest' },
      { file: 'Various', type: 'replace', code: 'text-[11px] → text-xs' },
      { file: 'Various', type: 'replace', code: 'text-[13px], text-[14px] → text-sm' },
    ],
    estimatedEffort: '3-4 hours',
  },
])

// Scan function
async function runScan() {
  isScanning.value = true
  try {
    const result = await scanCodebase()
    scanResult.value = result
    complianceScores.value = result.complianceScores
    lastScanDate.value = new Date(result.timestamp)
    trends.value = getTrends()
    trendSummary.value = getTrendSummary()
  } catch (error) {
    console.error('Scan failed:', error)
  } finally {
    isScanning.value = false
  }
}

onMounted(() => {
  // Load existing scan data
  const latest = getLatestScan()
  if (latest) {
    scanResult.value = latest
    complianceScores.value = latest.complianceScores
    lastScanDate.value = new Date(latest.timestamp)
  }
  trends.value = getTrends()
  trendSummary.value = getTrendSummary()
})
</script>

<template>
  <div class="app-page">
    <!-- Header -->
    <header class="app-header animate-fade-in-up">
      <div>
        <h1 class="app-title flex items-center gap-3">
          <Palette class="w-7 h-7 text-slate-700" />
          Design System Auditor
        </h1>
        <p class="app-subtitle mt-2">
          Monitor compliance and detect deviations from the design system
        </p>
      </div>
      <div class="flex items-center gap-3">
        <Button variant="neu" class="rounded-full" @click="$router.push('/admin/overview')">
          ← Back to Admin
        </Button>
        <Button variant="neu" class="rounded-full" @click="runScan" :disabled="isScanning">
          <RefreshCcw class="w-4 h-4 mr-2" :class="{ 'animate-spin': isScanning }" />
          {{ isScanning ? 'Scanning...' : 'Refresh Analysis' }}
        </Button>
      </div>
    </header>

    <!-- Compliance Scorecard -->
    <Card class="rounded-[2rem] border-none shadow-sm neu-card animate-fade-in-up delay-75">
      <CardHeader>
        <CardTitle class="text-xl flex items-center gap-2">
          <BarChart3 class="w-5 h-5 text-slate-700" />
          Compliance Scorecard
        </CardTitle>
        <CardDescription>Overall design system adherence across the codebase</CardDescription>
      </CardHeader>
      <CardContent>
        <div class="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-7 gap-4">
          <div class="text-center p-4 rounded-2xl bg-slate-50">
            <div class="text-3xl font-black text-slate-900">{{ complianceScores.overall }}%</div>
            <div class="text-[10px] font-black uppercase tracking-widest text-slate-500 mt-1">Overall</div>
          </div>
          <div class="text-center p-4 rounded-2xl bg-slate-50">
            <div class="text-3xl font-black" :class="complianceScores.colors >= 80 ? 'text-emerald-600' : 'text-amber-600'">
              {{ complianceScores.colors }}%
            </div>
            <div class="text-[10px] font-black uppercase tracking-widest text-slate-500 mt-1">Colors</div>
          </div>
          <div class="text-center p-4 rounded-2xl bg-slate-50">
            <div class="text-3xl font-black text-emerald-600">{{ complianceScores.radius }}%</div>
            <div class="text-[10px] font-black uppercase tracking-widest text-slate-500 mt-1">Radius</div>
          </div>
          <div class="text-center p-4 rounded-2xl bg-slate-50">
            <div class="text-3xl font-black" :class="complianceScores.shadows >= 80 ? 'text-emerald-600' : 'text-amber-600'">
              {{ complianceScores.shadows }}%
            </div>
            <div class="text-[10px] font-black uppercase tracking-widest text-slate-500 mt-1">Shadows</div>
          </div>
          <div class="text-center p-4 rounded-2xl bg-slate-50">
            <div class="text-3xl font-black text-emerald-600">{{ complianceScores.typography }}%</div>
            <div class="text-[10px] font-black uppercase tracking-widest text-slate-500 mt-1">Typography</div>
          </div>
          <div class="text-center p-4 rounded-2xl bg-slate-50">
            <div class="text-3xl font-black text-emerald-600">{{ complianceScores.spacing }}%</div>
            <div class="text-[10px] font-black uppercase tracking-widest text-slate-500 mt-1">Spacing</div>
          </div>
          <div class="text-center p-4 rounded-2xl bg-slate-50">
            <div class="text-3xl font-black text-emerald-600">{{ complianceScores.animations }}%</div>
            <div class="text-[10px] font-black uppercase tracking-widest text-slate-500 mt-1">Animations</div>
          </div>
        </div>

        <!-- Last Scan Info -->
        <div v-if="lastScanDate" class="mt-4 p-4 rounded-2xl bg-slate-50 border border-slate-100 flex items-center justify-between">
          <div class="flex items-center gap-2">
            <Clock class="w-4 h-4 text-slate-500" />
            <span class="text-xs text-slate-600">Last scan: {{ lastScanDate.toLocaleString('pt-BR') }}</span>
          </div>
          <div class="flex items-center gap-2">
            <span class="text-xs text-slate-500">Auto-saved to local storage</span>
          </div>
        </div>

        <!-- Quick Stats -->
        <div class="grid md:grid-cols-3 gap-4 mt-6">
          <div class="p-5 rounded-2xl bg-emerald-50/60 border border-emerald-100">
            <div class="flex items-center gap-2 mb-2">
              <CheckCircle2 class="w-5 h-5 text-emerald-600" />
              <span class="text-sm font-bold text-emerald-900">What's Working Well</span>
            </div>
            <ul class="text-xs text-emerald-800 space-y-1">
              <li>✓ Border radius system ({{ complianceScores.radius }}% compliant)</li>
              <li>✓ Typography weights & tracking</li>
              <li>✓ Spacing & density patterns</li>
            </ul>
          </div>
          <div class="p-5 rounded-2xl bg-amber-50/60 border border-amber-100">
            <div class="flex items-center gap-2 mb-2">
              <AlertTriangle class="w-5 h-5 text-amber-600" />
              <span class="text-sm font-bold text-amber-900">Needs Attention</span>
            </div>
            <ul class="text-xs text-amber-800 space-y-1">
              <li>✗ {{ totalDeviations }} total deviations found</li>
              <li>✗ {{ criticalIssues }} critical/high severity issues</li>
              <li>✗ 50+ hardcoded colors need tokens</li>
            </ul>
          </div>
          <div class="p-5 rounded-2xl bg-slate-50 border border-slate-100">
            <div class="flex items-center gap-2 mb-2">
              <Layers class="w-5 h-5 text-slate-700" />
              <span class="text-sm font-bold text-slate-900">Scan Stats</span>
            </div>
            <ul class="text-xs text-slate-600 space-y-1">
              <li v-if="scanResult">• {{ scanResult.stats.totalFiles }} files scanned</li>
              <li v-else>• 153 files in codebase</li>
              <li v-if="scanResult">• Last scan: {{ new Date(scanResult.timestamp).toLocaleDateString() }}</li>
              <li v-else>• Scan data loaded from storage</li>
            </ul>
          </div>
        </div>
      </CardContent>
    </Card>

    <!-- Tab Navigation -->
    <div class="app-tabs-bar animate-fade-in-up delay-100">
      <button
        @click="activeTab = 'overview'"
        :class="['px-6 py-2.5 rounded-xl text-sm font-bold transition-all whitespace-nowrap',
          activeTab === 'overview' ? 'bg-slate-900 text-white shadow-xl scale-105' : 'text-slate-500 hover:text-slate-800 hover:bg-white/40']"
      >
        <Eye class="w-4 h-4 mr-2 inline" />
        Overview
      </button>
      <button
        @click="activeTab = 'fixplan'"
        :class="['px-6 py-2.5 rounded-xl text-sm font-bold transition-all whitespace-nowrap',
          activeTab === 'fixplan' ? 'bg-slate-900 text-white shadow-xl scale-105' : 'text-slate-500 hover:text-slate-800 hover:bg-white/40']"
      >
        <Wrench class="w-4 h-4 mr-2 inline" />
        Fix Plan
      </button>
      <button
        @click="activeTab = 'colors'"
        :class="['px-6 py-2.5 rounded-xl text-sm font-bold transition-all whitespace-nowrap',
          activeTab === 'colors' ? 'bg-slate-900 text-white shadow-xl scale-105' : 'text-slate-500 hover:text-slate-800 hover:bg-white/40']"
      >
        <Palette class="w-4 h-4 mr-2 inline" />
        Colors
      </button>
      <button
        @click="activeTab = 'typography'"
        :class="['px-6 py-2.5 rounded-xl text-sm font-bold transition-all whitespace-nowrap',
          activeTab === 'typography' ? 'bg-slate-900 text-white shadow-xl scale-105' : 'text-slate-500 hover:text-slate-800 hover:bg-white/40']"
      >
        <Type class="w-4 h-4 mr-2 inline" />
        Typography
      </button>
      <button
        @click="activeTab = 'shapes'"
        :class="['px-6 py-2.5 rounded-xl text-sm font-bold transition-all whitespace-nowrap',
          activeTab === 'shapes' ? 'bg-slate-900 text-white shadow-xl scale-105' : 'text-slate-500 hover:text-slate-800 hover:bg-white/40']"
      >
        <Square class="w-4 h-4 mr-2 inline" />
        Shapes & Radius
      </button>
      <button
        @click="activeTab = 'spacing'"
        :class="['px-6 py-2.5 rounded-xl text-sm font-bold transition-all whitespace-nowrap',
          activeTab === 'spacing' ? 'bg-slate-900 text-white shadow-xl scale-105' : 'text-slate-500 hover:text-slate-800 hover:bg-white/40']"
      >
        <Ruler class="w-4 h-4 mr-2 inline" />
        Spacing
      </button>
    </div>

    <!-- Overview Tab -->
    <Card v-if="activeTab === 'overview'" class="rounded-[2rem] border-none shadow-sm neu-card animate-fade-in-up delay-150">
      <CardHeader>
        <CardTitle class="text-xl flex items-center gap-2">
          <Sparkles class="w-5 h-5 text-slate-700" />
          Design System Evolution Summary
        </CardTitle>
        <CardDescription>Comparison between original spec (2024) and current implementation (2026)</CardDescription>
      </CardHeader>
      <CardContent class="space-y-6">
        <!-- Original Design System -->
        <div class="p-6 rounded-2xl bg-gradient-to-br from-emerald-50/80 to-paper border border-emerald-100">
          <h3 class="text-lg font-black text-slate-900 mb-4 flex items-center gap-2">
            <CheckCircle2 class="w-5 h-5 text-emerald-600" />
            Original "Warm Paper" Vision (2024)
          </h3>
          <div class="grid md:grid-cols-2 gap-6">
            <div>
              <h4 class="text-[10px] font-black uppercase tracking-widest text-slate-500 mb-3">Core Principles</h4>
              <ul class="space-y-2 text-sm text-slate-700">
                <li class="flex items-start gap-2">
                  <span class="text-emerald-600 mt-0.5">✓</span>
                  <span><strong>Warm background:</strong> #FDF6E3 (psychology-friendly)</span>
                </li>
                <li class="flex items-start gap-2">
                  <span class="text-emerald-600 mt-0.5">✓</span>
                  <span><strong>Large radius:</strong> 1.25rem default, 2-2.5rem for cards</span>
                </li>
                <li class="flex items-start gap-2">
                  <span class="text-emerald-600 mt-0.5">✓</span>
                  <span><strong>Neumorphic depth:</strong> Soft extrusion with warm shadows</span>
                </li>
                <li class="flex items-start gap-2">
                  <span class="text-emerald-600 mt-0.5">✓</span>
                  <span><strong>Glassmorphism:</strong> Backdrop blur for floating elements</span>
                </li>
              </ul>
            </div>
            <div>
              <h4 class="text-[10px] font-black uppercase tracking-widest text-slate-500 mb-3">Typography</h4>
              <ul class="space-y-2 text-sm text-slate-700">
                <li class="flex items-start gap-2">
                  <span class="text-emerald-600 mt-0.5">✓</span>
                  <span><strong>Font:</strong> SF Pro Display / Inter</span>
                </li>
                <li class="flex items-start gap-2">
                  <span class="text-emerald-600 mt-0.5">✓</span>
                  <span><strong>Headers:</strong> Bold/Black with tracking-tight</span>
                </li>
                <li class="flex items-start gap-2">
                  <span class="text-emerald-600 mt-0.5">✓</span>
                  <span><strong>Micro-labels:</strong> 10px, Black, uppercase, tracking-widest</span>
                </li>
              </ul>
            </div>
          </div>
        </div>

        <!-- Current State -->
        <div class="p-6 rounded-2xl bg-gradient-to-br from-amber-50/80 to-paper border border-amber-100">
          <h3 class="text-lg font-black text-slate-900 mb-4 flex items-center gap-2">
            <AlertTriangle class="w-5 h-5 text-amber-600" />
            Current State & Deviations (2026)
          </h3>
          <div class="space-y-4">
            <div class="p-4 rounded-xl bg-white/60 border border-amber-100">
              <div class="flex items-center justify-between mb-2">
                <span class="text-sm font-bold text-slate-900">Color Drift</span>
                <Badge :class="severityColor('critical')">Critical</Badge>
              </div>
              <p class="text-xs text-slate-600">50+ hardcoded colors found. TimelineWidget has 30+ custom colors. NeumorphicBento uses cool gray instead of warm brown.</p>
            </div>
            <div class="p-4 rounded-xl bg-white/60 border border-amber-100">
              <div class="flex items-center justify-between mb-2">
                <span class="text-sm font-bold text-slate-900">Radius Inconsistency</span>
                <Badge :class="severityColor('high')">High</Badge>
              </div>
              <p class="text-xs text-slate-600">Button component uses rounded-md (6px) instead of rounded-xl minimum. 35+ instances of rounded-md/lg found.</p>
            </div>
            <div class="p-4 rounded-xl bg-white/60 border border-amber-100">
              <div class="flex items-center justify-between mb-2">
                <span class="text-sm font-bold text-slate-900">Typography Scale Drift</span>
                <Badge :class="severityColor('medium')">Medium</Badge>
              </div>
              <p class="text-xs text-slate-600">90+ instances of custom text sizes (text-[10px], text-[11px], etc.) instead of standard scale.</p>
            </div>
            <div class="p-4 rounded-xl bg-white/60 border border-amber-100">
              <div class="flex items-center justify-between mb-2">
                <span class="text-sm font-bold text-slate-900">Spacing Inconsistency</span>
                <Badge :class="severityColor('low')">Low</Badge>
              </div>
              <p class="text-xs text-slate-600">Control heights vary (h-10 to h-16). Input uses h-11, spec says h-12 (48px).</p>
            </div>
          </div>
        </div>

        <!-- Recommendations -->
        <div class="p-6 rounded-2xl bg-gradient-to-br from-slate-50/80 to-paper border border-slate-100">
          <h3 class="text-lg font-black text-slate-900 mb-4 flex items-center gap-2">
            <Code2 class="w-5 h-5 text-slate-700" />
            Recommended Actions
          </h3>
          <div class="grid md:grid-cols-2 gap-4">
            <div class="p-4 rounded-xl bg-white/60 border border-slate-200">
              <div class="flex items-center gap-2 mb-2">
                <div class="w-6 h-6 rounded-full bg-red-500 text-white flex items-center justify-center text-xs font-black">1</div>
                <span class="text-sm font-bold text-slate-900">Critical: Color Tokens</span>
              </div>
              <p class="text-xs text-slate-600">Create semantic tokens for status colors and migrate hardcoded values</p>
            </div>
            <div class="p-4 rounded-xl bg-white/60 border border-slate-200">
              <div class="flex items-center gap-2 mb-2">
                <div class="w-6 h-6 rounded-full bg-orange-500 text-white flex items-center justify-center text-xs font-black">2</div>
                <span class="text-sm font-bold text-slate-900">High: Button Radius</span>
              </div>
              <p class="text-xs text-slate-600">Update button component from rounded-md to rounded-xl minimum</p>
            </div>
            <div class="p-4 rounded-xl bg-white/60 border border-slate-200">
              <div class="flex items-center gap-2 mb-2">
                <div class="w-6 h-6 rounded-full bg-amber-400 text-amber-900 flex items-center justify-center text-xs font-black">3</div>
                <span class="text-sm font-bold text-slate-900">Medium: Typography Scale</span>
              </div>
              <p class="text-xs text-slate-600">Map custom text sizes to standard scale with appropriate tracking</p>
            </div>
            <div class="p-4 rounded-xl bg-white/60 border border-slate-200">
              <div class="flex items-center gap-2 mb-2">
                <div class="w-6 h-6 rounded-full bg-blue-400 text-blue-900 flex items-center justify-center text-xs font-black">4</div>
                <span class="text-sm font-bold text-slate-900">Low: Control Heights</span>
              </div>
              <p class="text-xs text-slate-600">Standardize on h-12 (48px) as primary control height</p>
            </div>
          </div>
        </div>
      </CardContent>
    </Card>

    <!-- Fix Plan Tab -->
    <Card v-if="activeTab === 'fixplan'" class="rounded-[2rem] border-none shadow-sm neu-card animate-fade-in-up delay-150">
      <CardHeader>
        <CardTitle class="text-xl flex items-center gap-2">
          <Wrench class="w-5 h-5 text-slate-700" />
          Fix Plan - Step by Step
        </CardTitle>
        <CardDescription>Priority-ordered action items with specific code changes</CardDescription>
      </CardHeader>
      <CardContent class="space-y-6">
        <!-- Trend Summary -->
        <div class="p-5 rounded-2xl bg-gradient-to-br from-emerald-50/80 to-paper border border-emerald-100">
          <div class="flex items-center justify-between mb-3">
            <h3 class="text-sm font-black text-slate-900 flex items-center gap-2">
              <TrendingUp class="w-4 h-4 text-emerald-600" />
              Compliance Trend
            </h3>
            <div v-if="trendSummary" class="flex items-center gap-2">
              <TrendingUp :class="['w-5 h-5', trendSummary.direction === 'up' ? 'text-emerald-600' : trendSummary.direction === 'down' ? 'text-red-500' : 'text-slate-400']" />
              <span :class="['text-sm font-bold', trendSummary.direction === 'up' ? 'text-emerald-600' : trendSummary.direction === 'down' ? 'text-red-500' : 'text-slate-500']">
                {{ trendSummary.change }}% {{ trendSummary.direction === 'up' ? 'improvement' : trendSummary.direction === 'down' ? 'decline' : 'stable' }}
              </span>
            </div>
          </div>
          <div v-if="trends.length > 0" class="h-32 flex items-end gap-2">
            <div v-for="(trend, idx) in trends.slice(-7)" :key="idx" 
                 class="flex-1 bg-emerald-500 rounded-t-lg transition-all hover:bg-emerald-600"
                 :style="{ height: `${trend.overall}%` }"
                 :title="`Overall: ${trend.overall}%`">
            </div>
          </div>
          <div v-else class="text-sm text-slate-500 text-center py-8">
            <Clock class="w-8 h-8 mx-auto mb-2 opacity-50" />
            <p>No trend data yet. Run a scan to start tracking.</p>
          </div>
        </div>

        <!-- Fix Priority List -->
        <div class="space-y-4">
          <div v-for="(item, idx) in fixPlan" :key="idx"
               class="p-6 rounded-2xl border bg-white/60 hover:bg-white transition-all">
            <div class="flex items-start justify-between gap-4 mb-4">
              <div class="flex items-center gap-3">
                <div :class="['w-10 h-10 rounded-full flex items-center justify-center text-white font-black text-sm',
                  item.severity === 'critical' ? 'bg-red-500' : item.severity === 'high' ? 'bg-orange-500' : 'bg-amber-400']">
                  {{ item.priority }}
                </div>
                <div>
                  <h4 class="text-base font-bold text-slate-900">{{ item.title }}</h4>
                  <p class="text-xs text-slate-600 mt-1">{{ item.description }}</p>
                </div>
              </div>
              <div class="text-right">
                <Badge :class="severityColor(item.severity)">{{ item.severity }}</Badge>
                <div class="text-xs text-slate-500 mt-2 flex items-center gap-1 justify-end">
                  <Clock class="w-3 h-3" />
                  {{ item.estimatedEffort }}
                </div>
              </div>
            </div>

            <!-- Files to Change -->
            <div class="mb-4">
              <div class="text-[10px] font-black uppercase tracking-widest text-slate-500 mb-2">Files to Modify</div>
              <div class="flex flex-wrap gap-2">
                <span v-for="(file, fIdx) in item.files" :key="fIdx"
                      class="px-3 py-1.5 rounded-full bg-slate-100 text-xs font-medium text-slate-700 border border-slate-200">
                  {{ file }}
                </span>
              </div>
            </div>

            <!-- Code Changes -->
            <div>
              <div class="text-[10px] font-black uppercase tracking-widest text-slate-500 mb-2">Specific Changes</div>
              <div class="space-y-2">
                <div v-for="(change, cIdx) in item.changes" :key="cIdx"
                     class="p-3 rounded-xl bg-slate-50 border border-slate-200 font-mono text-xs">
                  <span :class="change.type === 'add' ? 'text-emerald-600' : 'text-amber-600'">
                    {{ change.type === 'add' ? '+' : change.type === 'replace' ? '↔' : '-' }}
                  </span>
                  <span class="text-slate-700 ml-2">{{ change.code }}</span>
                  <span class="text-slate-400 ml-2">in {{ change.file }}</span>
                </div>
              </div>
            </div>
          </div>
        </div>

        <!-- Quick Actions -->
        <div class="p-5 rounded-2xl bg-slate-50 border border-slate-100">
          <div class="flex items-center justify-between">
            <div>
              <h4 class="text-sm font-bold text-slate-900">Ready to Start?</h4>
              <p class="text-xs text-slate-600 mt-1">Begin with Priority 1 - Create Semantic Color Tokens</p>
            </div>
            <Button variant="neu" class="rounded-full" @click="activeTab = 'colors'">
              <FileText class="w-4 h-4 mr-2" />
              View Color Analysis
            </Button>
          </div>
        </div>
      </CardContent>
    </Card>

    <!-- Colors Tab -->
    <Card v-if="activeTab === 'colors'" class="rounded-[2rem] border-none shadow-sm neu-card animate-fade-in-up delay-150">
      <CardHeader>
        <CardTitle class="text-xl flex items-center gap-2">
          <Palette class="w-5 h-5 text-slate-700" />
          Color Palette Analysis
        </CardTitle>
        <CardDescription>Original spec vs. discovered deviations</CardDescription>
      </CardHeader>
      <CardContent class="space-y-6">
        <!-- Original Palette -->
        <div>
          <h3 class="text-sm font-black text-slate-900 mb-3 flex items-center gap-2">
            <CheckCircle2 class="w-4 h-4 text-emerald-600" />
            Original "Warm Paper" Palette (Spec)
          </h3>
          <div class="grid grid-cols-2 md:grid-cols-4 gap-4">
            <div class="rounded-2xl overflow-hidden border border-slate-200 shadow-sm">
              <div class="h-24" :style="{ backgroundColor: designSystemSpec.colors.paper }"></div>
              <div class="p-3 bg-white">
                <div class="text-xs font-bold text-slate-900">Paper</div>
                <div class="text-[10px] text-slate-500 font-mono">{{ designSystemSpec.colors.paper }}</div>
                <div class="text-[9px] text-slate-400 mt-1">Primary Background</div>
              </div>
            </div>
            <div class="rounded-2xl overflow-hidden border border-slate-200 shadow-sm">
              <div class="h-24" :style="{ backgroundColor: designSystemSpec.colors.paperDarker }"></div>
              <div class="p-3 bg-white">
                <div class="text-xs font-bold text-slate-900">Paper Dark</div>
                <div class="text-[10px] text-slate-500 font-mono">{{ designSystemSpec.colors.paperDarker }}</div>
                <div class="text-[9px] text-slate-400 mt-1">Subtle Sections</div>
              </div>
            </div>
            <div class="rounded-2xl overflow-hidden border border-slate-200 shadow-sm">
              <div class="h-24" :style="{ backgroundColor: designSystemSpec.colors.iosText }"></div>
              <div class="p-3 bg-white">
                <div class="text-xs font-bold text-slate-900">iOS Text</div>
                <div class="text-[10px] text-slate-500 font-mono">{{ designSystemSpec.colors.iosText }}</div>
                <div class="text-[9px] text-slate-400 mt-1">Primary Text</div>
              </div>
            </div>
            <div class="rounded-2xl overflow-hidden border border-slate-200 shadow-sm">
              <div class="h-24" :style="{ backgroundColor: designSystemSpec.colors.muted }"></div>
              <div class="p-3 bg-white">
                <div class="text-xs font-bold text-slate-900">Muted</div>
                <div class="text-[10px] text-slate-500 font-mono">{{ designSystemSpec.colors.muted }}</div>
                <div class="text-[9px] text-slate-400 mt-1">Secondary Text</div>
              </div>
            </div>
          </div>
        </div>

        <!-- Deviations -->
        <div>
          <h3 class="text-sm font-black text-slate-900 mb-3 flex items-center gap-2">
            <XCircle class="w-4 h-4 text-red-500" />
            Hardcoded Colors Found (Deviations)
          </h3>
          <div class="space-y-3">
            <div v-for="(deviation, idx) in deviations.colors" :key="idx" 
                 class="p-4 rounded-xl border bg-white/60 hover:bg-white transition-all">
              <div class="flex items-start justify-between gap-4 mb-3">
                <div>
                  <div class="flex items-center gap-2 mb-1">
                    <span class="text-sm font-bold text-slate-900">{{ deviation.file }}</span>
                    <Badge :class="severityColor(deviation.severity)">{{ deviation.severity }}</Badge>
                  </div>
                  <div class="text-xs text-slate-600">{{ deviation.type }}</div>
                </div>
                <div class="text-right">
                  <div class="text-2xl font-black text-slate-900">{{ deviation.count }}</div>
                  <div class="text-[9px] text-slate-500 uppercase tracking-widest">Instances</div>
                </div>
              </div>
              <div class="flex flex-wrap gap-2">
                <div v-for="(color, cIdx) in deviation.values" :key="cIdx"
                     class="flex items-center gap-2 px-3 py-1.5 rounded-full border bg-white shadow-sm">
                  <div class="w-4 h-4 rounded-full border border-slate-200" :style="{ backgroundColor: color }"></div>
                  <span class="text-xs font-mono text-slate-700">{{ color }}</span>
                </div>
              </div>
            </div>
          </div>
        </div>

        <!-- Recommendations -->
        <div class="p-5 rounded-2xl bg-emerald-50/60 border border-emerald-100">
          <h4 class="text-sm font-black text-emerald-900 mb-3">Recommended Color Tokens to Add</h4>
          <div class="grid md:grid-cols-2 gap-3">
            <div class="p-3 rounded-xl bg-white/80 border border-emerald-100">
              <div class="flex items-center gap-2 mb-2">
                <div class="w-5 h-5 rounded-lg" style="background-color: #10b981"></div>
                <span class="text-xs font-bold text-slate-900">--color-status-confirmed</span>
              </div>
              <div class="text-[10px] text-slate-500 font-mono">#10b981 (emerald-500)</div>
            </div>
            <div class="p-3 rounded-xl bg-white/80 border border-emerald-100">
              <div class="flex items-center gap-2 mb-2">
                <div class="w-5 h-5 rounded-lg" style="background-color: #f59e0b"></div>
                <span class="text-xs font-bold text-slate-900">--color-status-pending</span>
              </div>
              <div class="text-[10px] text-slate-500 font-mono">#f59e0b (amber-500)</div>
            </div>
            <div class="p-3 rounded-xl bg-white/80 border border-emerald-100">
              <div class="flex items-center gap-2 mb-2">
                <div class="w-5 h-5 rounded-lg" style="background-color: #f87171"></div>
                <span class="text-xs font-bold text-slate-900">--color-status-canceled</span>
              </div>
              <div class="text-[10px] text-slate-500 font-mono">#f87171 (red-400)</div>
            </div>
            <div class="p-3 rounded-xl bg-white/80 border border-emerald-100">
              <div class="flex items-center gap-2 mb-2">
                <div class="w-5 h-5 rounded-lg" style="background-color: #059669"></div>
                <span class="text-xs font-bold text-slate-900">--color-status-paid</span>
              </div>
              <div class="text-[10px] text-slate-500 font-mono">#059669 (emerald-600)</div>
            </div>
          </div>
        </div>
      </CardContent>
    </Card>

    <!-- Typography Tab -->
    <Card v-if="activeTab === 'typography'" class="rounded-[2rem] border-none shadow-sm neu-card animate-fade-in-up delay-150">
      <CardHeader>
        <CardTitle class="text-xl flex items-center gap-2">
          <Type class="w-5 h-5 text-slate-700" />
          Typography Scale Analysis
        </CardTitle>
        <CardDescription>Font sizes, weights, and tracking patterns</CardDescription>
      </CardHeader>
      <CardContent class="space-y-6">
        <!-- Font Weights -->
        <div>
          <h3 class="text-sm font-black text-slate-900 mb-3">Font Weight Distribution</h3>
          <div class="space-y-2">
            <div class="flex items-center gap-3">
              <div class="w-24 text-xs text-slate-600">font-bold</div>
              <div class="flex-1 h-6 bg-slate-100 rounded-full overflow-hidden">
                <div class="h-full bg-slate-900" style="width: 45%"></div>
              </div>
              <div class="w-16 text-right text-xs font-bold text-slate-900">200+</div>
            </div>
            <div class="flex items-center gap-3">
              <div class="w-24 text-xs text-slate-600">font-black</div>
              <div class="flex-1 h-6 bg-slate-100 rounded-full overflow-hidden">
                <div class="h-full bg-slate-900" style="width: 35%"></div>
              </div>
              <div class="w-16 text-right text-xs font-bold text-slate-900">150+</div>
            </div>
            <div class="flex items-center gap-3">
              <div class="w-24 text-xs text-slate-600">font-semibold</div>
              <div class="flex-1 h-6 bg-slate-100 rounded-full overflow-hidden">
                <div class="h-full bg-slate-900" style="width: 15%"></div>
              </div>
              <div class="w-16 text-right text-xs font-bold text-slate-900">60+</div>
            </div>
            <div class="flex items-center gap-3">
              <div class="w-24 text-xs text-slate-600">font-medium</div>
              <div class="flex-1 h-6 bg-slate-100 rounded-full overflow-hidden">
                <div class="h-full bg-slate-900" style="width: 10%"></div>
              </div>
              <div class="w-16 text-right text-xs font-bold text-slate-900">40+</div>
            </div>
          </div>
        </div>

        <!-- Text Sizes -->
        <div>
          <h3 class="text-sm font-black text-slate-900 mb-3">Text Size Distribution</h3>
          <div class="grid md:grid-cols-2 gap-4">
            <div class="p-4 rounded-xl bg-emerald-50/60 border border-emerald-100">
              <h4 class="text-xs font-black text-emerald-900 mb-2 flex items-center gap-2">
                <CheckCircle2 class="w-3 h-3" />
                Standard Sizes (Aligned)
              </h4>
              <div class="space-y-1">
                <div class="flex justify-between text-xs">
                  <span class="text-slate-600">text-sm</span>
                  <span class="font-bold text-slate-900">120+ uses</span>
                </div>
                <div class="flex justify-between text-xs">
                  <span class="text-slate-600">text-xs</span>
                  <span class="font-bold text-slate-900">100+ uses</span>
                </div>
                <div class="flex justify-between text-xs">
                  <span class="text-slate-600">text-lg</span>
                  <span class="font-bold text-slate-900">50+ uses</span>
                </div>
                <div class="flex justify-between text-xs">
                  <span class="text-slate-600">text-xl</span>
                  <span class="font-bold text-slate-900">45+ uses</span>
                </div>
              </div>
            </div>
            <div class="p-4 rounded-xl bg-amber-50/60 border border-amber-100">
              <h4 class="text-xs font-black text-amber-900 mb-2 flex items-center gap-2">
                <AlertTriangle class="w-3 h-3" />
                Custom Sizes (Drift)
              </h4>
              <div class="space-y-1">
                <div class="flex justify-between text-xs">
                  <span class="text-slate-600">text-[10px]</span>
                  <span class="font-bold text-slate-900">40+ uses</span>
                </div>
                <div class="flex justify-between text-xs">
                  <span class="text-slate-600">text-[11px]</span>
                  <span class="font-bold text-slate-900">35+ uses</span>
                </div>
                <div class="flex justify-between text-xs">
                  <span class="text-slate-600">text-[13px]</span>
                  <span class="font-bold text-slate-900">10+ uses</span>
                </div>
                <div class="flex justify-between text-xs">
                  <span class="text-slate-600">text-[14px]</span>
                  <span class="font-bold text-slate-900">5+ uses</span>
                </div>
              </div>
            </div>
          </div>
        </div>

        <!-- Tracking -->
        <div>
          <h3 class="text-sm font-black text-slate-900 mb-3">Letter Spacing (Tracking)</h3>
          <div class="p-4 rounded-xl bg-slate-50 border border-slate-100">
            <div class="grid md:grid-cols-3 gap-4">
              <div class="text-center p-3 rounded-xl bg-white shadow-sm">
                <div class="text-2xl font-black text-slate-900">80+</div>
                <div class="text-[10px] text-slate-500 uppercase tracking-widest mt-1">tracking-widest</div>
                <div class="text-xs text-emerald-600 mt-2 flex items-center justify-center gap-1">
                  <CheckCircle2 class="w-3 h-3" /> Aligned
                </div>
              </div>
              <div class="text-center p-3 rounded-xl bg-white shadow-sm">
                <div class="text-2xl font-black text-slate-900">40+</div>
                <div class="text-[10px] text-slate-500 uppercase tracking-tight mt-1">tracking-tight</div>
                <div class="text-xs text-emerald-600 mt-2 flex items-center justify-center gap-1">
                  <CheckCircle2 class="w-3 h-3" /> Aligned
                </div>
              </div>
              <div class="text-center p-3 rounded-xl bg-white shadow-sm">
                <div class="text-2xl font-black text-slate-900">25+</div>
                <div class="text-[10px] text-slate-500 uppercase tracking-wider mt-1">tracking-wider</div>
                <div class="text-xs text-emerald-600 mt-2 flex items-center justify-center gap-1">
                  <CheckCircle2 class="w-3 h-3" /> Aligned
                </div>
              </div>
            </div>
          </div>
        </div>

        <!-- Recommendation -->
        <div class="p-5 rounded-2xl bg-blue-50/60 border border-blue-100">
          <h4 class="text-sm font-black text-blue-900 mb-3">Typography Recommendation</h4>
          <div class="space-y-2 text-sm text-slate-700">
            <p>✓ <strong>Keep:</strong> Font weights (font-bold, font-black dominant)</p>
            <p>✓ <strong>Keep:</strong> Tracking patterns (tracking-tight, tracking-widest)</p>
            <p class="flex items-start gap-2">
              <span class="text-amber-600">⚠</span>
              <span><strong>Map custom sizes:</strong> text-[10px] → text-xs + tracking-widest, text-[11px] → text-xs</span>
            </p>
          </div>
        </div>
      </CardContent>
    </Card>

    <!-- Shapes Tab -->
    <Card v-if="activeTab === 'shapes'" class="rounded-[2rem] border-none shadow-sm neu-card animate-fade-in-up delay-150">
      <CardHeader>
        <CardTitle class="text-xl flex items-center gap-2">
          <Square class="w-5 h-5 text-slate-700" />
          Border Radius Analysis
        </CardTitle>
        <CardDescription>Corner rounding patterns across the codebase</CardDescription>
      </CardHeader>
      <CardContent class="space-y-6">
        <!-- Spec -->
        <div class="p-5 rounded-2xl bg-slate-50 border border-slate-100">
          <h3 class="text-sm font-black text-slate-900 mb-4">Design System Spec</h3>
          <div class="space-y-3">
            <div class="flex items-center gap-4">
              <div class="w-32 text-xs text-slate-600">Default Card</div>
              <div class="flex-1 flex items-center gap-3">
                <div class="w-16 h-12 bg-slate-900 rounded-[1.25rem]"></div>
                <span class="text-xs font-mono text-slate-700">1.25rem (20px)</span>
              </div>
            </div>
            <div class="flex items-center gap-4">
              <div class="w-32 text-xs text-slate-600">Bento Cards</div>
              <div class="flex-1 flex items-center gap-3">
                <div class="w-16 h-12 bg-slate-900 rounded-[2rem]"></div>
                <span class="text-xs font-mono text-slate-700">2rem (32px)</span>
              </div>
            </div>
            <div class="flex items-center gap-4">
              <div class="w-32 text-xs text-slate-600">Large Cards</div>
              <div class="flex-1 flex items-center gap-3">
                <div class="w-16 h-12 bg-slate-900 rounded-[2.5rem]"></div>
                <span class="text-xs font-mono text-slate-700">2.5rem (40px)</span>
              </div>
            </div>
          </div>
        </div>

        <!-- Usage Distribution -->
        <div>
          <h3 class="text-sm font-black text-slate-900 mb-3">Usage Distribution</h3>
          <div class="space-y-2">
            <div class="flex items-center gap-3">
              <div class="w-28 text-xs text-slate-600">rounded-full</div>
              <div class="flex-1 h-6 bg-slate-100 rounded-full overflow-hidden">
                <div class="h-full bg-emerald-500" style="width: 35%"></div>
              </div>
              <div class="w-16 text-right text-xs font-bold text-emerald-600">120+</div>
            </div>
            <div class="flex items-center gap-3">
              <div class="w-28 text-xs text-slate-600">rounded-2xl</div>
              <div class="flex-1 h-6 bg-slate-100 rounded-full overflow-hidden">
                <div class="h-full bg-emerald-500" style="width: 30%"></div>
              </div>
              <div class="w-16 text-right text-xs font-bold text-emerald-600">100+</div>
            </div>
            <div class="flex items-center gap-3">
              <div class="w-28 text-xs text-slate-600">rounded-xl</div>
              <div class="flex-1 h-6 bg-slate-100 rounded-full overflow-hidden">
                <div class="h-full bg-emerald-500" style="width: 25%"></div>
              </div>
              <div class="w-16 text-right text-xs font-bold text-emerald-600">80+</div>
            </div>
            <div class="flex items-center gap-3">
              <div class="w-28 text-xs text-slate-600">rounded-3xl</div>
              <div class="flex-1 h-6 bg-slate-100 rounded-full overflow-hidden">
                <div class="h-full bg-emerald-500" style="width: 18%"></div>
              </div>
              <div class="w-16 text-right text-xs font-bold text-emerald-600">60+</div>
            </div>
            <div class="flex items-center gap-3">
              <div class="w-28 text-xs text-slate-600">rounded-[2rem]</div>
              <div class="flex-1 h-6 bg-slate-100 rounded-full overflow-hidden">
                <div class="h-full bg-amber-400" style="width: 12%"></div>
              </div>
              <div class="w-16 text-right text-xs font-bold text-amber-600">40+</div>
            </div>
            <div class="flex items-center gap-3">
              <div class="w-28 text-xs text-slate-600">rounded-lg ⚠️</div>
              <div class="flex-1 h-6 bg-slate-100 rounded-full overflow-hidden">
                <div class="h-full bg-red-400" style="width: 7%"></div>
              </div>
              <div class="w-16 text-right text-xs font-bold text-red-600">25+</div>
            </div>
            <div class="flex items-center gap-3">
              <div class="w-28 text-xs text-slate-600">rounded-md ⚠️</div>
              <div class="flex-1 h-6 bg-slate-100 rounded-full overflow-hidden">
                <div class="h-full bg-red-400" style="width: 3%"></div>
              </div>
              <div class="w-16 text-right text-xs font-bold text-red-600">10+</div>
            </div>
          </div>
        </div>

        <!-- Deviations -->
        <div class="space-y-3">
          <h3 class="text-sm font-black text-slate-900 mb-3 flex items-center gap-2">
            <XCircle class="w-4 h-4 text-red-500" />
            Critical Deviations
          </h3>
          <div v-for="(deviation, idx) in deviations.radius" :key="idx"
               class="p-4 rounded-xl border bg-white/60 hover:bg-white transition-all">
            <div class="flex items-start justify-between gap-4">
              <div>
                <div class="flex items-center gap-2 mb-1">
                  <span class="text-sm font-bold text-slate-900">{{ deviation.file }}</span>
                  <Badge :class="severityColor(deviation.severity)">{{ deviation.severity }}</Badge>
                </div>
                <div class="text-xs text-slate-600">{{ deviation.type }}</div>
              </div>
              <div class="text-right">
                <div class="text-2xl font-black text-slate-900">{{ deviation.count }}</div>
                <div class="text-[9px] text-slate-500 uppercase tracking-widest">Instances</div>
              </div>
            </div>
          </div>
        </div>
      </CardContent>
    </Card>

    <!-- Spacing Tab -->
    <Card v-if="activeTab === 'spacing'" class="rounded-[2rem] border-none shadow-sm neu-card animate-fade-in-up delay-150">
      <CardHeader>
        <CardTitle class="text-xl flex items-center gap-2">
          <Ruler class="w-5 h-5 text-slate-700" />
          Spacing & Density Analysis
        </CardTitle>
        <CardDescription>Padding, gaps, and control heights</CardDescription>
      </CardHeader>
      <CardContent class="space-y-6">
        <!-- Control Heights -->
        <div>
          <h3 class="text-sm font-black text-slate-900 mb-3">Control Heights</h3>
          <div class="p-5 rounded-2xl bg-slate-50 border border-slate-100 mb-4">
            <div class="flex items-center justify-between mb-2">
              <span class="text-xs text-slate-600">Spec: --app-control-height</span>
              <Badge class="bg-slate-900 text-white">2.75rem (44px)</Badge>
            </div>
            <div class="text-xs text-slate-500">Most used in codebase: h-12 (48px)</div>
          </div>
          <div class="space-y-2">
            <div class="flex items-center gap-3">
              <div class="w-24 text-xs text-slate-600">h-12 (48px)</div>
              <div class="flex-1 h-6 bg-slate-100 rounded-full overflow-hidden">
                <div class="h-full bg-emerald-500" style="width: 43%"></div>
              </div>
              <div class="w-16 text-right text-xs font-bold text-emerald-600">100+</div>
            </div>
            <div class="flex items-center gap-3">
              <div class="w-24 text-xs text-slate-600">h-11 (44px)</div>
              <div class="flex-1 h-6 bg-slate-100 rounded-full overflow-hidden">
                <div class="h-full bg-amber-400" style="width: 17%"></div>
              </div>
              <div class="w-16 text-right text-xs font-bold text-amber-600">40+</div>
            </div>
            <div class="flex items-center gap-3">
              <div class="w-24 text-xs text-slate-600">h-14 (56px)</div>
              <div class="flex-1 h-6 bg-slate-100 rounded-full overflow-hidden">
                <div class="h-full bg-amber-400" style="width: 17%"></div>
              </div>
              <div class="w-16 text-right text-xs font-bold text-amber-600">40+</div>
            </div>
            <div class="flex items-center gap-3">
              <div class="w-24 text-xs text-slate-600">h-10 (40px)</div>
              <div class="flex-1 h-6 bg-slate-100 rounded-full overflow-hidden">
                <div class="h-full bg-slate-400" style="width: 13%"></div>
              </div>
              <div class="w-16 text-right text-xs font-bold text-slate-600">30+</div>
            </div>
            <div class="flex items-center gap-3">
              <div class="w-24 text-xs text-slate-600">h-16 (64px)</div>
              <div class="flex-1 h-6 bg-slate-100 rounded-full overflow-hidden">
                <div class="h-full bg-slate-400" style="width: 8%"></div>
              </div>
              <div class="w-16 text-right text-xs font-bold text-slate-600">20+</div>
            </div>
          </div>
        </div>

        <!-- Deviations -->
        <div>
          <h3 class="text-sm font-black text-slate-900 mb-3">Spacing Deviations</h3>
          <div class="space-y-3">
            <div v-for="(deviation, idx) in deviations.spacing" :key="idx"
                 class="p-4 rounded-xl border bg-white/60 hover:bg-white transition-all">
              <div class="flex items-start justify-between gap-4">
                <div>
                  <div class="flex items-center gap-2 mb-1">
                    <span class="text-sm font-bold text-slate-900">{{ deviation.file }}</span>
                    <Badge :class="severityColor(deviation.severity)">{{ deviation.severity }}</Badge>
                  </div>
                  <div class="text-xs text-slate-600">{{ deviation.type }}</div>
                </div>
                <div class="text-right">
                  <div class="text-2xl font-black text-slate-900">{{ deviation.count }}</div>
                  <div class="text-[9px] text-slate-500 uppercase tracking-widest">Instances</div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </CardContent>
    </Card>
  </div>
</template>
