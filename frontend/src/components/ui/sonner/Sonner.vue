<script setup lang="ts">
import { Toaster as Sonner, type ToasterProps } from 'vue-sonner'
import 'vue-sonner/style.css'

defineProps<ToasterProps>()
</script>

<template>
  <Sonner
    class="toaster group"
    v-bind="$props"
    :toast-options="{
      classes: {
        toast: 'group toast group-[.toaster]:bg-white group-[.toaster]:text-slate-950 group-[.toaster]:border-slate-200 group-[.toaster]:shadow-lg rounded-[1.25rem] border font-ios',
        description: 'group-[.toast]:text-slate-500',
        actionButton: 'group-[.toast]:bg-slate-900 group-[.toast]:text-slate-50',
        cancelButton: 'group-[.toast]:bg-slate-100 group-[.toast]:text-slate-500',
      },
    }"
  />
</template>
