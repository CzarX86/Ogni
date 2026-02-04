<script setup lang="ts">
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { auth } from '../services/firebase'
import { signInWithEmailAndPassword, createUserWithEmailAndPassword, GoogleAuthProvider, signInWithPopup } from 'firebase/auth'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Label } from '@/components/ui/label'

const router = useRouter()
const email = ref('')
const password = ref('')
const isSignup = ref(false)
const isLoading = ref(false)
const errorMessage = ref('')

const handleAuth = async () => {
    isLoading.value = true
    errorMessage.value = ''
    try {
        if (isSignup.value) {
            await createUserWithEmailAndPassword(auth, email.value, password.value)
        } else {
            await signInWithEmailAndPassword(auth, email.value, password.value)
        }
        router.push('/')
    } catch (error: any) {
        if (error.code === 'auth/email-already-in-use') {
            errorMessage.value = 'Este e-mail já está em uso.'
        } else if (error.code === 'auth/weak-password') {
            errorMessage.value = 'A senha deve ter pelo menos 6 caracteres.'
        } else {
            errorMessage.value = isSignup.value ? 'Erro ao criar conta.' : 'E-mail ou senha incorretos.'
        }
    } finally {
        isLoading.value = false
    }
}

const handleGoogleLogin = async () => {
    errorMessage.value = ''
    try {
        const provider = new GoogleAuthProvider()
        await signInWithPopup(auth, provider)
        router.push('/')
    } catch (error: any) {
        errorMessage.value = 'Houve um erro no login com Google.'
    }
}
</script>

<template>
  <div class="min-h-screen flex items-center justify-center p-4">
    <Card class="w-full max-w-[400px] rounded-3xl border-none shadow-2xl bg-white/80 backdrop-blur-xl transition-all duration-500">
      <CardHeader class="space-y-1 text-center">
        <div class="flex justify-center mb-4">
            <div class="w-16 h-16 rounded-2xl bg-slate-900 flex items-center justify-center text-white text-3xl font-bold shadow-xl">R</div>
        </div>
        <CardTitle class="text-2xl font-bold tracking-tight">RorschApp</CardTitle>
        <CardDescription>
          {{ isSignup ? 'Crie sua conta profissional.' : 'Acesse sua conta clínica.' }}
        </CardDescription>
      </CardHeader>
      <CardContent class="grid gap-4">
        <div class="grid gap-2">
          <Label for="email">E-mail</Label>
          <Input id="email" v-model="email" type="email" placeholder="nome@exemplo.com" class="rounded-xl border-slate-200" />
        </div>
        <div class="grid gap-2">
          <Label for="password">Senha</Label>
          <Input id="password" v-model="password" type="password" class="rounded-xl border-slate-200" />
        </div>
        
        <p v-if="errorMessage" class="text-xs text-red-500 text-center animate-pulse">{{ errorMessage }}</p>

        <Button @click="handleAuth" :disabled="isLoading" class="w-full rounded-full bg-slate-900 h-11 text-sm font-semibold shadow-lg hover:bg-slate-800 transition-all active:scale-95">
          {{ isLoading ? (isSignup ? 'Criando...' : 'Entrando...') : (isSignup ? 'Criar Conta' : 'Entrar') }}
        </Button>

        <div class="text-center">
            <button @click="isSignup = !isSignup" class="text-xs text-slate-500 hover:text-slate-800 underline underline-offset-4">
                {{ isSignup ? 'Já tem uma conta? Entrar' : 'Novo por aqui? Criar conta' }}
            </button>
        </div>

        <div class="relative py-2">
          <div class="absolute inset-0 flex items-center text-slate-200"><span class="w-full border-t"></span></div>
          <div class="relative flex justify-center text-[10px] uppercase text-slate-400 font-bold tracking-widest bg-transparent px-2">
            <span>Ou continue com</span>
          </div>
        </div>

        <Button @click="handleGoogleLogin" variant="outline" class="w-full rounded-full h-11 border-slate-200 text-slate-600 hover:bg-slate-50 transition-all">
          Google
        </Button>
      </CardContent>
    </Card>
  </div>
</template>
