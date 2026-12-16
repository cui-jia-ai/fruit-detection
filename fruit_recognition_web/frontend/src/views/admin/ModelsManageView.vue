<template>
  <div>
    <section class="card mb-16">
      <div class="row-between">
        <div>
          <h2 class="card-title">模型清单</h2>
          <p class="card-hint">权重来自 fruit-detection/models，页面只读展示；切换模型请在识别页操作</p>
        </div>
        <span class="tag tag-lime">{{ availableCount }} / {{ models.length }} 个可用</span>
      </div>
    </section>

    <section class="grid grid-2">
      <article v-for="model in models" :key="model.key" class="card">
        <div class="row-between mb-12">
          <div>
            <h3 class="model-name">{{ model.label }}</h3>
            <p class="card-hint">key：{{ model.key }} · 结构：{{ model.arch }}</p>
          </div>
          <span class="tag" :class="model.available ? 'tag-lime' : 'tag-orange'">
            {{ model.available ? '权重已就绪' : '权重缺失' }}
          </span>
        </div>

        <div class="kpis">
          <div class="kpi">
            <span>测试准确率</span>
            <strong>{{ model.accuracy ? model.accuracy.toFixed(2) + '%' : '—' }}</strong>
          </div>
          <div class="kpi">
            <span>参数量</span>
            <strong>{{ formatParams(model.params) }}</strong>
          </div>
          <div class="kpi">
            <span>权重体积</span>
            <strong>{{ model.size_mb ? model.size_mb.toFixed(1) + ' MB' : '—' }}</strong>
          </div>
          <div class="kpi">
            <span>推理耗时</span>
            <strong>{{ model.infer_ms ? model.infer_ms.toFixed(1) + ' ms' : '—' }}</strong>
          </div>
        </div>

        <div class="per-class">
          <div class="pc-head">
            <span>逐类准确率</span>
            <span>训练 {{ model.epochs || '—' }} 轮 · {{ model.pretrained ? '预训练微调' : '从零训练' }}</span>
          </div>
          <div v-for="(value, name) in model.per_class" :key="name" class="pc-item">
            <span class="pc-name">{{ name }}</span>
            <div class="bar-track"><div class="bar-fill" :style="{ width: value + '%' }"></div></div>
            <span class="pc-value">{{ value.toFixed(0) }}%</span>
          </div>
          <p v-if="!Object.keys(model.per_class || {}).length" class="card-hint">暂无逐类数据（需要先运行 compare_models.py）</p>
        </div>
      </article>
    </section>

    <section class="card mt-16">
      <h2 class="card-title">维护提示</h2>
      <ul class="tips">
        <li>重新训练模型：在 fruit-detection 根目录执行 train_cnn.py，权重会写入 models/。</li>
        <li>更新对比指标：执行 compare_models.py，会重新生成 models_comparison.csv，本页数据随之刷新。</li>
        <li>权重缺失（显示红色标签）时，识别页会自动禁用该模型，不影响其他模型使用。</li>
      </ul>
    </section>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { modelApi } from '../../api'

const models = ref([])

const availableCount = computed(() => models.value.filter((m) => m.available).length)

function formatParams(value) {
  if (!value) return '—'
  return value >= 1e6 ? `${(value / 1e6).toFixed(2)} M` : `${(value / 1e3).toFixed(0)} K`
}

onMounted(async () => {
  const { data } = await modelApi.list()
  models.value = data.items
})
</script>

<style scoped>
.model-name { font-size: 16px; }
.kpis { display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px; }
.kpi {
  background: #fbfaf4; border: 1px solid var(--line); border-radius: var(--radius-sm);
  padding: 10px 12px; display: flex; flex-direction: column; gap: 2px;
}
.kpi span { font-size: 11.5px; color: var(--muted); }
.kpi strong { font-size: 14px; color: var(--green-deep); font-variant-numeric: tabular-nums; }
.per-class { margin-top: 14px; border-top: 1px dashed var(--line); padding-top: 12px; display: flex; flex-direction: column; gap: 7px; }
.pc-head { display: flex; justify-content: space-between; font-size: 11.5px; color: var(--muted); margin-bottom: 2px; }
.pc-item { display: grid; grid-template-columns: 40px minmax(0, 1fr) 40px; gap: 8px; align-items: center; font-size: 11.5px; }
.pc-name { color: var(--muted); }
.pc-value { text-align: right; color: var(--ink-soft); font-variant-numeric: tabular-nums; }
.tips { margin-top: 10px; padding-left: 18px; font-size: 13px; color: var(--ink-soft); line-height: 2; }
@media (max-width: 720px) {
  .kpis { grid-template-columns: repeat(2, 1fr); }
}
</style>
