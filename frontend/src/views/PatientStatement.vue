<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api } from '../services/api'
import { Card, CardContent } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Spinner } from '@/components/ui/spinner'
import { Printer, ArrowLeft, Calendar, CreditCard, User } from 'lucide-vue-next'

const route = useRoute()
const router = useRouter()
const patientId = route.params.id as string

const statement = ref<any>(null)
const isLoading = ref(true)

const fetchStatement = async () => {
    try {
        isLoading.value = true
        statement.value = await api.get(`/finance/patient-statement/${patientId}`)
    } catch (error) {
        console.error('Failed to fetch statement:', error)
    } finally {
        isLoading.value = false
    }
}

const formatCurrency = (value: number) => {
    return new Intl.NumberFormat('pt-BR', { style: 'currency', currency: 'BRL' }).format(value ?? 0)
}

const formatDate = (dateStr?: string) => {
    if (!dateStr) return 'Data indisponível'
    const parsed = new Date(dateStr)
    if (Number.isNaN(parsed.getTime())) return 'Data indisponível'
    return parsed.toLocaleDateString('pt-BR', {
        day: '2-digit', month: '2-digit', year: 'numeric'
    })
}

const formatTime = (dateStr: string) => {
    return new Date(dateStr).toLocaleTimeString('pt-BR', {
        hour: '2-digit', minute: '2-digit'
    })
}

const shortHash = (value?: string) => {
    const raw = String(value || '').trim()
    if (!raw) return 'N/D'
    if (raw.length <= 16) return raw
    return `${raw.slice(0, 8)}...${raw.slice(-8)}`
}

const printStatement = () => {
    window.print()
}

onMounted(fetchStatement)
</script>

<template>
    <div class="flex flex-col gap-6 w-full max-w-4xl mx-auto pb-20 print:p-0">
        <header class="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between no-print">
            <div class="flex items-center gap-4">
                <Button variant="ghost" size="icon" @click="router.back()" class="rounded-full">
                    <ArrowLeft class="w-5 h-5" />
                </Button>
                <div>
                    <h2 class="text-2xl font-bold text-slate-800">Extrato Detalhado</h2>
                    <p class="text-slate-500 text-sm">Histórico de sessões e pagamentos</p>
                </div>
            </div>
            <div class="flex gap-2 w-full sm:w-auto">
                <Button @click="printStatement" variant="outline" class="rounded-full gap-2 w-full sm:w-auto">
                    <Printer class="w-4 h-4" />
                    Imprimir
                </Button>
            </div>
        </header>

        <div v-if="isLoading" class="flex justify-center py-20">
            <Spinner class="w-10 h-10" />
        </div>

        <div v-else-if="statement" class="space-y-8 animate-in fade-in duration-500">
            <!-- Patient Mini Card -->
            <Card class="rounded-[2rem] border-none shadow-none neu-card bg-paper">
                <CardContent class="p-8 flex flex-col md:flex-row justify-between items-start md:items-center gap-6">
                    <div class="flex items-center gap-4">
                        <div class="w-16 h-16 rounded-3xl bg-white flex items-center justify-center text-slate-400 shadow-sm border border-slate-100">
                            <User class="w-8 h-8" />
                        </div>
                        <div>
                            <h3 class="text-xl font-bold text-slate-900">{{ statement.patient.name }}</h3>
                            <p class="text-slate-500 text-sm">CPF: {{ statement.patient.cpf || 'Não informado' }}</p>
                        </div>
                    </div>
                    <div class="text-left md:text-right">
                        <p class="text-[10px] font-black text-slate-400 uppercase tracking-widest mb-1">Período</p>
                        <p class="font-bold text-slate-800">Histórico Completo</p>
                    </div>
                </CardContent>
            </Card>

            <div class="grid md:grid-cols-2 gap-8">
                <!-- Sessions History -->
                <section class="space-y-4">
                    <div class="flex items-center gap-2 mb-4">
                        <Calendar class="w-5 h-5 text-emerald-500" />
                        <h4 class="font-bold text-slate-800 uppercase text-xs tracking-widest">Sessões Realizadas</h4>
                    </div>
                    <div class="space-y-3">
                        <div v-for="app in statement.appointments" :key="app.id" class="p-4 rounded-2xl bg-paper neu-card-sm border-none shadow-none flex flex-col gap-2 sm:flex-row sm:justify-between sm:items-center hover:shadow-md transition-all">
                            <div>
                                <p class="font-bold text-slate-800 text-sm">{{ formatDate(app.start_time) }}</p>
                                <p class="text-[10px] text-slate-400 font-black uppercase tracking-widest">{{ formatTime(app.start_time) }} • {{ app.status }}</p>
                            </div>
                            <p class="font-black text-slate-900">{{ formatCurrency(app.amount || 0) }}</p>
                        </div>
                        <div v-if="statement.appointments.length === 0" class="text-center py-10 opacity-40 italic text-sm">Nenhuma sessão encontrada.</div>
                    </div>
                </section>

                <!-- Payments History -->
                <section class="space-y-4">
                    <div class="flex items-center gap-2 mb-4">
                        <CreditCard class="w-5 h-5 text-emerald-500" />
                        <h4 class="font-bold text-slate-800 uppercase text-xs tracking-widest">Pagamentos Identificados</h4>
                    </div>
                    <div class="space-y-3">
                        <div v-for="pay in statement.payments" :key="pay.id" class="p-4 rounded-2xl bg-paper neu-card-sm border-none shadow-none flex flex-col gap-2 sm:flex-row sm:justify-between sm:items-center hover:shadow-md transition-all">
                            <div>
                                <p class="font-bold text-slate-800 text-sm">{{ pay.description }}</p>
                                <p class="text-[10px] text-slate-400 font-black uppercase tracking-widest">{{ formatDate(pay.date) }}</p>
                                <p class="text-[10px] text-slate-500 mt-1">
                                    Hash: {{ shortHash(pay.payment_confirmation_hash) }} •
                                    Assinatura: {{ shortHash(pay.payment_signature) }}
                                </p>
                            </div>
                            <p class="font-black text-emerald-600">{{ formatCurrency(pay.amount) }}</p>
                        </div>
                        <div v-if="statement.payments.length === 0" class="text-center py-10 opacity-40 italic text-sm">Nenhum pagamento registrado.</div>
                    </div>
                </section>
            </div>

            <section class="space-y-4">
                <div class="flex items-center gap-2 mb-2">
                    <CreditCard class="w-5 h-5 text-slate-500" />
                    <h4 class="font-bold text-slate-800 uppercase text-xs tracking-widest">Transações Certificadas</h4>
                </div>
                <div class="space-y-3">
                    <div
                        v-for="tx in (statement.payment_transactions || [])"
                        :key="tx.id"
                        class="p-4 rounded-2xl bg-white border border-slate-100 flex flex-col gap-2"
                    >
                        <p class="text-sm font-bold text-slate-800">{{ tx.description || tx.flow_type }}</p>
                        <p class="text-[10px] text-slate-500 font-black uppercase tracking-widest">
                            {{ tx.id }} • {{ tx.status }} • {{ formatDate(tx.created_at) }}
                        </p>
                        <p class="text-[11px] text-slate-600">
                            Integridade: <strong>{{ tx.integrity?.ok ? 'OK' : 'Falha' }}</strong> •
                            Hash cadeia: {{ shortHash(tx.security?.chain_hash) }}
                        </p>
                    </div>
                    <div v-if="(statement.payment_transactions || []).length === 0" class="text-center py-10 opacity-40 italic text-sm">
                        Nenhuma transação certificada encontrada.
                    </div>
                </div>
            </section>

            <!-- Footer for printing -->
            <footer class="mt-20 border-t border-slate-200 pt-10 text-center hidden print:block">
                <p class="text-sm font-bold text-slate-800">Relatório gerado automaticamente por PsicoSecretary</p>
                <p class="text-xs text-slate-500 mt-2">Este documento tem caráter informativo e comprobatório de comparecimento e quitação.</p>
                <div class="mt-16 border-t border-slate-300 w-64 mx-auto pt-2">
                    <p class="text-xs font-bold text-slate-700">Assinatura do Profissional</p>
                </div>
            </footer>
        </div>
    </div>
</template>

<style scoped>
@media print {
    .no-print {
        display: none !important;
    }
    body {
        background: white !important;
    }
}
</style>
