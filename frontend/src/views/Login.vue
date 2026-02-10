<script setup lang="ts">
import { ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { auth } from '../services/firebase'
import { signInWithEmailAndPassword, createUserWithEmailAndPassword, GoogleAuthProvider, signInWithPopup } from 'firebase/auth'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Mail, Lock, User, Sparkles, ChevronRight } from 'lucide-vue-next'
import { useMagneticTooltip } from '../composables/useMagneticTooltip'

const router = useRouter()
const { show: showTooltip, hide: hideTooltip } = useMagneticTooltip()
import { useAuth } from '../composables/useAuth'

const { devLogin } = useAuth()
const isLocalhost = window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1'

const handleDevLogin = () => {
  devLogin()
  router.push('/dashboard')
}

const email = ref('')
const password = ref('')
const name = ref('')
const isSignup = ref(false)
const errorMessage = ref('')
const isLoading = ref(false)

const handleGoogleLogin = async () => {
  const provider = new GoogleAuthProvider()
  try {
    isLoading.value = true
    await signInWithPopup(auth, provider)
    router.push('/dashboard')
  } catch (error: any) {
    errorMessage.value = 'Erro ao entrar com Google. Tente novamente.'
  } finally {
    isLoading.value = false
  }
}

const handleAuth = async () => {
  if (!email.value || !password.value) {
    errorMessage.value = 'Por favor, preencha todos os campos.'
    return
  }
  
  try {
    isLoading.value = true
    errorMessage.value = ''
    
    if (isSignup.value) {
      await createUserWithEmailAndPassword(auth, email.value, password.value)
    } else {
      await signInWithEmailAndPassword(auth, email.value, password.value)
    }
    
    router.push('/dashboard')
  } catch (error: any) {
    errorMessage.value = isSignup.value 
      ? 'Erro ao criar conta. Verifique os dados.' 
      : 'E-mail ou senha incorretos.'
  } finally {
    isLoading.value = false
  }
}

watch(isSignup, () => {
  errorMessage.value = ''
})
</script>

<template>
  <div class="min-h-screen w-full flex bg-slate-50 overflow-hidden font-inter">
    <!-- Left Side: Immersive Branding (Desktop Only) -->
    <div class="hidden lg:flex w-[60%] bg-slate-900 relative p-16 flex-col justify-between overflow-hidden">
      <!-- Background Ambient Elements -->
      <div class="absolute top-[-10%] right-[-10%] w-[600px] h-[600px] bg-indigo-500/20 rounded-full blur-[120px] animate-pulse"></div>
      <div class="absolute bottom-[-10%] left-[-10%] w-[500px] h-[500px] bg-emerald-500/10 rounded-full blur-[140px]"></div>
      
      <div class="relative z-10 flex items-center gap-3">
        <div class="w-10 h-10 rounded-xl bg-white flex items-center justify-center">
          <div class="w-5 h-5 bg-slate-900 rounded-sm rotate-45"></div>
        </div>
        <span class="text-white font-bold text-xl tracking-tight">PsicoSecretary</span>
      </div>

      <div class="relative z-10 space-y-8 max-w-[540px]">
        <div class="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-white/10 border border-white/10 backdrop-blur-md">
          <Sparkles class="w-3.5 h-3.5 text-emerald-400" />
          <span class="text-[11px] font-bold text-emerald-400 uppercase tracking-wider">Interface Premium 2.0</span>
        </div>
        
        <h1 class="text-6xl xl:text-7xl font-black text-white leading-[1.1] tracking-tighter">
          Gestão clínica <br/>
          <span class="text-transparent bg-clip-text bg-gradient-to-r from-emerald-400 to-indigo-400">em outro nível.</span>
        </h1>
        
        <p class="text-slate-400 text-lg font-medium leading-relaxed">
          Uma plataforma pensada para psicólogos que valorizam cada segundo do seu tempo e a segurança absoluta dos seus pacientes.
        </p>

        <div class="flex items-center gap-6 pt-4">
          <div class="flex -space-x-3">
            <div v-for="i in 4" :key="i" class="w-10 h-10 rounded-full border-2 border-slate-900 bg-slate-800 flex items-center justify-center text-[10px] font-bold text-slate-400">
              U{{ i }}
            </div>
          </div>
          <p class="text-sm font-bold text-slate-500 uppercase tracking-widest">
            +500 Psicólogos Ativos
          </p>
        </div>
      </div>

      <div class="relative z-10 text-slate-500 text-xs font-bold uppercase tracking-[0.2em]">
        © 2024 PsicoSecretary • Privacidade & Segurança
      </div>
    </div>

    <!-- Right Side: Auth Form -->
    <div class="flex-1 flex flex-col items-center justify-center p-8 md:p-16 relative bg-white/40 backdrop-blur-sm lg:bg-transparent">
      <!-- Background Shapes for Mobile -->
      <div class="lg:hidden absolute top-0 left-0 w-full h-full -z-10 overflow-hidden">
        <div class="absolute -top-24 -right-24 w-64 h-64 bg-indigo-500/10 rounded-full blur-3xl"></div>
        <div class="absolute -bottom-24 -left-24 w-64 h-64 bg-emerald-500/10 rounded-full blur-3xl"></div>
      </div>

      <div class="w-full max-w-[440px] space-y-10 animate-in fade-in zoom-in-95 duration-700">
        <!-- Brand Header for Mobile -->
        <div class="lg:hidden flex flex-col items-center gap-4 mb-12">
            <div class="w-12 h-12 rounded-2xl bg-slate-900 flex items-center justify-center shadow-xl">
                 <div class="w-6 h-6 bg-white rounded-md rotate-45"></div>
            </div>
            <h2 class="text-2xl font-black text-slate-900 tracking-tight">PsicoSecretary</h2>
        </div>

        <div class="text-center space-y-2">
          <h3 class="text-3xl font-black text-slate-900 tracking-tight">
            {{ isSignup ? 'Criar sua conta' : 'Boas-vindas!' }}
          </h3>
          <p class="text-slate-500 font-medium">
            {{ isSignup ? 'Comece sua jornada digital hoje mesmo.' : 'Sentimos sua falta! Entre para continuar.' }}
          </p>
        </div>

        <!-- Segmented Control Toggle -->
        <div class="p-1 bg-slate-100 rounded-2xl flex relative h-12 shadow-inner border border-slate-200/50">
          <div 
            class="absolute inset-1 w-[calc(50%-4px)] bg-white rounded-xl shadow-sm transition-all duration-300 ease-out z-0"
            :style="{ transform: isSignup ? 'translateX(100%)' : 'translateX(0)' }"
          ></div>
          <button @click="isSignup = false" :class="!isSignup ? 'text-slate-900' : 'text-slate-400'" class="flex-1 text-sm font-bold transition-all duration-300 z-10"> Login </button>
          <button @click="isSignup = true" :class="isSignup ? 'text-slate-900' : 'text-slate-400'" class="flex-1 text-sm font-bold transition-all duration-300 z-10"> Cadastro </button>
        </div>

        <!-- Social Login -->
        <div class="grid grid-cols-1 gap-4">
          <Button 
            variant="outline" 
            class="h-12 rounded-xl border-slate-200 font-bold gap-3 hover:bg-slate-50 hover:border-slate-300 transition-all hover:scale-[1.02] active:scale-[0.98]"
            @click="handleGoogleLogin"
            :disabled="isLoading"
          >
            <img src="https://www.google.com/favicon.ico" class="w-4 h-4" alt="Google" />
            Continuar com Google
          </Button>

          <!-- Dev Bypass -->
          <Button 
            v-if="isLocalhost"
            variant="ghost" 
            class="h-12 rounded-xl font-bold gap-3 text-amber-600 bg-amber-50 hover:bg-amber-100 transition-all"
            @click="handleDevLogin"
          >
             <Sparkles class="w-4 h-4" />
             Entrar como Dev (Local)
          </Button>
        </div>

        <div class="relative">
          <div class="absolute inset-0 flex items-center">
            <span class="w-full border-t border-slate-200"></span>
          </div>
          <div class="relative flex justify-center text-xs uppercase">
            <span class="bg-slate-50 lg:bg-white px-4 text-slate-400 font-bold tracking-widest">Ou e-mail</span>
          </div>
        </div>

        <!-- Email/Password Form -->
        <form @submit.prevent="handleAuth" class="space-y-5">
          <div v-if="isSignup" class="space-y-2 animate-in slide-in-from-top-2 duration-300">
            <div class="relative group">
              <User class="absolute left-4 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400 group-focus-within:text-slate-900 transition-colors" />
              <Input 
                v-model="name"
                placeholder="Seu nome completo" 
                class="h-12 pl-11 rounded-xl bg-white border-slate-200 focus:border-slate-900 focus:ring-0 transition-all shadow-sm"
              />
            </div>
          </div>

          <div class="space-y-2">
            <div class="relative group">
              <Mail class="absolute left-4 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400 group-focus-within:text-slate-900 transition-colors" />
              <Input 
                v-model="email"
                type="email" 
                placeholder="seu@email.com" 
                class="h-12 pl-11 rounded-xl bg-white border-slate-200 focus:border-slate-900 focus:ring-0 transition-all shadow-sm"
              />
            </div>
          </div>

          <div class="space-y-2">
            <div class="flex items-center justify-between px-1">
                 <span class="text-xs font-bold text-slate-400 uppercase tracking-widest">Senha</span>
                 <a 
                    v-if="!isSignup"
                    href="#" 
                    class="text-xs font-black text-slate-900 uppercase tracking-widest hover:underline underline-offset-4"
                    @mouseenter="showTooltip('Resetar Senha via E-mail')"
                    @mouseleave="hideTooltip"
                 >
                    Esqueceu?
                 </a>
            </div>
            <div class="relative group">
              <Lock class="absolute left-4 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400 group-focus-within:text-slate-900 transition-colors" />
              <Input 
                v-model="password"
                type="password" 
                placeholder="••••••••" 
                class="h-12 pl-11 rounded-xl bg-white border-slate-200 focus:border-slate-900 focus:ring-0 transition-all shadow-sm"
              />
            </div>
          </div>

          <div v-if="errorMessage" class="p-3 rounded-lg bg-red-50 border border-red-100 text-red-600 text-[13px] font-bold text-center animate-in shake">
            {{ errorMessage }}
          </div>

          <Button 
            type="submit" 
            class="w-full h-12 rounded-xl bg-slate-900 hover:bg-slate-800 text-white font-bold gap-2 shadow-lg shadow-slate-200 transition-all hover:scale-[1.02] active:scale-[0.98] group"
            :disabled="isLoading"
          >
            {{ isLoading ? 'Processando...' : (isSignup ? 'Criar minha conta' : 'Entrar na clínica') }}
            <ChevronRight v-if="!isLoading" class="w-4 h-4 group-hover:translate-x-1 transition-transform" />
          </Button>
        </form>

        <p class="text-center text-[13px] text-slate-500 font-medium">
          Ao continuar, você concorda com nossos <br/>
          <a href="#" class="text-slate-900 font-bold hover:underline">Termos de Serviço</a> e 
          <a href="#" class="text-slate-900 font-bold hover:underline">Política de Privacidade</a>.
        </p>
      </div>
    </div>
  </div>
</template>

<style scoped>
.fade-enter-active, .fade-leave-active { transition: opacity 0.3s ease; }
.fade-enter-from, .fade-leave-to { opacity: 0; }

@keyframes shake {
  0%, 100% { transform: translateX(0); }
  25% { transform: translateX(-4px); }
  75% { transform: translateX(4px); }
}

.animate-in.shake {
  animation: shake 0.4s cubic-bezier(.36,.07,.19,.97) both;
}
</style>
