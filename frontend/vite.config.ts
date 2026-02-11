import { fileURLToPath, URL } from 'node:url'
import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import tailwindcss from '@tailwindcss/vite'
import { VitePWA } from 'vite-plugin-pwa'

// https://vite.dev/config/
export default defineConfig({
  plugins: [
    vue(),
    tailwindcss(),
    VitePWA({
      registerType: 'autoUpdate',
      includeAssets: ['vite.svg', 'pwa-icon-192.png', 'pwa-icon-512.png'],
      workbox: {
        globPatterns: ['**/*.{js,css,html,ico,png,svg,woff2}'],
        runtimeCaching: [
          {
            urlPattern: /^https:\/\/.*\.run\.app\/.*/i,
            handler: 'NetworkFirst',
            options: {
              cacheName: 'api-cache',
              expiration: {
                maxEntries: 50,
                maxAgeSeconds: 60 * 60 * 24 // 24 hours
              },
              matchOptions: {
                ignoreVary: true
              }
            }
          },
          {
            urlPattern: /\.(?:png|jpg|jpeg|svg|gif|webp)$/,
            handler: 'CacheFirst',
            options: {
              cacheName: 'image-cache',
              matchOptions: {
                ignoreVary: true
              }
            }
          }
        ]
      },
      manifest: {
        name: 'RorschApp',
        short_name: 'RorschApp',
        description: 'Sua secretária virtual inteligente para gestão clínica.',
        theme_color: '#f9f7f2',
        background_color: '#f9f7f2',
        display: 'standalone',
        icons: [
          {
            src: 'pwa-icon-192.png',
            sizes: '192x192',
            type: 'image/png'
          },
          {
            src: 'pwa-icon-512.png',
            sizes: '512x512',
            type: 'image/png'
          }
        ]
      }
    })
  ],
  resolve: {
    alias: {
      '@': fileURLToPath(new URL('./src', import.meta.url))
    }
  },
  build: {
    rollupOptions: {
      output: {
        manualChunks(id) {
          if (!id.includes('node_modules')) return
          if (id.includes('firebase')) return 'vendor-firebase'
          if (id.includes('lucide-vue-next')) return 'vendor-icons'
          if (
            id.includes('/vue/') ||
            id.includes('vue-router') ||
            id.includes('@vueuse/')
          ) return 'vendor-vue'
          if (
            id.includes('radix-vue') ||
            id.includes('reka-ui')
          ) return 'vendor-ui'
          return 'vendor'
        }
      }
    }
  },
  server: {
    watch: {
      ignored: ['**/node_modules/**', '**/dist/**', '**/.git/**', '**/.firebase/**'],
      usePolling: false,
    },
    hmr: {
      overlay: true,
    }
  }
})
