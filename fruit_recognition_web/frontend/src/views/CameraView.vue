<template>
  <div class="page">
    <div class="row-between mb-16" style="align-items: flex-end">
      <div>
        <h1 class="page-title">摄像头识别</h1>
        <p class="page-sub">打开摄像头，把水果放到画面中，点击「拍照识别」即可</p>
      </div>
      <router-link to="/recognize" class="btn btn-ghost btn-sm">改用上传图片</router-link>
    </div>

    <div class="split">
      <section class="card">
        <div class="video-stage">
          <video ref="video" playsinline muted></video>
          <div v-if="!running" class="video-mask">
            <div class="drop-mark">◉</div>
            <p>{{ cameraError || '摄像头未开启' }}</p>
            <small>点击下方「开启摄像头」，浏览器会请求权限</small>
          </div>
          <div v-if="result && running" class="overlay">
            <strong>{{ result.predicted }}</strong>
            <span>{{ result.confidence.toFixed(2) }}%</span>
          </div>
        </div>

        <div class="controls mt-16">
          <select v-model="modelKey" class="select" style="max-width: 260px">
            <option v-for="model in models" :key="model.key" :value="model.key" :disabled="!model.available">
              {{ model.label }}
            </option>
          </select>
          <button v-if="!running" class="btn btn-primary" @click="start">开启摄像头</button>
          <template v-else>
            <button class="btn btn-primary" :disabled="loading" @click="capture">
              <span v-if="loading" class="spinner"></span>
              {{ loading ? '识别中…' : '拍照识别' }}
            </button>
            <button class="btn btn-ghost" @click="stop">关闭摄像头</button>
          </template>
        </div>
        <p v-if="error" class="form-error mt-12">{{ error }}</p>
      </section>

      <section class="card">
        <h2 class="card-title">本次结果</h2>
        <p class="card-hint mb-12">识别结果会自动保存到历史记录</p>

        <template v-if="result">
          <div class="result-hero">
            <img v-if="result.image_url" :src="result.image_url" alt="拍摄图片" />
            <div>
              <div class="result-label">{{ result.predicted }}</div>
              <div class="result-conf">{{ result.confidence.toFixed(2) }}%</div>
              <div class="result-note">{{ result.model_label }} · {{ result.elapsed_ms }} ms</div>
            </div>
          </div>
          <h3 class="sub-title">Top-3 概率</h3>
          <ProbBars :items="result.topk" />
        </template>

        <div v-else class="placeholder">
          <div class="placeholder-mark">◎</div>
          <p>拍照后在这里查看结果</p>
          <small>建议把水果放在画面中央、光线充足处</small>
        </div>
      </section>
    </div>

    <FruitInfoCard v-if="result" :fruit="result.predicted" class="mt-24" />

    <section class="card mt-24">
      <h2 class="card-title">摄像头打不开怎么办</h2>
      <ul class="faq">
        <li>浏览器需要摄像头权限，地址栏左侧的「相机」图标里选择允许。</li>
        <li>如果电脑有多个摄像头，可在开启后通过系统默认设备切换，或重启浏览器再试。</li>
        <li>本机没有摄像头时，可以改用「上传图片」页面完成演示。</li>
      </ul>
    </section>
  </div>
</template>

<script setup>
import { onBeforeUnmount, onMounted, ref } from 'vue'
import ProbBars from '../components/ProbBars.vue'
import FruitInfoCard from '../components/FruitInfoCard.vue'
import { errorText, modelApi, predictApi } from '../api'

const video = ref(null)
const canvas = ref(null)
const running = ref(false)
const loading = ref(false)
const result = ref(null)
const error = ref('')
const cameraError = ref('')
const models = ref([])
const modelKey = ref('resnet18')

let stream = null

onMounted(async () => {
  canvas.value = document.createElement('canvas')
  try {
    const { data } = await modelApi.list()
    models.value = data.items
    const preferred = data.items.find((m) => m.available && m.key === data.default)
    modelKey.value = (preferred || data.items.find((m) => m.available))?.key || 'resnet18'
  } catch (e) {
    error.value = errorText(e)
  }
})

async function start() {
  error.value = ''
  cameraError.value = ''
  if (!navigator.mediaDevices?.getUserMedia) {
    cameraError.value = '当前浏览器不支持调用摄像头'
    return
  }
  try {
    stream = await navigator.mediaDevices.getUserMedia({
      video: { width: { ideal: 1280 }, height: { ideal: 720 } },
      audio: false
    })
    video.value.srcObject = stream
    await video.value.play()
    running.value = true
  } catch (e) {
    running.value = false
    cameraError.value = e.name === 'NotAllowedError' ? '摄像头权限被拒绝' : '无法打开摄像头'
  }
}

function stop() {
  if (stream) {
    stream.getTracks().forEach((track) => track.stop())
    stream = null
  }
  if (video.value) video.value.srcObject = null
  running.value = false
}

async function capture() {
  const el = video.value
  if (!el || !el.videoWidth) {
    error.value = '画面还没准备好，稍等一下再拍'
    return
  }
  loading.value = true
  error.value = ''
  try {
    canvas.value.width = el.videoWidth
    canvas.value.height = el.videoHeight
    canvas.value.getContext('2d').drawImage(el, 0, 0, el.videoWidth, el.videoHeight)
    const blob = await new Promise((resolve) => canvas.value.toBlob(resolve, 'image/jpeg', 0.92))
    const file = new File([blob], `camera-${Date.now()}.jpg`, { type: 'image/jpeg' })
    const { data } = await predictApi.predict(file, modelKey.value, 'camera')
    result.value = data
  } catch (e) {
    error.value = errorText(e)
  } finally {
    loading.value = false
  }
}

onBeforeUnmount(stop)
</script>

<style scoped>
.page-title { font-size: 27px; letter-spacing: .5px; color: var(--green-deep); }
.page-sub { font-size: 13.5px; color: var(--muted); margin-top: 4px; }
.video-stage {
  position: relative; border-radius: var(--radius); overflow: hidden;
  background: #101613; aspect-ratio: 16 / 10;
  display: flex; align-items: center; justify-content: center;
}
.video-stage video { width: 100%; height: 100%; object-fit: cover; }
.video-mask {
  position: absolute; inset: 0; display: flex; flex-direction: column;
  align-items: center; justify-content: center; color: #93a48f; gap: 6px;
  background: radial-gradient(circle at 50% 40%, #1b241d, #0d110e);
}
.video-mask p { font-size: 14px; color: #cfdac8; }
.video-mask small { font-size: 12px; }
.drop-mark {
  width: 54px; height: 54px; border-radius: 50%; background: rgba(255, 255, 255, .06);
  display: flex; align-items: center; justify-content: center; font-size: 22px; margin-bottom: 6px;
}
.overlay {
  position: absolute; left: 16px; bottom: 16px; padding: 8px 16px; border-radius: 999px;
  background: rgba(9, 15, 11, .72); backdrop-filter: blur(6px);
  color: #fff; display: flex; align-items: baseline; gap: 8px;
}
.overlay strong { font-size: 17px; letter-spacing: 1px; }
.overlay span { font-size: 13px; color: var(--lime); }
.controls { display: flex; gap: 10px; flex-wrap: wrap; align-items: center; }
.result-hero { display: flex; gap: 14px; align-items: center; }
.result-hero img {
  width: 104px; height: 104px; object-fit: cover; border-radius: var(--radius-sm); border: 1px solid var(--line);
}
.result-label { font-size: 26px; font-weight: 700; color: var(--green-deep); }
.result-conf { font-size: 19px; font-weight: 700; color: var(--green); }
.result-note { font-size: 12px; color: var(--muted); margin-top: 2px; }
.sub-title { font-size: 13px; color: var(--muted); margin: 20px 0 10px; font-weight: 600; }
.placeholder { text-align: center; padding: 56px 16px; color: var(--muted); }
.placeholder-mark {
  width: 56px; height: 56px; border-radius: 50%; background: var(--bg-soft); margin: 0 auto 12px;
  display: flex; align-items: center; justify-content: center; font-size: 22px; color: #b9c2b3;
}
.placeholder p { font-size: 14px; color: var(--ink-soft); }
.placeholder small { font-size: 12.5px; }
.faq { margin-top: 10px; padding-left: 18px; font-size: 13px; color: var(--ink-soft); line-height: 2; }
</style>
