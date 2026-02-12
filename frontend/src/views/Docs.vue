<script setup lang="ts">
import { ref, onMounted, watch } from 'vue'
import { useRoute } from 'vue-router'
import markdownit from 'markdown-it'
import { docRegistry } from '../docs/docs-config'
import { Book, Layout, Brain } from 'lucide-vue-next'

const route = useRoute()
const md = markdownit({
  html: true,
  linkify: true,
  typographer: true
})

const content = ref('')
const currentDocId = ref('')
const isLoading = ref(false)

// Map categories to icons
const categoryIcons: Record<string, any> = {
  'Início': Layout,
  'Funcionalidades': Book,
  'Inteligência Artificial': Brain
}

const loadDoc = async (id: string) => {
  isLoading.value = true
  try {
    // Import markdown using Vite's raw import
    // Note: Vite requires literal paths for dynamic imports in some cases, 
    // but we can use a glob or a mapping.
    const docs = import.meta.glob('../docs/*.md', { query: '?raw', import: 'default' })
    const path = `../docs/${id}.md`
    
    if (docs[path]) {
      const rawText = await docs[path]()
      content.value = md.render(rawText as string)
      currentDocId.value = id
    } else {
      content.value = '<h1>Documento não encontrado</h1>'
    }
  } catch (error) {
    console.error('Erro ao carregar documento:', error)
    content.value = '<h1>Erro ao carregar conteúdo</h1>'
  } finally {
    isLoading.value = false
  }
}

onMounted(() => {
  const id = (route.params.id as string) || 'overview'
  loadDoc(id)
})

watch(() => route.params.id, (newId) => {
  if (newId) loadDoc(newId as string)
})

// Group registry by category
const groupedDocs = docRegistry.reduce((acc, doc) => {
  if (!acc[doc.category]) acc[doc.category] = []
  acc[doc.category]!.push(doc)
  return acc
}, {} as Record<string, typeof docRegistry>)

</script>

<template>
  <div class="min-h-screen bg-[#FDFCF9] text-slate-900 font-sans selection:bg-slate-200">
    <!-- Header -->
    <header class="min-h-16 border-b border-slate-200/60 glass sticky top-0 z-40 flex items-center px-6 md:px-12 justify-between safe-top-padding">
      <div class="flex items-center gap-3">
        <div class="w-8 h-8 bg-slate-900 rounded-lg flex items-center justify-center text-white font-bold shadow-lg">D</div>
        <span class="font-bold text-xl tracking-tight text-slate-800 underline decoration-slate-300 underline-offset-4">Documentação</span>
      </div>
      <div class="flex items-center gap-4">
        <span class="text-xs font-medium text-slate-400 uppercase tracking-widest hidden sm:block">RorschApp v1.0</span>
      </div>
    </header>

    <div class="max-w-7xl mx-auto flex flex-col md:flex-row min-h-[calc(100vh-4rem)]">
      <!-- Sidebar -->
      <aside class="w-full md:w-64 border-r border-slate-200/60 p-6 md:sticky md:top-[calc(env(safe-area-inset-top)+4rem)] md:h-[calc(100vh-4rem-env(safe-area-inset-top))] overflow-y-auto bg-slate-50/30">
        <div v-for="(docs, category) in groupedDocs" :key="category" class="mb-8">
          <h3 class="text-[10px] font-bold text-slate-400 uppercase tracking-[0.2em] mb-4 flex items-center gap-2 px-2">
            <component :is="categoryIcons[category] || Book" class="w-3 h-3 text-slate-300" />
            {{ category }}
          </h3>
          <nav class="space-y-1">
            <router-link 
              v-for="doc in docs" 
              :key="doc.id" 
              :to="{ name: 'Docs', params: { id: doc.id } }"
              class="group flex items-center gap-2 px-3 py-2 rounded-lg text-sm font-medium transition-all duration-200"
              :class="currentDocId === doc.id ? 'bg-white text-slate-900 shadow-sm ring-1 ring-slate-200/50' : 'text-slate-500 hover:text-slate-900 hover:bg-white/50'"
            >
              <div class="w-1.5 h-1.5 rounded-full bg-transparent transition-all group-hover:scale-110" :class="currentDocId === doc.id ? 'bg-slate-900' : 'group-hover:bg-slate-300'"></div>
              {{ doc.title }}
            </router-link>
          </nav>
        </div>
      </aside>

      <!-- Content Area -->
      <main class="flex-1 p-6 md:p-12 lg:p-20 overflow-y-auto">
        <div v-if="isLoading" class="flex items-center justify-center h-64">
          <div class="animate-spin rounded-full h-8 w-8 border-b-2 border-slate-900"></div>
        </div>
        <article 
          v-else 
          class="prose prose-slate max-w-none 
                 prose-h1:text-4xl prose-h1:font-extrabold prose-h1:tracking-tight prose-h1:text-slate-900 prose-h1:mb-8
                 prose-h2:text-2xl prose-h2:font-bold prose-h2:text-slate-800 prose-h2:mt-12 prose-h2:mb-4
                 prose-p:text-slate-600 prose-p:leading-relaxed prose-p:text-lg
                 prose-li:text-slate-600 prose-li:text-lg
                 prose-strong:text-slate-900
                 prose-code:bg-slate-100 prose-code:p-1 prose-code:rounded prose-code:before:content-none prose-code:after:content-none
                 prose-pre:bg-slate-900 prose-pre:text-slate-100 prose-pre:p-4 prose-pre:rounded-xl shadow-lg"
          v-html="content"
        ></article>

        <!-- Footer -->
        <div class="mt-20 pt-8 border-t border-slate-100 flex justify-between items-center text-sm text-slate-400">
          <span>Ultima atualização: Fevereiro 2026</span>
          <div class="flex gap-4">
             <a href="#" class="hover:text-slate-600 transition-colors">Suporte</a>
             <a href="#" class="hover:text-slate-600 transition-colors">Privacidade</a>
          </div>
        </div>
      </main>
    </div>
  </div>
</template>

<style scoped>
.glass {
  background: rgba(253, 252, 249, 0.8);
  backdrop-filter: blur(12px);
  -webkit-backdrop-filter: blur(12px);
}

/* Custom transitions */
.router-link-active {
  transform: translateX(2px);
}

/* Scrollbar styling */
::-webkit-scrollbar {
  width: 6px;
}
::-webkit-scrollbar-track {
  background: transparent;
}
::-webkit-scrollbar-thumb {
  background: #e2e8f0;
  border-radius: 10px;
}
::-webkit-scrollbar-thumb:hover {
  background: #cbd5e1;
}
</style>
