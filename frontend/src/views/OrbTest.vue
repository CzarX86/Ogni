<script setup lang="ts">
import { ref, onMounted, computed } from 'vue'
import AssistantOrb from '@/components/assistant/orb/AssistantOrb.vue'
import AssistantOrbOld from '@/components/assistant/orb/LegacyAssistantOrb.vue'
import AssistantOrbRorschach from '@/components/assistant/orb/AssistantOrbRorschach.vue'

import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription, DialogFooter } from '@/components/ui/dialog'
import { db } from '@/services/firebase'
import { collection, addDoc, onSnapshot, query, orderBy, serverTimestamp } from 'firebase/firestore'
import { 
  Maximize2, 
  ThumbsDown, 
  MessageCircle, 
  Heart, 
  Send, 
  MoreHorizontal,
  LayoutGrid,
  Smartphone
} from 'lucide-vue-next'
import { toast } from '@/components/ui/sonner'

const currentState = ref<'idle' | 'listening' | 'thinking' | 'speaking' | 'success' | 'error'>('idle')
const states = ['idle', 'listening', 'thinking', 'speaking', 'success', 'error'] as const

const voterName = ref('')
const commentText = ref('')
const selectedVersion = ref<string | null>(null)
const interactionType = ref<'like' | 'dislike' | 'comment' | null>(null)
const isInteractionDialogOpen = ref(false)
const isFullscreenOpen = ref(false)
const fullscreenVersion = ref<string | null>(null)

const stats = ref({
  old: { likes: 0, dislikes: 0, comments: 0 },
  premium: { likes: 0, dislikes: 0, comments: 0 },
  rorschach: { likes: 0, dislikes: 0, comments: 0 }
})

const viewMode = ref<'grid' | 'focused'>('focused')
const focusedVersion = ref<'old' | 'premium' | 'rorschach'>('premium')
const versions = ['old', 'premium', 'rorschach'] as const

const visibleVersions = computed(() => {
  return viewMode.value === 'grid' ? versions : [focusedVersion.value]
})

const commentsMap = ref<Record<string, any[]>>({
  old: [],
  premium: [],
  rorschach: []
})

function setState(state: typeof currentState.value) {
  currentState.value = state
}

function openInteraction(version: string, type: 'like' | 'dislike' | 'comment') {
  selectedVersion.value = version
  interactionType.value = type
  isInteractionDialogOpen.value = true
}

function openFullscreen(version: string) {
  fullscreenVersion.value = version
  isFullscreenOpen.value = true
}

async function submitInteraction() {
  if (!voterName.value.trim()) {
    toast.error('Por favor, digite seu nome')
    return
  }
  
  if (interactionType.value === 'comment' && !commentText.value.trim()) {
    toast.error('Por favor, digite seu comentário')
    return
  }

  try {
    const collectionName = interactionType.value === 'comment' ? 'orb_comments' : 'orb_reactions'
    const data: any = {
      version: selectedVersion.value,
      userName: voterName.value,
      timestamp: serverTimestamp()
    }
    
    if (interactionType.value === 'comment') {
      data.text = commentText.value
    } else {
      data.type = interactionType.value
    }

    await addDoc(collection(db, collectionName), data)
    
    toast.success('Interação registrada com sucesso!')
    isInteractionDialogOpen.value = false
    commentText.value = ''
    // We keep voterName for consecutive interactions
  } catch (error) {
    console.error('Erro ao interagir:', error)
    toast.error('Ocorreu um erro ao processar sua interação.')
  }
}

onMounted(() => {
  // Reactions listener
  onSnapshot(collection(db, 'orb_reactions'), (snapshot) => {
    const s = {
      old: { ...stats.value.old, likes: 0, dislikes: 0 },
      premium: { ...stats.value.premium, likes: 0, dislikes: 0 },
      rorschach: { ...stats.value.rorschach, likes: 0, dislikes: 0 }
    }
    snapshot.forEach((doc) => {
      const data = doc.data()
      const version = data.version as keyof typeof s
      if (s[version]) {
        if (data.type === 'like') s[version].likes++
        else if (data.type === 'dislike') s[version].dislikes++
      }
    })
    stats.value = { 
      old: { ...stats.value.old, ...s.old },
      premium: { ...stats.value.premium, ...s.premium },
      rorschach: { ...stats.value.rorschach, ...s.rorschach }
    }
  })

  // Comments listener
  const qComments = query(collection(db, 'orb_comments'), orderBy('timestamp', 'desc'))
  onSnapshot(qComments, (snapshot) => {
    const newCommentsMap: Record<string, any[]> = { old: [], premium: [], rorschach: [] }
    const newStatsComments: Record<string, number> = { old: 0, premium: 0, rorschach: 0 }

    snapshot.forEach((doc) => {
      const data = doc.data()
      const version = data.version as keyof typeof newCommentsMap
      if (newCommentsMap[version]) {
        newCommentsMap[version].push(data)
        const currentCount = newStatsComments[version] || 0
        newStatsComments[version] = currentCount + 1
      }
    })

    commentsMap.value = newCommentsMap
    stats.value.old.comments = newStatsComments.old || 0
    stats.value.premium.comments = newStatsComments.premium || 0
    stats.value.rorschach.comments = newStatsComments.rorschach || 0
  })
})
</script>

<template>
  <div class="min-h-screen bg-black text-white p-4 md:p-8 flex flex-col items-center gap-8 md:gap-12 relative overflow-x-hidden selection:bg-emerald-500/30">
    <!-- Instagram Style Navigation Label -->
    <div class="fixed top-4 left-1/2 -translate-x-1/2 z-50 bg-black/50 backdrop-blur-xl px-6 py-2 rounded-full border border-white/10 hidden md:block">
      <span class="text-sm font-bold tracking-widest uppercase opacity-50">Discovery Feed</span>
    </div>

    <div class="max-w-4xl w-full space-y-4 text-center relative z-10 pt-4 md:pt-16">
      <h1 class="text-5xl md:text-7xl font-black text-white tracking-tighter italic">ORB EXPLORER</h1>
      <p class="text-slate-500 text-lg md:text-xl font-medium max-w-2xl mx-auto">Explore as diferentes gerações de assistência virtual e deixe seu feedback na comunidade.</p>
    </div>

    <!-- State Controls (Reimagined as "Stories" or Filters) - Grid Mode Only -->
    <div v-if="viewMode === 'grid'" class="flex gap-4 p-2 overflow-x-auto w-full max-w-3xl no-scrollbar snap-x relative z-10">
      <button 
        v-for="state in states" 
        :key="state"
        @click="setState(state)"
        class="flex-shrink-0 flex flex-col items-center gap-2 snap-start group"
      >
        <div 
          class="size-16 md:size-20 rounded-full p-[3px] transition-all duration-300"
          :class="currentState === state ? 'bg-gradient-to-tr from-yellow-400 via-red-500 to-purple-600' : 'bg-slate-800 group-hover:bg-slate-700'"
        >
          <div class="size-full bg-black rounded-full flex items-center justify-center overflow-hidden border-2 border-black">
             <div class="scale-50 opacity-80 group-hover:scale-75 transition-transform duration-500">
               <AssistantOrb v-if="state === 'idle'" :size="40" state="idle" />
               <div v-else class="size-6 bg-emerald-500/20 rounded-full blur-md"></div>
             </div>
          </div>
        </div>
        <span class="text-[10px] uppercase font-black tracking-tighter" :class="currentState === state ? 'text-white' : 'text-slate-500'">{{ state }}</span>
      </button>
    </div>

    <!-- View Mode & Version Controls -->
    <div class="flex flex-col items-center gap-6 w-full max-w-2xl px-4 relative z-20">
      
      <!-- View Mode Toggle -->
      <div class="bg-slate-900/50 backdrop-blur-md p-1 rounded-lg border border-white/10 flex items-center gap-1">
        <button 
          @click="viewMode = 'focused'"
          class="px-4 py-2 rounded-md text-xs font-bold uppercase tracking-wider transition-all flex items-center gap-2"
          :class="viewMode === 'focused' ? 'bg-white text-black shadow-lg' : 'text-slate-500 hover:text-white'"
        >
          <Smartphone class="size-3" /> Foco
        </button>
        <div class="w-px h-4 bg-white/10 mx-1"></div>
        <button 
          @click="viewMode = 'grid'"
          class="px-4 py-2 rounded-md text-xs font-bold uppercase tracking-wider transition-all flex items-center gap-2"
          :class="viewMode === 'grid' ? 'bg-white text-black shadow-lg' : 'text-slate-500 hover:text-white'"
        >
          <LayoutGrid class="size-3" /> Grid
        </button>
      </div>

      <!-- Version Selector (Only in Focused Mode) -->
      <transition 
        enter-active-class="transition-all duration-300 ease-out"
        enter-from-class="opacity-0 -translate-y-4"
        enter-to-class="opacity-100 translate-y-0"
        leave-active-class="transition-all duration-200 ease-in"
        leave-from-class="opacity-100 translate-y-0"
        leave-to-class="opacity-0 -translate-y-4"
      >
        <div v-if="viewMode === 'focused'" class="flex items-center gap-2 flex-wrap justify-center">
            <button 
              v-for="ver in versions" 
              :key="ver"
              @click="focusedVersion = ver"
              class="px-5 py-2.5 rounded-full border transition-all text-xs font-black uppercase tracking-widest"
              :class="focusedVersion === ver ? 'bg-white text-black border-white scale-105 shadow-[0_0_20px_rgba(255,255,255,0.3)]' : 'bg-transparent text-slate-500 border-white/10 hover:border-white/30 hover:text-white'"
            >
              {{ ver === 'old' ? 'Classic' : ver === 'premium' ? 'Premium' : 'Rorschach' }}
            </button>
        </div>
      </transition>

    </div>

    <!-- Main Posts Section -->
    <div 
      class="w-full max-w-7xl relative z-10 transition-all duration-500"
      :class="viewMode === 'grid' ? 'grid grid-cols-1 lg:grid-cols-3 gap-12' : 'flex justify-center'"
    >
      
      <!-- Card Template (Instagram Inspired) -->
      <div v-for="version in visibleVersions" :key="version" 
           class="bg-black border border-white/10 rounded-xl overflow-hidden flex flex-col group/post h-fit shadow-2xl transition-all duration-500 hover:border-white/20"
           :class="viewMode === 'focused' ? 'w-full max-w-md border-white/20 shadow-[0_0_50px_rgba(0,0,0,0.5)]' : ''"
      >
        
        <!-- Post Header -->
        <div class="flex items-center justify-between p-4 border-b border-white/5 bg-white/[0.02]">
          <div class="flex items-center gap-3">
            <div class="size-8 rounded-full bg-gradient-to-tr from-slate-200 to-slate-500 p-0.5 flex items-center justify-center text-[10px] font-black text-black uppercase">
              {{ version[0] }}
            </div>
            <div>
              <div class="text-sm font-bold flex items-center gap-2">
                {{ version === 'old' ? 'Classic Neumorphic' : version === 'premium' ? 'Premium Glass' : 'Rorschach Fabric' }}
                <span v-if="version === 'premium'" class="size-3 bg-emerald-500 rounded-full flex items-center justify-center">
                  <svg viewBox="0 0 24 24" class="size-2 text-white fill-current"><path d="M9 16.17L4.83 12l-1.42 1.41L9 19 21 7l-1.41-1.41z"/></svg>
                </span>
              </div>
              <div class="text-[10px] text-slate-500 font-bold uppercase tracking-widest">Version {{ version === 'old' ? '1.0' : version === 'premium' ? '2.0' : 'Special Edition' }}</div>
            </div>
          </div>
          <button class="text-slate-500 hover:text-white transition-colors" @click="openFullscreen(version)">
            <MoreHorizontal class="size-5" />
          </button>
        </div>

        <!-- Post Media (The Orb) -->
        <div class="aspect-square relative flex items-center justify-center bg-[#050505] overflow-hidden cursor-pointer" @dblclick="openInteraction(version, 'like')">
           <div class="absolute inset-x-0 bottom-0 h-32 bg-gradient-to-t from-black/50 to-transparent pointer-events-none"></div>
           
           <!-- Version Specific Backgrounds -->
           <div v-if="version === 'premium'" class="absolute inset-0 bg-emerald-500/5 blur-[100px] rounded-full scale-150"></div>
           <div v-if="version === 'rorschach'" class="absolute inset-0 bg-[url('@/assets/rorschach_fabric.png')] opacity-[0.03] scale-150 grayscale pointer-events-none"></div>

           <div class="relative group/orb transition-transform duration-700 group-hover/post:scale-110">
              <AssistantOrbOld v-if="version === 'old'" :size="180" :state="currentState" />
              <AssistantOrb v-if="version === 'premium'" :size="200" :state="currentState" />
              <AssistantOrbRorschach v-if="version === 'rorschach'" :size="190" :state="currentState" />
           </div>

           <!-- Fullscreen Trigger Overlay -->
           <button @click="openFullscreen(version)" class="absolute top-4 right-4 p-2 bg-black/40 backdrop-blur-md rounded-full border border-white/10 opacity-0 group-hover/post:opacity-100 transition-opacity">
              <Maximize2 class="size-4 text-white" />
           </button>
        </div>

        <!-- Focused Mode State Controls -->
        <div v-if="viewMode === 'focused'" class="px-4 py-3 border-t border-white/5 bg-white/[0.01] overflow-x-auto no-scrollbar">
           <div class="flex items-center gap-2 min-w-max justify-center">
              <button 
                v-for="state in states" 
                :key="state"
                @click="setState(state)"
                class="px-3 py-1.5 rounded-full text-[10px] uppercase font-black tracking-wider transition-all border"
                :class="currentState === state ? 'bg-white text-black border-white shadow-[0_0_10px_rgba(255,255,255,0.2)]' : 'bg-transparent text-slate-500 border-white/10 hover:border-white/30 hover:text-white'"
              >
                {{ state }}
              </button>
           </div>
        </div>

        <!-- Post Actions -->
        <div class="p-4 space-y-4">
          <div class="flex items-center justify-between">
            <div class="flex items-center gap-4">
              <button @click="openInteraction(version, 'like')" class="hover:scale-110 transition-transform active:scale-95 group/btn">
                <Heart class="size-7 group-hover/btn:text-red-500 group-hover/btn:fill-red-500 transition-colors" />
              </button>
              <button @click="openInteraction(version, 'comment')" class="hover:scale-110 transition-transform active:scale-95 text-white">
                <MessageCircle class="size-7" />
              </button>
              <button @click="openInteraction(version, 'dislike')" class="hover:scale-110 transition-transform active:scale-95 group/btn">
                <ThumbsDown class="size-6 text-slate-500 group-hover/btn:text-rose-500 transition-colors" />
              </button>
            </div>
            <div v-if="version === 'premium'" class="bg-emerald-500 text-black text-[9px] font-black px-2 py-1 rounded-sm uppercase italic">High-Response</div>
          </div>

          <!-- Likes & Caption -->
          <div class="space-y-1">
             <div class="text-sm font-bold">{{ stats[version].likes }} curtidas</div>
             <div class="text-xs text-slate-400">
               <span class="text-white font-bold mr-2">{{ version === 'old' ? 'ClassicUser' : version === 'premium' ? 'NextGenTech' : 'TheDesigner' }}</span>
               {{ version === 'old' ? 'Explorando as origens do design neumórfico.' : version === 'premium' ? 'A perfeição do vidro e luz em um orbe.' : 'A arte do caos simbiótico inspirado em Rorschach.' }}
             </div>
          </div>

          <!-- Comments Feed -->
          <div class="space-y-2 pt-2 border-t border-white/5">
             <div v-if="(commentsMap[version]?.length || 0) > 0" class="space-y-2">
               <div v-for="(msg, idx) in (commentsMap[version]?.slice(0, 2) || [])" :key="idx" class="text-xs">
                 <span class="font-bold mr-2 text-emerald-400">{{ msg.userName }}</span>
                 <span class="text-slate-300">{{ msg.text }}</span>
               </div>
               <button v-if="stats[version].comments > 2" class="text-[10px] text-slate-500 font-bold uppercase tracking-wider hover:text-white transition-colors">
                 Ver todos os {{ stats[version].comments }} comentários
               </button>
             </div>
             <div v-else class="text-[10px] text-slate-600 italic">Seja o primeiro a comentar...</div>
          </div>

          <!-- Quick Comment Input -->
          <button @click="openInteraction(version, 'comment')" class="w-full text-left text-[11px] text-slate-500 py-2 border-t border-white/5 mt-4">
             Adicionar um comentário...
          </button>
        </div>
      </div>
    </div>

    <!-- Interaction Dialog -->
    <Dialog v-model:open="isInteractionDialogOpen">
      <DialogContent class="sm:max-w-[425px] bg-neutral-900 border-white/10 text-white rounded-3xl p-8">
        <DialogHeader class="mb-4">
          <DialogTitle class="text-3xl font-black italic tracking-tighter">
            {{ interactionType === 'comment' ? 'PARTICIPAR' : 'REGISTRAR' }}
          </DialogTitle>
          <DialogDescription class="text-slate-400 font-medium">
             {{ interactionType === 'comment' ? 'Deixe sua marca na evolução deste orbe.' : 'Confirme seu nome para registrar sua reação.' }}
          </DialogDescription>
        </DialogHeader>
        
        <div class="space-y-6">
          <div class="space-y-2">
            <label class="text-[10px] font-black uppercase text-slate-500 tracking-[0.2em]">Seu Nome</label>
            <Input 
              v-model="voterName" 
              placeholder="Ex: Julio Cezar" 
              class="bg-white/5 border-white/10 h-14 rounded-xl text-lg focus-visible:ring-emerald-500 font-bold"
            />
          </div>
          
          <div v-if="interactionType === 'comment'" class="space-y-2">
            <label class="text-[10px] font-black uppercase text-slate-500 tracking-[0.2em]">Comentário</label>
            <textarea 
              v-model="commentText"
              placeholder="O que achou deste design?"
              class="w-full bg-white/5 border border-white/10 rounded-xl p-4 h-32 focus:border-emerald-500 transition-colors text-white font-medium resize-none"
            ></textarea>
          </div>
        </div>

        <DialogFooter class="mt-8">
          <Button @click="submitInteraction" class="w-full h-14 rounded-2xl bg-white text-black hover:bg-emerald-500 hover:text-black transition-all font-black text-lg gap-2">
            <Send class="size-5" /> {{ interactionType === 'comment' ? 'PUBLICAR' : 'CONFIRMAR' }}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>

    <!-- Fullscreen Dialog (Enhanced) -->
    <Dialog v-model:open="isFullscreenOpen">
      <DialogContent class="max-w-none w-screen h-screen bg-black/95 border-none p-0 flex flex-col md:flex-row focus:outline-none">
        <!-- Media Side -->
        <div class="flex-1 relative flex items-center justify-center bg-black overflow-hidden border-r border-white/10">
           <div v-if="fullscreenVersion === 'premium'" class="absolute inset-0 bg-emerald-500/5 blur-[150px] rounded-full scale-150"></div>
           <div class="relative z-10 transition-transform duration-1000 scale-125 md:scale-150">
              <AssistantOrbOld v-if="fullscreenVersion === 'old'" :size="300" :state="currentState" />
              <AssistantOrb v-if="fullscreenVersion === 'premium'" :size="350" :state="currentState" />
              <AssistantOrbRorschach v-if="fullscreenVersion === 'rorschach'" :size="320" :state="currentState" />
           </div>
           
           <!-- Overlay Info -->
           <div class="absolute bottom-12 left-12 text-left z-20 hidden md:block">
             <div class="text-[10px] text-emerald-500 font-black tracking-[0.4em] uppercase mb-4">State Spectrum</div>
             <div class="text-6xl font-black italic tracking-tighter">{{ currentState }}</div>
           </div>
        </div>

        <!-- Social Side -->
        <div class="w-full md:w-[450px] bg-black flex flex-col pt-12 md:pt-0">
           <div class="p-6 border-b border-white/10 flex items-center justify-between">
              <div class="font-black text-xl tracking-tighter italic">COMUNIDADE</div>
              <Button variant="ghost" size="icon" @click="isFullscreenOpen = false" class="rounded-full hover:bg-white/5">
                <Send class="size-5 rotate-45" />
              </Button>
           </div>
           
           <!-- Comments Scroll Area -->
           <div class="flex-1 overflow-y-auto p-6 space-y-6 no-scrollbar">
              <div v-for="(msg, idx) in commentsMap[fullscreenVersion || '']" :key="idx" class="flex gap-4 group">
                 <div class="size-10 rounded-full bg-white/5 border border-white/10 shrink-0 flex items-center justify-center font-black text-[10px]">
                   {{ msg.userName[0] }}
                 </div>
                 <div class="space-y-1">
                   <div class="flex items-center gap-2">
                     <span class="font-black text-sm">{{ msg.userName }}</span>
                     <span class="text-[9px] text-slate-600 font-bold uppercase tracking-widest">Agora</span>
                   </div>
                   <p class="text-sm text-slate-300 leading-relaxed">{{ msg.text }}</p>
                   <div class="flex items-center gap-4 pt-2 opacity-0 group-hover:opacity-100 transition-opacity">
                      <button class="text-[9px] font-black text-slate-500 hover:text-white uppercase transition-colors">Responder</button>
                      <button class="text-[9px] font-black text-slate-500 hover:text-white uppercase transition-colors">Curtir</button>
                   </div>
                 </div>
              </div>
              <div v-if="!(commentsMap[fullscreenVersion || '']?.length)" class="flex flex-col items-center justify-center h-full text-slate-600 space-y-4">
                 <MessageCircle class="size-12 opacity-20" />
                 <p class="text-sm font-medium italic">Nenhum comentário ainda...</p>
              </div>
           </div>

           <!-- Action Area -->
           <div class="p-6 bg-white/[0.02] border-t border-white/10 space-y-4">
              <div class="flex items-center justify-between">
                 <div class="flex items-center gap-6">
                   <button @click="openInteraction(fullscreenVersion!, 'like')"><Heart class="size-7" /></button>
                   <button @click="openInteraction(fullscreenVersion!, 'comment')"><MessageCircle class="size-7" /></button>
                 </div>
                  <div class="text-lg font-black">{{ (stats as any)[fullscreenVersion || 'old'].likes }} likes</div>
              </div>
           </div>
        </div>
      </DialogContent>
    </Dialog>
  </div>
</template>

<style scoped>
.no-scrollbar::-webkit-scrollbar {
  display: none;
}
.no-scrollbar {
  -ms-overflow-style: none;
  scrollbar-width: none;
}

:deep(.dialog-content) {
  border-radius: 20px !important;
}

/* Custom transitions and styles */
.group\/post {
  backface-visibility: hidden;
  transform: translateZ(0);
}
</style>
