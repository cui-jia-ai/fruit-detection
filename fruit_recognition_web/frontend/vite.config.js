import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

export default defineConfig({
  plugins: [vue()],
  server: {
    port: 5173,
    open: false,
    proxy: {
      // 接口代理：/api/xxx -> http://127.0.0.1:8008/api/xxx
      '/api': {
        target: 'http://127.0.0.1:8008',
        changeOrigin: true
      },
      // 上传的图片：/media/uploads/xxx.jpg
      '/media': {
        target: 'http://127.0.0.1:8008',
        changeOrigin: true
      }
    }
  }
})
