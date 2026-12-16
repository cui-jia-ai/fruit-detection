<template>
  <div class="admin-shell">
    <aside class="sidebar">
      <div class="side-brand">
        <span class="mark">果</span>
        <div>
          <strong>管理后台</strong>
          <small>识果乐园</small>
        </div>
      </div>
      <nav class="side-nav">
        <router-link
          v-for="item in links"
          :key="item.to"
          :to="item.to"
          class="side-link"
          :class="{ exact: item.exact && $route.path === item.to }"
        >
          <span class="side-dot"></span>
          {{ item.label }}
        </router-link>
      </nav>
      <div class="side-foot">
        <router-link to="/" class="btn btn-ghost btn-sm btn-block">返回前台</router-link>
      </div>
    </aside>

    <section class="admin-main">
      <header class="admin-head">
        <div>
          <h1>{{ $route.meta.title || '管理后台' }}</h1>
          <p>当前登录：{{ displayName }}（管理员）</p>
        </div>
        <router-link to="/recognize" class="btn btn-primary btn-sm">去识别页</router-link>
      </header>
      <div class="admin-body">
        <router-view />
      </div>
    </section>
  </div>
</template>

<script setup>
import { useAuth } from '../../store/auth'

const { displayName } = useAuth()

const links = [
  { to: '/admin', label: '数据仪表盘', exact: true },
  { to: '/admin/users', label: '用户管理' },
  { to: '/admin/records', label: '识别记录' },
  { to: '/admin/models', label: '模型管理' }
]
</script>

<style scoped>
.admin-shell { display: grid; grid-template-columns: 224px minmax(0, 1fr); min-height: calc(100vh - 62px); }
.sidebar {
  background: var(--green-deep); color: #e6f0e2; padding: 22px 16px;
  display: flex; flex-direction: column; gap: 24px;
}
.side-brand { display: flex; align-items: center; gap: 10px; padding: 0 6px; }
.mark {
  width: 34px; height: 34px; border-radius: 11px; background: rgba(167, 201, 87, .18);
  color: var(--lime); display: flex; align-items: center; justify-content: center; font-weight: 700;
}
.side-brand strong { display: block; font-size: 14.5px; letter-spacing: .5px; }
.side-brand small { font-size: 11px; color: rgba(230, 240, 226, .55); }
.side-nav { display: flex; flex-direction: column; gap: 4px; flex: 1; }
.side-link {
  display: flex; align-items: center; gap: 10px; padding: 10px 12px; border-radius: 11px;
  font-size: 13.5px; color: rgba(230, 240, 226, .76); transition: background .15s ease, color .15s ease;
}
.side-link:hover { background: rgba(255, 255, 255, .07); color: #fff; }
.side-link.router-link-active:not(.exact), .side-link.exact { background: rgba(167, 201, 87, .16); color: #fff; }
.side-dot { width: 6px; height: 6px; border-radius: 50%; background: currentColor; opacity: .6; }
.side-foot { padding-top: 12px; border-top: 1px solid rgba(255, 255, 255, .12); }
.side-foot .btn { border-color: rgba(255, 255, 255, .2); background: transparent; color: #dfeada; }
.side-foot .btn:hover { border-color: var(--lime); color: var(--lime); }

.admin-main { background: var(--bg); min-width: 0; }
.admin-head {
  padding: 22px 30px; border-bottom: 1px solid var(--line); background: #fbf9f2;
  display: flex; align-items: center; justify-content: space-between; gap: 16px; flex-wrap: wrap;
}
.admin-head h1 { font-size: 20px; letter-spacing: .5px; color: var(--green-deep); }
.admin-head p { font-size: 12.5px; color: var(--muted); margin-top: 2px; }
.admin-body { padding: 26px 30px 50px; }

@media (max-width: 860px) {
  .admin-shell { grid-template-columns: 1fr; }
  .sidebar { flex-direction: row; align-items: center; overflow-x: auto; padding: 12px; gap: 14px; }
  .side-nav { flex-direction: row; flex: 1; }
  .side-link { white-space: nowrap; }
  .side-foot { display: none; }
  .admin-body { padding: 18px 14px 40px; }
  .admin-head { padding: 16px; }
}
</style>
