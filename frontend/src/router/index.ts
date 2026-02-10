import { createRouter, createWebHistory } from 'vue-router'
import { auth } from '../services/firebase'
import { onAuthStateChanged } from 'firebase/auth'
import Dashboard from '../views/Dashboard.vue'
import Patients from '../views/Patients.vue'
import Finance from '../views/Finance.vue'
import Records from '../views/Records.vue'
import Settings from '../views/Settings.vue'
import Login from '../views/Login.vue'
import PatientDetails from '../views/PatientDetails.vue'
import Docs from '../views/Docs.vue'
import Onboarding from '../views/Onboarding.vue'
import PatientInvitation from '../views/PatientInvitation.vue'
import LandingPage from '../views/LandingPage.vue'
import PatientStatement from '../views/PatientStatement.vue'
import { api } from '../services/api'


const routes = [
  {
    path: '/',
    name: 'Landing',
    component: LandingPage,
    meta: { public: true }
  },
  {
    path: '/dashboard',
    name: 'Dashboard',
    component: Dashboard,
    meta: { requiresAuth: true }
  },
  {
    path: '/patients',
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
    name: 'Settings',
    component: Settings,
    meta: { requiresAuth: true }
  },
  {
    path: '/docs',
    name: 'DocsOverview',
    component: Docs,
    meta: { requiresAuth: false }
  },
  {
    path: '/docs/:id',
    name: 'Docs',
    component: Docs,
    meta: { requiresAuth: false },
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
    meta: { public: true }
  },
  {
    path: '/financeiro/extrato/:id',
    name: 'PatientStatement',
    component: PatientStatement,
    meta: { requiresAuth: true },
    props: true
  },
  {
    path: '/login',
    name: 'Login',
    component: Login
  },
  {
    path: '/curator',
    name: 'Curator',
    component: () => import('../views/CuratorDashboard.vue'),
    meta: { requiresAuth: true }
  },
  {
    path: '/orb-test',
    name: 'OrbTest',
    component: () => import('../views/OrbTest.vue'),
    meta: { public: true }
  },
  {
    path: '/design-test',
    name: 'DesignTest',
    component: () => import('../views/NeumorphicBento.vue'),
    meta: { public: true }
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes,
  scrollBehavior(_to, _from, savedPosition) {
    if (savedPosition) {
      return savedPosition
    } else {
      return { top: 0, behavior: 'smooth' }
    }
  }
})

import { user as authUser } from '../composables/useAuth'

// Navigation Guard
router.beforeEach(async (to, _from, next) => {
  const requiresAuth = to.matched.some(record => record.meta.requiresAuth)
  
  // Check if we already have a user (e.g. dev login)
  let currentUser = authUser.value

  // If no local user, wait for firebase
  if (!currentUser) {
    currentUser = await new Promise((resolve) => {
      const unsubscribe = onAuthStateChanged(auth, (u) => {
        unsubscribe()
        resolve(u)
      })
    })
  }

  if (to.meta.public) {
    return next()
  }

  if (requiresAuth && !currentUser) {
    next('/login')
  } else if (to.path === '/login' && currentUser) {
    next('/dashboard')
  } else if (requiresAuth && currentUser && to.path !== '/onboarding') {
    // Check if setup is completed
    try {
      const profile: any = await api.get('/psychologists/me')
      if (profile && !profile.setup_completed) {
        next('/onboarding')
      } else {
        next()
      }
    } catch (error) {
      console.error('Failed to check setup status:', error)
      next()
    }
  } else {
    next()
  }
})

export default router
