import { createApp } from 'vue'
import './style.css'
import App from './App.vue'
import router from './router'
import { setupPwaAutoUpdate } from './services/pwaUpdate'

setupPwaAutoUpdate()

const app = createApp(App)
app.use(router)

// Wait for initial route resolution to avoid layout flashes on refresh.
router.isReady().then(() => {
  app.mount('#app')
})
