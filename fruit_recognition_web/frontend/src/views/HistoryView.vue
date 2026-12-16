<template>
  <div class="page">
    <div class="row-between mb-16" style="align-items: flex-end">
      <div>
        <h1 class="page-title">识别记录</h1>
        <p class="page-sub">共 {{ total }} 条记录，按时间倒序展示</p>
      </div>
      <router-link to="/recognize" class="btn btn-primary btn-sm">去识别一张</router-link>
    </div>

    <section class="card mb-16">
      <div class="filters">
        <select v-model="filters.fruit" class="select" @change="search">
          <option value="">全部水果</option>
          <option v-for="name in fruits" :key="name" :value="name">{{ name }}</option>
        </select>
        <select v-model="filters.modelKey" class="select" @change="search">
          <option value="">全部模型</option>
          <option v-for="model in models" :key="model.key" :value="model.key">{{ model.label }}</option>
        </select>
        <input
          v-model.trim="filters.keyword"
          class="input"
          placeholder="搜索类别、模型或文件名"
          @keyup.enter="search"
        />
        <button class="btn btn-primary btn-sm" @click="search">查询</button>
        <button class="btn btn-ghost btn-sm" @click="reset">重置</button>
      </div>
    </section>

    <section class="card card-flat" style="padding: 8px 18px 18px">
      <div v-if="loading" class="empty">
        <div class="spinner spinner-dark" style="margin: 0 auto 10px"></div>
        正在加载…
      </div>

      <EmptyState v-else-if="!records.length" mark="空" text="还没有识别记录，去识别一张水果吧">
        <router-link to="/recognize" class="btn btn-primary btn-sm mt-12">开始识别</router-link>
      </EmptyState>

      <table v-else class="table">
        <thead>
          <tr>
            <th style="width: 76px">图片</th>
            <th>识别结果</th>
            <th>置信度</th>
            <th>所用模型</th>
            <th>来源</th>
            <th>耗时</th>
            <th>时间</th>
            <th style="width: 120px">操作</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="item in records" :key="item.id">
            <td>
              <img :src="item.image_url" class="thumb" alt="记录图片" @click="openDetail(item)" />
            </td>
            <td><strong>{{ item.predicted }}</strong></td>
            <td class="num">{{ item.confidence.toFixed(2) }}%</td>
            <td><span class="tag tag-muted">{{ item.model_label }}</span></td>
            <td>
              <span class="tag" :class="item.source === 'camera' ? 'tag-gold' : ''">
                {{ item.source === 'camera' ? '摄像头' : '上传' }}
              </span>
            </td>
            <td class="num">{{ item.elapsed_ms.toFixed(0) }} ms</td>
            <td class="num muted">{{ formatTime(item.created_at) }}</td>
            <td>
              <div class="row" style="gap: 6px">
                <button class="btn btn-ghost btn-sm" @click="openDetail(item)">详情</button>
                <button class="btn btn-danger btn-sm" @click="remove(item)">删除</button>
              </div>
            </td>
          </tr>
        </tbody>
      </table>

      <div v-if="records.length" class="pager">
        <span>第 {{ page }} / {{ totalPages }} 页</span>
        <button :disabled="page <= 1" @click="go(page - 1)">上一页</button>
        <button :disabled="page >= totalPages" @click="go(page + 1)">下一页</button>
      </div>
    </section>

    <!-- 详情弹窗 -->
    <div v-if="detail" class="modal-mask" @click.self="detail = null">
      <div class="modal">
        <div class="row-between mb-12">
          <h2 class="card-title">识别详情 #{{ detail.id }}</h2>
          <button class="close" @click="detail = null">×</button>
        </div>
        <div class="detail-body">
          <img :src="detail.image_url" alt="记录图片" />
          <div class="detail-info">
            <div class="row" style="gap: 8px">
              <span class="detail-label">{{ detail.predicted }}</span>
              <span class="tag tag-lime">{{ detail.confidence.toFixed(2) }}%</span>
            </div>
            <p class="muted-line">模型：{{ detail.model_label }}（{{ detail.model_key }}）</p>
            <p class="muted-line">来源：{{ detail.source === 'camera' ? '摄像头拍照' : '本地上传' }} · 耗时 {{ detail.elapsed_ms.toFixed(0) }} ms</p>
            <p class="muted-line">时间：{{ formatTime(detail.created_at) }}</p>
            <p class="muted-line">文件名：{{ detail.filename || '—' }}</p>
          </div>
        </div>
        <h3 class="sub-title">Top-3 概率</h3>
        <ProbBars :items="detail.topk" />
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import EmptyState from '../components/EmptyState.vue'
import ProbBars from '../components/ProbBars.vue'
import { errorText, modelApi, recordApi } from '../api'

const records = ref([])
const models = ref([])
const total = ref(0)
const page = ref(1)
const size = 10
const loading = ref(false)
const error = ref('')
const detail = ref(null)
const fruits = ['桃子', '苹果', '荔枝', '香蕉']

const filters = reactive({ fruit: '', modelKey: '', keyword: '' })
const totalPages = computed(() => Math.max(Math.ceil(total.value / size), 1))

function formatTime(value) {
  if (!value) return '—'
  return String(value).replace('T', ' ').slice(0, 16)
}

async function load() {
  loading.value = true
  error.value = ''
  try {
    const { data } = await recordApi.list({
      page: page.value,
      size,
      fruit: filters.fruit,
      model_key: filters.modelKey,
      keyword: filters.keyword
    })
    records.value = data.items
    total.value = data.total
  } catch (e) {
    error.value = errorText(e)
  } finally {
    loading.value = false
  }
}

function search() {
  page.value = 1
  load()
}

function reset() {
  filters.fruit = ''
  filters.modelKey = ''
  filters.keyword = ''
  search()
}

function go(target) {
  if (target < 1 || target > totalPages.value) return
  page.value = target
  load()
}

async function openDetail(item) {
  try {
    const { data } = await recordApi.detail(item.id)
    detail.value = data
  } catch (e) {
    error.value = errorText(e)
  }
}

async function remove(item) {
  if (!window.confirm(`确定删除「${item.predicted}」这条记录吗？`)) return
  try {
    await recordApi.remove(item.id)
    if (records.value.length === 1 && page.value > 1) page.value -= 1
    await load()
  } catch (e) {
    error.value = errorText(e)
  }
}

onMounted(async () => {
  try {
    const { data } = await modelApi.list()
    models.value = data.items
  } catch (e) {
    models.value = []
  }
  load()
})
</script>

<style scoped>
.page-title { font-size: 27px; letter-spacing: .5px; color: var(--green-deep); }
.page-sub { font-size: 13.5px; color: var(--muted); margin-top: 4px; }
.filters { display: grid; grid-template-columns: 160px 210px minmax(0, 1fr) auto auto; gap: 10px; align-items: center; }
.thumb {
  width: 56px; height: 56px; object-fit: cover; border-radius: 10px; border: 1px solid var(--line);
  cursor: pointer; transition: transform .15s ease;
}
.thumb:hover { transform: scale(1.06); }
.muted { color: var(--muted); font-size: 12.5px; }
.modal-mask {
  position: fixed; inset: 0; background: rgba(16, 24, 18, .45); backdrop-filter: blur(3px);
  display: flex; align-items: center; justify-content: center; z-index: 100; padding: 24px;
}
.modal {
  background: var(--surface); border-radius: var(--radius-lg); padding: 24px;
  width: min(620px, 100%); max-height: 86vh; overflow-y: auto; box-shadow: var(--shadow);
}
.close { font-size: 24px; color: var(--muted); line-height: 1; padding: 0 4px; }
.close:hover { color: var(--ink); }
.detail-body { display: flex; gap: 18px; align-items: center; margin-bottom: 8px; }
.detail-body img { width: 170px; height: 170px; object-fit: cover; border-radius: var(--radius); border: 1px solid var(--line); }
.detail-label { font-size: 26px; font-weight: 700; color: var(--green-deep); }
.muted-line { font-size: 12.8px; color: var(--muted); margin-top: 4px; }
.sub-title { font-size: 13px; color: var(--muted); margin: 18px 0 10px; font-weight: 600; }
@media (max-width: 900px) {
  .filters { grid-template-columns: 1fr 1fr; }
  .filters .input { grid-column: 1 / -1; }
  .detail-body { flex-direction: column; align-items: flex-start; }
}
</style>
