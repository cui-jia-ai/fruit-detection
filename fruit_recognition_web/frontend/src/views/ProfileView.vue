<template>
  <div class="page page-narrow">
    <div class="mb-16">
      <h1 class="page-title">个人中心</h1>
      <p class="page-sub">查看账号信息与我的识别统计</p>
    </div>

    <div class="split">
      <!-- 左：账号 -->
      <section class="card">
        <div class="profile-head">
          <span class="avatar-lg">{{ initial }}</span>
          <div>
            <h2>{{ user.nickname || user.username }}</h2>
            <p class="muted-line">
              账号 {{ user.username }} ·
              <span class="tag" :class="user.role === 'admin' ? 'tag-gold' : 'tag-muted'">
                {{ user.role === 'admin' ? '管理员' : '普通用户' }}
              </span>
            </p>
            <p class="muted-line">注册于 {{ formatTime(user.created_at) }}</p>
          </div>
        </div>

        <div class="divider"></div>

        <h3 class="block-title">修改资料</h3>
        <div class="field">
          <label class="label">昵称</label>
          <input v-model.trim="form.nickname" class="input" placeholder="昵称" />
        </div>
        <div class="field">
          <label class="label">原密码（仅修改密码时填写）</label>
          <input v-model="form.oldPassword" type="password" class="input" placeholder="当前密码" />
        </div>
        <div class="field">
          <label class="label">新密码</label>
          <input v-model="form.newPassword" type="password" class="input" placeholder="至少 6 位" />
        </div>

        <p v-if="message" class="ok-tip">{{ message }}</p>
        <p v-if="error" class="form-error">{{ error }}</p>

        <button class="btn btn-primary btn-block" :disabled="saving" @click="save">
          <span v-if="saving" class="spinner"></span>
          {{ saving ? '保存中…' : '保存修改' }}
        </button>
      </section>

      <!-- 右：统计 -->
      <section>
        <div class="grid grid-2 mb-16">
          <StatCard label="累计识别" :value="stats.total_records" unit="次" accent="var(--green)" />
          <StatCard label="今日识别" :value="stats.today_records" unit="次" accent="var(--lime)" />
          <StatCard label="平均置信度" :value="stats.avg_confidence" unit="%" accent="var(--orange)" />
          <StatCard label="最常识别" :value="stats.favorite_fruit" accent="var(--gold)" />
        </div>

        <div class="card mb-16">
          <h3 class="block-title">类别分布</h3>
          <div v-if="stats.distribution.length" class="dist">
            <div v-for="item in stats.distribution" :key="item.name" class="dist-row">
              <span class="dist-name">{{ item.name }}</span>
              <div class="bar-track">
                <div class="bar-fill" :style="{ width: distWidth(item.value) }"></div>
              </div>
              <span class="dist-value">{{ item.value }}</span>
            </div>
          </div>
          <p v-else class="muted-line">还没有识别数据</p>
        </div>

        <div class="card">
          <div class="row-between mb-12">
            <h3 class="block-title" style="margin: 0">最近识别</h3>
            <router-link to="/history" class="btn btn-ghost btn-sm">全部记录</router-link>
          </div>
          <div v-if="stats.recent.length" class="recent">
            <div v-for="item in stats.recent" :key="item.id" class="recent-item">
              <img :src="item.image_url" alt="记录图片" />
              <div class="recent-info">
                <strong>{{ item.predicted }}</strong>
                <small>{{ item.model_label }} · {{ item.confidence.toFixed(2) }}%</small>
              </div>
              <span class="muted">{{ formatTime(item.created_at).slice(5) }}</span>
            </div>
          </div>
          <p v-else class="muted-line">暂无记录</p>
        </div>
      </section>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import StatCard from '../components/StatCard.vue'
import { authApi, errorText, statsApi } from '../api'
import { setUser, useAuth } from '../store/auth'

const { state } = useAuth()
const user = ref({ ...(state.user || {}) })
const stats = ref({ total_records: 0, today_records: 0, avg_confidence: 0, favorite_fruit: '暂无', distribution: [], recent: [] })
const form = reactive({ nickname: '', oldPassword: '', newPassword: '' })
const saving = ref(false)
const message = ref('')
const error = ref('')

const initial = computed(() => (user.value.nickname || user.value.username || '?').slice(0, 1).toUpperCase())

function formatTime(value) {
  if (!value) return '—'
  return String(value).replace('T', ' ').slice(0, 16)
}

function distWidth(value) {
  const max = Math.max(...stats.value.distribution.map((i) => i.value), 1)
  return `${Math.max((value / max) * 100, 4)}%`
}

async function load() {
  try {
    const [meRes, statsRes] = await Promise.all([authApi.me(), statsApi.overview()])
    user.value = meRes.data
    form.nickname = meRes.data.nickname || meRes.data.username
    stats.value = statsRes.data
  } catch (e) {
    error.value = errorText(e)
  }
}

async function save() {
  error.value = ''
  message.value = ''
  if (form.newPassword && form.newPassword.length < 6) {
    error.value = '新密码至少 6 位'
    return
  }
  saving.value = true
  try {
    const { data } = await authApi.updateMe({
      nickname: form.nickname,
      old_password: form.newPassword ? form.oldPassword : null,
      new_password: form.newPassword || null
    })
    user.value = data
    setUser(data)
    message.value = '保存成功'
    form.oldPassword = ''
    form.newPassword = ''
  } catch (e) {
    error.value = errorText(e)
  } finally {
    saving.value = false
  }
}

onMounted(load)
</script>

<style scoped>
.page-title { font-size: 27px; letter-spacing: .5px; color: var(--green-deep); }
.page-sub { font-size: 13.5px; color: var(--muted); margin-top: 4px; }
.profile-head { display: flex; align-items: center; gap: 16px; }
.avatar-lg {
  width: 64px; height: 64px; border-radius: 20px; background: var(--green-light); color: var(--green);
  display: flex; align-items: center; justify-content: center; font-size: 24px; font-weight: 700;
}
.profile-head h2 { font-size: 20px; }
.muted-line { font-size: 12.5px; color: var(--muted); margin-top: 3px; }
.divider { height: 1px; background: var(--line); margin: 20px 0; }
.block-title { font-size: 14px; font-weight: 700; margin-bottom: 12px; }
.ok-tip { font-size: 12.5px; color: var(--green); background: var(--green-light); padding: 9px 12px; border-radius: var(--radius-sm); margin-bottom: 12px; }
.dist { display: flex; flex-direction: column; gap: 10px; }
.dist-row { display: grid; grid-template-columns: 44px minmax(0, 1fr) 32px; gap: 10px; align-items: center; font-size: 12.5px; }
.dist-name { color: var(--ink-soft); font-weight: 600; }
.dist-value { text-align: right; color: var(--muted); }
.recent { display: flex; flex-direction: column; gap: 10px; }
.recent-item { display: flex; align-items: center; gap: 12px; }
.recent-item img { width: 42px; height: 42px; object-fit: cover; border-radius: 10px; border: 1px solid var(--line); }
.recent-info { flex: 1; display: flex; flex-direction: column; }
.recent-info strong { font-size: 13.5px; }
.recent-info small { font-size: 11.5px; color: var(--muted); }
.muted { color: var(--muted); font-size: 11.5px; }
</style>
