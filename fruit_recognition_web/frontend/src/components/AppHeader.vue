<template>
  <header class="app-header">
    <div class="inner">
      <router-link to="/" class="brand">
        <span class="brand-mark">果</span>
        <span class="brand-text">
          <strong>识果乐园</strong>
          <small>水果图像识别系统</small>
        </span>
      </router-link>

      <nav class="nav">
        <router-link v-for="item in links" :key="item.to" :to="item.to" class="nav-link">
          {{ item.label }}
        </router-link>
      </nav>

      <div class="spacer"></div>

      <template v-if="isLoggedIn">
        <router-link v-if="isAdmin" to="/admin" class="btn btn-ghost btn-sm">管理后台</router-link>
        <router-link to="/profile" class="user-chip">
          <span class="avatar">{{ initial }}</span>
          <span class="name">{{ displayName }}</span>
        </router-link>
        <button class="btn btn-ghost btn-sm" @click="logout">退出</button>
      </template>
      <template v-else>
        <router-link to="/login" class="btn btn-ghost btn-sm">登录</router-link>
        <router-link to="/register" class="btn btn-primary btn-sm">注册体验</router-link>
      </template>
    </div>
  </header>
</template>

<script setup>
import { computed } from 'vue'
import { useRouter } from 'vue-router'
import { useAuth, clearSession } from '../store/auth'

const router = useRouter()
const { isLoggedIn, isAdmin, displayName, state } = useAuth()

const links = [
  { to: '/', label: '首页' },
  { to: '/recognize', label: '智能识别' },
  { to: '/camera', label: '摄像头识别' },
  { to: '/history', label: '识别记录' },
  { to: '/compare', label: '水果对比' },
  { to: '/quiz', label: '知识测验' },
  { to: '/models', label: '模型对比' }
]

const initial = computed(() => (displayName.value || '?').slice(0, 1).toUpperCase())

function logout() {
  clearSession()
  router.push('/')
}
</script>

<style scoped>
.app-header {
  position: sticky; top: 0; z-index: 50;
  background: rgba(247, 245, 237, 0.88);
  backdrop-filter: blur(12px);
  border-bottom: 1px solid var(--line);
}
.inner {
  max-width: 1180px; margin: 0 auto; padding: 12px 24px;
  display: flex; align-items: center; gap: 18px;
}
.brand { display: flex; align-items: center; gap: 10px; }
.brand-mark {
  width: 38px; height: 38px; border-radius: 12px;
  background: linear-gradient(140deg, var(--green) 0%, var(--green-deep) 100%);
  color: #dff0c4; display: flex; align-items: center; justify-content: center;
  font-weight: 700; font-size: 17px; letter-spacing: 1px;
  box-shadow: 0 6px 16px rgba(23, 57, 42, 0.25);
}
.brand-text { display: flex; flex-direction: column; line-height: 1.15; }
.brand-text strong { font-size: 16px; letter-spacing: 1px; }
.brand-text small { font-size: 11px; color: var(--muted); letter-spacing: .5px; }

.nav { display: flex; align-items: center; gap: 4px; margin-left: 8px; }
.nav-link {
  padding: 8px 13px; border-radius: 999px; font-size: 13.5px; color: var(--ink-soft);
  transition: background .15s ease, color .15s ease;
}
.nav-link:hover { background: var(--green-light); color: var(--green); }
.nav-link.router-link-exact-active { background: var(--green); color: #fff; font-weight: 600; }

.user-chip {
  display: flex; align-items: center; gap: 8px; padding: 4px 12px 4px 4px;
  border: 1px solid var(--line); border-radius: 999px; background: #fff;
  transition: border-color .15s ease;
}
.user-chip:hover { border-color: var(--green); }
.avatar {
  width: 28px; height: 28px; border-radius: 50%; background: var(--lime-soft);
  color: #55701a; display: flex; align-items: center; justify-content: center;
  font-size: 12.5px; font-weight: 700;
}
.name { font-size: 13px; color: var(--ink-soft); max-width: 100px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }

@media (max-width: 900px) {
  .inner { flex-wrap: wrap; gap: 10px; padding: 10px 16px; }
  .nav { order: 3; width: 100%; overflow-x: auto; margin-left: 0; padding-bottom: 2px; }
  .nav-link { white-space: nowrap; }
}
</style>
