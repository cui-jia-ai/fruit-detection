<template>
  <div v-if="info" class="fruit-info card">
    <div class="info-head">
      <span class="info-badge" :style="{ background: info.color }">{{ info.emoji }}</span>
      <div class="info-title">
        <h3>{{ info.name }}小知识</h3>
        <p>营养优点 · 食用注意 · 挑选技巧</p>
      </div>
      <div class="spacer"></div>
      <div class="nutrition-tags">
        <span v-for="n in info.nutrition" :key="n" class="tag tag-lime">{{ n }}</span>
      </div>
    </div>

    <div class="info-grid">
      <section class="info-block benefits">
        <h4><span class="dot"></span>吃{{ info.name }}的好处</h4>
        <ul>
          <li v-for="(item, i) in info.benefits" :key="i">{{ item }}</li>
        </ul>
      </section>

      <section class="info-block cautions">
        <h4><span class="dot"></span>食用注意点</h4>
        <ul>
          <li v-for="(item, i) in info.cautions" :key="i">{{ item }}</li>
        </ul>
      </section>

      <section class="info-block selection">
        <h4><span class="dot"></span>怎么挑{{ info.name }}</h4>
        <ul>
          <li v-for="(item, i) in info.selection" :key="i">{{ item }}</li>
        </ul>
        <p class="season-line">应季时间：{{ info.season }}</p>
      </section>
    </div>
  </div>

  <div v-else-if="loading" class="card empty">
    <div class="spinner spinner-dark" style="margin: 0 auto 10px"></div>
    正在加载水果小知识…
  </div>
</template>

<script setup>
import { onMounted, ref, watch } from 'vue'
import { modelApi } from '../api'

// 可复用组件：只要传入识别出的水果名称，就自动展示对应的知识卡片
const props = defineProps({
  fruit: { type: String, required: true }
})

const info = ref(null)
const loading = ref(false)

async function load() {
  if (!props.fruit) return
  loading.value = true
  info.value = null
  try {
    const { data } = await modelApi.fruitDetail(props.fruit)
    info.value = data
  } catch (e) {
    info.value = null // 没有该水果的知识内容时静默隐藏卡片
  } finally {
    loading.value = false
  }
}

watch(() => props.fruit, load)
onMounted(load)
</script>

<style scoped>
.fruit-info { border-top: 3px solid var(--lime); }
.info-head { display: flex; align-items: center; gap: 14px; flex-wrap: wrap; }
.info-badge {
  width: 48px; height: 48px; border-radius: 14px; flex: 0 0 48px;
  display: flex; align-items: center; justify-content: center;
  font-size: 20px; font-weight: 700; color: rgba(255, 255, 255, .95);
}
.info-title h3 { font-size: 17px; color: var(--green-deep); letter-spacing: .5px; }
.info-title p { font-size: 12px; color: var(--muted); margin-top: 2px; }
.nutrition-tags { display: flex; gap: 6px; flex-wrap: wrap; }

.info-grid {
  display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 18px; margin-top: 18px;
}
.info-block h4 {
  display: flex; align-items: center; gap: 7px; font-size: 13.5px; margin-bottom: 10px;
  color: var(--green-deep);
}
.info-block .dot { width: 7px; height: 7px; border-radius: 50%; background: var(--green); }
.cautions h4 { color: #b5651d; }
.cautions .dot { background: #e0a03f; }
.selection h4 { color: #5c7a1c; }
.selection .dot { background: var(--lime); }
.info-block ul { list-style: none; display: flex; flex-direction: column; gap: 8px; }
.info-block li {
  position: relative; padding-left: 14px; font-size: 12.8px; line-height: 1.75; color: var(--ink-soft);
}
.info-block li::before {
  content: ''; position: absolute; left: 0; top: 9px; width: 5px; height: 5px;
  border-radius: 50%; background: #c8d2c2;
}
.cautions li::before { background: #ecd3ad; }
.season-line { margin-top: 12px; font-size: 12px; color: var(--muted); }

@media (max-width: 900px) {
  .info-grid { grid-template-columns: 1fr; }
}
</style>
