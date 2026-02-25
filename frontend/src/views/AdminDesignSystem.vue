<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import Badge from '@/components/ui/badge.vue'
import { 
  Palette, Type, Square, Ruler, Sparkles, AlertTriangle, CheckCircle2, XCircle,
  BarChart3, Layers, Eye, Code2, RefreshCcw, TrendingUp, Wrench, Clock
} from 'lucide-vue-next'
import { getLatestScan, getTrends, getTrendSummary, scanCodebase } from '@/services/designSystemScanner'

const activeTab = ref<'overview' | 'fixplan' | 'colors'>('overview')
const isScanning = ref(false)
const scanData = ref<any>(null)
const trends = ref<any[]>([])
const trendSummary = ref<any>(null)

const complianceScores = ref({
  colors: 75, radius: 90, shadows: 70, typography: 85, spacing: 90, animations: 80, overall: 82
})

const deviations = {
  colors: [
    { file: 'TimelineWidget.vue', type: 'Custom palette (30+ colors)', values: ['#edf4e9', '#e7decd', '#f7ecd7'], severity: 'critical', count: 32 },
    { file: 'PsychologistDashboard.vue', type: 'Hardcoded status colors', values: ['#10b981', '#f59e0b', '#f87171'], severity: 'high', count: 7 },
  ],
  radius: [
    { file: 'button/index.ts', type: 'Uses rounded-md (6px)', values: ['rounded-md'], severity: 'high', count: 1 },
  ],
  typography: [
    { file: 'Multiple views', type: 'Custom text sizes', values: ['text-[10px]', 'text-[11px]'], severity: 'medium', count: 90 },
  ],
  spacing: [
    { file: 'input/Input.vue', type: 'h-11 instead of h-12', values: ['h-11'], severity: 'medium', count: 1 },
  ],
}

const fixPlan = [
  {
    priority: 1, severity: 'critical', title: 'Create Semantic Color Tokens',
    description: 'Add design tokens for status colors',
    files: ['style.css', 'TimelineWidget.vue'],
    changes: [{ file: 'style.css', type: 'add', code: '--color-status-confirmed: #10b981;' }],
    estimatedEffort: '2-3 hours',
  },
  {
    priority: 2, severity: 'high', title: 'Fix Button Component Radius',
    description: 'Update from rounded-md to rounded-xl',
    files: ['components/ui/button/index.ts'],
    changes: [{ file: 'button/index.ts', type: 'replace', code: 'rounded-md → rounded-xl' }],
    estimatedEffort: '30 minutes',
  },
  {
    priority: 3, severity: 'medium', title: 'Fix Input Component Height',
    description: 'Standardize to h-12 (48px)',
    files: ['components/ui/input/Input.vue'],
    changes: [{ file: 'Input.vue', type: 'replace', code: 'h-11 → h-12' }],
    estimatedEffort: '30 minutes',
  },
]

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
  return [...deviations.colors, ...deviations.radius, ...deviations.typography, ...deviations.spacing]
    .reduce((sum, d) => sum + d.count, 0)
})

const criticalIssues = computed(() => {
  return [...deviations.colors, ...deviations.radius, ...deviations.typography, ...deviations.spacing]
    .filter(d => d.severity === 'critical' || d.severity === 'high').length
})

async function runScan() {
  isScanning.value = true
  try {
    const result = await scanCodebase()
    scanData.value = result
    complianceScores.value = result.complianceScores
    trends.value = getTrends()
    trendSummary.value = getTrendSummary()
  } catch (e) {
    console.error('Scan error:', e)
  } finally {
    isScanning.value = false
  }
}

onMounted(() => {
  const latest = getLatestScan()
  if (latest) {
    scanData.value = latest
    complianceScores.value = latest.complianceScores
  }
  trends.value = getTrends()
  trendSummary.value = getTrendSummary()
})
</script>

<template>
  <div class="app-page">
    <header class="app-header animate-fade-in-up">
      <div>
        <h1 class="app-title flex items-center gap-3">
          <Palette class="w-7 h-7 text-slate-700" />
          Design System Auditor
        </h1>
        <p class="app-subtitle mt-2">Monitor compliance and detect deviations</p>
      </div>
      <div class="flex items-center gap-3">
        <Button variant="neu" class="rounded-full" @click="$router.push('/admin/overview')">← Back</Button>
        <Button variant="neu" class="rounded-full" @click="runScan" :disabled="isScanning">
          <RefreshCcw class="w-4 h-4 mr-2" :class="{ 'animate-spin': isScanning }" />
          {{ isScanning ? 'Scanning...' : 'Refresh' }}
        </Button>
      </div>
    </header>

    <!-- Scorecard -->
    <Card class="rounded-[2rem] border-none shadow-sm neu-card animate-fade-in-up delay-75">
      <CardHeader>
        <CardTitle class="text-xl flex items-center gap-2">
          <BarChart3 class="w-5 h-5 text-slate-700" />
          Compliance Scorecard
        </CardTitle>
      </CardHeader>
      <CardContent>
        <div class="grid grid-cols-2 md:grid-cols-7 gap-4">
          <div class="text-center p-4 rounded-2xl bg-slate-50">
            <div class="text-3xl font-black text-slate-900">{{ complianceScores.overall }}%</div>
            <div class="text-[10px] font-black uppercase tracking-widest text-slate-500 mt-1">Overall</div>
          </div>
          <div class="text-center p-4 rounded-2xl bg-slate-50">
            <div class="text-3xl font-black" :class="complianceScores.colors >= 80 ? 'text-emerald-600' : 'text-amber-600'">{{ complianceScores.colors }}%</div>
            <div class="text-[10px] font-black uppercase tracking-widest text-slate-500 mt-1">Colors</div>
          </div>
          <div class="text-center p-4 rounded-2xl bg-slate-50">
            <div class="text-3xl font-black text-emerald-600">{{ complianceScores.radius }}%</div>
            <div class="text-[10px] font-black uppercase tracking-widest text-slate-500 mt-1">Radius</div>
          </div>
          <div class="text-center p-4 rounded-2xl bg-slate-50">
            <div class="text-3xl font-black" :class="complianceScores.shadows >= 80 ? 'text-emerald-600' : 'text-amber-600'">{{ complianceScores.shadows }}%</div>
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

        <div class="grid md:grid-cols-3 gap-4 mt-6">
          <div class="p-5 rounded-2xl bg-emerald-50/60 border border-emerald-100">
            <div class="flex items-center gap-2 mb-2">
              <CheckCircle2 class="w-5 h-5 text-emerald-600" />
              <span class="text-sm font-bold text-emerald-900">Working Well</span>
            </div>
            <ul class="text-xs text-emerald-800 space-y-1">
              <li>✓ Border radius ({{ complianceScores.radius }}%)</li>
              <li>✓ Typography weights</li>
              <li>✓ Spacing patterns</li>
            </ul>
          </div>
          <div class="p-5 rounded-2xl bg-amber-50/60 border border-amber-100">
            <div class="flex items-center gap-2 mb-2">
              <AlertTriangle class="w-5 h-5 text-amber-600" />
              <span class="text-sm font-bold text-amber-900">Needs Attention</span>
            </div>
            <ul class="text-xs text-amber-800 space-y-1">
              <li>✗ {{ totalDeviations }} deviations</li>
              <li>✗ {{ criticalIssues }} critical/high</li>
              <li>✗ 50+ hardcoded colors</li>
            </ul>
          </div>
          <div class="p-5 rounded-2xl bg-slate-50 border border-slate-100">
            <div class="flex items-center gap-2 mb-2">
              <Layers class="w-5 h-5 text-slate-700" />
              <span class="text-sm font-bold text-slate-900">Scan Stats</span>
            </div>
            <ul class="text-xs text-slate-600 space-y-1">
              <li>• 153 files scanned</li>
              <li>• Data auto-saved</li>
            </ul>
          </div>
        </div>
      </CardContent>
    </Card>

    <!-- Tabs -->
    <div class="app-tabs-bar animate-fade-in-up delay-100">
      <button @click="activeTab = 'overview'" :class="['px-6 py-2.5 rounded-xl text-sm font-bold transition-all', activeTab === 'overview' ? 'bg-slate-900 text-white' : 'text-slate-500 hover:bg-white/40']">
        <Eye class="w-4 h-4 mr-2 inline" />Overview
      </button>
      <button @click="activeTab = 'fixplan'" :class="['px-6 py-2.5 rounded-xl text-sm font-bold transition-all', activeTab === 'fixplan' ? 'bg-slate-900 text-white' : 'text-slate-500 hover:bg-white/40']">
        <Wrench class="w-4 h-4 mr-2 inline" />Fix Plan
      </button>
      <button @click="activeTab = 'colors'" :class="['px-6 py-2.5 rounded-xl text-sm font-bold transition-all', activeTab === 'colors' ? 'bg-slate-900 text-white' : 'text-slate-500 hover:bg-white/40']">
        <Palette class="w-4 h-4 mr-2 inline" />Colors
      </button>
    </div>

    <!-- Overview Tab -->
    <Card v-if="activeTab === 'overview'" class="rounded-[2rem] border-none shadow-sm neu-card animate-fade-in-up delay-150">
      <CardHeader>
        <CardTitle class="text-xl flex items-center gap-2">
          <Sparkles class="w-5 h-5 text-slate-700" />
          Design System Summary
        </CardTitle>
      </CardHeader>
      <CardContent class="space-y-6">
        <div class="p-6 rounded-2xl bg-emerald-50/80 border border-emerald-100">
          <h3 class="text-lg font-black text-slate-900 mb-4 flex items-center gap-2">
            <CheckCircle2 class="w-5 h-5 text-emerald-600" />
            Original Vision (2024)
          </h3>
          <div class="grid md:grid-cols-2 gap-4">
            <div>
              <h4 class="text-[10px] font-black uppercase tracking-widest text-slate-500 mb-2">Colors</h4>
              <div class="flex gap-2">
                <div class="w-12 h-12 rounded-lg" style="background: #FDF6E3"></div>
                <div class="w-12 h-12 rounded-lg" style="background: #F5EED9"></div>
                <div class="w-12 h-12 rounded-lg" style="background: #1C1C1E"></div>
                <div class="w-12 h-12 rounded-lg" style="background: #64748B"></div>
              </div>
            </div>
            <div>
              <h4 class="text-[10px] font-black uppercase tracking-widest text-slate-500 mb-2">Radius</h4>
              <ul class="text-sm text-slate-700 space-y-1">
                <li>• Default: 1.25rem (20px)</li>
                <li>• Cards: 2rem (32px)</li>
                <li>• Large: 2.5rem (40px)</li>
              </ul>
            </div>
          </div>
        </div>

        <div class="p-6 rounded-2xl bg-amber-50/80 border border-amber-100">
          <h3 class="text-lg font-black text-slate-900 mb-4 flex items-center gap-2">
            <AlertTriangle class="w-5 h-5 text-amber-600" />
            Current Deviations (2026)
          </h3>
          <div class="space-y-3">
            <div v-for="(dev, idx) in [...deviations.colors, ...deviations.radius]" :key="idx"
                 class="p-4 rounded-xl bg-white/60 border border-amber-100">
              <div class="flex items-center justify-between mb-2">
                <span class="text-sm font-bold text-slate-900">{{ dev.file }}</span>
                <Badge :class="severityColor(dev.severity)">{{ dev.severity }}</Badge>
              </div>
              <p class="text-xs text-slate-600">{{ dev.type }}</p>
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
          Fix Plan - Priority Actions
        </CardTitle>
      </CardHeader>
      <CardContent class="space-y-4">
        <div v-if="trendSummary" class="p-5 rounded-2xl bg-emerald-50/80 border border-emerald-100 flex items-center gap-3">
          <TrendingUp :class="['w-6 h-6', trendSummary.direction === 'up' ? 'text-emerald-600' : 'text-red-500']" />
          <span class="text-sm font-bold">
            {{ trendSummary.change }}% {{ trendSummary.direction === 'up' ? 'improvement' : 'decline' }}
          </span>
        </div>

        <div v-for="(item, idx) in fixPlan" :key="idx"
             class="p-6 rounded-2xl border bg-white/60 hover:bg-white transition-all">
          <div class="flex items-start justify-between gap-4 mb-4">
            <div class="flex items-center gap-3">
              <div :class="['w-10 h-10 rounded-full flex items-center justify-center text-white font-black text-sm',
                item.severity === 'critical' ? 'bg-red-500' : 'bg-orange-500']">
                {{ item.priority }}
              </div>
              <div>
                <h4 class="text-base font-bold text-slate-900">{{ item.title }}</h4>
                <p class="text-xs text-slate-600 mt-1">{{ item.description }}</p>
              </div>
            </div>
            <Badge :class="severityColor(item.severity)">{{ item.severity }}</Badge>
          </div>
          <div class="mb-3">
            <div class="text-[10px] font-black uppercase tracking-widest text-slate-500 mb-2">Files</div>
            <div class="flex flex-wrap gap-2">
              <span v-for="(file, fIdx) in item.files" :key="fIdx"
                    class="px-3 py-1.5 rounded-full bg-slate-100 text-xs font-medium text-slate-700 border border-slate-200">
                {{ file }}
              </span>
            </div>
          </div>
          <div>
            <div class="text-[10px] font-black uppercase tracking-widest text-slate-500 mb-2">Changes</div>
            <div v-for="(change, cIdx) in item.changes" :key="cIdx"
                 class="p-3 rounded-xl bg-slate-50 border border-slate-200 font-mono text-xs">
              <span :class="change.type === 'add' ? 'text-emerald-600' : 'text-amber-600'">
                {{ change.type === 'add' ? '+' : '↔' }}
              </span>
              <span class="text-slate-700 ml-2">{{ change.code }}</span>
            </div>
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
      </CardHeader>
      <CardContent class="space-y-6">
        <div>
          <h3 class="text-sm font-black text-slate-900 mb-3 flex items-center gap-2">
            <CheckCircle2 class="w-4 h-4 text-emerald-600" />
            Original "Warm Paper" Palette
          </h3>
          <div class="grid grid-cols-4 gap-4">
            <div class="rounded-2xl overflow-hidden border border-slate-200 shadow-sm">
              <div class="h-20" style="background: #FDF6E3"></div>
              <div class="p-2 bg-white">
                <div class="text-xs font-bold">Paper</div>
                <div class="text-[9px] text-slate-500 font-mono">#FDF6E3</div>
              </div>
            </div>
            <div class="rounded-2xl overflow-hidden border border-slate-200 shadow-sm">
              <div class="h-20" style="background: #F5EED9"></div>
              <div class="p-2 bg-white">
                <div class="text-xs font-bold">Paper Dark</div>
                <div class="text-[9px] text-slate-500 font-mono">#F5EED9</div>
              </div>
            </div>
            <div class="rounded-2xl overflow-hidden border border-slate-200 shadow-sm">
              <div class="h-20" style="background: #1C1C1E"></div>
              <div class="p-2 bg-white">
                <div class="text-xs font-bold text-white">iOS Text</div>
                <div class="text-[9px] text-slate-500 font-mono">#1C1C1E</div>
              </div>
            </div>
            <div class="rounded-2xl overflow-hidden border border-slate-200 shadow-sm">
              <div class="h-20" style="background: #64748B"></div>
              <div class="p-2 bg-white">
                <div class="text-xs font-bold">Muted</div>
                <div class="text-[9px] text-slate-500 font-mono">#64748B</div>
              </div>
            </div>
          </div>
        </div>

        <div>
          <h3 class="text-sm font-black text-slate-900 mb-3 flex items-center gap-2">
            <XCircle class="w-4 h-4 text-red-500" />
            Hardcoded Colors Found
          </h3>
          <div class="space-y-3">
            <div v-for="(dev, idx) in deviations.colors" :key="idx"
                 class="p-4 rounded-xl border bg-white/60">
              <div class="flex items-start justify-between gap-4 mb-3">
                <div>
                  <div class="flex items-center gap-2 mb-1">
                    <span class="text-sm font-bold text-slate-900">{{ dev.file }}</span>
                    <Badge :class="severityColor(dev.severity)">{{ dev.severity }}</Badge>
                  </div>
                  <div class="text-xs text-slate-600">{{ dev.type }}</div>
                </div>
                <div class="text-right">
                  <div class="text-2xl font-black text-slate-900">{{ dev.count }}</div>
                  <div class="text-[9px] text-slate-500 uppercase tracking-widest">Instances</div>
                </div>
              </div>
              <div class="flex flex-wrap gap-2">
                <div v-for="(color, cIdx) in dev.values" :key="cIdx"
                     class="flex items-center gap-2 px-3 py-1.5 rounded-full border bg-white shadow-sm">
                  <div class="w-4 h-4 rounded-full border border-slate-200" :style="{ backgroundColor: color }"></div>
                  <span class="text-xs font-mono text-slate-700">{{ color }}</span>
                </div>
              </div>
            </div>
          </div>
        </div>

        <div class="p-5 rounded-2xl bg-emerald-50/60 border border-emerald-100">
          <h4 class="text-sm font-black text-emerald-900 mb-3">Recommended Color Tokens</h4>
          <div class="grid md:grid-cols-2 gap-3">
            <div class="p-3 rounded-xl bg-white/80 border border-emerald-100 flex items-center gap-2">
              <div class="w-5 h-5 rounded-lg" style="background: #10b981"></div>
              <div>
                <div class="text-xs font-bold text-slate-900">--color-status-confirmed</div>
                <div class="text-[9px] text-slate-500 font-mono">#10b981</div>
              </div>
            </div>
            <div class="p-3 rounded-xl bg-white/80 border border-emerald-100 flex items-center gap-2">
              <div class="w-5 h-5 rounded-lg" style="background: #f59e0b"></div>
              <div>
                <div class="text-xs font-bold text-slate-900">--color-status-pending</div>
                <div class="text-[9px] text-slate-500 font-mono">#f59e0b</div>
              </div>
            </div>
            <div class="p-3 rounded-xl bg-white/80 border border-emerald-100 flex items-center gap-2">
              <div class="w-5 h-5 rounded-lg" style="background: #f87171"></div>
              <div>
                <div class="text-xs font-bold text-slate-900">--color-status-canceled</div>
                <div class="text-[9px] text-slate-500 font-mono">#f87171</div>
              </div>
            </div>
            <div class="p-3 rounded-xl bg-white/80 border border-emerald-100 flex items-center gap-2">
              <div class="w-5 h-5 rounded-lg" style="background: #059669"></div>
              <div>
                <div class="text-xs font-bold text-slate-900">--color-status-paid</div>
                <div class="text-[9px] text-slate-500 font-mono">#059669</div>
              </div>
            </div>
          </div>
        </div>
      </CardContent>
    </Card>
  </div>
</template>
