<script setup lang="ts">
import { ref, computed, watch, provide } from 'vue'
import { useRoute } from 'vue-router'
import { Toaster } from '@/components/ui/sonner'
import Navbar from '@/components/layout/Navbar.vue'
import ChatWidget from '@/components/assistant/ChatWidget.vue'
import MagneticParticles from '@/components/assistant/visuals/MagneticParticles.vue'
import AssistantScreenSaver from '@/components/assistant/visuals/AssistantScreenSaver.vue'
import LogoutOverlay from '@/components/auth/LogoutOverlay.vue'
import MagneticTooltip from '@/components/ui/MagneticTooltip.vue'
import PerspectiveSwitcher from '@/components/layout/PerspectiveSwitcher.vue'
import { useAuth } from '@/composables/useAuth'
import { useUIPreferences } from '@/composables/useUIPreferences'
import { useInactivity } from '@/composables/useInactivity'

const { user } = useAuth()
const { preferences, fetchPreferences } = useUIPreferences()
// const router = useRouter() // Removed as unused
const route = useRoute()

// Fetch preferences when user is authenticated
watch(user, async (newUser) => {
  if (newUser) {
    await fetchPreferences()
  }
}, { immediate: true })

const isPublicPage = computed(() => ['/login', '/', '/orb-test', '/design-test'].includes(route.path))
const isLoggingOut = ref(false)
const logoutUserName = computed(() => user.value?.displayName || user.value?.email || '')
// const tenantId = computed(() => user.value?.uid || "default-psy-1")

// AI Assistant & Screensaver State
const screensaverActive = ref(false)
const inactivityTimeout = computed(() => (preferences.value.screensaverTimeout || 60) * 1000)
const { isInactive, resetInactivity } = useInactivity(inactivityTimeout.value)

const showParticles = computed(() => preferences.value.enableParticles)

// Global Logout logic
const handleGlobalLogout = async (logoutFn: () => Promise<void>) => {
  isLoggingOut.value = true
  await new Promise(resolve => setTimeout(resolve, 2000))
  await logoutFn()
  isLoggingOut.value = false
}

provide('globalLogout', handleGlobalLogout)

// Watchers
watch([isInactive, () => preferences.value.enableScreensaver], ([inactive, enabled]) => {
  if (inactive && enabled && !isPublicPage.value) {
    screensaverActive.value = true
  }
})

const dismissScreensaver = () => {
  screensaverActive.value = false
  resetInactivity()
}
</script>

<template>
  <LogoutOverlay :active="isLoggingOut" :userName="logoutUserName" />
  <MagneticTooltip />

  <div v-if="isPublicPage">
    <RouterView />
  </div>

  <div v-else class="min-h-screen flex flex-col bg-slate-50/50 relative z-0">
    <Toaster position="top-right" richColors />
    <AssistantScreenSaver :active="screensaverActive" @dismiss="dismissScreensaver" />
    <MagneticParticles v-if="showParticles" />
    
    <!-- Top Navigation -->
    <Navbar />

    <!-- Main Content Area -->
    <div class="flex-1 flex flex-col p-4 md:p-8 max-w-7xl mx-auto w-full">
      <RouterView v-slot="{ Component }">
        <transition mode="out-in" name="fade">
          <component :is="Component" />
        </transition>
      </RouterView>
    </div>

    <ChatWidget :screensaver-active="screensaverActive" />
    <PerspectiveSwitcher />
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
