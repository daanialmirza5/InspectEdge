import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// Proxies /api to the FastAPI backend during development so the frontend
// can make same-origin requests (no CORS headaches) and image/video URLs
// returned by the API "just work" in <img>/<video> tags.
const backendTarget = process.env.VITE_API_PROXY_TARGET || 'http://127.0.0.1:8000'

export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      '/api': {
        target: backendTarget,
        changeOrigin: true,
      },
    },
  },
})
