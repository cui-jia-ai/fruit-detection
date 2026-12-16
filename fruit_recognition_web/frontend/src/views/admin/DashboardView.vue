<template>
  <div>
    <div class="grid grid-4 mb-16">
      <StatCard label="注册用户" :value="overview.total_users" unit="人" accent="var(--green)" />
      <StatCard label="累计识别" :value="overview.total_records" unit="次" accent="var(--lime)" />
      <StatCard label="今日识别" :value="overview.today_records" unit="次" accent="var(--orange)" />
      <StatCard label="平均置信度" :value="overview.avg_confidence" unit="%" accent="var(--gold)" />
    </div>

    <div class="split mb-16">
      <section class="card">
        <div class="row-between mb-16">
          <div>
            <h2 class="card-title">近 7 天识别趋势</h2>
            <p class="card-hint">柱高表示当天识别次数</p>
          </div>
          <span class="tag tag-muted">最近 7 天</span>
        </div>
        <div class="trend">
          <div v-for="day in overview.trend" :key="day.date" class="trend-col">
            <span class="trend-value">{{ day.value }}</span>
            <div class="trend-track">
              <div class="trend-bar" :style="{ height: trendHeight(day.value) }"></div>
            </div>
            <span class="trend-date">{{ day.date }}</span>
          </div>
        </div>
      </section>

      <section class="card">
        <h2 class="card-title mb-12">类别分布</h2>
        <div v-if="overview.distribution.length" class="dist">
          <div v-for="item in overview.distribution" :key="item.name" class="dist-row">
            <span class="dist-name">{{ item.name }}</span>
            <div class="bar-track"><div class="bar-fill" :style="{ width: distWidth(item.value) }"></div></div>
            <span class="dist-value">{{ item.value }}</span>
          </div>
        </div>
        <p v-else class="muted-line">暂无识别数据</p>

        <h2 class="card-title mt-24 mb-12">模型使用次数</h2>
        <div v-if="overview.models.length" class="dist">
          <div v-for="item in overview.models" :key="item.name" class="dist-row">
            <span class="dist-name model-name">{{ item.name }}</span>
            <div class="bar-track"><div class="bar-fill lime" :style="{ width: modelWidth(item.value) }"></div></div>
            <span class="dist-value">{{ item.value }}</span>
          </div>
        </div>
        <p v-else class="muted-line">暂无模型使用数据</p>
      </section>
    </div>

    <section class="card">
      <div class="row-between mb-12">
        <h2 class="card-title">最新识别记录</h2>
        <router-link to="/admin/records" class="btn btn-ghost btn-sm">查看全部</router-link>
      </div>
      <table v-if="recent.length" class="table">
        <thead>
          <tr>
            <th>用户</th>
            <th>识别结果</th>
            <th>置信度</th>
            <th>模型</th>
            <th>来源</th>
            <th>时间</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="item in recent" :key="item.id">
            <td>{{ item.username || '—' }}</td>
            <td><strong>{{ item.predicted }}</strong></td>
            <td class="num">{{ item.confidence.toFixed(2) }}%</td>
            <td><span class="tag tag-muted">{{ item.model_label }}</span></td>
            <td>{{ item.source === 'camera' ? '摄像头' : '上传' }}</td>
            <td class="num muted">{{ formatTime(item.created_at) }}</td>
          </tr>
        </tbody>
      </table>
      <p v-else class="muted-line">还没有任何识别记录</p>
    </section>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import StatCard from '../../components/StatCard.vue'
import { adminApi, errorText } from '../../api'

const overview = ref({
  total_users: 0, total_records: 0, today_records: 0, avg_confidence: 0,
  trend: [], distribution: [], models: []
})
const recent = ref([])

function formatTime(value) {
  if (!value) return '—'
  return String(value).replace('T', ' ').slice(5, 16)
}

function distWidth(value) {
  const max = Math.max(...overview.value.distribution.map((i) => i.value), 1)
  return `${Math.max((value / max) * 100, 4)}%`
}
function modelWidth(value) {
  const max = Math.max(...overview.value.models.map((i) => i.value), 1)
  return `${Math.max((value / max) * 100, 4)}%`
}
function trendHeight(value) {
  const max = Math.max(...overview.value.trend.map((i) => i.value), 1)
  return `${Math.max((value / max) * 100, 3)}%`
}

onMounted(async () => {
  try {
    const [overviewRes, recordsRes] = await Promise.all([
      adminApi.overview(),
      adminApi.records({ page: 1, size: 6 })
    ])
    overview.value = overviewRes.data
    recent.value = recordsRes.data.items
  } catch (e) {
    console.error(errorText(e))
  }
})
</script>

<style scoped>
.trend { display: flex; align-items: flex-end; gap: 10px; height: 200px; }
.trend-col { flex: 1; display: flex; flex-direction: column; align-items: center; gap: 6px; height: 100%; }
.trend-value { font-size: 11.5px; color: var(--ink-soft); font-variant-numeric: tabular-nums; }
.trend-track { flex: 1; width: 100%; display: flex; align-items: flex-end; }
.trend-bar {
  width: 100%; border-radius: 8px 8px 4px 4px;
  background: linear-gradient(180deg, var(--lime), var(--green));
  transition: height .5s ease; min-height: 4px;
}
.trend-date { font-size: 11px; color: var(--muted); }
.dist { display: flex; flex-direction: column; gap: 10px; }
.dist-row { display: grid; grid-template-columns: 46px minmax(0, 1fr) 34px; gap: 10px; align-items: center; font-size: 12.5px; }
.dist-name { color: var(--ink-soft); font-weight: 600; }
.model-name { font-size: 11.5px; }
.dist-value { text-align: right; color: var(--muted); }
.bar-fill.lime { background: var(--lime); }
.muted { color: var(--muted); font-size: 12.5px; }
.muted-line { font-size: 12.5px; color: var(--muted); }
</style>
