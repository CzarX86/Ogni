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


const routes = [
  {
    path: '/',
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
    path: '/login',
    name: 'Login',
    component: Login
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

// Navigation Guard
router.beforeEach(async (to, _from, next) => {
  const requiresAuth = to.matched.some(record => record.meta.requiresAuth)
  
  // Wait for firebase auth to initialize if not already
  const user = await new Promise((resolve) => {
    const unsubscribe = onAuthStateChanged(auth, (u) => {
      unsubscribe()
      resolve(u)
    })
  })

  if (requiresAuth && !user) {
    next('/login')
  } else if (to.path === '/login' && user) {
    next('/')
  } else {
    next()
  }
})

export default router
