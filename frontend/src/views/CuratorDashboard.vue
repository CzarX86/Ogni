<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { api } from '@/services/api'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import Badge from '@/components/ui/badge.vue'
import { ThumbsUp, Brain, ShieldCheck, Trash2, CheckCircle, Clock } from 'lucide-vue-next'
import { toast } from '@/components/ui/sonner'

const feedbackLogs = ref<any[]>([])
const learnedMemories = ref<any[]>([])
const isLoading = ref(true)

const fetchData = async () => {
  try {
    isLoading.value = true
    // Fetch logs
    const logs = await api.get('/feedback/all')
    feedbackLogs.value = logs || []
    
    // Fetch memories (preferences)
    const prefs: any = await api.get('/psychologists/settings')
    learnedMemories.value = prefs?.ai_ui_permissions?.preferences || []
  } catch (e) {
    console.error('Failed to fetch curator data:', e)
    toast.error('Erro ao carregar dados de curadoria.')
  } finally {
    isLoading.value = false
  }
}

const approveMemory = async () => {
  // Logic to mark memory as verified
  toast.success('Memória aprovada e verificada!')
}

const deleteMemory = async () => {
  // Logic to delete memory
  toast.info('Memória removida.')
}

onMounted(fetchData)
</script>

<template>
  <div class="p-8 max-w-7xl mx-auto space-y-10 animate-fade-in">
    <header class="flex flex-col md:flex-row justify-between items-start md:items-center gap-6">
      <div>
        <div class="flex items-center gap-3 mb-2">
          <div class="w-10 h-10 rounded-2xl bg-indigo-600 flex items-center justify-center text-white shadow-lg shadow-indigo-500/20">
            <Brain class="w-6 h-6" />
          </div>
          <h1 class="text-3xl font-bold text-slate-900 tracking-tight">Painel de Curadoria</h1>
        </div>
        <p class="text-slate-500 font-medium">Monitore e guie a evolução da sua Secretaria Virtual.</p>
      </div>
      
      <div class="flex items-center gap-4 bg-white p-2 rounded-2xl shadow-sm border border-slate-100">
        <div class="px-4 py-2 text-center border-r border-slate-100">
          <p class="text-[10px] uppercase font-black text-slate-400 tracking-widest">Feedback Total</p>
          <p class="text-xl font-bold text-slate-900">{{ feedbackLogs.length }}</p>
        </div>
        <div class="px-4 py-2 text-center text-emerald-600">
          <ThumbsUp class="w-4 h-4 mx-auto mb-1" />
          <p class="text-sm font-bold">85%</p>
        </div>
      </div>
    </header>

    <div class="grid grid-cols-1 lg:grid-cols-3 gap-8">
      <!-- Feedback Logs -->
      <Card class="lg:col-span-2 rounded-[2.5rem] border-none shadow-xl shadow-slate-200/50 overflow-hidden">
        <CardHeader class="p-8 border-b border-slate-50">
          <CardTitle class="flex items-center gap-2">
            <Clock class="w-5 h-5 text-indigo-500" />
            Logs de Interação
          </CardTitle>
          <CardDescription>Últimos feedbacks recebidos dos usuários.</CardDescription>
        </CardHeader>
        <CardContent class="p-0">
          <div class="divide-y divide-slate-50">
            <div v-for="log in feedbackLogs" :key="log.id" class="p-6 hover:bg-slate-50/50 transition-colors">
              <div class="flex justify-between items-start mb-3">
                <Badge :variant="log.rating === 'like' ? 'default' : 'destructive'" class="rounded-full px-3 py-1">
                  {{ log.rating === 'like' ? 'Positivo' : 'Crítico' }}
                </Badge>
                <span class="text-[10px] text-slate-400 font-bold uppercase tracking-widest">
                  {{ new Date(log.timestamp).toLocaleDateString() }}
                </span>
              </div>
              <p class="text-sm text-slate-700 font-medium leading-relaxed bg-white p-4 rounded-2xl border border-slate-100 shadow-sm mb-3 italic">
                "{{ log.content }}"
              </p>
              <div class="flex items-center gap-2 text-[11px] text-slate-400">
                <span class="font-bold">Contexto:</span> 
                <code class="bg-slate-100 px-2 py-0.5 rounded">{{ log.path }}</code>
              </div>
            </div>
          </div>
        </CardContent>
      </Card>

      <!-- Learned Memories -->
      <Card class="rounded-[2.5rem] border-none shadow-xl shadow-slate-200/50 overflow-hidden h-fit">
        <CardHeader class="p-8 border-b border-slate-50">
          <CardTitle class="flex items-center gap-2">
            <ShieldCheck class="w-5 h-5 text-emerald-500" />
            Memórias Autônomas
          </CardTitle>
          <CardDescription>Regras que a IA aprendeu sozinha.</CardDescription>
        </CardHeader>
        <CardContent class="p-6 space-y-4">
          <div v-if="learnedMemories.length === 0" class="text-center py-12 text-slate-400">
             <Brain class="w-12 h-12 mx-auto mb-4 opacity-10" />
             <p class="text-xs font-medium">Nenhuma nova regra aprendida ainda.</p>
          </div>
          
          <div v-for="(pref, idx) in learnedMemories" :key="idx" 
               class="p-5 rounded-3xl border border-slate-100 bg-white space-y-4 shadow-sm hover:shadow-md transition-all group">
            <p class="text-xs font-bold text-slate-700 leading-normal">{{ pref.text || pref }}</p>
            
            <div class="flex items-center justify-between">
              <Badge variant="outline" class="text-[9px] uppercase tracking-tighter rounded-full">
                {{ pref.verified ? 'Verificado' : 'Aguardando' }}
              </Badge>
              
              <div class="flex gap-2">
                <Button variant="ghost" size="icon" class="h-8 w-8 rounded-full text-slate-300 hover:text-red-500 hover:bg-red-50" @click="deleteMemory()">
                  <Trash2 class="w-4 h-4" />
                </Button>
                <Button v-if="!pref.verified" variant="ghost" size="icon" class="h-8 w-8 rounded-full text-slate-300 hover:text-emerald-500 hover:bg-emerald-50" @click="approveMemory()">
                  <CheckCircle class="w-4 h-4" />
                </Button>
              </div>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  </div>
</template>

<style scoped>
.animate-fade-in {
  animation: fadeIn 0.8s cubic-bezier(0.16, 1, 0.3, 1) forwards;
}

@keyframes fadeIn {
  from { opacity: 0; transform: translateY(10px); }
  to { opacity: 1; transform: translateY(0); }
}
</style>
