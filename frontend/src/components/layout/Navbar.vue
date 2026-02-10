<script setup lang="ts">
import { ref, computed, inject } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { Button } from '@/components/ui/button'
import { Sheet, SheetContent, SheetTrigger } from '@/components/ui/sheet'
import { Separator } from '@/components/ui/separator'
import { Avatar, AvatarFallback, AvatarImage } from '@/components/ui/avatar'
import { 
  DropdownMenu, 
  DropdownMenuContent, 
  DropdownMenuItem, 
  DropdownMenuLabel, 
  DropdownMenuSeparator, 
  DropdownMenuTrigger 
} from '@/components/ui/dropdown-menu'
import AssistantOrb from '@/components/assistant/orb/AssistantOrb.vue'
import { Menu, LayoutDashboard, Users, Banknote, FileText, LogOut, Settings, BookOpen, Book, Sparkles } from 'lucide-vue-next'

import { useAssistant } from '@/composables/useAssistant'
import { useUIPreferences } from '@/composables/useUIPreferences'
import { usePerspective } from '@/composables/usePerspective'
import { useAuth } from '@/composables/useAuth'

interface MenuItem {
  label: string
  icon: any
  path: string
  name: string
  external?: boolean
}

const { logout } = useAuth()
const { perspective } = usePerspective()

const { preferences } = useUIPreferences()
const { state: assistantState } = useAssistant()

const globalLogout = inject<(fn: () => Promise<void>) => Promise<void>>('globalLogout')

const showOrbInNavbar = computed(() => preferences.value.orbPosition === 'navbar')
const router = useRouter()
const route = useRoute()
const isOpen = ref(false)

const menuItems = computed<MenuItem[]>(() => {
  if (perspective.value === 'patient') {
    return [
      { label: 'Minhas Sessões', icon: LayoutDashboard, path: '/', name: 'Dashboard' },
      { label: 'Documentos', icon: FileText, path: '/records', name: 'Records' },
    ]
  }
  
  const items = [
    { label: 'Agenda', icon: LayoutDashboard, path: '/dashboard', name: 'Dashboard' },
    { label: 'Pacientes', icon: Users, path: '/patients', name: 'Patients' },
    { label: 'Financeiro', icon: Banknote, path: '/finance', name: 'Finance' },
    { label: 'Prontuário', icon: FileText, path: '/records', name: 'Records' },
    { label: 'Configurações', icon: Settings, path: '/settings', name: 'Settings' },
    { label: 'Documentação', icon: Book, path: '/docs', name: 'Docs' },
    { label: 'Galeria Orb', icon: Sparkles, path: '/orb-test', name: 'OrbTest' },
  ]
  
  if (perspective.value === 'owner') {
     items.splice(items.length - 1, 0, { label: 'Curadoria', icon: BookOpen, path: '/curator', name: 'Curator' })
  }
  
  return items
})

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

// Helper to check active route
const isActive = (path: string) => route.path === path
</script>

<template>
  <nav class="border-b border-slate-200/50 bg-white/90 backdrop-blur-md sticky top-0 z-50 shadow-sm transition-all duration-300">
    <div class="flex h-16 items-center px-4 md:px-8 max-w-7xl mx-auto justify-between">
      <!-- Logo & Brand -->
      <div class="flex items-center gap-3">
        <AssistantOrb :size="36" variant="logo" state="idle" :audio-reactive="false" class="flex-shrink-0" />
        <span class="font-bold text-lg hidden md:block text-slate-900">RorschApp</span>
      </div>

      <!-- Desktop Navigation -->
      <div class="hidden md:flex items-center gap-1">
        <template v-for="item in menuItems" :key="item.path">
          <a v-if="item.external" :href="item.path" target="_blank" rel="noopener noreferrer">
             <Button variant="ghost" class="h-9 gap-2 rounded-full px-5 text-sm font-medium transition-all duration-300 hover:scale-105 active:scale-95 text-slate-500 hover:text-slate-900 hover:bg-slate-100/50">
               <component :is="item.icon" class="w-4 h-4" />
               {{ item.label }}
             </Button>
          </a>
          <router-link v-else :to="item.path">
             <Button :variant="isActive(item.path) ? 'secondary' : 'ghost'" class="h-9 gap-2 rounded-full px-5 text-sm font-medium transition-all duration-300 hover:scale-105 active:scale-95" :class="{'bg-slate-900 text-white shadow-md hover:bg-slate-800': isActive(item.path), 'text-slate-500 hover:text-slate-900 hover:bg-slate-100/50': !isActive(item.path)}"> 
               <component :is="item.icon" class="w-4 h-4" />
               {{ item.label }}
             </Button>
          </router-link>
        </template>
      </div>

      <!-- User Profile & Mobile Menu -->
      <div class="flex items-center gap-4">
        
        <!-- AI Assistant Trigger -->
        <div v-if="showOrbInNavbar" class="hidden md:flex items-center gap-2 mr-2 cursor-pointer group" title="AI Assistant">
           <AssistantOrb :size="40" :state="assistantState" :audio-reactive="true" class="group-hover:opacity-100 transition-opacity ring-2 ring-transparent group-hover:ring-slate-100 rounded-full" />
           <div class="hidden lg:block text-right">
             <p class="text-xs font-semibold text-slate-700">AI Secretary</p>
             <p class="text-[10px] text-emerald-600 animate-pulse">Online</p>
           </div>
        </div>

        <div class="hidden md:flex items-center gap-3 pl-4 border-l border-slate-200">
          <div class="text-right hidden lg:block">
             <p class="text-xs font-semibold text-slate-900">{{ perspective === 'patient' ? 'Paciente Exemplo' : 'Dr. Júlio' }}</p>
             <p class="text-[10px] text-slate-500 uppercase tracking-widest font-bold">{{ perspective }}</p>
          </div>
          
          <DropdownMenu>
            <DropdownMenuTrigger>
              <Avatar 
                class="h-9 w-9 cursor-pointer hover:ring-2 hover:ring-slate-200 transition-all hover:scale-110 active:scale-90 hover:shadow-lg"
              >
                 <AvatarImage src="https://github.com/shadcn.png" />
                 <AvatarFallback>CN</AvatarFallback>
              </Avatar>
            </DropdownMenuTrigger>
            <DropdownMenuContent align="end" class="w-56 rounded-2xl p-2 bg-white/95 backdrop-blur-xl border-slate-100 shadow-xl">
              <DropdownMenuLabel class="font-bold text-slate-900">Minha Conta</DropdownMenuLabel>
              <DropdownMenuSeparator class="bg-slate-100" />
              <DropdownMenuItem @click="goToProfile" class="rounded-xl cursor-pointer focus:bg-slate-50 focus:text-slate-900 text-slate-600">
                <Settings class="mr-2 h-4 w-4" />
                <span>Perfil & Configurações</span>
              </DropdownMenuItem>
              <DropdownMenuItem @click="$router.push('/finance')" class="rounded-xl cursor-pointer focus:bg-slate-50 focus:text-slate-900 text-slate-600">
                <Banknote class="mr-2 h-4 w-4" />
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

        <!-- Mobile Menu Trigger -->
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
            
            <nav class="flex flex-col gap-2">
               <template v-for="item in menuItems" :key="item.path">
                 <a v-if="item.external" :href="item.path" target="_blank" rel="noopener noreferrer" @click="isOpen = false">
                   <Button variant="ghost" class="w-full justify-start gap-3 h-12 text-base rounded-xl text-slate-500">
                      <component :is="item.icon" class="w-5 h-5" />
                      {{ item.label }}
                   </Button>
                 </a>
                 <router-link v-else :to="item.path" @click="isOpen = false">
                   <Button :variant="isActive(item.path) ? 'secondary' : 'ghost'" class="w-full justify-start gap-3 h-12 text-base rounded-xl" :class="isActive(item.path) ? 'bg-slate-100 font-bold' : 'text-slate-500'">
                      <component :is="item.icon" class="w-5 h-5" />
                      {{ item.label }}
                   </Button>
                 </router-link>
               </template>
            </nav>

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
