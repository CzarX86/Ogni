<script setup lang="ts">
import { ref } from 'vue'
import { 
  Dialog, 
  DialogContent, 
  DialogHeader, 
  DialogTitle, 
  DialogDescription,
  DialogFooter
} from '@/components/ui/dialog'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Sparkles, Loader2 } from 'lucide-vue-next'
import { api } from '@/services/api'
import { toast } from '@/components/ui/sonner'

const props = defineProps<{
  name: string
}>()

const emit = defineEmits<{
  (e: 'generated', bio: string): void
}>()

const isOpen = ref(false)
const isGenerating = ref(false)

const form = ref({
  approach: '',
  specialties: '',
  target_audience: '',
  experience_years: '',
  tone: 'Profissional e Acolhedor',
  persona: 'first_person', // 'first_person' (Eu) vs 'third_person' (O Dr. Julio)
  sentiment: 'empático', // 'empático', 'formal', 'prático', 'entusiasta'
  length: 'medium' // 'short', 'medium', 'long'
})

const generateBio = async () => {
  try {
    isGenerating.value = true
    const data = await api.post('/ai/generate-bio', {
      ...form.value,
      name: props.name
    })
    emit('generated', data.bio)
    isOpen.value = false
    toast.success('Bio gerada com sucesso!')
  } catch (error) {
    console.error('Failed to generate bio:', error)
    toast.error('Erro ao gerar bio com IA.')
  } finally {
    isGenerating.value = false
  }
}
</script>

<template>
  <Dialog v-model:open="isOpen">
    <Button 
      type="button" 
      variant="outline" 
      size="sm" 
      class="gap-2 rounded-full border-slate-200 hover:bg-slate-50 text-slate-600 font-bold px-4 h-9"
      @click="isOpen = true"
    >
      <Sparkles class="w-3.5 h-3.5 text-emerald-500" />
      Gerar com IA
    </Button>

    <DialogContent class="sm:max-w-[550px] rounded-[2.5rem] p-8 max-h-[90vh] overflow-y-auto">
      <DialogHeader>
        <DialogTitle class="text-2xl font-bold flex items-center gap-2">
          <Sparkles class="w-6 h-6 text-emerald-500" />
          Assistente de Bio
        </DialogTitle>
        <DialogDescription class="text-slate-500">
          Personalize sua apresentação profissional.
        </DialogDescription>
      </DialogHeader>

      <div class="grid gap-6 py-4">
        <!-- Technical Details Section -->
        <div class="grid gap-4 bg-slate-50/50 p-6 rounded-[2rem] border border-slate-100">
          <div class="grid gap-2">
            <Label class="text-[10px] font-bold uppercase tracking-widest text-slate-400 ml-1">Abordagem Teórica</Label>
            <Input v-model="form.approach" placeholder="Ex: TCC, Psicanálise..." class="rounded-2xl border-slate-100 h-12 bg-white" />
          </div>
          
          <div class="grid gap-2">
            <Label class="text-[10px] font-bold uppercase tracking-widest text-slate-400 ml-1">Especialidades / Foco</Label>
            <Input v-model="form.specialties" placeholder="Ex: Ansiedade, Fobia Social..." class="rounded-2xl border-slate-100 h-12 bg-white" />
          </div>

          <div class="grid grid-cols-2 gap-4">
            <div class="grid gap-2">
              <Label class="text-[10px] font-bold uppercase tracking-widest text-slate-400 ml-1">Público-alvo</Label>
              <Input v-model="form.target_audience" placeholder="Ex: Adultos..." class="rounded-2xl border-slate-100 h-12 bg-white" />
            </div>
            <div class="grid gap-2">
              <Label class="text-[10px] font-bold uppercase tracking-widest text-slate-400 ml-1">Anos de Exp.</Label>
              <Input v-model="form.experience_years" placeholder="Ex: 5 anos" class="rounded-2xl border-slate-100 h-12 bg-white" />
            </div>
          </div>
        </div>

        <!-- Fine-tuning Section -->
        <div class="space-y-4">
          <Label class="text-[10px] font-bold uppercase tracking-widest text-slate-400 ml-1">Ajuste Fino (Style Tuning)</Label>
          
          <!-- Persona -->
          <div class="grid gap-3">
             <span class="text-xs font-semibold text-slate-600">Voz Narrativa:</span>
             <div class="flex gap-2 p-1 bg-slate-100 rounded-2xl w-fit">
               <button 
                 type="button"
                 v-for="opt in [{id: 'first_person', label: '1ª Pessoa (Eu)'}, {id: 'third_person', label: '3ª Pessoa (Dr/a)'}]"
                 :key="opt.id"
                 @click="form.persona = opt.id"
                 :class="['px-4 py-2 text-xs font-bold rounded-xl transition-all', form.persona === opt.id ? 'bg-white shadow-sm text-slate-800' : 'text-slate-400 hover:text-slate-600']"
               >
                 {{ opt.label }}
               </button>
             </div>
          </div>

          <!-- Sentiment -->
          <div class="grid gap-3">
             <span class="text-xs font-semibold text-slate-600">Sentimento/Vibe:</span>
             <div class="grid grid-cols-2 sm:grid-cols-4 gap-2">
               <button 
                 type="button"
                 v-for="s in ['empático', 'formal', 'prático', 'acolhedor']"
                 :key="s"
                 @click="form.sentiment = s"
                 :class="['px-3 py-2 text-[10px] uppercase font-bold rounded-xl border transition-all', form.sentiment === s ? 'bg-slate-900 border-slate-900 text-white' : 'bg-white border-slate-100 text-slate-400 hover:border-slate-300']"
               >
                 {{ s }}
               </button>
             </div>
          </div>

          <!-- Length -->
          <div class="grid gap-3">
            <span class="text-xs font-semibold text-slate-600">Extensão:</span>
            <div class="flex gap-2">
               <button 
                 type="button"
                 v-for="l in ['short', 'medium', 'long']"
                 :key="l"
                 @click="form.length = l"
                 :class="['flex-1 py-2 text-[10px] uppercase font-bold rounded-xl border transition-all', form.length === l ? 'bg-emerald-500 border-emerald-500 text-white' : 'bg-white border-slate-100 text-slate-400']"
               >
                 {{ l === 'short' ? 'Curta' : l === 'medium' ? 'Média' : 'Longa' }}
               </button>
            </div>
          </div>
        </div>
      </div>

      <DialogFooter>
        <Button 
          @click="generateBio" 
          :disabled="isGenerating || !form.approach"
          class="w-full rounded-2xl h-14 bg-slate-900 text-white text-lg font-bold shadow-xl hover:scale-[1.02] transition-all"
        >
          <template v-if="isGenerating">
            <Loader2 class="w-5 h-5 mr-2 animate-spin" />
            Gerando minha Bio...
          </template>
          <template v-else>
            Criar Bio Profissional
          </template>
        </Button>
      </DialogFooter>
    </DialogContent>
  </Dialog>
</template>
