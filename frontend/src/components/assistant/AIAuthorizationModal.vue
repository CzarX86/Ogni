<script setup lang="ts">
import { computed } from 'vue'
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from '@/components/ui/dialog'
import { Button } from '@/components/ui/button'
import { ShieldCheck, Zap, MousePointer2, FileEdit, ArrowRight } from 'lucide-vue-next'

const props = defineProps<{
  open: boolean
  actionType: string
}>()

const emit = defineEmits<{
  (e: 'authorize', all: boolean): void
  (e: 'cancel'): void
}>()

const info = computed(() => {
  const type = props.actionType
  if (type === 'navigate') {
    return {
      title: 'Navegação Assistida',
      icon: ArrowRight,
      color: 'bg-emerald-100 text-emerald-600',
      desc: 'A IA poderá mudar de página para levar você rapidamente a relatórios ou prontuários.'
    }
  } else if (type === 'click') {
    return {
      title: 'Cliques Automáticos',
      icon: MousePointer2,
      color: 'bg-amber-100 text-amber-600',
      desc: 'A IA poderá clicar em botões para abrir modais ou disparar filtros conforme seu comando.'
    }
  } else if (type === 'fill_form') {
    return {
      title: 'Preenchimento de Formulários',
      icon: FileEdit,
      color: 'bg-emerald-100 text-emerald-600',
      desc: 'A IA poderá preencher campos de texto (como evoluções ou cadastros) para economizar seu tempo.'
    }
  }
  return {
    title: 'Interação com Interface',
    icon: Zap,
    color: 'bg-slate-100 text-slate-600',
    desc: 'A IA tentou realizar uma ação na interface para auxiliar seu fluxo de trabalho.'
  }
})

const handleAuthorize = (all: boolean) => emit('authorize', all)
const handleCancel = () => emit('cancel')
</script>

<template>
  <Dialog :open="open" @update:open="(v: boolean) => !v && handleCancel()">
    <DialogContent class="sm:max-w-[450px] rounded-[2.5rem] glass border-none shadow-2xl p-10 overflow-hidden">
      <!-- Premium Privacy Badge -->
      <div class="absolute -top-12 -right-12 w-40 h-40 bg-emerald-500/5 blur-3xl rounded-full"></div>
      
      <DialogHeader class="relative z-10">
        <div class="w-16 h-16 rounded-2xl bg-slate-900 text-white flex items-center justify-center mb-6 shadow-xl shadow-slate-900/20">
          <ShieldCheck class="w-8 h-8" />
        </div>
        <DialogTitle class="text-2xl font-bold text-slate-900 leading-tight">Autorização de Privacidade (LGPD)</DialogTitle>
        <DialogDescription class="text-slate-500 text-base mt-2">
          Para sua segurança, a RorschApp exige que você autorize as capacidades da IA de interagir com sua interface.
        </DialogDescription>
      </DialogHeader>

      <div class="py-8 space-y-6 relative z-10">
        <div class="flex gap-4 p-5 rounded-3xl bg-slate-50 border border-slate-100 transition-all hover:bg-white hover:shadow-md">
          <div :class="['w-12 h-12 rounded-xl flex items-center justify-center shrink-0', info.color]">
            <component :is="info.icon" class="w-6 h-6" />
          </div>
          <div>
            <h4 class="font-bold text-slate-800">{{ info.title }}</h4>
            <p class="text-xs text-slate-500 leading-relaxed mt-1">{{ info.desc }}</p>
          </div>
        </div>

        <div class="p-4 rounded-2xl bg-amber-50/50 border border-amber-100">
          <p class="text-[10px] text-amber-700 font-medium leading-relaxed uppercase tracking-wider">
            🔒 Seus dados sensíveis continuam protegidos. A IA atua apenas como um braço direito na navegação, sem armazenar logs de preenchimento fora desta sessão.
          </p>
        </div>
      </div>

      <DialogFooter class="flex flex-col gap-3 sm:flex-col sm:space-x-0 relative z-10">
        <Button @click="handleAuthorize(true)" class="w-full h-14 rounded-full bg-slate-900 text-base font-bold shadow-lg hover:shadow-xl transition-all">
          Autorizar esta e outras futuras
        </Button>
        <div class="flex gap-2">
            <Button variant="ghost" @click="handleAuthorize(false)" class="flex-1 h-12 rounded-full text-slate-500 hover:text-slate-900 font-bold">
              Só desta vez
            </Button>
            <Button variant="outline" @click="handleCancel" class="flex-1 h-12 rounded-full border-slate-200 text-slate-400 font-bold">
              Agora não
            </Button>
        </div>
      </DialogFooter>
    </DialogContent>
  </Dialog>
</template>
