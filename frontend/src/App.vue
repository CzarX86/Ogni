<script setup lang="ts">
import { ref, computed, provide } from 'vue'
import { useRoute } from 'vue-router'
import { Toaster } from '@/components/ui/sonner'
import Navbar from '@/components/layout/Navbar.vue'
import ChatWidget from '@/components/assistant/ChatWidget.vue'
import LogoutOverlay from '@/components/auth/LogoutOverlay.vue'
import MagneticTooltip from '@/components/ui/MagneticTooltip.vue'
import { useAuth } from '@/composables/useAuth'
import { useUIPreferences } from '@/composables/useUIPreferences'

const { user } = useAuth()
const { preferences } = useUIPreferences()
// const router = useRouter() // Removed as unused
const route = useRoute()

const routeRequiresAuth = computed(() =>
  route.matched.some((record) => record.meta.requiresAuth === true),
)

const isPublicPage = computed(() => {
  // App shell should be rendered only for authenticated routes.
  return !routeRequiresAuth.value
})
const isOnboardingPage = computed(() => route.path === '/onboarding')
const showChatWidget = computed(() => {
  if (!user.value) return false
  if (route.path.startsWith('/accountant')) {
    // Keep assistant available when the orb is explicitly configured in navbar.
    return preferences.value.orbPosition === 'navbar'
  }
  return true
})
const mainContentClass = computed(() => {
  if (isOnboardingPage.value) {
    return 'flex-1 flex flex-col w-full'
  }
  return 'flex-1 flex flex-col p-4 md:p-8 max-w-7xl mx-auto w-full'
})
const isLoggingOut = ref(false)
const logoutUserName = computed(() => user.value?.displayName || user.value?.email || '')
// const tenantId = computed(() => user.value?.uid || "default-psy-1")

// Global Logout logic
const handleGlobalLogout = async (logoutFn: () => Promise<void>) => {
  isLoggingOut.value = true
  await new Promise(resolve => setTimeout(resolve, 2000))
  await logoutFn()
  isLoggingOut.value = false
}

provide('globalLogout', handleGlobalLogout)

</script>

<template>
  <Toaster position="top-right" richColors />
  <LogoutOverlay :active="isLoggingOut" :userName="logoutUserName" />
  <MagneticTooltip />

  <div v-if="isPublicPage">
    <RouterView v-slot="{ Component }">
      <transition name="fade" mode="out-in">
        <component :is="Component" />
      </transition>
    </RouterView>
  </div>

  <div v-else class="h-[100dvh] flex flex-col bg-slate-50/50 relative z-0 overflow-hidden">
    <!-- Top Navigation -->
    <Navbar v-if="user && !isOnboardingPage" />

    <!-- Main Content Area -->
    <div :class="[mainContentClass, 'overflow-y-auto']">
      <RouterView v-slot="{ Component }">
        <transition mode="out-in" name="fade">
          <component :is="Component" />
        </transition>
      </RouterView>
    </div>

    <ChatWidget v-if="showChatWidget" />
  </div>
</template>

<style>
/* Smooth transitions */
.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.2s ease;
}

.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}
</style>
