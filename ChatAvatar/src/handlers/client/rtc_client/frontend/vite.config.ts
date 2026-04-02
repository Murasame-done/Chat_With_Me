import legacyPlugin from '@vitejs/plugin-legacy'
import vue from '@vitejs/plugin-vue'
import { defineConfig } from 'vite'
import { join } from 'path'

const managementProxyTarget = 'http://127.0.0.1:18000'
const ragProxyTarget = 'http://127.0.0.1:19000'

export default defineConfig({
  base: './',
  build: {
    rollupOptions: {
      output: {
        entryFileNames: 'assets/[name].js',
        chunkFileNames: 'assets/[name].js',
        assetFileNames: 'assets/[name].[ext]',
      },
    },
  },
  server: {
    proxy: {
      '/health': {
        target: managementProxyTarget,
        changeOrigin: true,
      },
      '/api/v1': {
        target: ragProxyTarget,
        changeOrigin: true,
      },
      '/api': {
        target: managementProxyTarget,
        changeOrigin: true,
      },
      '/static': {
        target: managementProxyTarget,
        changeOrigin: true,
      },
      '/download': {
        target: 'http://127.0.0.1:8282',
        changeOrigin: true,
        secure: false,
      },
      '/openavatarchat': {
        target: 'http://127.0.0.1:8282',
        changeOrigin: true,
        secure: false,
      },
      '/webrtc/offer': {
        target: 'http://127.0.0.1:8282',
        changeOrigin: true,
        secure: false,
      },
      '/ws': {
        target: 'ws://127.0.0.1:8282',
        ws: true,
        rewriteWsOrigin: true,
        secure: false,
      },
    },
  },
  plugins: [
    vue(),
    legacyPlugin({
      modernPolyfills: true,
    }),
  ],
  resolve: {
    alias: {
      '@': join(__dirname, 'src'),
    },
  },
})

