<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import Badge from '@/components/ui/badge.vue'
import { Input } from '@/components/ui/input'
import {
  Palette, Type, Square, Ruler, Sparkles, AlertTriangle, CheckCircle2, XCircle,
  BarChart3, Layers, Eye, Code2, RefreshCcw, TrendingUp, Wrench, Clock,
  Copy, Check, Search, BookOpen, Component, Info, Lightbulb
} from 'lucide-vue-next'
import { getLatestScan, getTrends, getTrendSummary, scanCodebase } from '@/services/designSystemScanner'

const activeTab = ref<'overview' | 'documentation' | 'components' | 'guidelines' | 'fixplan' | 'colors'>('overview')
const isScanning = ref(false)
const scanData = ref<any>(null)
const trends = ref<any[]>([])
const trendSummary = ref<any>(null)
const searchQuery = ref('')
const copiedClass = ref<string | null>(null)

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

// Design System Tokens
const colorPalette = {
  warmPaper: [
    { name: 'Paper', hex: '#FDF6E3', cssVar: '--color-paper', tailwind: 'bg-paper', usage: 'Primary background' },
    { name: 'Paper Darker', hex: '#F5EED9', cssVar: '--color-paper-darker', tailwind: 'bg-paper-darker', usage: 'Secondary backgrounds, inputs' },
    { name: 'iOS Text', hex: '#1C1C1E', cssVar: '--color-foreground', tailwind: 'text-slate-900', usage: 'Primary text' },
    { name: 'Muted', hex: '#64748B', cssVar: '--color-muted-foreground', tailwind: 'text-slate-500', usage: 'Secondary text, labels' },
    { name: 'Border', hex: '#E2E8F0', cssVar: '--color-border', tailwind: 'border-slate-200', usage: 'Borders, dividers' },
  ],
  semantic: [
    { name: 'Confirmed', hex: '#10b981', cssVar: '--color-status-confirmed', tailwind: 'text-emerald-500', usage: 'Success states, confirmed appointments' },
    { name: 'Pending', hex: '#f59e0b', cssVar: '--color-status-pending', tailwind: 'text-amber-500', usage: 'Pending states, warnings' },
    { name: 'Canceled', hex: '#f87171', cssVar: '--color-status-canceled', tailwind: 'text-red-400', usage: 'Canceled appointments, errors' },
    { name: 'Paid', hex: '#059669', cssVar: '--color-status-paid', tailwind: 'text-emerald-600', usage: 'Payment confirmed' },
    { name: 'Unpaid', hex: '#64748B', cssVar: '--color-status-unpaid', tailwind: 'text-slate-500', usage: 'Payment pending' },
  ],
}

const typographyScale = {
  sizes: [
    { class: 'text-xs', size: '0.75rem', px: '12px', example: 'Extra small - Micro labels, timestamps' },
    { class: 'text-sm', size: '0.875rem', px: '14px', example: 'Small - Secondary text, captions' },
    { class: 'text-base', size: '1rem', px: '16px', example: 'Base - Body text, default' },
    { class: 'text-lg', size: '1.125rem', px: '18px', example: 'Large - Lead paragraphs' },
    { class: 'text-xl', size: '1.25rem', px: '20px', example: 'Extra large - Subheadings' },
    { class: 'text-2xl', size: '1.5rem', px: '24px', example: 'Section titles' },
    { class: 'text-3xl', size: '1.875rem', px: '30px', example: 'Page titles' },
    { class: 'text-4xl', size: '2.25rem', px: '36px', example: 'Hero headings' },
    { class: 'text-5xl', size: '3rem', px: '48px', example: 'Display text' },
    { class: 'text-6xl', size: '3.75rem', px: '60px', example: 'Large display' },
  ],
  weights: [
    { class: 'font-thin', weight: '100', name: 'Thin' },
    { class: 'font-light', weight: '300', name: 'Light' },
    { class: 'font-normal', weight: '400', name: 'Normal' },
    { class: 'font-medium', weight: '500', name: 'Medium' },
    { class: 'font-semibold', weight: '600', name: 'Semibold' },
    { class: 'font-bold', weight: '700', name: 'Bold' },
    { class: 'font-extrabold', weight: '800', name: 'Extrabold' },
    { class: 'font-black', weight: '900', name: 'Black' },
  ],
  tracking: [
    { class: 'tracking-tighter', value: '-0.05em', name: 'Tighter' },
    { class: 'tracking-tight', value: '-0.025em', name: 'Tight' },
    { class: 'tracking-normal', value: '0em', name: 'Normal' },
    { class: 'tracking-wide', value: '0.025em', name: 'Wide' },
    { class: 'tracking-wider', value: '0.05em', name: 'Wider' },
    { class: 'tracking-widest', value: '0.1em', name: 'Widest' },
  ],
  fontFamily: '"SF Pro Display", "Inter", system-ui, sans-serif',
}

const spacingScale = {
  padding: [
    { class: 'p-1', value: '0.25rem', px: '4px' },
    { class: 'p-2', value: '0.5rem', px: '8px' },
    { class: 'p-3', value: '0.75rem', px: '12px' },
    { class: 'p-4', value: '1rem', px: '16px' },
    { class: 'p-5', value: '1.25rem', px: '20px' },
    { class: 'p-6', value: '1.5rem', px: '24px' },
    { class: 'p-8', value: '2rem', px: '32px' },
    { class: 'p-10', value: '2.5rem', px: '40px' },
    { class: 'p-12', value: '3rem', px: '48px' },
  ],
  gaps: [
    { class: 'gap-1', value: '0.25rem', px: '4px' },
    { class: 'gap-2', value: '0.5rem', px: '8px' },
    { class: 'gap-3', value: '0.75rem', px: '12px' },
    { class: 'gap-4', value: '1rem', px: '16px' },
    { class: 'gap-6', value: '1.5rem', px: '24px' },
    { class: 'gap-8', value: '2rem', px: '32px' },
  ],
  controlHeights: [
    { class: 'h-8', value: '2rem', px: '32px', usage: 'Small buttons, compact inputs' },
    { class: 'h-10', value: '2.5rem', px: '40px', usage: 'Default buttons' },
    { class: 'h-11', value: '2.75rem', px: '44px', usage: 'Standard inputs (legacy)' },
    { class: 'h-12', value: '3rem', px: '48px', usage: 'Standard inputs (current)' },
  ],
}

const borderRadiusScale = [
  { class: 'rounded-md', value: '0.375rem', px: '6px', usage: 'Small elements, badges' },
  { class: 'rounded-lg', value: '0.5rem', px: '8px', usage: 'Cards, buttons' },
  { class: 'rounded-xl', value: '0.75rem', px: '12px', usage: 'Default radius - cards, modals' },
  { class: 'rounded-2xl', value: '1rem', px: '16px', usage: 'Large cards, panels' },
  { class: 'rounded-3xl', value: '1.5rem', px: '24px', usage: 'Hero sections' },
  { class: 'rounded-full', value: '9999px', px: 'Full', usage: 'Avatars, pills, FABs' },
]

const shadowLevels = [
  { class: 'shadow-sm', name: 'Small', usage: 'Subtle elevation' },
  { class: 'shadow-md', name: 'Medium', usage: 'Default cards' },
  { class: 'shadow-lg', name: 'Large', usage: 'Dropdowns, modals' },
  { class: 'shadow-xl', name: 'Extra Large', usage: 'Floating panels' },
  { class: 'shadow-2xl', name: '2XL', usage: 'Hero elements' },
]

const neumorphicUtils = [
  { class: 'neu-flat', name: 'Neu Flat', description: 'Soft extrusion for buttons and cards' },
  { class: 'neu-pressed', name: 'Neu Pressed', description: 'Inset depth for active states, inputs' },
  { class: 'neu-convex', name: 'Neu Convex', description: 'Gradient pop for premium CTAs' },
  { class: 'neu-card', name: 'Neu Card', description: 'Card variant with soft shadows' },
  { class: 'neu-card-sm', name: 'Neu Card SM', description: 'Smaller card variant' },
]

const glassmorphismUtils = [
  { class: 'glass', name: 'Glass', description: 'Standard glassmorphism with blur' },
  { class: 'glass-dark', name: 'Glass Dark', description: 'Dark variant for dark mode' },
]

const animations = {
  entrance: [
    { class: 'animate-fade-in-up', name: 'Fade In Up', description: 'Default entrance animation' },
  ],
  hover: [
    { class: 'hover:scale-[1.02]', name: 'Scale Up', description: 'Subtle scale on hover' },
    { class: 'hover-lift', name: 'Hover Lift', description: 'Lift effect on hover' },
    { class: 'neu-card-lift', name: 'Neu Lift', description: 'Neumorphic lift effect' },
  ],
  loading: [
    { class: 'animate-pulse', name: 'Pulse', description: 'Loading skeleton' },
    { class: 'animate-spin', name: 'Spin', description: 'Loading spinner' },
  ],
  transitions: [
    { class: 'transition-all duration-150', name: 'Fast', duration: '150ms' },
    { class: 'transition-all duration-300', name: 'Normal', duration: '300ms' },
    { class: 'transition-all duration-500', name: 'Slow', duration: '500ms' },
    { class: 'transition-all duration-700', name: 'Slower', duration: '700ms' },
  ],
}

const buttonVariants = [
  { variant: 'default', class: 'bg-slate-900 text-white hover:bg-slate-800', description: 'Primary actions' },
  { variant: 'destructive', class: 'bg-red-500 text-white hover:bg-red-600', description: 'Delete, cancel actions' },
  { variant: 'outline', class: 'border border-slate-200 bg-transparent hover:bg-slate-50', description: 'Secondary actions' },
  { variant: 'secondary', class: 'bg-slate-100 text-slate-900 hover:bg-slate-200', description: 'Less prominent actions' },
  { variant: 'ghost', class: 'bg-transparent hover:bg-slate-100', description: 'Minimal emphasis' },
  { variant: 'link', class: 'text-slate-900 underline-offset-4 hover:underline', description: 'Inline links' },
  { variant: 'neu', class: 'neu-button', description: 'Neumorphic style' },
]

const buttonSizes = [
  { size: 'sm', class: 'h-8 px-3 text-xs', height: '32px', padding: '12px horizontal' },
  { size: 'default', class: 'h-10 px-4 py-2', height: '40px', padding: '16px horizontal' },
  { size: 'lg', class: 'h-11 px-8 text-lg', height: '44px', padding: '32px horizontal' },
  { size: 'icon', class: 'h-10 w-10', height: '40px', padding: 'Icon only' },
]

const inputStates = [
  { state: 'default', class: 'neu-input', description: 'Default state' },
  { state: 'focus', class: 'neu-input focus:ring-2 focus:ring-emerald-500/20', description: 'Focused state' },
  { state: 'disabled', class: 'neu-input opacity-50 cursor-not-allowed', description: 'Disabled state' },
  { state: 'error', class: 'neu-input ring-2 ring-red-500/50', description: 'Error state' },
]

const cardTypes = [
  { type: 'standard', class: 'app-card', description: 'Standard app card' },
  { type: 'glass', class: 'app-card-soft', description: 'Glassmorphic card' },
  { type: 'neumorphic', class: 'neu-card', description: 'Neumorphic card' },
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

function copyToClipboard(text: string) {
  navigator.clipboard.writeText(text)
  copiedClass.value = text
  setTimeout(() => {
    copiedClass.value = null
  }, 2000)
}

function CodeSnippet({ code, label }: { code: string; label?: string }) {
  return `
    <div class="relative group">
      ${label ? `<div class="text-[10px] font-black uppercase tracking-widest text-slate-500 mb-2">${label}</div>` : ''}
      <div class="p-3 rounded-xl bg-slate-900 border border-slate-800 font-mono text-xs text-emerald-400 overflow-x-auto">
        <code>${code}</code>
      </div>
      <button 
        onclick="navigator.clipboard.writeText('${code}')"
        class="absolute top-2 right-2 p-1.5 rounded-lg bg-slate-800 text-slate-400 opacity-0 group-hover:opacity-100 transition-opacity hover:text-white"
      >
        <Copy class="w-3.5 h-3.5" />
      </button>
    </div>
  `
}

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
          Design System
        </h1>
        <p class="app-subtitle mt-2">Single source of truth for UI components and patterns</p>
      </div>
      <div class="flex items-center gap-3">
        <Button variant="neu" class="rounded-full" @click="$router.push('/admin/overview')">← Back</Button>
        <Button variant="neu" class="rounded-full" @click="runScan" :disabled="isScanning">
          <RefreshCcw class="w-4 h-4 mr-2" :class="{ 'animate-spin': isScanning }" />
          {{ isScanning ? 'Scanning...' : 'Refresh' }}
        </Button>
      </div>
    </header>

    <!-- Search Bar -->
    <Card class="rounded-[2rem] border-none shadow-sm neu-card animate-fade-in-up delay-75">
      <CardContent class="p-4">
        <div class="relative">
          <Search class="absolute left-4 top-1/2 -translate-y-1/2 w-5 h-5 text-slate-400" />
          <Input 
            v-model="searchQuery"
            placeholder="Search tokens, components, patterns..." 
            class="pl-12 neu-input"
          />
        </div>
      </CardContent>
    </Card>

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
      </CardContent>
    </Card>

    <!-- Tabs -->
    <div class="app-tabs-bar animate-fade-in-up delay-100">
      <button @click="activeTab = 'overview'" :class="['px-4 py-2.5 rounded-xl text-sm font-bold transition-all flex items-center gap-2', activeTab === 'overview' ? 'bg-slate-900 text-white' : 'text-slate-500 hover:bg-white/40']">
        <Eye class="w-4 h-4" />Overview
      </button>
      <button @click="activeTab = 'documentation'" :class="['px-4 py-2.5 rounded-xl text-sm font-bold transition-all flex items-center gap-2', activeTab === 'documentation' ? 'bg-slate-900 text-white' : 'text-slate-500 hover:bg-white/40']">
        <BookOpen class="w-4 h-4" />Documentation
      </button>
      <button @click="activeTab = 'components'" :class="['px-4 py-2.5 rounded-xl text-sm font-bold transition-all flex items-center gap-2', activeTab === 'components' ? 'bg-slate-900 text-white' : 'text-slate-500 hover:bg-white/40']">
        <Component class="w-4 h-4" />Components
      </button>
      <button @click="activeTab = 'guidelines'" :class="['px-4 py-2.5 rounded-xl text-sm font-bold transition-all flex items-center gap-2', activeTab === 'guidelines' ? 'bg-slate-900 text-white' : 'text-slate-500 hover:bg-white/40']">
        <Lightbulb class="w-4 h-4" />Guidelines
      </button>
      <button @click="activeTab = 'fixplan'" :class="['px-4 py-2.5 rounded-xl text-sm font-bold transition-all flex items-center gap-2', activeTab === 'fixplan' ? 'bg-slate-900 text-white' : 'text-slate-500 hover:bg-white/40']">
        <Wrench class="w-4 h-4" />Fix Plan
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

    <!-- Documentation Tab -->
    <div v-if="activeTab === 'documentation'" class="space-y-6 animate-fade-in-up delay-150">
      
      <!-- Colors Section -->
      <Card class="rounded-[2rem] border-none shadow-sm neu-card">
        <CardHeader>
          <CardTitle class="text-xl flex items-center gap-2">
            <Palette class="w-5 h-5 text-slate-700" />
            Colors
          </CardTitle>
          <CardDescription>Warm Paper palette and semantic status colors</CardDescription>
        </CardHeader>
        <CardContent class="space-y-8">
          <!-- Warm Paper Palette -->
          <div>
            <h4 class="text-sm font-black text-slate-900 mb-4 flex items-center gap-2">
              <span class="w-2 h-2 rounded-full bg-emerald-500"></span>
              Warm Paper Palette
            </h4>
            <div class="grid grid-cols-2 md:grid-cols-5 gap-4">
              <div v-for="color in colorPalette.warmPaper" :key="color.name"
                   class="group cursor-pointer" @click="copyToClipboard(color.tailwind)">
                <div class="w-full aspect-square rounded-2xl border border-slate-200 shadow-sm mb-3 transition-transform group-hover:scale-[1.02]"
                     :style="{ backgroundColor: color.hex }">
                </div>
                <div class="text-xs font-bold text-slate-900">{{ color.name }}</div>
                <div class="text-[10px] text-slate-500 font-mono">{{ color.hex }}</div>
                <div class="text-[9px] text-slate-400 font-mono mt-1">{{ color.tailwind }}</div>
                <div class="text-[9px] text-slate-500 mt-1">{{ color.usage }}</div>
                <div v-if="copiedClass === color.tailwind" class="mt-2 flex items-center gap-1 text-emerald-600 text-xs">
                  <Check class="w-3 h-3" /> Copied!
                </div>
              </div>
            </div>
          </div>

          <!-- Semantic Colors -->
          <div>
            <h4 class="text-sm font-black text-slate-900 mb-4 flex items-center gap-2">
              <span class="w-2 h-2 rounded-full bg-blue-500"></span>
              Semantic Status Colors
            </h4>
            <div class="grid grid-cols-2 md:grid-cols-5 gap-4">
              <div v-for="color in colorPalette.semantic" :key="color.name"
                   class="group cursor-pointer" @click="copyToClipboard(color.tailwind)">
                <div class="w-full aspect-square rounded-2xl border border-slate-200 shadow-sm mb-3 transition-transform group-hover:scale-[1.02]"
                     :style="{ backgroundColor: color.hex }">
                </div>
                <div class="text-xs font-bold text-slate-900">{{ color.name }}</div>
                <div class="text-[10px] text-slate-500 font-mono">{{ color.hex }}</div>
                <div class="text-[9px] text-slate-400 font-mono mt-1">{{ color.tailwind }}</div>
                <div class="text-[9px] text-slate-500 mt-1">{{ color.usage }}</div>
              </div>
            </div>
          </div>

          <!-- Usage Examples -->
          <div>
            <h4 class="text-sm font-black text-slate-900 mb-4">Usage Examples</h4>
            <div class="grid md:grid-cols-3 gap-4">
              <div class="p-4 rounded-xl bg-paper border border-slate-200">
                <div class="text-[10px] font-black uppercase tracking-widest text-slate-500 mb-2">Background</div>
                <div class="p-4 rounded-lg bg-paper text-sm">bg-paper</div>
              </div>
              <div class="p-4 rounded-xl bg-white border border-slate-200">
                <div class="text-[10px] font-black uppercase tracking-widest text-slate-500 mb-2">Text</div>
                <div class="text-slate-900 text-sm">text-slate-900</div>
              </div>
              <div class="p-4 rounded-xl border-2 border-slate-200">
                <div class="text-[10px] font-black uppercase tracking-widest text-slate-500 mb-2">Border</div>
                <div class="text-slate-600 text-sm">border-slate-200</div>
              </div>
            </div>
          </div>
        </CardContent>
      </Card>

      <!-- Typography Section -->
      <Card class="rounded-[2rem] border-none shadow-sm neu-card">
        <CardHeader>
          <CardTitle class="text-xl flex items-center gap-2">
            <Type class="w-5 h-5 text-slate-700" />
            Typography
          </CardTitle>
          <CardDescription>Font sizes, weights, and tracking</CardDescription>
        </CardHeader>
        <CardContent class="space-y-8">
          <!-- Font Sizes -->
          <div>
            <h4 class="text-sm font-black text-slate-900 mb-4">Font Sizes</h4>
            <div class="space-y-3">
              <div v-for="size in typographyScale.sizes" :key="size.class"
                   class="flex items-center gap-4 p-3 rounded-xl bg-white/60 border border-slate-100">
                <div class="w-24 shrink-0">
                  <div :class="[size.class, 'font-medium text-slate-900']">Aa</div>
                </div>
                <div class="flex-1">
                  <div class="flex items-center gap-2">
                    <code class="text-xs font-mono text-emerald-600">{{ size.class }}</code>
                    <span class="text-xs text-slate-500">{{ size.size }} ({{ size.px }})</span>
                  </div>
                  <div class="text-xs text-slate-600 mt-1">{{ size.example }}</div>
                </div>
              </div>
            </div>
          </div>

          <!-- Font Weights -->
          <div>
            <h4 class="text-sm font-black text-slate-900 mb-4">Font Weights</h4>
            <div class="grid md:grid-cols-4 gap-3">
              <div v-for="weight in typographyScale.weights" :key="weight.class"
                   class="p-4 rounded-xl bg-white/60 border border-slate-100 text-center">
                <div :class="[weight.class, 'text-lg text-slate-900']">Aa</div>
                <div class="text-[9px] font-mono text-slate-500 mt-2">{{ weight.class }}</div>
                <div class="text-[9px] text-slate-400">{{ weight.weight }}</div>
                <div class="text-xs font-bold text-slate-700 mt-1">{{ weight.name }}</div>
              </div>
            </div>
          </div>

          <!-- Tracking -->
          <div>
            <h4 class="text-sm font-black text-slate-900 mb-4">Letter Spacing (Tracking)</h4>
            <div class="grid md:grid-cols-3 gap-3">
              <div v-for="track in typographyScale.tracking" :key="track.class"
                   class="p-4 rounded-xl bg-white/60 border border-slate-100">
                <div :class="[track.class, 'text-sm text-slate-900']">TRACKING</div>
                <div class="flex items-center gap-2 mt-2">
                  <code class="text-xs font-mono text-emerald-600">{{ track.class }}</code>
                  <span class="text-xs text-slate-500">{{ track.value }}</span>
                </div>
                <div class="text-xs font-bold text-slate-700 mt-1">{{ track.name }}</div>
              </div>
            </div>
          </div>

          <!-- Font Family -->
          <div class="p-4 rounded-xl bg-slate-900 border border-slate-800">
            <div class="text-[10px] font-black uppercase tracking-widest text-slate-400 mb-2">Font Family Stack</div>
            <code class="text-sm font-mono text-emerald-400">{{ typographyScale.fontFamily }}</code>
          </div>
        </CardContent>
      </Card>

      <!-- Spacing Section -->
      <Card class="rounded-[2rem] border-none shadow-sm neu-card">
        <CardHeader>
          <CardTitle class="text-xl flex items-center gap-2">
            <Ruler class="w-5 h-5 text-slate-700" />
            Spacing
          </CardTitle>
          <CardDescription>Padding, gaps, and control heights</CardDescription>
        </CardHeader>
        <CardContent class="space-y-8">
          <!-- Padding Scale -->
          <div>
            <h4 class="text-sm font-black text-slate-900 mb-4">Padding Scale</h4>
            <div class="flex flex-wrap gap-2 items-end">
              <div v-for="pad in spacingScale.padding" :key="pad.class" class="text-center">
                <div class="w-16 bg-slate-900 rounded-t-lg mx-auto" :style="{ height: pad.px }"></div>
                <div class="text-[9px] font-mono text-slate-500 mt-1">{{ pad.class }}</div>
                <div class="text-[9px] text-slate-400">{{ pad.px }}</div>
              </div>
            </div>
          </div>

          <!-- Gap Examples -->
          <div>
            <h4 class="text-sm font-black text-slate-900 mb-4">Gap Examples</h4>
            <div class="space-y-4">
              <div v-for="gap in spacingScale.gaps" :key="gap.class" class="flex items-center gap-4">
                <code class="text-xs font-mono text-emerald-600 w-16">{{ gap.class }}</code>
                <div class="flex gap-2" :class="gap.class">
                  <div class="w-12 h-12 rounded-lg bg-slate-200"></div>
                  <div class="w-12 h-12 rounded-lg bg-slate-300"></div>
                  <div class="w-12 h-12 rounded-lg bg-slate-400"></div>
                </div>
                <span class="text-xs text-slate-500">{{ gap.px }}</span>
              </div>
            </div>
          </div>

          <!-- Control Heights -->
          <div>
            <h4 class="text-sm font-black text-slate-900 mb-4">Control Heights</h4>
            <div class="space-y-3">
              <div v-for="height in spacingScale.controlHeights" :key="height.class"
                   class="flex items-center gap-4 p-3 rounded-xl bg-white/60 border border-slate-100">
                <div :class="[height.class, 'w-32 rounded-lg bg-slate-900']"></div>
                <div class="flex-1">
                  <code class="text-xs font-mono text-emerald-600">{{ height.class }}</code>
                  <span class="text-xs text-slate-500 ml-2">{{ height.px }}</span>
                  <div class="text-xs text-slate-600 mt-1">{{ height.usage }}</div>
                </div>
              </div>
            </div>
          </div>
        </CardContent>
      </Card>

      <!-- Border Radius Section -->
      <Card class="rounded-[2rem] border-none shadow-sm neu-card">
        <CardHeader>
          <CardTitle class="text-xl flex items-center gap-2">
            <Square class="w-5 h-5 text-slate-700" />
            Border Radius
          </CardTitle>
          <CardDescription>Rounded corners scale</CardDescription>
        </CardHeader>
        <CardContent class="space-y-6">
          <div class="grid md:grid-cols-3 gap-4">
            <div v-for="radius in borderRadiusScale" :key="radius.class"
                 class="p-4 rounded-xl bg-white/60 border border-slate-100">
              <div class="flex items-center gap-4 mb-3">
                <div :class="[radius.class, 'w-16 h-16 bg-slate-900']"></div>
                <div>
                  <code class="text-xs font-mono text-emerald-600">{{ radius.class }}</code>
                  <div class="text-xs text-slate-500">{{ radius.px }}</div>
                </div>
              </div>
              <div class="text-xs text-slate-600">{{ radius.usage }}</div>
            </div>
          </div>

          <!-- Example Cards -->
          <div>
            <h4 class="text-sm font-black text-slate-900 mb-4">Example Cards</h4>
            <div class="grid md:grid-cols-3 gap-4">
              <div class="p-4 rounded-xl bg-slate-900 text-white">
                <div class="text-xs font-bold mb-1">rounded-xl</div>
                <div class="text-[10px] text-slate-400">Default for cards</div>
              </div>
              <div class="p-4 rounded-2xl bg-slate-800 text-white">
                <div class="text-xs font-bold mb-1">rounded-2xl</div>
                <div class="text-[10px] text-slate-400">Large panels</div>
              </div>
              <div class="p-4 rounded-3xl bg-slate-700 text-white">
                <div class="text-xs font-bold mb-1">rounded-3xl</div>
                <div class="text-[10px] text-slate-400">Hero sections</div>
              </div>
            </div>
          </div>
        </CardContent>
      </Card>

      <!-- Shadows & Depth Section -->
      <Card class="rounded-[2rem] border-none shadow-sm neu-card">
        <CardHeader>
          <CardTitle class="text-xl flex items-center gap-2">
            <Layers class="w-5 h-5 text-slate-700" />
            Shadows & Depth
          </CardTitle>
          <CardDescription>Shadow levels and neumorphic utilities</CardDescription>
        </CardHeader>
        <CardContent class="space-y-8">
          <!-- Shadow Levels -->
          <div>
            <h4 class="text-sm font-black text-slate-900 mb-4">Shadow Levels</h4>
            <div class="grid md:grid-cols-5 gap-4">
              <div v-for="shadow in shadowLevels" :key="shadow.class"
                   class="p-4 rounded-xl bg-white border border-slate-100 text-center" :class="shadow.class">
                <div class="w-16 h-16 rounded-xl bg-slate-900 mx-auto mb-3"></div>
                <code class="text-xs font-mono text-emerald-600">{{ shadow.class }}</code>
                <div class="text-xs font-bold text-slate-700 mt-1">{{ shadow.name }}</div>
                <div class="text-[9px] text-slate-500 mt-1">{{ shadow.usage }}</div>
              </div>
            </div>
          </div>

          <!-- Neumorphic Utilities -->
          <div>
            <h4 class="text-sm font-black text-slate-900 mb-4">Neumorphic Utilities</h4>
            <div class="grid md:grid-cols-3 gap-4">
              <div v-for="neu in neumorphicUtils" :key="neu.class"
                   class="p-4 rounded-xl border border-slate-100" :class="neu.class">
                <code class="text-xs font-mono text-emerald-600">{{ neu.class }}</code>
                <div class="text-xs font-bold text-slate-900 mt-2">{{ neu.name }}</div>
                <div class="text-xs text-slate-600 mt-1">{{ neu.description }}</div>
              </div>
            </div>
          </div>

          <!-- Glassmorphism -->
          <div>
            <h4 class="text-sm font-black text-slate-900 mb-4">Glassmorphism</h4>
            <div class="grid md:grid-cols-2 gap-4">
              <div class="p-6 rounded-xl glass">
                <code class="text-xs font-mono text-emerald-600">.glass</code>
                <div class="text-xs font-bold text-slate-900 mt-2">Glass</div>
                <div class="text-xs text-slate-600 mt-1">Standard glassmorphism with blur</div>
              </div>
              <div class="p-6 rounded-xl glass-dark bg-slate-900">
                <code class="text-xs font-mono text-emerald-400">.glass-dark</code>
                <div class="text-xs font-bold text-white mt-2">Glass Dark</div>
                <div class="text-xs text-slate-400 mt-1">Dark variant for dark mode</div>
              </div>
            </div>
          </div>
        </CardContent>
      </Card>

      <!-- Animations Section -->
      <Card class="rounded-[2rem] border-none shadow-sm neu-card">
        <CardHeader>
          <CardTitle class="text-xl flex items-center gap-2">
            <Sparkles class="w-5 h-5 text-slate-700" />
            Animations
          </CardTitle>
          <CardDescription>Motion and transitions</CardDescription>
        </CardHeader>
        <CardContent class="space-y-8">
          <!-- Entrance Animations -->
          <div>
            <h4 class="text-sm font-black text-slate-900 mb-4">Entrance Animations</h4>
            <div class="grid md:grid-cols-3 gap-4">
              <div v-for="anim in animations.entrance" :key="anim.class"
                   class="p-4 rounded-xl bg-white/60 border border-slate-100" :class="anim.class">
                <code class="text-xs font-mono text-emerald-600">{{ anim.class }}</code>
                <div class="text-xs font-bold text-slate-900 mt-2">{{ anim.name }}</div>
                <div class="text-xs text-slate-600 mt-1">{{ anim.description }}</div>
              </div>
            </div>
          </div>

          <!-- Hover Effects -->
          <div>
            <h4 class="text-sm font-black text-slate-900 mb-4">Hover Effects</h4>
            <div class="grid md:grid-cols-3 gap-4">
              <div v-for="hover in animations.hover" :key="hover.class"
                   class="p-4 rounded-xl bg-white/60 border border-slate-100 cursor-pointer transition-all" :class="hover.class.replace('hover:', '')">
                <code class="text-xs font-mono text-emerald-600">{{ hover.class }}</code>
                <div class="text-xs font-bold text-slate-900 mt-2">{{ hover.name }}</div>
                <div class="text-xs text-slate-600 mt-1">{{ hover.description }}</div>
              </div>
            </div>
          </div>

          <!-- Loading Animations -->
          <div>
            <h4 class="text-sm font-black text-slate-900 mb-4">Loading Animations</h4>
            <div class="flex gap-4">
              <div class="p-4 rounded-xl bg-white/60 border border-slate-100 animate-pulse">
                <code class="text-xs font-mono text-emerald-600">animate-pulse</code>
                <div class="text-xs font-bold text-slate-900 mt-2">Pulse</div>
              </div>
              <div class="p-4 rounded-xl bg-white/60 border border-slate-100 flex items-center gap-2">
                <RefreshCcw class="w-5 h-5 animate-spin text-slate-700" />
                <div>
                  <code class="text-xs font-mono text-emerald-600">animate-spin</code>
                  <div class="text-xs font-bold text-slate-900 mt-2">Spin</div>
                </div>
              </div>
            </div>
          </div>

          <!-- Transition Durations -->
          <div>
            <h4 class="text-sm font-black text-slate-900 mb-4">Transition Durations</h4>
            <div class="grid md:grid-cols-4 gap-3">
              <div v-for="trans in animations.transitions" :key="trans.class"
                   class="p-4 rounded-xl bg-white/60 border border-slate-100">
                <code class="text-xs font-mono text-emerald-600">{{ trans.class }}</code>
                <div class="text-xs font-bold text-slate-900 mt-2">{{ trans.name }}</div>
                <div class="text-[9px] text-slate-500 mt-1">{{ trans.duration }}</div>
              </div>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>

    <!-- Components Tab -->
    <div v-if="activeTab === 'components'" class="space-y-6 animate-fade-in-up delay-150">
      
      <!-- Buttons Section -->
      <Card class="rounded-[2rem] border-none shadow-sm neu-card">
        <CardHeader>
          <CardTitle class="text-xl flex items-center gap-2">
            <Component class="w-5 h-5 text-slate-700" />
            Buttons
          </CardTitle>
          <CardDescription>All button variants and sizes</CardDescription>
        </CardHeader>
        <CardContent class="space-y-8">
          <!-- Button Variants -->
          <div>
            <h4 class="text-sm font-black text-slate-900 mb-4">Variants</h4>
            <div class="flex flex-wrap gap-3">
              <Button v-for="btn in buttonVariants" :key="btn.variant" :variant="btn.variant as any">
                {{ btn.variant }}
              </Button>
            </div>
            <div class="grid md:grid-cols-4 gap-3 mt-4">
              <div v-for="btn in buttonVariants" :key="btn.variant"
                   class="p-3 rounded-xl bg-white/60 border border-slate-100">
                <code class="text-xs font-mono text-emerald-600">variant="{{ btn.variant }}"</code>
                <div class="text-xs text-slate-600 mt-1">{{ btn.description }}</div>
              </div>
            </div>
          </div>

          <!-- Button Sizes -->
          <div>
            <h4 class="text-sm font-black text-slate-900 mb-4">Sizes</h4>
            <div class="flex flex-wrap items-center gap-3">
              <Button size="sm">Small</Button>
              <Button>Default</Button>
              <Button size="lg">Large</Button>
              <Button size="icon"><Eye class="w-4 h-4" /></Button>
            </div>
            <div class="grid md:grid-cols-4 gap-3 mt-4">
              <div v-for="size in buttonSizes" :key="size.size"
                   class="p-3 rounded-xl bg-white/60 border border-slate-100">
                <code class="text-xs font-mono text-emerald-600">size="{{ size.size }}"</code>
                <div class="text-xs text-slate-500 mt-1">{{ size.height }}</div>
                <div class="text-xs text-slate-600 mt-1">{{ size.usage }}</div>
              </div>
            </div>
          </div>
        </CardContent>
      </Card>

      <!-- Input Fields Section -->
      <Card class="rounded-[2rem] border-none shadow-sm neu-card">
        <CardHeader>
          <CardTitle class="text-xl flex items-center gap-2">
            <Input class="w-5 h-5 text-slate-700" style="display: none;" />
            Input Fields
          </CardTitle>
          <CardDescription>Different input states</CardDescription>
        </CardHeader>
        <CardContent class="space-y-6">
          <div class="grid md:grid-cols-2 gap-4">
            <div v-for="state in inputStates" :key="state.state">
              <div class="text-[10px] font-black uppercase tracking-widest text-slate-500 mb-2">{{ state.state }}</div>
              <Input 
                :placeholder="`${state.state} state`"
                :class="state.class"
                :disabled="state.state === 'disabled'"
              />
              <code class="text-xs font-mono text-emerald-600 mt-2 block">{{ state.class }}</code>
              <div class="text-xs text-slate-600 mt-1">{{ state.description }}</div>
            </div>
          </div>
        </CardContent>
      </Card>

      <!-- Cards Section -->
      <Card class="rounded-[2rem] border-none shadow-sm neu-card">
        <CardHeader>
          <CardTitle class="text-xl flex items-center gap-2">
            <Layers class="w-5 h-5 text-slate-700" />
            Cards
          </CardTitle>
          <CardDescription>Card variants</CardDescription>
        </CardHeader>
        <CardContent class="space-y-6">
          <div class="grid md:grid-cols-3 gap-4">
            <div v-for="card in cardTypes" :key="card.type" :class="['p-6', card.class]">
              <div class="text-sm font-bold text-slate-900 mb-2">{{ card.type }}</div>
              <p class="text-xs text-slate-600 mb-3">{{ card.description }}</p>
              <code class="text-xs font-mono text-emerald-600">{{ card.class }}</code>
            </div>
          </div>
        </CardContent>
      </Card>

      <!-- Badges Section -->
      <Card class="rounded-[2rem] border-none shadow-sm neu-card">
        <CardHeader>
          <CardTitle class="text-xl flex items-center gap-2">
            <Badge class="w-5 h-5 text-slate-700" style="display: none;" />
            Badges
          </CardTitle>
          <CardDescription>Status and category badges</CardDescription>
        </CardHeader>
        <CardContent>
          <div class="flex flex-wrap gap-2">
            <Badge variant="default">Default</Badge>
            <Badge variant="secondary">Secondary</Badge>
            <Badge variant="destructive">Destructive</Badge>
            <Badge variant="outline">Outline</Badge>
            <Badge class="bg-emerald-500 text-white">Success</Badge>
            <Badge class="bg-amber-500 text-white">Warning</Badge>
            <Badge class="bg-blue-500 text-white">Info</Badge>
          </div>
        </CardContent>
      </Card>
    </div>

    <!-- Guidelines Tab -->
    <Card v-if="activeTab === 'guidelines'" class="rounded-[2rem] border-none shadow-sm neu-card animate-fade-in-up delay-150">
      <CardHeader>
        <CardTitle class="text-xl flex items-center gap-2">
          <Lightbulb class="w-5 h-5 text-slate-700" />
          Usage Guidelines
        </CardTitle>
        <CardDescription>Best practices and do's & don'ts</CardDescription>
      </CardHeader>
      <CardContent class="space-y-8">
        <!-- Colors Guidelines -->
        <div>
          <h4 class="text-lg font-black text-slate-900 mb-4 flex items-center gap-2">
            <Palette class="w-5 h-5 text-slate-700" />
            Color Accessibility
          </h4>
          <div class="grid md:grid-cols-2 gap-4">
            <div class="p-5 rounded-2xl bg-emerald-50/60 border border-emerald-100">
              <div class="flex items-center gap-2 mb-3">
                <CheckCircle2 class="w-5 h-5 text-emerald-600" />
                <span class="text-sm font-bold text-emerald-900">Do's</span>
              </div>
              <ul class="text-sm text-emerald-800 space-y-2">
                <li>✓ Use semantic color tokens for status indicators</li>
                <li>✓ Ensure minimum contrast ratio of 4.5:1 for text</li>
                <li>✓ Use Warm Paper palette for backgrounds</li>
                <li>✓ Test colors in both light and dark modes</li>
              </ul>
            </div>
            <div class="p-5 rounded-2xl bg-red-50/60 border border-red-100">
              <div class="flex items-center gap-2 mb-3">
                <XCircle class="w-5 h-5 text-red-500" />
                <span class="text-sm font-bold text-red-900">Don'ts</span>
              </div>
              <ul class="text-sm text-red-800 space-y-2">
                <li>✗ Don't hardcode hex values in components</li>
                <li>✗ Don't use color alone to convey meaning</li>
                <li>✗ Don't create custom color palettes</li>
                <li>✗ Don't use low contrast text on backgrounds</li>
              </ul>
            </div>
          </div>
        </div>

        <!-- Border Radius Guidelines -->
        <div>
          <h4 class="text-lg font-black text-slate-900 mb-4 flex items-center gap-2">
            <Square class="w-5 h-5 text-slate-700" />
            When to Use Which Radius
          </h4>
          <div class="space-y-3">
            <div class="p-4 rounded-xl bg-white/60 border border-slate-100 flex items-center gap-4">
              <div class="w-12 h-12 rounded-md bg-slate-900"></div>
              <div>
                <code class="text-xs font-mono text-emerald-600">rounded-md (6px)</code>
                <div class="text-sm text-slate-700">Small elements: badges, tags, small buttons</div>
              </div>
            </div>
            <div class="p-4 rounded-xl bg-white/60 border border-slate-100 flex items-center gap-4">
              <div class="w-12 h-12 rounded-xl bg-slate-900"></div>
              <div>
                <code class="text-xs font-mono text-emerald-600">rounded-xl (12px)</code>
                <div class="text-sm text-slate-700">Default: cards, modals, standard buttons</div>
              </div>
            </div>
            <div class="p-4 rounded-xl bg-white/60 border border-slate-100 flex items-center gap-4">
              <div class="w-12 h-12 rounded-2xl bg-slate-900"></div>
              <div>
                <code class="text-xs font-mono text-emerald-600">rounded-2xl (16px)</code>
                <div class="text-sm text-slate-700">Large panels, hero sections, feature cards</div>
              </div>
            </div>
            <div class="p-4 rounded-xl bg-white/60 border border-slate-100 flex items-center gap-4">
              <div class="w-12 h-12 rounded-full bg-slate-900"></div>
              <div>
                <code class="text-xs font-mono text-emerald-600">rounded-full</code>
                <div class="text-sm text-slate-700">Avatars, pills, floating action buttons</div>
              </div>
            </div>
          </div>
        </div>

        <!-- Animation Guidelines -->
        <div>
          <h4 class="text-lg font-black text-slate-900 mb-4 flex items-center gap-2">
            <Sparkles class="w-5 h-5 text-slate-700" />
            Animation Timing Guidelines
          </h4>
          <div class="p-5 rounded-2xl bg-slate-50 border border-slate-100">
            <div class="grid md:grid-cols-4 gap-4">
              <div class="text-center">
                <div class="text-2xl font-black text-slate-900">150ms</div>
                <div class="text-xs text-slate-600 mt-1">Fast interactions</div>
                <div class="text-[10px] text-slate-400 mt-1">Small UI elements</div>
              </div>
              <div class="text-center">
                <div class="text-2xl font-black text-slate-900">300ms</div>
                <div class="text-xs text-slate-600 mt-1">Standard transitions</div>
                <div class="text-[10px] text-slate-400 mt-1">Most animations</div>
              </div>
              <div class="text-center">
                <div class="text-2xl font-black text-slate-900">500ms</div>
                <div class="text-xs text-slate-600 mt-1">Smooth transitions</div>
                <div class="text-[10px] text-slate-400 mt-1">Page transitions</div>
              </div>
              <div class="text-center">
                <div class="text-2xl font-black text-slate-900">700ms</div>
                <div class="text-xs text-slate-600 mt-1">Entrance animations</div>
                <div class="text-[10px] text-slate-400 mt-1">Hero elements</div>
              </div>
            </div>
          </div>
          <div class="mt-4 p-4 rounded-xl bg-amber-50/60 border border-amber-100">
            <div class="flex items-start gap-3">
              <Info class="w-5 h-5 text-amber-600 shrink-0 mt-0.5" />
              <div>
                <div class="text-sm font-bold text-amber-900">Animation Best Practices</div>
                <ul class="text-sm text-amber-800 space-y-1 mt-2">
                  <li>• Always provide visual feedback for user actions</li>
                  <li>• Keep animations subtle and purposeful</li>
                  <li>• Use easing curves for natural motion (cubic-bezier)</li>
                  <li>• Respect user preferences for reduced motion</li>
                </ul>
              </div>
            </div>
          </div>
        </div>

        <!-- Spacing Guidelines -->
        <div>
          <h4 class="text-lg font-black text-slate-900 mb-4 flex items-center gap-2">
            <Ruler class="w-5 h-5 text-slate-700" />
            Spacing Principles
          </h4>
          <div class="grid md:grid-cols-2 gap-4">
            <div class="p-5 rounded-2xl bg-emerald-50/60 border border-emerald-100">
              <div class="flex items-center gap-2 mb-3">
                <CheckCircle2 class="w-5 h-5 text-emerald-600" />
                <span class="text-sm font-bold text-emerald-900">Do's</span>
              </div>
              <ul class="text-sm text-emerald-800 space-y-2">
                <li>✓ Use the 8px grid system (p-2, p-4, p-6, p-8)</li>
                <li>✓ Maintain consistent gaps between related elements</li>
                <li>✓ Use generous padding for touch targets (min 44px)</li>
                <li>✓ Apply consistent spacing within card components</li>
              </ul>
            </div>
            <div class="p-5 rounded-2xl bg-red-50/60 border border-red-100">
              <div class="flex items-center gap-2 mb-3">
                <XCircle class="w-5 h-5 text-red-500" />
                <span class="text-sm font-bold text-red-900">Don'ts</span>
              </div>
              <ul class="text-sm text-red-800 space-y-2">
                <li>✗ Don't use arbitrary pixel values</li>
                <li>✗ Don't mix different gap sizes inconsistently</li>
                <li>✗ Don't create touch targets smaller than 44px</li>
                <li>✗ Don't overcrowd components with insufficient padding</li>
              </ul>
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

    <!-- Colors Tab (Legacy - kept for backward compatibility) -->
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
      </CardContent>
    </Card>
  </div>
</template>
