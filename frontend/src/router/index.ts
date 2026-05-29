import { createRouter, createWebHistory } from 'vue-router'
import { supabase } from '@/services/supabase'
import { api } from '../services/api'
import { APP_STORAGE_KEYS, clearClientPersistence, getSessionValue, setSessionValue } from '@/services/clientStorage'
import { useUIPreferences } from '@/composables/useUIPreferences'
import type { Perspective } from '@/composables/usePerspective'
import {
  isRouteAllowedForPerspective,
  resolveDefaultPathByPerspective,
} from '@/config/perspectiveAccess'

const LandingPage = () => import('../views/LandingPage.vue')
const Dashboard = () => import('../views/Dashboard.vue')
const Patients = () => import('../views/Patients.vue')
const PatientDetails = () => import('../views/PatientDetails.vue')
const Finance = () => import('../views/Finance.vue')
const AccountantDashboard = () => import('../views/AccountantDashboard.vue')
const Records = () => import('../views/Records.vue')
const Settings = () => import('../views/Settings.vue')
const Subscription = () => import('../views/Subscription.vue')
const Docs = () => import('../views/Docs.vue')
const Onboarding = () => import('../views/Onboarding.vue')
const PatientInvitation = () => import('../views/PatientInvitation.vue')
const PatientStatement = () => import('../views/PatientStatement.vue')
const PatientAgenda = () => import('../views/PatientAgenda.vue')
const PatientContracts = () => import('../views/PatientContracts.vue')
const UsageStatement = () => import('../views/UsageStatement.vue')
const Login = () => import('../views/Login.vue')
const CuratorDashboard = () => import('../views/CuratorDashboard.vue')
const AdminDashboard = () => import('../views/AdminDashboard.vue')
const AdminAIInsights = () => import('../views/AdminAIInsights.vue')
const AdminBillingMatrix = () => import('../views/AdminBillingMatrix.vue')
const AdminApprovalTasks = () => import('../views/AdminApprovalTasks.vue')
const AdminAIToolLogs = () => import('../views/AdminAIToolLogs.vue')
const AdminAgentOps = () => import('../views/AdminAgentOps.vue')
const AdminOrbStudio = () => import('../views/AdminOrbStudio.vue')
const AdminDesignSystem = () => import('../views/AdminDesignSystem.vue')
const OrbTest = () => import('../views/OrbTest.vue')
const NeumorphicBento = () => import('../views/NeumorphicBento.vue')
const AccountantAffiliateLanding = () => import('../views/AccountantAffiliateLanding.vue')
const Agenda = () => import('../views/Agenda.vue')
const PatientPayments = () => import('../views/PatientPayments.vue')
const SupervisionHub = () => import('../views/SupervisionHub.vue')


const routes = [
  {
    path: '/',
    name: 'Landing',
    component: LandingPage,
    meta: {
      public: true,
      inventory: {
        title: 'Landing principal',
        description: 'Página pública inicial do produto.',
        group: 'Páginas públicas',
        access: 'public',
      },
    }
  },
  {
    path: '/dashboard',
    name: 'Dashboard',
    component: Dashboard,
    meta: { requiresAuth: true }
  },
  {
    path: '/admin/overview',
    name: 'AdminOverview',
    component: AdminDashboard,
    meta: {
      requiresAuth: true,
      inventory: {
        title: 'Admin - Visão Geral',
        description: 'Painel operacional da plataforma para owners.',
        group: 'Superfícies administrativas',
        access: 'owner',
      },
    },
  },
  {
    path: '/admin/operations',
    name: 'AdminOperations',
    component: AdminDashboard,
    meta: {
      requiresAuth: true,
      inventory: {
        title: 'Admin - Operação & Suporte',
        description: 'Fila e ações operacionais com foco em suporte.',
        group: 'Superfícies administrativas',
        access: 'owner',
      },
    },
  },
  {
    path: '/admin/integrations',
    name: 'AdminIntegrations',
    component: AdminDashboard,
    meta: {
      requiresAuth: true,
      inventory: {
        title: 'Admin - Integrações',
        description: 'Status de integrações e conectividade da plataforma.',
        group: 'Superfícies administrativas',
        access: 'owner',
      },
    },
  },
  {
    path: '/admin/accounting',
    name: 'AdminAccounting',
    component: AdminDashboard,
    meta: {
      requiresAuth: true,
      inventory: {
        title: 'Admin - Operação Contábil',
        description: 'Vínculos e operação entre psicólogos e contadores.',
        group: 'Superfícies administrativas',
        access: 'owner',
      },
    },
  },
  {
    path: '/admin/onboarding',
    name: 'AdminOnboarding',
    component: AdminDashboard,
    meta: {
      requiresAuth: true,
      inventory: {
        title: 'Admin - Onboarding',
        description: 'Acompanhamento e conteúdo de onboarding.',
        group: 'Superfícies administrativas',
        access: 'owner',
      },
    },
  },
  {
    path: '/admin/ai',
    name: 'AdminAIInsights',
    component: AdminAIInsights,
    meta: {
      requiresAuth: true,
      inventory: {
        title: 'Admin - Inteligência IA',
        description: 'Indicadores de uso, custo e risco operacional da IA.',
        group: 'Superfícies administrativas',
        access: 'owner',
      },
    },
  },
  {
    path: '/admin/billing-matrix',
    name: 'AdminBillingMatrix',
    component: AdminBillingMatrix,
    meta: {
      requiresAuth: true,
      inventory: {
        title: 'Admin - Matriz de Pacotes',
        description: 'Versionamento de preços e pacotes por vigência com histórico auditável.',
        group: 'Superfícies administrativas',
        access: 'owner',
      },
    },
  },
  {
    path: '/admin/approvals',
    name: 'AdminApprovals',
    component: AdminApprovalTasks,
    meta: {
      requiresAuth: true,
      inventory: {
        title: 'Admin - Aprovações HL',
        description: 'Fila de aprovações humanas para ações sensíveis da IA.',
        group: 'Superfícies administrativas',
        access: 'owner',
      },
    },
  },
  {
    path: '/admin/ai-logs',
    name: 'AdminAIToolLogs',
    component: AdminAIToolLogs,
    meta: {
      requiresAuth: true,
      inventory: {
        title: 'Admin - Logs de Tool Calling',
        description: 'Observabilidade das ferramentas chamadas pelos agentes de IA.',
        group: 'Superfícies administrativas',
        access: 'owner',
      },
    },
  },
  {
    path: '/admin/agent-ops',
    name: 'AdminAgentOps',
    component: AdminAgentOps,
    meta: {
      requiresAuth: true,
      inventory: {
        title: 'Admin - AI Ops',
        description: 'Console operacional dos agentes de IA com AgentOS.',
        group: 'Superfícies administrativas',
        access: 'owner',
      },
    },
  },
  {
    path: '/patients',
    alias: ['/pacientes'],
    name: 'Patients',
    component: Patients,
    meta: { requiresAuth: true }
  },
  {
    path: '/patients/:id',
    name: 'PatientDetails',
    component: PatientDetails,
    meta: { requiresAuth: true },
    props: true
  },
  {
    path: '/finance',
    alias: ['/financeiro'],
    name: 'Finance',
    component: Finance,
    meta: { requiresAuth: true }
  },
  {
    path: '/accountant',
    name: 'AccountantDashboard',
    component: AccountantDashboard,
    meta: { requiresAuth: true }
  },
  {
    path: '/records',
    name: 'Records',
    component: Records,
    meta: { requiresAuth: true }
  },
  {
    path: '/settings',
    alias: ['/ajustes', '/configuracoes'],
    name: 'Settings',
    component: Settings,
    meta: { requiresAuth: true }
  },
  {
    path: '/agenda',
    alias: ['/agenda', '/calendario'],
    name: 'Agenda',
    component: Agenda,
    meta: { requiresAuth: true }
  },
  {
    path: '/financeiro/paciente/:patientId',
    name: 'PatientPayments',
    component: PatientPayments,
    meta: { requiresAuth: true }
  },
  {
    path: '/supervision',
    name: 'SupervisionHub',
    component: SupervisionHub,
    meta: { requiresAuth: true }
  },
  {
    path: '/subscription',
    name: 'Subscription',
    component: Subscription,
    meta: { requiresAuth: true }
  },
  {
    path: '/docs',
    name: 'DocsOverview',
    component: Docs,
    meta: {
      requiresAuth: false,
      inventory: {
        title: 'Docs (visão geral)',
        description: 'Central de documentação dentro do frontend.',
        group: 'Conteúdo aberto',
        access: 'public',
      },
    }
  },
  {
    path: '/docs/:id',
    name: 'Docs',
    component: Docs,
    meta: {
      requiresAuth: false,
      inventory: {
        title: 'Docs (conteúdo específico)',
        description: 'Rota dinâmica para páginas individuais de documentação.',
        group: 'Conteúdo aberto',
        access: 'public',
        note: 'Substitua :id pelo identificador da página de docs.',
      },
    },
    props: true
  },
  {
    path: '/onboarding',
    name: 'Onboarding',
    component: Onboarding,
    meta: { requiresAuth: true }
  },
  {
    path: '/register/:token',
    name: 'PatientInvitation',
    component: PatientInvitation,
    meta: {
      public: true,
      inventory: {
        title: 'Convite de paciente',
        description: 'Página pública de convite com token.',
        group: 'Fluxos públicos com token',
        access: 'public',
        note: 'Substitua :token por um token válido de convite.',
      },
    }
  },
  {
    path: '/financeiro/extrato/:id',
    name: 'PatientStatement',
    component: PatientStatement,
    meta: { requiresAuth: true },
    props: true
  },
  {
    path: '/patient/agenda',
    name: 'PatientAgenda',
    component: PatientAgenda,
    meta: { requiresAuth: true }
  },
  {
    path: '/patient/contracts',
    name: 'PatientContracts',
    component: PatientContracts,
    meta: { requiresAuth: true }
  },
  {
    path: '/ai/extrato',
    name: 'UsageStatement',
    component: UsageStatement,
    meta: { requiresAuth: true }
  },
  {
    path: '/login',
    name: 'Login',
    component: Login
  },
  {
    path: '/curator',
    name: 'Curator',
    component: CuratorDashboard,
    meta: {
      requiresAuth: true,
      inventory: {
        title: 'Curadoria',
        description: 'Painel de curadoria para manutenção de conteúdo e IA.',
        group: 'Superfícies administrativas',
        access: 'owner',
      },
    }
  },
  {
    path: '/admin/orb',
    name: 'AdminOrbStudio',
    component: AdminOrbStudio,
    meta: {
      requiresAuth: true,
      inventory: {
        title: 'Orb Studio',
        description: 'Ferramenta administrativa para ajustes do Orb.',
        group: 'Superfícies administrativas',
        access: 'owner',
      },
    }
  },
  {
    path: '/admin/design-system',
    name: 'AdminDesignSystem',
    component: AdminDesignSystem,
    meta: {
      requiresAuth: true,
      inventory: {
        title: 'Design System Auditor',
        description: 'Monitor de compliance e detecção de desvios do design system.',
        group: 'Superfícies administrativas',
        access: 'owner',
      },
    }
  },
  {
    path: '/orb-test',
    name: 'OrbTest',
    component: OrbTest,
    meta: {
      public: true,
      inventory: {
        title: 'Orb Test',
        description: 'Página de teste visual/comportamental do Orb.',
        group: 'Sandbox e testes',
        access: 'public',
      },
    }
  },
  {
    path: '/design-test',
    name: 'DesignTest',
    component: NeumorphicBento,
    meta: {
      public: true,
      inventory: {
        title: 'Design Test',
        description: 'Página de experimentação visual.',
        group: 'Sandbox e testes',
        access: 'public',
      },
    }
  },
  {
    path: '/parceria/contador',
    name: 'AccountantAffiliateLanding',
    component: AccountantAffiliateLanding,
    meta: {
      public: true,
      inventory: {
        title: 'Landing de parceria para contadores',
        description: 'Página pública de afiliação para captação de contadores.',
        group: 'Parcerias',
        access: 'public',
      },
    }
  },
  // Catch-all 404 route — must be last
  {
    path: '/:pathMatch(.*)*',
    name: 'NotFound',
    redirect: '/',
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes,
  scrollBehavior(to, from, savedPosition) {
    if (savedPosition) {
      return savedPosition
    }
    
    // If we are navigating between admin tabs, don't force scroll-to-top
    // This allows the AdminDashboard component to handle its own internal scrolling
    if (to.path.startsWith('/admin/') && from.path.startsWith('/admin/')) {
      return false
    }

    return { top: 0, behavior: 'smooth' }
  }
})

import { user as authUser } from '../composables/useAuth'
const { preferences } = useUIPreferences()

const resolveGuardPerspective = ({
  isOwner,
  isAccountant,
}: {
  isOwner: boolean
  isAccountant: boolean
}): Perspective => {
  const sessionPreferred = String(getSessionValue(APP_STORAGE_KEYS.userPerspective) || '').trim().toLowerCase()
  const statePreferred = String(preferences.value.preferredPerspective || '').trim().toLowerCase()
  const preferredRaw = sessionPreferred || statePreferred
  const preferred: Perspective | '' =
    preferredRaw === 'owner' || preferredRaw === 'psychologist' || preferredRaw === 'patient' || preferredRaw === 'accountant'
      ? preferredRaw
      : ''

  if (isAccountant && !isOwner) return 'accountant'
  if (!preferred) return isOwner ? 'owner' : 'psychologist'

  if (preferred === 'owner') return isOwner ? 'owner' : 'psychologist'
  if (preferred === 'patient') return isOwner ? 'patient' : 'psychologist'
  if (preferred === 'accountant') return isOwner || isAccountant ? 'accountant' : 'psychologist'
  return preferred === 'psychologist' ? 'psychologist' : (isOwner ? 'owner' : 'psychologist')
}

// Navigation Guard
router.beforeEach(async (to, _from, next) => {
  const requiresAuth = to.matched.some(record => record.meta.requiresAuth)
  
  // Check if we already have a user (e.g. dev login)
  let currentUser = authUser.value

  // If no local user, check Supabase session
  if (!currentUser) {
    const { data: { session } } = await supabase.auth.getSession()
    currentUser = session?.user ?? null
  }

  if (to.meta.public) {
    return next()
  }

  const isVerifiedUser = !!currentUser && (
    !currentUser.email ||
    currentUser.email_confirmed_at
  )

  if (requiresAuth && !currentUser) {
    next('/login')
  } else if (requiresAuth && currentUser && !isVerifiedUser) {
    try {
      await supabase.auth.signOut()
    } catch {
      // Ignore signOut failures here; route protection still applies.
    }
    await clearClientPersistence()
    next('/login?verify=1')
  } else if (to.path === '/login' && currentUser && isVerifiedUser) {
    next('/dashboard')
  } else if (requiresAuth && currentUser && isVerifiedUser) {
    // Check if setup is completed
    try {
      const perms: any = await api.get('/psychologists/permissions')
      const isOwner = !!perms?.is_owner
      const roles: string[] = Array.isArray(perms?.roles) ? perms.roles : []
      const isAccountant = !isOwner && roles.includes('accountant')
      const isAccountantMode = isAccountant && !isOwner
      const activePerspective = resolveGuardPerspective({ isOwner, isAccountant })
      const sessionPerspective = String(getSessionValue(APP_STORAGE_KEYS.userPerspective) || '').trim()
      if (sessionPerspective !== activePerspective) {
        setSessionValue(APP_STORAGE_KEYS.userPerspective, activePerspective)
      }
      if (preferences.value.preferredPerspective !== activePerspective) {
        preferences.value.preferredPerspective = activePerspective
      }

      if (!isRouteAllowedForPerspective({
        perspective: activePerspective,
        path: to.path,
        isOwner,
        isAccountantMode,
      })) {
        const fallbackPath = resolveDefaultPathByPerspective(activePerspective, {
          isOwner,
          isAccountantMode,
        })
        if (to.path !== fallbackPath) return next(fallbackPath)
        return next()
      }

      if (isAccountantMode) return next()

      if (to.path === '/curator' || to.path.startsWith('/admin/')) {
        if (!isOwner) {
          return next('/dashboard')
        }
      }

      const profile: any = await api.get('/psychologists/me')
      if (!isOwner && profile && !profile.setup_completed && to.path !== '/onboarding') {
        return next('/onboarding')
      } else {
        return next()
      }
    } catch (error) {
      console.error('Failed to check setup status:', error)
      return next()
    }
  } else {
    next()
  }
})

export default router
