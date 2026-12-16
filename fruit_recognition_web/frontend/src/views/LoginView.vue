<template>
  <div class="auth-wrap">
    <div class="auth-panel">
      <div class="auth-brand">
        <span class="mark">果</span>
        <div>
          <strong>识果乐园</strong>
          <small>水果图像识别系统</small>
        </div>
      </div>
      <h2>欢迎回来</h2>
      <p class="sub">登录后即可上传图片识别、查看历史记录</p>

      <form @submit.prevent="submit">
        <div v-if="error" class="form-error">{{ error }}</div>

        <div class="field">
          <label class="label">用户名</label>
          <input v-model.trim="form.username" class="input" placeholder="请输入用户名" autocomplete="username" />
        </div>
        <div class="field">
          <label class="label">密码</label>
          <input v-model="form.password" type="password" class="input" placeholder="请输入密码" autocomplete="current-password" />
        </div>

        <button class="btn btn-primary btn-block" type="submit" :disabled="loading">
          <span v-if="loading" class="spinner"></span>
          {{ loading ? '登录中…' : '登 录' }}
        </button>
      </form>

      <div class="auth-foot">
        还没有账号？<router-link to="/register">立即注册</router-link>
      </div>
      <div class="demo-tip">
        <span>体验账号</span>
        <button type="button" @click="fill('demo', 'demo123')">demo / demo123</button>
        <button type="button" @click="fill('admin', 'admin123')">管理员 admin / admin123</button>
      </div>
    </div>

    <div class="auth-side">
      <h3>四类水果，五种模型</h3>
      <p>ResNet18 在测试集上达到 96.71% 的准确率，ResNet50 预训练微调为 96.05%。</p>
      <ul>
        <li>上传图片，返回 Top-3 概率</li>
        <li>摄像头拍照即时识别</li>
        <li>每次识别自动归档</li>
      </ul>
      <div class="side-fruits">
        <span style="background: #f3a5a5">桃</span>
        <span style="background: #e4572e">苹</span>
        <span style="background: #c1440e">荔</span>
        <span style="background: #e9c46a">蕉</span>
      </div>
    </div>
  </div>
</template>

<script setup>
import { reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { authApi, errorText } from '../api'
import { setSession } from '../store/auth'

const router = useRouter()
const route = useRoute()

const form = reactive({ username: '', password: '' })
const loading = ref(false)
const error = ref('')

function fill(username, password) {
  form.username = username
  form.password = password
}

async function submit() {
  if (!form.username || !form.password) {
    error.value = '请填写用户名和密码'
    return
  }
  loading.value = true
  error.value = ''
  try {
    const { data } = await authApi.login(form)
    setSession(data.access_token, data.user)
    const redirect = route.query.redirect
    router.push(typeof redirect === 'string' ? redirect : (data.user.role === 'admin' ? '/admin' : '/recognize'))
  } catch (e) {
    error.value = errorText(e)
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.auth-wrap {
  max-width: 980px; margin: 48px auto 70px; padding: 0 24px;
  display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 0.9fr); gap: 24px; align-items: stretch;
}
.auth-panel {
  background: var(--surface); border: 1px solid var(--line); border-radius: var(--radius-lg);
  padding: 34px; box-shadow: var(--shadow);
}
.auth-brand { display: flex; align-items: center; gap: 10px; margin-bottom: 26px; }
.mark {
  width: 38px; height: 38px; border-radius: 12px; background: var(--green-deep); color: #dff0c4;
  display: flex; align-items: center; justify-content: center; font-weight: 700;
}
.auth-brand strong { display: block; font-size: 15px; }
.auth-brand small { color: var(--muted); font-size: 11.5px; }
.auth-panel h2 { font-size: 24px; letter-spacing: .5px; }
.sub { color: var(--muted); font-size: 13px; margin: 6px 0 22px; }
.auth-foot { text-align: center; font-size: 13px; color: var(--muted); margin-top: 18px; }
.auth-foot a { color: var(--green); font-weight: 600; }
.demo-tip {
  margin-top: 18px; padding-top: 16px; border-top: 1px dashed var(--line);
  display: flex; flex-wrap: wrap; align-items: center; gap: 8px; font-size: 12px; color: var(--muted);
}
.demo-tip button {
  padding: 4px 10px; border-radius: 999px; background: var(--bg-soft); color: var(--ink-soft);
  font-size: 11.5px;
}
.demo-tip button:hover { background: var(--green-light); color: var(--green); }

.auth-side {
  border-radius: var(--radius-lg); padding: 34px; color: #fff;
  background: linear-gradient(150deg, var(--green-deep) 0%, #2f6d51 100%);
  display: flex; flex-direction: column; justify-content: center;
  box-shadow: 0 18px 40px rgba(23, 57, 42, .22);
}
.auth-side h3 { font-size: 22px; letter-spacing: .5px; }
.auth-side p { font-size: 13.5px; color: rgba(255, 255, 255, .8); margin: 10px 0 18px; line-height: 1.8; }
.auth-side ul { list-style: none; display: flex; flex-direction: column; gap: 9px; font-size: 13px; color: rgba(255, 255, 255, .86); }
.auth-side li::before { content: '·'; margin-right: 8px; color: var(--lime); font-weight: 700; }
.side-fruits { display: flex; gap: 10px; margin-top: 26px; }
.side-fruits span {
  width: 44px; height: 44px; border-radius: 14px; display: flex; align-items: center; justify-content: center;
  font-weight: 700; color: rgba(255, 255, 255, .92); background: rgba(255, 255, 255, .16);
  border: 1px solid rgba(255, 255, 255, .18);
}

@media (max-width: 860px) {
  .auth-wrap { grid-template-columns: 1fr; margin-top: 24px; }
  .auth-side { display: none; }
}
</style>
