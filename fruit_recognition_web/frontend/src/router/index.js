import { createRouter, createWebHashHistory } from 'vue-router'

import HomeView from '../views/HomeView.vue'

const routes = [
  { path: '/', name: 'home', component: HomeView, meta: { title: '首页' } },
  { path: '/login', name: 'login', component: () => import('../views/LoginView.vue'), meta: { title: '登录' } },
  { path: '/register', name: 'register', component: () => import('../views/RegisterView.vue'), meta: { title: '注册' } },
  { path: '/recognize', name: 'recognize', component: () => import('../views/RecognizeView.vue'), meta: { title: '智能识别', auth: true } },
  { path: '/camera', name: 'camera', component: () => import('../views/CameraView.vue'), meta: { title: '摄像头识别', auth: true } },
  { path: '/history', name: 'history', component: () => import('../views/HistoryView.vue'), meta: { title: '识别记录', auth: true } },
  { path: '/models', name: 'models', component: () => import('../views/ModelsView.vue'), meta: { title: '模型对比' } },
  { path: '/compare', name: 'compare', component: () => import('../views/CompareView.vue'), meta: { title: '水果对比' } },
  { path: '/quiz', name: 'quiz', component: () => import('../views/QuizView.vue'), meta: { title: '知识测验' } },
  { path: '/profile', name: 'profile', component: () => import('../views/ProfileView.vue'), meta: { title: '个人中心', auth: true } },
  {
    path: '/admin',
    component: () => import('../views/admin/AdminLayout.vue'),
    meta: { admin: true },
    children: [
      { path: '', name: 'admin-dashboard', component: () => import('../views/admin/DashboardView.vue'), meta: { title: '管理仪表盘', admin: true } },
      { path: 'users', name: 'admin-users', component: () => import('../views/admin/UsersView.vue'), meta: { title: '用户管理', admin: true } },
      { path: 'records', name: 'admin-records', component: () => import('../views/admin/RecordsView.vue'), meta: { title: '记录管理', admin: true } },
      { path: 'models', name: 'admin-models', component: () => import('../views/admin/ModelsManageView.vue'), meta: { title: '模型管理', admin: true } }
    ]
  },
  { path: '/:pathMatch(.*)*', redirect: '/' }
]

const router = createRouter({
  history: createWebHashHistory(),
  routes,
  scrollBehavior: () => ({ top: 0 })
})

router.beforeEach((to) => {
  const token = localStorage.getItem('fr_token')
  let user = null
  try {
    user = JSON.parse(localStorage.getItem('fr_user') || 'null')
  } catch (e) {
    user = null
  }

  if (to.meta.auth && !token) {
    return { path: '/login', query: { redirect: to.fullPath } }
  }
  if (to.meta.admin && user?.role !== 'admin') {
    return { path: '/' }
  }
  return true
})

router.afterEach((to) => {
  document.title = to.meta.title ? `${to.meta.title} · 识果乐园` : '识果乐园 · 水果图像识别系统'
})

export default router
