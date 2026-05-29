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
    build: {
      minify: 'esbuild',
    },
    server: {
      proxy: {
        '/api': {
          target: resolveApiProxyTarget(env),
          changeOrigin: true,
          rewrite: (path) => path.replace(/^\/api/, ''),
        },
        '/runs': {
          target: resolveApiProxyTarget(env),
          changeOrigin: true,
        },
        '/templates': {
          target: resolveApiProxyTarget(env),
          changeOrigin: true,
        },
        '/fillers': {
          target: resolveApiProxyTarget(env),
          changeOrigin: true,
        },
        '/download': {
          target: resolveApiProxyTarget(env),
          changeOrigin: true,
        },
        '/health': {
          target: resolveApiProxyTarget(env),
          changeOrigin: true,
        },
      },
    },
  }
})
