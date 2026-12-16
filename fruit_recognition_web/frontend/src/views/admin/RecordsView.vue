<template>
  <div>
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
        <input v-model.trim="filters.keyword" class="input" placeholder="搜索用户 / 类别 / 模型" @keyup.enter="search" />
        <button class="btn btn-primary btn-sm" @click="search">查询</button>
        <button class="btn btn-ghost btn-sm" @click="reset">重置</button>
        <span class="spacer"></span>
        <span class="muted">共 {{ total }} 条</span>
      </div>
    </section>

    <section class="card card-flat" style="padding: 8px 18px 18px">
      <div v-if="loading" class="empty">正在加载…</div>
      <EmptyState v-else-if="!records.length" mark="空" text="没有符合条件的记录" />
      <table v-else class="table">
        <thead>
          <tr>
            <th style="width: 66px">图片</th>
            <th>用户</th>
            <th>识别结果</th>
            <th>置信度</th>
            <th>模型</th>
            <th>来源</th>
            <th>耗时</th>
            <th>时间</th>
            <th style="width: 70px">操作</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="item in records" :key="item.id">
            <td><img :src="item.image_url" class="thumb" alt="记录图片" @click="preview = item.image_url" /></td>
            <td>{{ item.username || '—' }}</td>
            <td><strong>{{ item.predicted }}</strong></td>
            <td class="num">{{ item.confidence.toFixed(2) }}%</td>
            <td><span class="tag tag-muted">{{ item.model_label }}</span></td>
            <td>{{ item.source === 'camera' ? '摄像头' : '上传' }}</td>
            <td class="num">{{ item.elapsed_ms.toFixed(0) }} ms</td>
            <td class="num muted">{{ formatTime(item.created_at) }}</td>
            <td><button class="btn btn-danger btn-sm" @click="remove(item)">删除</button></td>
          </tr>
        </tbody>
      </table>

      <div v-if="records.length" class="pager">
        <span>第 {{ page }} / {{ totalPages }} 页</span>
        <button :disabled="page <= 1" @click="go(page - 1)">上一页</button>
        <button :disabled="page >= totalPages" @click="go(page + 1)">下一页</button>
      </div>
    </section>

    <div v-if="preview" class="modal-mask" @click.self="preview = ''">
      <div class="preview-box">
        <img :src="preview" alt="大图预览" />
        <button class="close" @click="preview = ''">×</button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import EmptyState from '../../components/EmptyState.vue'
import { adminApi, errorText, modelApi } from '../../api'

const records = ref([])
const models = ref([])
const total = ref(0)
const page = ref(1)
const size = 10
const loading = ref(false)
const preview = ref('')
const fruits = ['桃子', '苹果', '荔枝', '香蕉']
const filters = reactive({ fruit: '', modelKey: '', keyword: '' })
const totalPages = computed(() => Math.max(Math.ceil(total.value / size), 1))

function formatTime(value) {
  if (!value) return '—'
  return String(value).replace('T', ' ').slice(0, 16)
}

async function load() {
  loading.value = true
  try {
    const { data } = await adminApi.records({
      page: page.value, size,
      fruit: filters.fruit, model_key: filters.modelKey, keyword: filters.keyword
    })
    records.value = data.items
    total.value = data.total
  } catch (e) {
    window.alert(errorText(e))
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

async function remove(item) {
  if (!window.confirm(`确定删除该条记录（${item.predicted}）吗？`)) return
  try {
    await adminApi.removeRecord(item.id)
    if (records.value.length === 1 && page.value > 1) page.value -= 1
    await load()
  } catch (e) {
    window.alert(errorText(e))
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
.filters { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
.filters .select { width: 150px; }
.filters .input { max-width: 230px; }
.muted { color: var(--muted); font-size: 12.5px; }
.thumb { width: 46px; height: 46px; object-fit: cover; border-radius: 8px; border: 1px solid var(--line); cursor: pointer; }
.modal-mask {
  position: fixed; inset: 0; background: rgba(16, 24, 18, .55); z-index: 100;
  display: flex; align-items: center; justify-content: center; padding: 24px;
}
.preview-box { position: relative; max-width: 720px; max-height: 86vh; }
.preview-box img { max-height: 86vh; border-radius: var(--radius); }
.close {
  position: absolute; top: -12px; right: -12px; width: 32px; height: 32px; border-radius: 50%;
  background: #fff; color: var(--ink); font-size: 19px; box-shadow: var(--shadow);
}
</style>
