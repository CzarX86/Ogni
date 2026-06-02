<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { supabase } from '../services/supabase'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Mail, Lock, User, ChevronRight, Sparkles, Phone, ShieldCheck } from 'lucide-vue-next'
import { useMagneticTooltip } from '../composables/useMagneticTooltip'
import { useAuth } from '../composables/useAuth'
import { api } from '../services/api'
import { APP_STORAGE_KEYS, setSessionValue } from '@/services/clientStorage'

const router = useRouter()
const route = useRoute()
const { show: showTooltip, hide: hideTooltip } = useMagneticTooltip()
const { signUp, signIn, resetPassword } = useAuth()
const WHATSAPP_PHONE_PREFILL_TTL_MS = 1000 * 60 * 60 * 24

const email = ref('')
const phone = ref('')
const password = ref('')
const confirmPassword = ref('')
const whatsappCode = ref('')
const name = ref('')
const isSignup = ref(false)
const authMethod = ref<'email' | 'whatsapp'>('email')
const showPassword = ref(false)
const usePassword = ref(true)
const isWhatsappCodeSent = ref(false)
const errorMessage = ref('')
const infoMessage = ref('')
const isLoading = ref(false)
const requiresEmailVerification = ref(false)
const verificationSentTo = ref('')
const pendingWhatsappPurpose = ref<'login' | 'signup' | null>(null)
const pendingWhatsappPhoneDigits = ref('')
const pendingRegisterUid = ref('')
const phoneAvailable = ref<boolean | null>(null)
const emailAvailable = ref<boolean | null>(null)
let checkTimer: ReturnType<typeof setTimeout> | null = null

const normalizedEmail = computed(() => email.value.trim().toLowerCase())
const normalizedPhoneDigits = computed(() => phone.value.replace(/\D/g, ''))
const normalizedPhoneE164 = computed(() => {
  const digits = normalizedPhoneDigits.value
  if (!digits) return ''
  if (digits.length === 10 || digits.length === 11) return `+55${digits}`
  return `+${digits}`
})
const isEmailFormatValid = computed(() => /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(normalizedEmail.value))
const isWhatsappMode = computed(() => authMethod.value === 'whatsapp')
const isPhoneFormatValid = computed(() => {
  const digits = normalizedPhoneDigits.value
  return digits.length === 10 || digits.length === 11 || (digits.length >= 12 && digits.length <= 15)
})
const isRegisterPhoneValid = computed(() => {
  const digits = normalizedPhoneDigits.value
  return digits.length >= 10 && digits.length <= 15
})

const passwordRules = computed(() => [
  { label: 'Pelo menos 8 caracteres', passed: password.value.length >= 8 },
  { label: 'Uma letra maiúscula', passed: /[A-Z]/.test(password.value) },
  { label: 'Uma letra minúscula', passed: /[a-z]/.test(password.value) },
  { label: 'Um número', passed: /\d/.test(password.value) },
  { label: 'Um caractere especial (!@#$...)', passed: /[^A-Za-z0-9]/.test(password.value) },
])

const isPasswordValid = computed(() => passwordRules.value.every((rule) => rule.passed))
const isConfirmPasswordValid = computed(() => !usePassword.value || password.value === confirmPassword.value)

const submitLabel = computed(() => {
  if (isLoading.value) return 'Processando...'
  if (isWhatsappMode.value) {
    if (!isWhatsappCodeSent.value) return 'Enviar código no WhatsApp'
    return isSignup.value ? 'Validar código e criar conta' : 'Validar código e entrar'
  }
  if (isSignup.value && !isWhatsappCodeSent.value) return 'Criar minha conta'
  return isSignup.value ? 'Validar código e finalizar cadastro' : 'Entrar na clínica'
})

const isSubmitDisabled = computed(() => {
  if (isLoading.value) return true
  if (isWhatsappMode.value) {
    if (!isPhoneFormatValid.value) return true
    if (isWhatsappCodeSent.value) return whatsappCode.value.replace(/\D/g, '').length !== 6
    return false
  }
  // Login mode (email)
  if (!isSignup.value) {
    if (!email.value.trim() || !password.value) return true
    return false
  }
  // Register mode
  if (!name.value.trim() || !email.value.trim() || !phone.value.trim()) return true
  if (!isEmailFormatValid.value || !isRegisterPhoneValid.value) return true
  if (usePassword.value) {
    if (!isPasswordValid.value || !isConfirmPasswordValid.value) return true
  }
  return false
})

const authErrorMessage = (error: any, context: 'signup' | 'login' | 'reset') => {
  const message = error?.message || ''
  if (message.includes('already registered') || message.includes('already exists')) {
    return 'Esse e-mail já está em uso.'
  }
  if (message.includes('Invalid login') || message.includes('Invalid email')) {
    return 'E-mail ou senha incorretos.'
  }
  if (message.includes('Email not confirmed')) {
    return 'E-mail ainda não confirmado. Verifique sua caixa de entrada.'
  }
  if (message.includes('rate limit') || message.includes('too many')) {
    return 'Muitas tentativas. Aguarde alguns minutos e tente novamente.'
  }
  if (context === 'signup') return 'Erro ao criar conta. Verifique os dados e tente novamente.'
  if (context === 'reset') return 'Não foi possível enviar o e-mail de redefinição.'
  return 'Falha no login. Tente novamente.'
}

const apiErrorMessage = (error: any, fallback: string) => {
  return error?.response?.data?.detail || error?.message || fallback
}

const clearFeedback = () => {
  errorMessage.value = ''
  infoMessage.value = ''
}

const resetWhatsappFlow = () => {
  isWhatsappCodeSent.value = false
  whatsappCode.value = ''
  pendingWhatsappPurpose.value = null
  pendingWhatsappPhoneDigits.value = ''
  pendingRegisterUid.value = ''
}

const currentWhatsappPurpose = () => (isSignup.value ? 'signup' : 'login') as 'login' | 'signup'

const checkAvailability = async () => {
  if (!isEmailFormatValid.value && !isRegisterPhoneValid.value) return
  const params = new URLSearchParams()
  if (normalizedEmail.value && isEmailFormatValid.value) params.set('email', normalizedEmail.value)
  if (normalizedPhoneDigits.value && isRegisterPhoneValid.value) params.set('phone', normalizedPhoneDigits.value)
  if (!params.toString()) return
  try {
    const res: any = await api.get(`/auth/check-availability?${params.toString()}`)
    if (res?.email) emailAvailable.value = res.email.available
    if (res?.phone) phoneAvailable.value = res.phone.available
  } catch {
    // Silently ignore — availability check is best-effort
  }
}

const debouncedCheckAvailability = () => {
  if (checkTimer) clearTimeout(checkTimer)
  checkTimer = setTimeout(checkAvailability, 500)
}

const handleRegister = async () => {
  if (!name.value.trim() || !normalizedEmail.value || !normalizedPhoneDigits.value) {
    errorMessage.value = 'Preencha nome, email e telefone.'
    return
  }
  if (!isEmailFormatValid.value) {
    errorMessage.value = 'Informe um e-mail válido.'
    return
  }
  if (!isRegisterPhoneValid.value) {
    errorMessage.value = 'Informe um telefone válido com DDD.'
    return
  }
  if (usePassword.value && !isPasswordValid.value) {
    errorMessage.value = 'A senha precisa cumprir todos os critérios.'
    return
  }
  if (usePassword.value && password.value !== confirmPassword.value) {
    errorMessage.value = 'As senhas não conferem.'
    return
  }

  try {
    isLoading.value = true
    clearFeedback()
    const body: any = {
      email: normalizedEmail.value,
      phone: normalizedPhoneDigits.value,
      name: name.value.trim(),
    }
    if (usePassword.value) body.password = password.value

    const res: any = await api.post('/auth/register', body)

    if (res?.access_token) {
      // Password was set — login immediately
      await supabase.auth.setSession({
        access_token: res.access_token,
        refresh_token: 'register-session',
        expires_in: 86400,
      })
      router.push('/agenda')
    } else if (res?.next_step === 'verify_otp') {
      // No password — trigger OTP flow
      pendingRegisterUid.value = res.uid
      pendingWhatsappPhoneDigits.value = normalizedPhoneDigits.value
      await requestWhatsappCodeForRegister()
    }
  } catch (error: any) {
    errorMessage.value = apiErrorMessage(error, 'Erro ao criar conta.')
  } finally {
    isLoading.value = false
  }
}

const requestWhatsappCodeForRegister = async () => {
  const phoneDigits = pendingWhatsappPhoneDigits.value || normalizedPhoneDigits.value
  if (!phoneDigits) return

  try {
    isLoading.value = true
    clearFeedback()
    await api.post('/auth/whatsapp/request-code', {
      phone: phoneDigits,
      purpose: 'signup',
    })
    isWhatsappCodeSent.value = true
    pendingWhatsappPurpose.value = 'signup'
    infoMessage.value = 'Enviamos um código no seu WhatsApp para validar o telefone.'
  } catch (error: any) {
    errorMessage.value = apiErrorMessage(error, 'Não foi possível enviar o código.')
  } finally {
    isLoading.value = false
  }
}

const verifyRegisterOtp = async () => {
  const phoneDigits = pendingWhatsappPhoneDigits.value || normalizedPhoneDigits.value
  const numericCode = whatsappCode.value.replace(/\D/g, '')
  if (numericCode.length !== 6) {
    errorMessage.value = 'Informe o código com 6 dígitos.'
    return
  }

  try {
    isLoading.value = true
    clearFeedback()
    const res: any = await api.post('/auth/whatsapp/verify-code', {
      phone: phoneDigits,
      code: numericCode,
      purpose: 'signup',
    })
    if (res?.access_token) {
      await supabase.auth.setSession({
        access_token: res.access_token,
        refresh_token: 'whatsapp-otp-session',
        expires_in: 86400,
      })
    }
    resetWhatsappFlow()
    router.push('/agenda')
  } catch (error: any) {
    errorMessage.value = apiErrorMessage(error, 'Não foi possível validar o código.')
  } finally {
    isLoading.value = false
  }
}

const handleForgotPassword = async () => {
  if (!isEmailFormatValid.value) {
    errorMessage.value = 'Informe um e-mail válido para resetar a senha.'
    return
  }

  try {
    isLoading.value = true
    errorMessage.value = ''
    const { error } = await resetPassword(normalizedEmail.value)
    if (error) throw error
    infoMessage.value = `Enviamos um link de redefinição para ${normalizedEmail.value}.`
  } catch (error: any) {
    errorMessage.value = authErrorMessage(error, 'reset')
  } finally {
    isLoading.value = false
  }
}

const handleResendVerificationEmail = async () => {
  if (!isEmailFormatValid.value) {
    errorMessage.value = 'Informe um e-mail válido para reenviar a verificação.'
    return
  }

  try {
    isLoading.value = true
    clearFeedback()
    const { error } = await supabase.auth.resend({ type: 'signup', email: normalizedEmail.value })
    if (error) throw error
    verificationSentTo.value = normalizedEmail.value
    infoMessage.value = `Reenviamos o link de verificação para ${verificationSentTo.value}.`
  } catch (error: any) {
    errorMessage.value = authErrorMessage(error, 'login')
  } finally {
    isLoading.value = false
  }
}

const requestWhatsappCode = async () => {
  if (!isPhoneFormatValid.value) {
    errorMessage.value = 'Informe um número válido com DDD.'
    return
  }

  const purpose = currentWhatsappPurpose()
  const phoneForSession = normalizedPhoneDigits.value

  if (!phoneForSession) {
    errorMessage.value = 'Informe um número válido com DDD.'
    return
  }

  try {
    isLoading.value = true
    clearFeedback()
    const res: any = await api.post('/auth/whatsapp/request-code', {
      phone: phoneForSession,
      purpose,
    })
    isWhatsappCodeSent.value = true
    pendingWhatsappPurpose.value = purpose
    pendingWhatsappPhoneDigits.value = phoneForSession
    if (normalizedPhoneE164.value) {
      setSessionValue(APP_STORAGE_KEYS.whatsappPhonePrefill, normalizedPhoneE164.value, WHATSAPP_PHONE_PREFILL_TTL_MS)
    }
    infoMessage.value = res?.message || 'Código enviado com sucesso no seu WhatsApp.'
  } catch (error: any) {
    errorMessage.value = apiErrorMessage(error, 'Não foi possível enviar o código no WhatsApp.')
  } finally {
    isLoading.value = false
  }
}

const verifyWhatsappCode = async () => {
  const purpose = pendingWhatsappPurpose.value || currentWhatsappPurpose()
  const phoneForVerification = pendingWhatsappPhoneDigits.value || normalizedPhoneDigits.value

  if (!phoneForVerification) {
    errorMessage.value = 'Informe um número válido com DDD.'
    return
  }

  const numericCode = whatsappCode.value.replace(/\D/g, '')
  if (numericCode.length !== 6) {
    errorMessage.value = 'Informe o código com 6 dígitos.'
    return
  }

  try {
    isLoading.value = true
    clearFeedback()
    const res: any = await api.post('/auth/whatsapp/verify-code', {
      phone: phoneForVerification,
      code: numericCode,
      purpose,
    })
    if (res?.access_token) {
      const base64Url = res.access_token.split('.')[1]
      const base64 = base64Url.replace(/-/g, '+').replace(/_/g, '/')
      const jsonPayload = decodeURIComponent(atob(base64).split('').map(c => '%' + ('00' + c.charCodeAt(0).toString(16)).slice(-2)).join(''))
      const payload = JSON.parse(jsonPayload)
      console.log('[Login] verify-code OK. uid:', payload.sub)
      await supabase.auth.setSession({
        access_token: res.access_token,
        refresh_token: 'whatsapp-otp-session',
        expires_in: 86400,
      })
      const session = (await supabase.auth.getSession()).data.session
      console.log('[Login] setSession done. authUser:', session?.user?.id)
    } else {
      console.log('[Login] verify-code: NO access_token in response', res)
    }
    const verifiedPhone = typeof res?.phone_e164 === 'string' && res.phone_e164 ? res.phone_e164 : normalizedPhoneE164.value
    if (verifiedPhone) {
      setSessionValue(APP_STORAGE_KEYS.whatsappPhonePrefill, verifiedPhone, WHATSAPP_PHONE_PREFILL_TTL_MS)
    }
    resetWhatsappFlow()
    console.log('[Login] router.push /agenda')
    router.push('/agenda')
  } catch (error: any) {
    errorMessage.value = apiErrorMessage(error, 'Não foi possível validar o código de WhatsApp.')
  } finally {
    isLoading.value = false
  }
}

const handleAuth = async () => {
  // Signup mode — always use unified register endpoint
  if (isSignup.value) {
    if (!isWhatsappCodeSent.value) {
      await handleRegister()
    } else {
      await verifyRegisterOtp()
    }
    return
  }

  // Login mode — WhatsApp
  if (isWhatsappMode.value) {
    if (isWhatsappCodeSent.value) {
      await verifyWhatsappCode()
    } else {
      await requestWhatsappCode()
    }
    return
  }

  // Login mode — Email
  if (!normalizedEmail.value || !password.value) {
    errorMessage.value = 'Por favor, preencha todos os campos.'
    return
  }

  if (!isEmailFormatValid.value) {
    errorMessage.value = 'Informe um e-mail válido.'
    return
  }

  try {
    isLoading.value = true
    clearFeedback()
    const { error } = await signIn(normalizedEmail.value, password.value)
    if (error) throw error
    router.push('/agenda')
  } catch (error: any) {
    errorMessage.value = authErrorMessage(error, 'login')
  } finally {
    isLoading.value = false
  }
}

watch(isSignup, () => {
  errorMessage.value = ''
  infoMessage.value = ''
  requiresEmailVerification.value = false
  verificationSentTo.value = ''
  showPassword.value = isSignup.value
  usePassword.value = true
  resetWhatsappFlow()
  phoneAvailable.value = null
  emailAvailable.value = null
})

watch(authMethod, () => {
  clearFeedback()
  requiresEmailVerification.value = false
  verificationSentTo.value = ''
  resetWhatsappFlow()
})

watch([email, phone, password, whatsappCode, confirmPassword], () => {
  if (errorMessage.value) errorMessage.value = ''
})

// Debounced availability check on email/phone change
watch([email, phone], () => {
  phoneAvailable.value = null
  emailAvailable.value = null
  if (isSignup.value && (email.value || phone.value)) {
    debouncedCheckAvailability()
  }
})

onMounted(() => {
  if (route.query.verify === '1') {
    authMethod.value = 'email'
    requiresEmailVerification.value = true
    infoMessage.value = 'Para continuar, valide seu e-mail e depois faça login.'
  }
})
</script>

<template>
  <div class="min-h-screen w-full flex bg-slate-50 overflow-hidden font-inter">
    <!-- Left Side: Immersive Branding (Desktop Only) -->
    <div class="hidden lg:flex w-[60%] bg-slate-900 relative p-16 flex-col justify-between overflow-hidden">
      <!-- Background Ambient Elements -->
      <div class="absolute top-[-10%] right-[-10%] w-[600px] h-[600px] bg-emerald-500/20 rounded-full blur-[120px] animate-pulse"></div>
      <div class="absolute bottom-[-10%] left-[-10%] w-[500px] h-[500px] bg-emerald-500/10 rounded-full blur-[140px]"></div>

      <div class="relative z-10 flex items-center gap-3">
        <div class="w-10 h-10 rounded-xl bg-white flex items-center justify-center">
          <div class="w-5 h-5 bg-slate-900 rounded-sm rotate-45"></div>
        </div>
        <span class="text-white font-bold text-xl tracking-tight">Ogni</span>
      </div>

      <div class="relative z-10 space-y-8 max-w-[540px]">
        <div class="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-white/10 border border-white/10 backdrop-blur-md">
          <Sparkles class="w-3.5 h-3.5 text-emerald-400" />
          <span class="text-[11px] font-bold text-emerald-400 uppercase tracking-wider">Interface Premium 2.0</span>
        </div>

        <h1 class="text-6xl xl:text-7xl font-black text-white leading-[1.1] tracking-tighter">
          Gestão clínica <br/>
          <span class="text-transparent bg-clip-text bg-gradient-to-r from-emerald-400 to-lime-400">em outro nível.</span>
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
        © 2024 Ogni • Privacidade & Segurança
      </div>
    </div>

    <!-- Right Side: Auth Form -->
    <div class="flex-1 flex flex-col items-center justify-center p-8 md:p-16 relative bg-white/40 backdrop-blur-sm lg:bg-transparent">
      <!-- Background Shapes for Mobile -->
      <div class="lg:hidden absolute top-0 left-0 w-full h-full -z-10 overflow-hidden">
        <div class="absolute -top-24 -right-24 w-64 h-64 bg-emerald-500/10 rounded-full blur-3xl"></div>
        <div class="absolute -bottom-24 -left-24 w-64 h-64 bg-emerald-500/10 rounded-full blur-3xl"></div>
      </div>

      <div class="w-full max-w-[440px] space-y-10 animate-in fade-in zoom-in-95 duration-700">
        <!-- Brand Header for Mobile -->
        <div class="lg:hidden flex flex-col items-center gap-4 mb-12">
            <div class="w-12 h-12 rounded-2xl bg-slate-900 flex items-center justify-center shadow-xl">
                 <div class="w-6 h-6 bg-white rounded-md rotate-45"></div>
            </div>
            <h2 class="text-2xl font-black text-slate-900 tracking-tight">Ogni</h2>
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

        <!-- Login: Email/WhatsApp toggle -->
        <div v-if="!isSignup" class="p-1 bg-slate-100 rounded-2xl flex relative h-12 shadow-inner border border-slate-200/50">
          <div
            class="absolute inset-1 w-[calc(50%-4px)] bg-white rounded-xl shadow-sm transition-all duration-300 ease-out z-0"
            :style="{ transform: isWhatsappMode ? 'translateX(100%)' : 'translateX(0)' }"
          ></div>
          <button
            type="button"
            @click="authMethod = 'email'"
            :disabled="isWhatsappCodeSent"
            :class="!isWhatsappMode ? 'text-slate-900' : 'text-slate-400'"
            class="flex-1 text-sm font-bold transition-all duration-300 z-10"
          >
            E-mail
          </button>
          <button
            type="button"
            @click="authMethod = 'whatsapp'"
            :disabled="isWhatsappCodeSent"
            :class="isWhatsappMode ? 'text-slate-900' : 'text-slate-400'"
            class="flex-1 text-sm font-bold transition-all duration-300 z-10"
          >
            WhatsApp
          </button>
        </div>

        <div class="relative">
          <div class="absolute inset-0 flex items-center">
            <span class="w-full border-t border-slate-200"></span>
          </div>
          <div class="relative flex justify-center text-xs uppercase">
            <span class="bg-slate-50 lg:bg-white px-4 text-slate-400 font-bold tracking-widest">
              {{ !isSignup && isWhatsappMode ? 'Validação por código' : isSignup ? 'Cadastro unificado' : 'Acesso por e-mail' }}
            </span>
          </div>
        </div>

        <!-- Auth Form -->
        <form @submit.prevent="handleAuth" class="space-y-5">
          <!-- LOGIN: Email mode -->
          <template v-if="!isSignup && !isWhatsappMode">
            <div class="space-y-2">
              <div class="relative group">
                <Mail class="absolute left-4 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400 group-focus-within:text-slate-900 transition-colors" />
                <Input
                  v-model="email"
                  type="email"
                  placeholder="seu@email.com"
                  autocomplete="email"
                  class="h-12 pl-11 rounded-xl bg-white border-slate-200 focus:border-slate-900 focus:ring-0 transition-all shadow-sm"
                />
              </div>
            </div>

            <div class="space-y-2">
              <div class="flex items-center justify-between px-1">
                <span class="text-xs font-bold text-slate-400 uppercase tracking-widest">Senha</span>
                <a
                  href="#"
                  class="text-xs font-black text-slate-900 uppercase tracking-widest hover:underline underline-offset-4"
                  @click.prevent="handleForgotPassword"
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
                  :type="showPassword ? 'text' : 'password'"
                  placeholder="••••••••"
                  autocomplete="current-password"
                  class="h-12 pl-11 pr-24 rounded-xl bg-white border-slate-200 focus:border-slate-900 focus:ring-0 transition-all shadow-sm"
                />
                <button
                  type="button"
                  class="absolute right-3 top-1/2 -translate-y-1/2 px-2 py-1 text-[11px] font-black uppercase tracking-wider text-slate-600 hover:text-slate-900"
                  @click="showPassword = !showPassword"
                >
                  {{ showPassword ? 'Ocultar' : 'Mostrar' }}
                </button>
              </div>
            </div>
          </template>

          <!-- LOGIN: WhatsApp mode -->
          <template v-if="!isSignup && isWhatsappMode">
            <div class="space-y-2">
              <div class="relative group">
                <Input
                  v-model="phone"
                  type="tel"
                  placeholder="Telefone com DDD (+55 ou 11... )"
                  autocomplete="tel"
                  :disabled="isWhatsappCodeSent"
                  class="h-12 rounded-xl bg-white border-slate-200 focus:border-slate-900 focus:ring-0 transition-all shadow-sm"
                />
              </div>
              <p class="px-1 text-[11px] text-slate-500">
                Enviamos um código no WhatsApp para validar o número e concluir o login.
              </p>
            </div>

            <div v-if="isWhatsappCodeSent" class="space-y-2 animate-in slide-in-from-top-2 duration-300">
              <div class="relative group">
                <Input
                  v-model="whatsappCode"
                  type="text"
                  inputmode="numeric"
                  maxlength="6"
                  placeholder="Digite o código de 6 dígitos"
                  autocomplete="one-time-code"
                  class="h-12 rounded-xl bg-white border-slate-200 focus:border-slate-900 focus:ring-0 transition-all shadow-sm tracking-[0.25em] text-center font-bold"
                />
              </div>
              <Button
                type="button"
                variant="ghost"
                class="w-full h-10 rounded-xl text-xs font-bold"
                :disabled="isLoading"
                @click="requestWhatsappCode"
              >
                Reenviar código no WhatsApp
              </Button>
            </div>
          </template>

          <!-- SIGNUP: Unified form -->
          <template v-if="isSignup && !isWhatsappCodeSent">
            <!-- Unified indicator -->
            <div class="p-3 rounded-xl border border-emerald-200 bg-emerald-50/60 flex items-start gap-3">
              <ShieldCheck class="w-5 h-5 text-emerald-600 mt-0.5 shrink-0" />
              <p class="text-xs font-medium text-emerald-800 leading-relaxed">
                Você poderá fazer login com <strong>Email</strong> E <strong>WhatsApp</strong> usando a mesma conta. Seus dados ficam vinculados automaticamente.
              </p>
            </div>

            <div class="space-y-2">
              <div class="relative group">
                <User class="absolute left-4 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400 group-focus-within:text-slate-900 transition-colors" />
                <Input
                  v-model="name"
                  placeholder="Seu nome completo"
                  autocomplete="name"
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
                  autocomplete="email"
                  class="h-12 pl-11 rounded-xl bg-white border-slate-200 focus:border-slate-900 focus:ring-0 transition-all shadow-sm"
                  @blur="debouncedCheckAvailability"
                />
              </div>
              <p v-if="emailAvailable === false" class="px-1 text-[11px] text-red-500 font-medium">Email já cadastrado</p>
              <p v-else-if="emailAvailable === true" class="px-1 text-[11px] text-emerald-600 font-medium">Email disponível</p>
            </div>

            <div class="space-y-2">
              <div class="relative group">
                <Phone class="absolute left-4 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400 group-focus-within:text-slate-900 transition-colors" />
                <Input
                  v-model="phone"
                  type="tel"
                  placeholder="Telefone com DDD (11999999999)"
                  autocomplete="tel"
                  class="h-12 pl-11 rounded-xl bg-white border-slate-200 focus:border-slate-900 focus:ring-0 transition-all shadow-sm"
                  @blur="debouncedCheckAvailability"
                />
              </div>
              <p v-if="phoneAvailable === false" class="px-1 text-[11px] text-red-500 font-medium">Telefone já cadastrado</p>
              <p v-else-if="phoneAvailable === true" class="px-1 text-[11px] text-emerald-600 font-medium">Telefone disponível</p>
            </div>

            <!-- Password toggle -->
            <div class="space-y-3">
              <button
                type="button"
                class="w-full flex items-center justify-between p-3 rounded-xl border border-slate-200 bg-slate-50/80 hover:bg-slate-100 transition-colors"
                @click="usePassword = !usePassword"
              >
                <div class="flex items-center gap-2">
                  <Lock class="w-4 h-4 text-slate-500" />
                  <span class="text-sm font-bold text-slate-700">Quero usar senha também</span>
                </div>
                <div
                  class="w-5 h-5 rounded border-2 flex items-center justify-center transition-colors"
                  :class="usePassword ? 'bg-slate-900 border-slate-900' : 'border-slate-300'"
                >
                  <svg v-if="usePassword" class="w-3 h-3 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="3" d="M5 13l4 4L19 7"/></svg>
                </div>
              </button>

              <p class="px-1 text-[11px] text-slate-400 leading-relaxed">
                Se optar por não usar senha, o login será feito apenas via código enviado no WhatsApp.
              </p>

              <template v-if="usePassword">
                <div class="relative group">
                  <Lock class="absolute left-4 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400 group-focus-within:text-slate-900 transition-colors" />
                  <Input
                    v-model="password"
                    :type="showPassword ? 'text' : 'password'"
                    placeholder="Crie sua senha"
                    autocomplete="new-password"
                    class="h-12 pl-11 pr-24 rounded-xl bg-white border-slate-200 focus:border-slate-900 focus:ring-0 transition-all shadow-sm"
                  />
                  <button
                    type="button"
                    class="absolute right-3 top-1/2 -translate-y-1/2 px-2 py-1 text-[11px] font-black uppercase tracking-wider text-slate-600 hover:text-slate-900"
                    @click="showPassword = !showPassword"
                  >
                    {{ showPassword ? 'Ocultar' : 'Mostrar' }}
                  </button>
                </div>

                <div class="relative group">
                  <Lock class="absolute left-4 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400 group-focus-within:text-slate-900 transition-colors" />
                  <Input
                    v-model="confirmPassword"
                    type="password"
                    placeholder="Confirme sua senha"
                    autocomplete="new-password"
                    class="h-12 pl-11 rounded-xl bg-white border-slate-200 focus:border-slate-900 focus:ring-0 transition-all shadow-sm"
                    :class="confirmPassword && !isConfirmPasswordValid ? 'border-red-300' : ''"
                  />
                </div>
                <p v-if="confirmPassword && !isConfirmPasswordValid" class="px-1 text-[11px] text-red-500 font-medium">Senhas não conferem</p>

                <div class="p-3 rounded-xl border border-slate-200 bg-slate-50/80">
                  <p class="text-[11px] font-bold uppercase tracking-wider text-slate-500">Critérios da senha</p>
                  <div class="mt-2 space-y-1.5">
                    <div
                      v-for="rule in passwordRules"
                      :key="rule.label"
                      class="text-xs font-medium transition-colors"
                      :class="rule.passed ? 'text-emerald-700' : 'text-slate-500'"
                    >
                      {{ rule.passed ? 'OK' : '...' }} {{ rule.label }}
                    </div>
                  </div>
                </div>
              </template>
            </div>
          </template>

          <!-- SIGNUP: OTP verification after register -->
          <template v-if="isSignup && isWhatsappCodeSent">
            <div class="space-y-2 animate-in slide-in-from-top-2 duration-300">
              <p class="text-sm font-medium text-slate-600 text-center">
                Enviamos um código de verificação no WhatsApp para <strong>{{ normalizedPhoneDigits }}</strong>.
              </p>
              <div class="relative group">
                <Input
                  v-model="whatsappCode"
                  type="text"
                  inputmode="numeric"
                  maxlength="6"
                  placeholder="Digite o código de 6 dígitos"
                  autocomplete="one-time-code"
                  class="h-12 rounded-xl bg-white border-slate-200 focus:border-slate-900 focus:ring-0 transition-all shadow-sm tracking-[0.25em] text-center font-bold"
                />
              </div>
              <Button
                type="button"
                variant="ghost"
                class="w-full h-10 rounded-xl text-xs font-bold"
                :disabled="isLoading"
                @click="requestWhatsappCodeForRegister"
              >
                Reenviar código no WhatsApp
              </Button>
            </div>
          </template>

          <div v-if="errorMessage" class="p-3 rounded-lg bg-red-50 border border-red-100 text-red-600 text-[13px] font-bold text-center animate-in shake">
            {{ errorMessage }}
          </div>

          <div v-if="infoMessage" class="p-3 rounded-lg bg-emerald-50 border border-emerald-100 text-emerald-700 text-[13px] font-semibold text-center">
            {{ infoMessage }}
          </div>

          <div v-if="requiresEmailVerification && !isSignup && !isWhatsappMode" class="space-y-2">
            <Button
              type="button"
              variant="outline"
              class="w-full h-11 rounded-xl border-slate-300 font-bold"
              :disabled="isLoading"
              @click="handleResendVerificationEmail"
            >
              Reenviar verificação por e-mail
            </Button>
          </div>

          <Button
            type="submit"
            class="w-full h-12 rounded-xl bg-slate-900 hover:bg-slate-800 text-white font-bold gap-2 shadow-lg shadow-slate-200 transition-all hover:scale-[1.02] active:scale-[0.98] group"
            :disabled="isSubmitDisabled"
          >
            {{ submitLabel }}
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
