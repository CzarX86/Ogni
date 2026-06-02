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

// === CORE (active) ===
const LandingPage = () => import('../views/LandingPage.vue')
const Patients = () => import('../views/Patients.vue')
const PatientDetails = () => import('../views/PatientDetails.vue')
const Finance = () => import('../views/Finance.vue')
const Records = () => import('../views/Records.vue')
const Settings = () => import('../views/Settings.vue')
const Agenda = () => import('../views/Agenda.vue')
const AgendaPremium = () => import('../views/AgendaPremium.vue')
const Login = () => import('../views/Login.vue')

const AdminIntegrations = () => import('../views/AdminIntegrations.vue')
const AdminWebhookLog = () => import('../views/AdminWebhookLog.vue')

// === DORMANT (disabled 2026-05-30 — see .planning/notes/system-module-inventory.md) ===
// const Dashboard = () => import('../views/Dashboard.vue')
// const AccountantDashboard = () => import('../views/AccountantDashboard.vue')
// const Subscription = () => import('../views/Subscription.vue')
// const Docs = () => import('../views/Docs.vue')
// const Onboarding = () => import('../views/Onboarding.vue')
// const PatientInvitation = () => import('../views/PatientInvitation.vue')
// const PatientStatement = () => import('../views/PatientStatement.vue')
// const PatientAgenda = () => import('../views/PatientAgenda.vue')
// const PatientContracts = () => import('../views/PatientContracts.vue')
// const UsageStatement = () => import('../views/UsageStatement.vue')
// const CuratorDashboard = () => import('../views/CuratorDashboard.vue')
// const AdminDashboard = () => import('../views/AdminDashboard.vue')
// const AdminAIInsights = () => import('../views/AdminAIInsights.vue')
// const AdminBillingMatrix = () => import('../views/AdminBillingMatrix.vue')
// const AdminApprovalTasks = () => import('../views/AdminApprovalTasks.vue')
// const AdminAIToolLogs = () => import('../views/AdminAIToolLogs.vue')
// const AdminAgentOps = () => import('../views/AdminAgentOps.vue')
// const AdminOrbStudio = () => import('../views/AdminOrbStudio.vue')
// const AdminDesignSystem = () => import('../views/AdminDesignSystem.vue')
// const OrbTest = () => import('../views/OrbTest.vue')
// const NeumorphicBento = () => import('../views/NeumorphicBento.vue')
// const AccountantAffiliateLanding = () => import('../views/AccountantAffiliateLanding.vue')
// const PatientPayments = () => import('../views/PatientPayments.vue')
// const SupervisionHub = () => import('../views/SupervisionHub.vue')


const routes = [
  // ============================================================
  // CORE ROUTES (active)
  // ============================================================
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
    alias: ['/calendario'],
    name: 'Agenda',
    component: Agenda,
    meta: { requiresAuth: true }
  },
  {
    path: '/agenda-premium',
    name: 'AgendaPremium',
    component: AgendaPremium,
    meta: { requiresAuth: true }
  },
  {
    path: '/login',
    name: 'Login',
    component: Login
  },
  {
    path: '/admin/integrations',
    name: 'AdminIntegrations',
    component: AdminIntegrations,
    meta: { requiresAuth: true }
  },
  {
    path: '/admin/webhook-log',
    name: 'AdminWebhookLog',
    component: AdminWebhookLog,
    meta: { requiresAuth: true }
  },

  // ============================================================
  // DORMANT ROUTES (disabled 2026-05-30)
  // See .planning/notes/system-module-inventory.md
  // To reactivate: uncomment and restore import above.
  // ============================================================
  // {
  //   path: '/dashboard',
  //   name: 'Dashboard',
  //   component: Dashboard,
  //   meta: { requiresAuth: true }
  // },
  // {
  //   path: '/admin/overview',
  //   name: 'AdminOverview',
  //   component: AdminDashboard,
  //   meta: { requiresAuth: true },
  // },
  // {
  //   path: '/admin/operations',
  //   name: 'AdminOperations',
  //   component: AdminDashboard,
  //   meta: { requiresAuth: true },
  // },
  // {
  //   path: '/admin/integrations',
  //   name: 'AdminIntegrations',
  //   component: AdminDashboard,
  //   meta: { requiresAuth: true },
  // },
  // {
  //   path: '/admin/accounting',
  //   name: 'AdminAccounting',
  //   component: AdminDashboard,
  //   meta: { requiresAuth: true },
  // },
  // {
  //   path: '/admin/onboarding',
  //   name: 'AdminOnboarding',
  //   component: AdminDashboard,
  //   meta: { requiresAuth: true },
  // },
  // {
  //   path: '/admin/ai',
  //   name: 'AdminAIInsights',
  //   component: AdminAIInsights,
  //   meta: { requiresAuth: true },
  // },
  // {
  //   path: '/admin/billing-matrix',
  //   name: 'AdminBillingMatrix',
  //   component: AdminBillingMatrix,
  //   meta: { requiresAuth: true },
  // },
  // {
  //   path: '/admin/approvals',
  //   name: 'AdminApprovals',
  //   component: AdminApprovalTasks,
  //   meta: { requiresAuth: true },
  // },
  // {
  //   path: '/admin/ai-logs',
  //   name: 'AdminAIToolLogs',
  //   component: AdminAIToolLogs,
  //   meta: { requiresAuth: true },
  // },
  // {
  //   path: '/admin/agent-ops',
  //   name: 'AdminAgentOps',
  //   component: AdminAgentOps,
  //   meta: { requiresAuth: true },
  // },
  // {
  //   path: '/accountant',
  //   name: 'AccountantDashboard',
  //   component: AccountantDashboard,
  //   meta: { requiresAuth: true }
  // },
  // {
  //   path: '/financeiro/paciente/:patientId',
  //   name: 'PatientPayments',
  //   component: PatientPayments,
  //   meta: { requiresAuth: true }
  // },
  // {
  //   path: '/supervision',
  //   name: 'SupervisionHub',
  //   component: SupervisionHub,
  //   meta: { requiresAuth: true }
  // },
  // {
  //   path: '/subscription',
  //   name: 'Subscription',
  //   component: Subscription,
  //   meta: { requiresAuth: true }
  // },
  // {
  //   path: '/docs',
  //   name: 'DocsOverview',
  //   component: Docs,
  //   meta: { requiresAuth: false },
  // },
  // {
  //   path: '/docs/:id',
  //   name: 'Docs',
  //   component: Docs,
  //   meta: { requiresAuth: false },
  //   props: true
  // },
  // {
  //   path: '/onboarding',
  //   name: 'Onboarding',
  //   component: Onboarding,
  //   meta: { requiresAuth: true }
  // },
  // {
  //   path: '/register/:token',
  //   name: 'PatientInvitation',
  //   component: PatientInvitation,
  //   meta: { public: true },
  // },
  // {
  //   path: '/financeiro/extrato/:id',
  //   name: 'PatientStatement',
  //   component: PatientStatement,
  //   meta: { requiresAuth: true },
  //   props: true
  // },
  // {
  //   path: '/patient/agenda',
  //   name: 'PatientAgenda',
  //   component: PatientAgenda,
  //   meta: { requiresAuth: true }
  // },
  // {
  //   path: '/patient/contracts',
  //   name: 'PatientContracts',
  //   component: PatientContracts,
  //   meta: { requiresAuth: true }
  // },
  // {
  //   path: '/ai/extrato',
  //   name: 'UsageStatement',
  //   component: UsageStatement,
  //   meta: { requiresAuth: true }
  // },
  // {
  //   path: '/curator',
  //   name: 'Curator',
  //   component: CuratorDashboard,
  //   meta: { requiresAuth: true },
  // },
  // {
  //   path: '/admin/orb',
  //   name: 'AdminOrbStudio',
  //   component: AdminOrbStudio,
  //   meta: { requiresAuth: true },
  // },
  // {
  //   path: '/admin/design-system',
  //   name: 'AdminDesignSystem',
  //   component: AdminDesignSystem,
  //   meta: { requiresAuth: true },
  // },
  // {
  //   path: '/orb-test',
  //   name: 'OrbTest',
  //   component: OrbTest,
  //   meta: { public: true },
  // },
  // {
  //   path: '/design-test',
  //   name: 'DesignTest',
  //   component: NeumorphicBento,
  //   meta: { public: true },
  // },
  // {
  //   path: '/parceria/contador',
  //   name: 'AccountantAffiliateLanding',
  //   component: AccountantAffiliateLanding,
  //   meta: { public: true },
  // },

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
  console.log('[Router] beforeEach to:', to.path, 'authUser:', currentUser?.id)

  // If no local user, check Supabase session
  if (!currentUser) {
    const { data: { session } } = await supabase.auth.getSession()
    currentUser = session?.user ?? null
    console.log('[Router] getSession user:', currentUser?.id)
  }

  if (to.meta.public) {
    return next()
  }

  const isVerifiedUser = !!currentUser && (
    !currentUser.email ||
    currentUser.email_confirmed_at
  )

  if (requiresAuth && !currentUser) {
    console.log('[Router] REDIRECT /login — no currentUser')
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
    next('/agenda')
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

      // DORMANT: admin/curator guard removed — routes disabled (2026-05-30)

      const profile: any = await api.get('/psychologists/me')
      if (!isOwner && profile && !profile.setup_completed) {
        // DORMANT: onboarding redirect removed — route disabled
        return next()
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
