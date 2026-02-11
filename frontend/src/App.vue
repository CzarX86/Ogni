<script setup lang="ts">
import { ref, computed, watch, provide } from 'vue'
import { useRoute } from 'vue-router'
import { Toaster } from '@/components/ui/sonner'
import Navbar from '@/components/layout/Navbar.vue'
import ChatWidget from '@/components/assistant/ChatWidget.vue'
import LogoutOverlay from '@/components/auth/LogoutOverlay.vue'
import MagneticTooltip from '@/components/ui/MagneticTooltip.vue'
import { useAuth } from '@/composables/useAuth'
import { useUIPreferences } from '@/composables/useUIPreferences'

const { user } = useAuth()
const { fetchPreferences } = useUIPreferences()
// const router = useRouter() // Removed as unused
const route = useRoute()

// Fetch preferences when user is authenticated
watch(user, async (newUser) => {
  if (newUser) {
    await fetchPreferences()
  }
}, { immediate: true })

const isPublicPage = computed(() => {
  if (route.path === '/login') return true
  return route.matched.some((record) => record.meta.public === true)
})
const isOnboardingPage = computed(() => route.path === '/onboarding')
const showChatWidget = computed(() => !route.path.startsWith('/accountant'))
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
  <LogoutOverlay :active="isLoggingOut" :userName="logoutUserName" />
  <MagneticTooltip />

  <div v-if="isPublicPage">
    <RouterView v-slot="{ Component }">
      <transition name="fade" mode="out-in">
        <component :is="Component" />
      </transition>
    </RouterView>
  </div>

  <div v-else class="min-h-screen flex flex-col bg-slate-50/50 relative z-0">
    <Toaster position="top-right" richColors />
    <!-- Top Navigation -->
    <Navbar v-if="!isOnboardingPage" />

    <!-- Main Content Area -->
    <div :class="mainContentClass">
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
