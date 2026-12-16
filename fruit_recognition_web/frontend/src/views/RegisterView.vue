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
      <h2>创建账号</h2>
      <p class="sub">注册后即可使用识别、历史记录等全部功能</p>

      <form @submit.prevent="submit">
        <div v-if="error" class="form-error">{{ error }}</div>

        <div class="field">
          <label class="label">用户名</label>
          <input v-model.trim="form.username" class="input" placeholder="3-50 个字符，登录用" />
        </div>
        <div class="field">
          <label class="label">昵称（可选）</label>
          <input v-model.trim="form.nickname" class="input" placeholder="显示在页面右上角" />
        </div>
        <div class="field">
          <label class="label">密码</label>
          <input v-model="form.password" type="password" class="input" placeholder="至少 6 位" />
        </div>
        <div class="field">
          <label class="label">确认密码</label>
          <input v-model="form.confirm" type="password" class="input" placeholder="再输入一次密码" />
        </div>

        <button class="btn btn-primary btn-block" type="submit" :disabled="loading">
          <span v-if="loading" class="spinner"></span>
          {{ loading ? '注册中…' : '注 册' }}
        </button>
      </form>

      <div class="auth-foot">
        已有账号？<router-link to="/login">返回登录</router-link>
      </div>
    </div>

    <div class="auth-side">
      <h3>三步开始使用</h3>
      <ol>
        <li>注册并登录账号</li>
        <li>上传图片或打开摄像头</li>
        <li>查看识别结果与历史记录</li>
      </ol>
      <p>系统会自动保存每次识别所用的模型、置信度与耗时，方便复盘模型表现。</p>
    </div>
  </div>
</template>

<script setup>
import { reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { authApi, errorText } from '../api'
import { setSession } from '../store/auth'

const router = useRouter()
const form = reactive({ username: '', nickname: '', password: '', confirm: '' })
const loading = ref(false)
const error = ref('')

async function submit() {
  error.value = ''
  if (!form.username || !form.password) {
    error.value = '请填写用户名和密码'
    return
  }
  if (form.password.length < 6) {
    error.value = '密码至少 6 位'
    return
  }
  if (form.password !== form.confirm) {
    error.value = '两次输入的密码不一致'
    return
  }
  loading.value = true
  try {
    const { data } = await authApi.register({
      username: form.username,
      password: form.password,
      nickname: form.nickname || form.username
    })
    setSession(data.access_token, data.user)
    router.push('/recognize')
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
  display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 0.85fr); gap: 24px;
}
.auth-panel {
  background: var(--surface); border: 1px solid var(--line); border-radius: var(--radius-lg);
  padding: 34px; box-shadow: var(--shadow);
}
.auth-brand { display: flex; align-items: center; gap: 10px; margin-bottom: 22px; }
.mark {
  width: 38px; height: 38px; border-radius: 12px; background: var(--green-deep); color: #dff0c4;
  display: flex; align-items: center; justify-content: center; font-weight: 700;
}
.auth-brand strong { display: block; font-size: 15px; }
.auth-brand small { color: var(--muted); font-size: 11.5px; }
.auth-panel h2 { font-size: 24px; letter-spacing: .5px; }
.sub { color: var(--muted); font-size: 13px; margin: 6px 0 20px; }
.auth-foot { text-align: center; font-size: 13px; color: var(--muted); margin-top: 18px; }
.auth-foot a { color: var(--green); font-weight: 600; }

.auth-side {
  border-radius: var(--radius-lg); padding: 34px; color: #fff;
  background: linear-gradient(150deg, #2f6d51 0%, var(--green-deep) 100%);
  display: flex; flex-direction: column; justify-content: center;
  box-shadow: 0 18px 40px rgba(23, 57, 42, .22);
}
.auth-side h3 { font-size: 21px; }
.auth-side ol { margin: 16px 0 18px; padding-left: 18px; display: flex; flex-direction: column; gap: 10px; font-size: 13.5px; }
.auth-side p { font-size: 13px; color: rgba(255, 255, 255, .78); line-height: 1.8; }

@media (max-width: 860px) {
  .auth-wrap { grid-template-columns: 1fr; margin-top: 24px; }
  .auth-side { display: none; }
}
</style>
