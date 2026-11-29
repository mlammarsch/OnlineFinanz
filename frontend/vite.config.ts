import { defineConfig } from 'vitest/config'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

// Minimale Schnittstelle fuer den Proxy-Ereignisstrom; die von Vite gelieferte
// Typisierung des `configure`-Rueckrufs fuehrt `.on` nicht, deshalb die Sicht
// hier explizit (kein `any`).
type ProxyEventTarget = {
  on(event: 'proxyRes', listener: (proxyRes: { headers: Record<string, unknown> }) => void): void
}

// Vite-Konfiguration fuer die Finanzuebersicht (T-116).
//
// Der Dev-Proxy leitet alle Aufrufe unter /api an den lokalen FastAPI-Server
// (uvicorn, genau ein Worker, D3) auf http://127.0.0.1:8000 weiter - auch die
// Server-Sent-Events-Route GET /api/events (F-UI-07). SSE-Antworten werden
// nicht gepuffert: der Kopfzeilensatz wird fuer text/event-stream angepasst,
// damit keep-alive-Kommentare den Browser sofort erreichen.
export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    port: 5173,
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:8000',
        changeOrigin: true,
        configure: (proxy) => {
          const target = proxy as unknown as ProxyEventTarget
          target.on('proxyRes', (proxyRes) => {
            const contentType = proxyRes.headers['content-type']
            if (typeof contentType === 'string' && contentType.includes('text/event-stream')) {
              proxyRes.headers['cache-control'] = 'no-cache'
              proxyRes.headers['x-accel-buffering'] = 'no'
            }
          })
        },
      },
    },
  },
  test: {
    environment: 'node',
    include: ['src/**/*.test.{ts,tsx}'],
  },
})
