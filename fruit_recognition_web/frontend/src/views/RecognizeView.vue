<template>
  <div class="page">
    <div class="row-between mb-16" style="align-items: flex-end">
      <div>
        <h1 class="page-title">智能识别</h1>
        <p class="page-sub">上传一张水果图片，系统会返回最可能的类别与 Top-3 概率</p>
      </div>
      <router-link to="/history" class="btn btn-ghost btn-sm">查看识别记录</router-link>
    </div>

    <div class="split">
      <!-- 左：上传区 -->
      <section class="card">
        <div class="row-between mb-12">
          <div>
            <h2 class="card-title">选择图片</h2>
            <p class="card-hint">支持拖拽上传，图片仅用于本次识别并归档到你的记录</p>
          </div>
          <span class="tag" v-if="file">{{ (file.size / 1024).toFixed(0) }} KB</span>
        </div>

        <UploadZone v-model="file" @error="error = $event" />

        <div class="controls mt-16">
          <div class="field" style="margin-bottom: 0">
            <label class="label">识别模型</label>
            <select v-model="modelKey" class="select">
              <option v-for="model in models" :key="model.key" :value="model.key" :disabled="!model.available">
                {{ model.label }}{{ model.accuracy ? `（准确率 ${model.accuracy}%）` : '' }}{{ model.available ? '' : ' · 权重缺失' }}
              </option>
            </select>
          </div>
          <button class="btn btn-primary" :disabled="!file || loading" @click="predict">
            <span v-if="loading" class="spinner"></span>
            {{ loading ? '识别中…' : '开始识别' }}
          </button>
        </div>

        <p v-if="error" class="form-error mt-12">{{ error }}</p>
      </section>

      <!-- 右：结果区 -->
      <section class="card result-card">
        <div class="row-between mb-12">
          <h2 class="card-title">识别结果</h2>
          <span v-if="result" class="tag tag-lime">{{ result.model_label }}</span>
        </div>

        <div v-if="loading" class="empty">
          <div class="spinner spinner-dark" style="margin: 0 auto 10px"></div>
          正在推理，请稍候…
        </div>

        <template v-else-if="result">
          <div class="result-hero">
            <img :src="result.image_url" alt="识别图片" />
            <div class="result-main">
              <span class="result-label">{{ result.predicted }}</span>
              <span class="result-conf">{{ result.confidence.toFixed(2) }}<small>%</small></span>
              <span class="result-note">推理耗时 {{ result.elapsed_ms }} ms · 已保存到记录</span>
            </div>
          </div>

          <h3 class="sub-title">Top-3 概率</h3>
          <ProbBars :items="result.topk" />

          <div class="result-actions mt-16">
            <button class="btn btn-ghost btn-sm" @click="reset">再识别一张</button>
            <router-link to="/history" class="btn btn-ghost btn-sm">查看历史</router-link>
          </div>
        </template>

        <div v-else class="placeholder">
          <div class="placeholder-mark">?</div>
          <p>识别结果会显示在这里</p>
          <small>包括类别、置信度、Top-3 概率与推理耗时</small>
        </div>
      </section>
    </div>

    <FruitInfoCard v-if="result" :fruit="result.predicted" class="mt-24" />

    <section class="card mt-24">
      <h2 class="card-title">拍摄小技巧</h2>
      <div class="grid grid-4 mt-12 tips">
        <div v-for="tip in tips" :key="tip.title" class="tip">
          <strong>{{ tip.title }}</strong>
          <p>{{ tip.desc }}</p>
        </div>
      </div>
    </section>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import UploadZone from '../components/UploadZone.vue'
import ProbBars from '../components/ProbBars.vue'
import FruitInfoCard from '../components/FruitInfoCard.vue'
import { errorText, modelApi, predictApi } from '../api'

const models = ref([])
const modelKey = ref('resnet18')
const file = ref(null)
const result = ref(null)
const loading = ref(false)
const error = ref('')

const tips = [
  { title: '主体清晰', desc: '让水果占据画面中心，避免过多背景干扰。' },
  { title: '光线充足', desc: '自然光下颜色更真实，逆光或过暗会降低置信度。' },
  { title: '单个水果', desc: '一张图只放一个水果，多目标会影响判断。' },
  { title: '贴近真实', desc: '与训练集风格接近的图片（正面、无遮挡）效果最好。' }
]

onMounted(async () => {
  try {
    const { data } = await modelApi.list()
    models.value = data.items
    const preferred = data.items.find((m) => m.key === data.default && m.available)
    const firstAvailable = data.items.find((m) => m.available)
    modelKey.value = (preferred || firstAvailable)?.key || 'resnet18'
  } catch (e) {
    error.value = errorText(e)
  }
})

async function predict() {
  if (!file.value) return
  loading.value = true
  error.value = ''
  try {
    const { data } = await predictApi.predict(file.value, modelKey.value)
    result.value = data
  } catch (e) {
    error.value = errorText(e)
  } finally {
    loading.value = false
  }
}

function reset() {
  file.value = null
  result.value = null
  error.value = ''
}
</script>

<style scoped>
.page-title { font-size: 27px; letter-spacing: .5px; color: var(--green-deep); }
.page-sub { font-size: 13.5px; color: var(--muted); margin-top: 4px; }
.controls { display: flex; align-items: flex-end; gap: 12px; }
.controls .field { flex: 1; }
.result-card { min-height: 420px; }
.result-hero { display: flex; gap: 16px; align-items: center; }
.result-hero img {
  width: 132px; height: 132px; object-fit: cover; border-radius: var(--radius);
  border: 1px solid var(--line); background: #141a16;
}
.result-main { display: flex; flex-direction: column; gap: 4px; }
.result-label { font-size: 30px; font-weight: 700; color: var(--green-deep); letter-spacing: 1px; }
.result-conf { font-size: 22px; font-weight: 700; color: var(--green); font-variant-numeric: tabular-nums; }
.result-conf small { font-size: 13px; margin-left: 2px; color: var(--muted); }
.result-note { font-size: 12px; color: var(--muted); }
.sub-title { font-size: 13px; color: var(--muted); margin: 20px 0 10px; font-weight: 600; }
.result-actions { display: flex; gap: 10px; }
.placeholder { text-align: center; padding: 70px 16px; color: var(--muted); }
.placeholder-mark {
  width: 58px; height: 58px; border-radius: 50%; background: var(--bg-soft); margin: 0 auto 14px;
  display: flex; align-items: center; justify-content: center; font-size: 24px; color: #b9c2b3;
}
.placeholder p { font-size: 14px; color: var(--ink-soft); }
.placeholder small { font-size: 12.5px; }
.tips .tip strong { font-size: 13.5px; }
.tips .tip p { font-size: 12.5px; color: var(--muted); margin-top: 4px; }
@media (max-width: 720px) {
  .controls { flex-direction: column; align-items: stretch; }
}
</style>
