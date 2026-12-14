/// <reference types="vitest/config" />
import path from 'node:path'
import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// Vite proxies /api to the backend (the Docker `frontend` service sets API_PROXY_TARGET).
const apiTarget = process.env.API_PROXY_TARGET ?? 'http://localhost:8000'
// Edits made on the host don't reach a watcher inside a container (the Docker `frontend` service
// sets VITE_WATCH_POLLING=true), so there Vite checks files on a timer instead.
const watchByPolling = process.env.VITE_WATCH_POLLING === 'true'

export default defineConfig({
  plugins: [react(), tailwindcss()],
  resolve: { alias: { '@': path.resolve(import.meta.dirname, './src') } },
  server: {
    watch: watchByPolling ? { usePolling: true, interval: 300 } : undefined,
    proxy: {
      '/api': {
        target: apiTarget,
        // Overwrite (never append) X-Forwarded-For so the backend's rate limiter sees the real
        // client address and the first entry cannot be spoofed.
        configure: (proxy) => {
          proxy.on('proxyReq', (proxyReq, req) => {
            proxyReq.setHeader('X-Forwarded-For', req.socket.remoteAddress ?? '')
          })
        },
      },
      '/healthz': apiTarget,
      '/readyz': apiTarget,
    },
  },
  test: {
    environment: 'jsdom',
    globals: true,
    setupFiles: ['./src/test/setup.ts'],
    css: false,
  },
})
