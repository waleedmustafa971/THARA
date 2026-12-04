import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// Dev: /api is proxied to the FastAPI backend (uvicorn on :8000). If THARA_API_KEY is set in the
// environment, the proxy adds it server-side, so the key never reaches browser code.
const apiKey = process.env.THARA_API_KEY
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      '/api': {
        target: process.env.THARA_API ?? 'http://127.0.0.1:8000',
        changeOrigin: true,
        ...(apiKey ? { headers: { 'X-API-Key': apiKey } } : {}),
      },
    },
  },
  build: { chunkSizeWarningLimit: 2500 },
})
