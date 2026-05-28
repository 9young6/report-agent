import { defineConfig, loadEnv } from 'vite'
import react from '@vitejs/plugin-react'
import { resolveApiProxyTarget } from './src/config/runtime.js'

export default defineConfig(({ mode }) => {
  const env = {
    ...process.env,
    ...loadEnv(mode, '.', ''),
  }

  return {
    plugins: [react()],
    server: {
      proxy: {
        '/api': {
          target: resolveApiProxyTarget(env),
          changeOrigin: true,
          rewrite: (path) => path.replace(/^\/api/, ''),
        },
      },
    },
  }
})
