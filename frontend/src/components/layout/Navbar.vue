<script setup lang="ts">
import { ref, computed, inject, onMounted, watch } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { Button } from '@/components/ui/button'
import { Sheet, SheetContent, SheetTrigger } from '@/components/ui/sheet'
import { Separator } from '@/components/ui/separator'
import { Avatar, AvatarFallback, AvatarImage } from '@/components/ui/avatar'
import { HoverCard, HoverCardContent, HoverCardTrigger } from '@/components/ui/hover-card'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import AssistantOrb from '@/components/assistant/orb/AssistantOrb.vue'
import {
  Menu,
  LayoutDashboard,
  Users,
  Banknote,
  FileText,
  LogOut,
  Settings,
  BookOpen,
  Book,
  Sparkles,
  CreditCard,
  Palette,
  Shield,
  User,
  ReceiptText,
  Check,
  ChevronDown,
} from 'lucide-vue-next'

import { useAssistant } from '@/composables/useAssistant'
import { useAssistantSheet } from '@/composables/useAssistantSheet'
import { useAIAssistantTasks, type AssistantTask } from '@/composables/useAIAssistantTasks'
import { useUIPreferences } from '@/composables/useUIPreferences'
import { usePerspective, type Perspective } from '@/composables/usePerspective'
import { useAuth } from '@/composables/useAuth'
import { api } from '@/services/api'
import { resolveAvatarUrl, avatarInitials } from '@/lib/avatar'

interface MenuItem {
  label: string
  icon: any
  path: string
  external?: boolean
  activePrefixes?: string[]
}

interface MenuGroup {
  id: string
  label: string
  icon: any
  items: MenuItem[]
}

interface PerspectiveOption {
  id: Perspective
  label: string
  icon: any
  colorClass: string
}

const { logout, user } = useAuth()
const { perspective, isActualOwner } = usePerspective()

const { preferences } = useUIPreferences()
const { state: assistantState } = useAssistant()
const { open: openAssistantSheet } = useAssistantSheet()
const { recentTasks, activeTasksCount, getStatusMeta } = useAIAssistantTasks()
const hoveredOrbTaskId = ref<string | null>(null)

const globalLogout = inject<(fn: () => Promise<void>) => Promise<void>>('globalLogout')

const showOrbInNavbar = computed(() => preferences.value.orbPosition === 'navbar')
const orbDotOffsets: Array<Record<string, string>> = [
  { top: '-2px', left: '2px' },
  { top: '8px', left: '-5px' },
  { bottom: '9px', left: '-5px' },
  { bottom: '-2px', left: '7px' },
  { top: '14px', left: '-4px' },
]

const orbTaskDots = computed(() => {
  return recentTasks.value
    .filter((task) => task.isUnread)
    .slice(0, orbDotOffsets.length)
    .map((task, index) => ({
      task,
      style: orbDotOffsets[index] || {},
    }))
})

const unreadTasksCount = computed(() => orbTaskDots.value.length)

const hoveredOrbTask = computed<AssistantTask | null>(() => {
  if (!hoveredOrbTaskId.value) return null
  return recentTasks.value.find((task) => task.id === hoveredOrbTaskId.value) || null
})
const router = useRouter()
const route = useRoute()
const isOpen = ref(false)
const permissions = ref<any>(null)

const hasAccountantRole = computed(() => {
  const roles = Array.isArray(permissions.value?.roles) ? permissions.value.roles : []
  return roles.includes('accountant')
})
const isAccountantMode = computed(() => hasAccountantRole.value && !isActualOwner.value)
const isAccountantNavigation = computed(() => isAccountantMode.value || perspective.value === 'accountant')
const showSubscriptionMenuItem = computed(() => perspective.value === 'psychologist' && !isAccountantMode.value)
const showPerspectiveShortcuts = computed(() => isActualOwner.value)
const showGeneralAccountActions = computed(() => !isAccountantNavigation.value)
const profile = ref<any>(null)

const perspectiveOptions: PerspectiveOption[] = [
  { id: 'owner', label: 'Admin/Dono', icon: Shield, colorClass: 'bg-slate-700 text-white' },
  { id: 'psychologist', label: 'Psicólogo', icon: User, colorClass: 'bg-emerald-600 text-white' },
  { id: 'accountant', label: 'Contador', icon: ReceiptText, colorClass: 'bg-blue-600 text-white' },
  { id: 'patient', label: 'Paciente', icon: Users, colorClass: 'bg-green-500 text-white' },
]

const defaultPerspectiveOption: PerspectiveOption = {
  id: 'psychologist',
  label: 'Psicólogo',
  icon: User,
  colorClass: 'bg-emerald-600 text-white',
}

const currentPerspectiveOption = computed<PerspectiveOption>(() => {
  return perspectiveOptions.find((item) => item.id === perspective.value) ?? defaultPerspectiveOption
})

const profileName = computed(() => {
  if (perspective.value === 'owner') return 'Admin SaaS'
  if (isAccountantNavigation.value) return 'Contador'
  if (perspective.value === 'patient') return 'Paciente Exemplo'
  return profile.value?.name || user.value?.displayName || 'Psicólogo'
})

const profileAvatar = computed(() => {
  const googleAvatar = user.value?.photoURL || ''
  return resolveAvatarUrl(profile.value, googleAvatar)
})

const profileInitials = computed(() => {
  return avatarInitials(profileName.value)
})

const menuGroups = computed<MenuGroup[]>(() => {
  if (isAccountantNavigation.value) {
    return [
      {
        id: 'accounting',
        label: 'Contábil',
        icon: ReceiptText,
        items: [{ label: 'Portal do Contador', icon: ReceiptText, path: '/accountant' }],
      },
      {
        id: 'resources',
        label: 'Recursos',
        icon: Book,
        items: [{ label: 'Documentação', icon: Book, path: '/docs', activePrefixes: ['/docs'] }],
      },
    ]
  }

  if (perspective.value === 'patient') {
    return [
      {
        id: 'patient',
        label: 'Paciente',
        icon: Users,
        items: [{ label: 'Meus Documentos', icon: FileText, path: '/records' }],
      },
      {
        id: 'resources',
        label: 'Recursos',
        icon: Book,
        items: [{ label: 'Documentação', icon: Book, path: '/docs', activePrefixes: ['/docs'] }],
      },
    ]
  }

  if (perspective.value === 'owner') {
    return [
      {
        id: 'admin',
        label: 'Administração',
        icon: Shield,
        items: [
          { label: 'Dashboard SaaS', icon: LayoutDashboard, path: '/dashboard' },
          { label: 'Curadoria IA', icon: BookOpen, path: '/curator' },
          { label: 'Orb Studio', icon: Palette, path: '/admin/orb', activePrefixes: ['/admin/orb'] },
        ],
      },
      {
        id: 'operations',
        label: 'Operação',
        icon: Users,
        items: [
          { label: 'Pacientes', icon: Users, path: '/patients', activePrefixes: ['/patients'] },
          { label: 'Prontuário', icon: FileText, path: '/records' },
          { label: 'Financeiro', icon: Banknote, path: '/finance', activePrefixes: ['/finance'] },
        ],
      },
      {
        id: 'resources',
        label: 'Recursos',
        icon: Sparkles,
        items: [
          { label: 'Extrato IA', icon: Sparkles, path: '/ai/extrato', activePrefixes: ['/ai/extrato'] },
          { label: 'Galeria Orb', icon: Sparkles, path: '/orb-test', activePrefixes: ['/orb-test'] },
          { label: 'Documentação', icon: Book, path: '/docs', activePrefixes: ['/docs'] },
        ],
      },
    ]
  }

  const financeItems: MenuItem[] = [{ label: 'Financeiro', icon: Banknote, path: '/finance', activePrefixes: ['/finance'] }]
  if (showSubscriptionMenuItem.value) {
    financeItems.push({ label: 'Assinatura', icon: CreditCard, path: '/subscription' })
  }

  return [
    {
      id: 'clinic',
      label: 'Clínica',
      icon: LayoutDashboard,
      items: [
        { label: 'Agenda', icon: LayoutDashboard, path: '/dashboard' },
        { label: 'Pacientes', icon: Users, path: '/patients', activePrefixes: ['/patients'] },
        { label: 'Prontuário', icon: FileText, path: '/records' },
      ],
    },
    {
      id: 'finance',
      label: 'Financeiro',
      icon: Banknote,
      items: financeItems,
    },
    {
      id: 'resources',
      label: 'Recursos',
      icon: Sparkles,
      items: [
        { label: 'Extrato IA', icon: Sparkles, path: '/ai/extrato', activePrefixes: ['/ai/extrato'] },
        { label: 'Documentação', icon: Book, path: '/docs', activePrefixes: ['/docs'] },
      ],
    },
  ]
})

const isMenuItemActive = (item: MenuItem) => {
  if (item.external) return false
  if (route.path === item.path) return true
  return item.activePrefixes?.some((prefix) => route.path.startsWith(prefix)) ?? false
}

const isMenuGroupActive = (group: MenuGroup) => {
  return group.items.some((item) => isMenuItemActive(item))
}

const formatTaskTimestamp = (isoDate: string) => {
  const date = new Date(isoDate)
  if (Number.isNaN(date.getTime())) return ''
  return date.toLocaleString('pt-BR', {
    day: '2-digit',
    month: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
  })
}

const compactTaskUpdate = (text: string) => {
  const value = String(text || '').trim()
  if (value.length <= 62) return value
  return `${value.slice(0, 59)}...`
}

const openAssistantChat = () => {
  openAssistantSheet({ channel: 'chat' })
}

const openTaskDetailFromOrb = (taskId: string) => {
  openAssistantSheet({ channel: 'tasks', taskId })
  hoveredOrbTaskId.value = null
}

const setPerspectiveAndNavigate = async (target: Perspective) => {
  perspective.value = target

  if (target === 'patient') {
    await router.push('/records')
  } else if (target === 'accountant') {
    await router.push('/accountant')
  } else {
    await router.push('/dashboard')
  }

  isOpen.value = false
}

const handleLogout = async () => {
  if (globalLogout) {
    await globalLogout(async () => {
      await logout()
      router.push('/login')
    })
  } else {
    await logout()
    router.push('/login')
  }
}

const goToProfile = () => {
  router.push('/settings')
}

const goToSubscription = () => {
  if (!showSubscriptionMenuItem.value) return
  router.push('/subscription')
}

const fetchProfile = async () => {
  if (!user.value) return
  if (perspective.value !== 'psychologist' || isAccountantNavigation.value) return
  try {
    profile.value = await api.get('/psychologists/me')
  } catch (error) {
    console.error('Failed to fetch profile avatar:', error)
  }
}

const fetchPermissions = async () => {
  if (!user.value) return
  try {
    permissions.value = await api.get('/psychologists/permissions')
  } catch (error) {
    console.error('Failed to fetch permissions in navbar:', error)
  }
}

onMounted(async () => {
  if (!user.value) return
  await fetchPermissions()
  await fetchProfile()
})
watch(perspective, () => {
  if (!user.value) return
  fetchProfile()
})
watch(
  user,
  async (currentUser) => {
    if (!currentUser) {
      permissions.value = null
      profile.value = null
      return
    }
    await fetchPermissions()
    await fetchProfile()
  },
  { immediate: true },
)

watch(recentTasks, (tasks) => {
  if (tasks.length === 0) {
    hoveredOrbTaskId.value = null
    return
  }
  if (hoveredOrbTaskId.value && !tasks.some((task) => task.id === hoveredOrbTaskId.value)) {
    hoveredOrbTaskId.value = null
  }
}, { immediate: true })
</script>

<template>
  <nav class="border-b border-slate-200/50 bg-white/90 backdrop-blur-md sticky top-0 z-50 shadow-sm transition-all duration-300">
    <div class="flex h-16 items-center px-4 md:px-8 max-w-7xl mx-auto justify-between">
      <div class="flex items-center gap-3">
        <div v-if="showOrbInNavbar" class="group/orb relative">
          <button
            type="button"
            class="relative rounded-full p-0.5 transition-transform duration-300 hover:scale-105 active:scale-95"
            title="AI Assistant"
            @click="openAssistantChat"
          >
            <AssistantOrb
              :size="36"
              :state="assistantState"
              :audio-reactive="true"
              class="transition-opacity ring-2 ring-transparent group-hover/orb:ring-slate-100 rounded-full"
            />
          </button>

          <div class="absolute -inset-3 pointer-events-none">
            <button
              v-for="dot in orbTaskDots"
              :key="dot.task.id"
              type="button"
              :style="dot.style"
              :class="[
                'absolute h-2.5 w-2.5 rounded-full border transition-all duration-300 pointer-events-auto',
                getStatusMeta(dot.task.status).dotClass,
                hoveredOrbTaskId === dot.task.id
                  ? 'opacity-100 scale-110 ring-2 ring-emerald-200/70'
                  : 'opacity-30 scale-90 group-hover/orb:opacity-95 group-hover/orb:scale-105'
              ]"
              @mouseenter="hoveredOrbTaskId = dot.task.id"
              @mouseleave="hoveredOrbTaskId = null"
              @click.stop="openTaskDetailFromOrb(dot.task.id)"
            >
              <span class="sr-only">{{ dot.task.title }}</span>
            </button>

            <div
              v-if="hoveredOrbTask"
              class="absolute top-full left-0 mt-3 w-[240px] rounded-2xl border border-slate-700/80 bg-slate-950/95 px-3 py-2.5 shadow-2xl pointer-events-none z-20"
            >
              <div class="flex items-center justify-between gap-2">
                <span class="text-[10px] font-black uppercase tracking-[0.12em] text-slate-200">Tarefa IA</span>
                <span :class="['rounded-full border px-2 py-0.5 text-[10px] font-bold', getStatusMeta(hoveredOrbTask.status).chipClass]">
                  {{ getStatusMeta(hoveredOrbTask.status).label }}
                </span>
              </div>
              <p class="mt-1 text-[11px] font-semibold text-slate-100 truncate">{{ hoveredOrbTask.title }}</p>
              <p class="mt-1 text-[10px] text-slate-300 leading-tight">{{ compactTaskUpdate(hoveredOrbTask.latestUpdate) }}</p>
              <p class="mt-1 text-[9px] text-slate-400">{{ formatTaskTimestamp(hoveredOrbTask.updatedAt) }}</p>
            </div>
          </div>

          <div class="absolute -top-0.5 -right-0.5 flex h-3.5 w-3.5 pointer-events-none">
            <span class="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75"></span>
            <span class="relative inline-flex rounded-full h-3.5 w-3.5 bg-emerald-500 border border-white/60"></span>
          </div>

          <div class="absolute top-full left-0 mt-2 opacity-0 group-hover/orb:opacity-100 translate-y-2 group-hover/orb:translate-y-0 transition-all duration-300 pointer-events-none">
            <div class="px-2.5 py-1 rounded-xl border border-emerald-500/35 bg-slate-950/90 text-[9px] font-bold text-emerald-300 uppercase tracking-wider whitespace-nowrap shadow-2xl">
              {{ unreadTasksCount > 0 ? `${unreadTasksCount} novidade(s)` : (activeTasksCount > 0 ? `${activeTasksCount} tarefa(s) ativa(s)` : 'Falar com Assistente') }}
            </div>
          </div>
        </div>

        <AssistantOrb v-else :size="36" variant="logo" state="idle" :audio-reactive="false" class="flex-shrink-0" />
        <button
          v-if="showOrbInNavbar"
          type="button"
          class="font-bold text-lg hidden md:block text-slate-900 text-left"
          @click="openAssistantChat"
        >
          RorschApp
        </button>
        <span v-else class="font-bold text-lg hidden md:block text-slate-900">RorschApp</span>
      </div>

      <div class="hidden md:flex items-center gap-2">
        <HoverCard v-for="group in menuGroups" :key="group.id" :open-delay="80" :close-delay="120">
          <HoverCardTrigger as-child>
            <Button
              variant="ghost"
              class="h-9 gap-2 rounded-full px-4 text-sm font-medium transition-all duration-300 hover:scale-[1.02] active:scale-95"
              :class="isMenuGroupActive(group) ? 'bg-slate-900 text-white shadow-md hover:bg-slate-800' : 'text-slate-500 hover:text-slate-900 hover:bg-slate-100/60'"
            >
              <component :is="group.icon" class="w-4 h-4" />
              {{ group.label }}
              <ChevronDown class="w-4 h-4 opacity-60" />
            </Button>
          </HoverCardTrigger>
          <HoverCardContent align="start" side="bottom" :side-offset="10" class="w-72 rounded-2xl p-2 bg-white/95 backdrop-blur-xl border-slate-100 shadow-xl">
            <p class="px-2 pb-2 pt-1 text-[11px] font-bold uppercase tracking-widest text-slate-500">
              {{ group.label }}
            </p>
            <div class="space-y-1">
              <template v-for="item in group.items" :key="item.path">
                <a
                  v-if="item.external"
                  :href="item.path"
                  target="_blank"
                  rel="noopener noreferrer"
                  class="flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium text-slate-600 transition-colors hover:bg-slate-100/80 hover:text-slate-900"
                >
                  <component :is="item.icon" class="w-4 h-4" />
                  {{ item.label }}
                </a>
                <router-link v-else :to="item.path" class="block">
                  <span
                    class="flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition-colors"
                    :class="isMenuItemActive(item) ? 'bg-slate-900 text-white' : 'text-slate-600 hover:bg-slate-100/80 hover:text-slate-900'"
                  >
                    <component :is="item.icon" class="w-4 h-4" />
                    {{ item.label }}
                  </span>
                </router-link>
              </template>
            </div>
          </HoverCardContent>
        </HoverCard>

        <DropdownMenu v-if="showPerspectiveShortcuts">
          <DropdownMenuTrigger as-child>
            <Button
              variant="ghost"
              class="ml-1 h-10 w-10 rounded-full border border-slate-200 bg-white p-0 shadow-sm hover:bg-slate-50 hover:shadow"
              :title="`Atalho de visão: ${currentPerspectiveOption.label}`"
            >
              <span :class="['h-8 w-8 rounded-full flex items-center justify-center', currentPerspectiveOption.colorClass]">
                <component :is="currentPerspectiveOption.icon" class="w-4 h-4" />
              </span>
            </Button>
          </DropdownMenuTrigger>
          <DropdownMenuContent align="end" class="w-60 rounded-2xl p-2 bg-white/95 backdrop-blur-xl border-slate-100 shadow-xl">
            <DropdownMenuLabel class="font-bold text-slate-900">Alternar Visão</DropdownMenuLabel>
            <DropdownMenuSeparator class="bg-slate-100" />
            <DropdownMenuItem
              v-for="option in perspectiveOptions"
              :key="option.id"
              class="rounded-xl cursor-pointer focus:bg-slate-50 text-slate-700"
              @click="setPerspectiveAndNavigate(option.id)"
            >
              <span :class="['mr-2 h-6 w-6 rounded-full flex items-center justify-center', option.colorClass]">
                <component :is="option.icon" class="w-3.5 h-3.5" />
              </span>
              <span class="flex-1">{{ option.label }}</span>
              <Check v-if="perspective === option.id" class="w-4 h-4 text-emerald-600" />
            </DropdownMenuItem>
          </DropdownMenuContent>
        </DropdownMenu>
      </div>

      <div class="flex items-center gap-4">
        <div class="hidden md:flex items-center gap-3 pl-4 border-l border-slate-200">
          <div class="text-right hidden lg:block">
            <p class="text-xs font-semibold text-slate-900">{{ profileName }}</p>
            <p class="text-[10px] text-slate-500 uppercase tracking-widest font-bold">{{ currentPerspectiveOption.label }}</p>
          </div>

          <DropdownMenu>
            <DropdownMenuTrigger>
              <Avatar class="h-9 w-9 cursor-pointer hover:ring-2 hover:ring-slate-200 transition-all hover:scale-110 active:scale-90 hover:shadow-lg">
                <AvatarImage :src="profileAvatar" />
                <AvatarFallback>{{ profileInitials }}</AvatarFallback>
              </Avatar>
            </DropdownMenuTrigger>
            <DropdownMenuContent align="end" class="w-56 rounded-2xl p-2 bg-white/95 backdrop-blur-xl border-slate-100 shadow-xl">
              <DropdownMenuLabel class="font-bold text-slate-900">Minha Conta</DropdownMenuLabel>
              <DropdownMenuSeparator class="bg-slate-100" />

              <DropdownMenuItem
                v-if="showGeneralAccountActions"
                @click="goToProfile"
                class="rounded-xl cursor-pointer focus:bg-slate-50 focus:text-slate-900 text-slate-600"
              >
                <Settings class="mr-2 h-4 w-4" />
                <span>Perfil & Configurações</span>
              </DropdownMenuItem>

              <DropdownMenuItem
                v-if="showSubscriptionMenuItem"
                @click="goToSubscription"
                class="rounded-xl cursor-pointer focus:bg-slate-50 focus:text-slate-900 text-slate-600"
              >
                <CreditCard class="mr-2 h-4 w-4" />
                <span>Assinatura</span>
              </DropdownMenuItem>

              <DropdownMenuSeparator class="bg-slate-100" />
              <DropdownMenuItem @click="handleLogout" class="rounded-xl cursor-pointer focus:bg-red-50 focus:text-red-600 text-red-500">
                <LogOut class="mr-2 h-4 w-4" />
                <span>Sair da conta</span>
              </DropdownMenuItem>
            </DropdownMenuContent>
          </DropdownMenu>
        </div>

        <Sheet v-model:open="isOpen">
          <SheetTrigger asChild>
            <Button variant="ghost" size="icon" class="md:hidden">
              <Menu class="w-5 h-5" />
            </Button>
          </SheetTrigger>
          <SheetContent side="left" class="w-[300px] sm:w-[350px] flex flex-col gap-6">
            <div class="flex items-center gap-3 px-2">
              <AssistantOrb :size="36" variant="logo" state="idle" :audio-reactive="false" class="flex-shrink-0" />
              <span class="font-bold text-lg">RorschApp</span>
            </div>

            <Separator />

            <nav class="flex flex-col gap-4">
              <div v-for="group in menuGroups" :key="`mobile-${group.id}`" class="space-y-1">
                <p class="text-xs font-bold uppercase tracking-wider text-slate-400 px-2">{{ group.label }}</p>
                <template v-for="item in group.items" :key="item.path">
                  <a v-if="item.external" :href="item.path" target="_blank" rel="noopener noreferrer" @click="isOpen = false">
                    <Button variant="ghost" class="w-full justify-start gap-3 h-11 text-sm rounded-xl text-slate-500">
                      <component :is="item.icon" class="w-4 h-4" />
                      {{ item.label }}
                    </Button>
                  </a>
                  <router-link v-else :to="item.path" @click="isOpen = false">
                    <Button
                      :variant="isMenuItemActive(item) ? 'secondary' : 'ghost'"
                      class="w-full justify-start gap-3 h-11 text-sm rounded-xl"
                      :class="isMenuItemActive(item) ? 'bg-slate-100 font-bold' : 'text-slate-500'"
                    >
                      <component :is="item.icon" class="w-4 h-4" />
                      {{ item.label }}
                    </Button>
                  </router-link>
                </template>
              </div>
            </nav>

            <div v-if="showPerspectiveShortcuts" class="space-y-2">
              <Separator class="my-2" />
              <p class="text-xs font-bold uppercase tracking-wider text-slate-400 px-2">Atalhos de Visão</p>
              <Button
                v-for="option in perspectiveOptions"
                :key="option.id"
                variant="ghost"
                class="w-full justify-start gap-3 h-11 rounded-xl"
                :class="perspective === option.id ? 'bg-slate-100 text-slate-900 font-semibold' : 'text-slate-600'"
                @click="setPerspectiveAndNavigate(option.id)"
              >
                <span :class="['h-6 w-6 rounded-full flex items-center justify-center', option.colorClass]">
                  <component :is="option.icon" class="w-3.5 h-3.5" />
                </span>
                {{ option.label }}
              </Button>
            </div>

            <div class="space-y-1">
              <Separator class="my-2" />
              <p class="text-xs font-bold uppercase tracking-wider text-slate-400 px-2">Minha Conta</p>

              <Button v-if="showGeneralAccountActions" variant="ghost" class="w-full justify-start gap-3 h-11 rounded-xl text-slate-600" @click="goToProfile(); isOpen = false">
                <Settings class="w-5 h-5" />
                Perfil & Configurações
              </Button>

              <Button
                v-if="showSubscriptionMenuItem"
                variant="ghost"
                class="w-full justify-start gap-3 h-11 rounded-xl text-slate-600"
                @click="goToSubscription(); isOpen = false"
              >
                <CreditCard class="w-5 h-5" />
                Assinatura
              </Button>
            </div>

            <div class="mt-auto">
              <Separator class="my-4" />
              <Button variant="ghost" class="w-full justify-start gap-3 text-red-500 hover:text-red-600 hover:bg-red-50" @click="handleLogout">
                <LogOut class="w-5 h-5" />
                Sair da conta
              </Button>
            </div>
          </SheetContent>
        </Sheet>
      </div>
    </div>
  </nav>
</template>
