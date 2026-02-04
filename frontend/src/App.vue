<script setup lang="ts">
import { ref, computed, watch } from 'vue'
import { useRoute } from 'vue-router'
import Navbar from './components/Navbar.vue'
import ChatWidget from './components/ChatWidget.vue'
import AICounter from './components/AICounter.vue'
import MagneticParticles from '@/components/ui/MagneticParticles.vue'
import { useAuth } from './composables/useAuth'
import { useUIPreferences } from './composables/useUIPreferences'
import { useInactivity } from './composables/useInactivity'
import { useFavicon } from './composables/useFavicon'
import AssistantScreenSaver from '@/components/ui/AssistantScreenSaver.vue'
import { Toaster } from '@/components/ui/sonner'

const { preferences } = useUIPreferences()
useFavicon() // Activate animated favicon

const route = useRoute()
const { user } = useAuth()
const isLoginPage = computed(() => route.path === '/login')
const tenantId = computed(() => user.value?.uid || "default-psy-1")

// Inactivity Tracker based on preferences
const inactivityTimeout = computed(() => (preferences.value.screensaverTimeout || 60) * 1000)
const { isInactive, resetInactivity } = useInactivity(inactivityTimeout.value)

const screensaverActive = ref(false)

// Trigger screensaver when inactive AND enabled
watch([isInactive, () => preferences.value.enableScreensaver], ([inactive, enabled]) => {
  if (inactive && enabled) {
    screensaverActive.value = true
  } else if (!enabled) {
    screensaverActive.value = false
  }
})

function dismissScreensaver() {
  screensaverActive.value = false
  resetInactivity()
}

// Computed properties for cleaner template bindings
const showParticles = computed(() => preferences.value.enableParticles)

watch(preferences, (val) => {
  console.log('[App.vue] Preferences changed:', val)
}, { deep: true })
</script>

<template>
  <div v-if="isLoginPage">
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
    <AICounter :tenantId="tenantId" />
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
