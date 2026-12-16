<template>
  <div class="page">
    <div class="mb-16">
      <h1 class="page-title">模型对比</h1>
      <p class="page-sub">
        5 个模型在同一测试集（152 张）上的表现。指标来自训练脚本保存的权重与
        compare_models.py 的统一评估结果。
      </p>
    </div>

    <div v-if="loading" class="card empty">
      <div class="spinner spinner-dark" style="margin: 0 auto 10px"></div>
      正在读取模型指标…
    </div>

    <template v-else>
      <!-- 准确率对比 -->
      <section class="card mb-16">
        <div class="row-between mb-16">
          <div>
            <h2 class="section-title">测试集准确率</h2>
            <p class="section-sub">同一预处理与测试集，横向可比</p>
          </div>
          <span class="tag tag-lime">真实权重评估</span>
        </div>
        <div class="chart">
          <div v-for="model in sortedModels" :key="model.key" class="chart-row">
            <span class="chart-name">{{ model.label }}</span>
            <div class="chart-track">
              <div class="chart-bar" :style="{ width: (model.accuracy || 0) + '%' }">
                <span v-if="model.accuracy">{{ model.accuracy.toFixed(2) }}%</span>
              </div>
            </div>
          </div>
        </div>
      </section>

      <!-- 模型卡片 -->
      <section class="grid grid-3 mb-16">
        <article v-for="model in models" :key="model.key" class="card model-card">
          <div class="row-between">
            <h3>{{ model.label }}</h3>
            <span class="tag" :class="model.available ? 'tag-lime' : 'tag-orange'">
              {{ model.available ? '可用' : '权重缺失' }}
            </span>
          </div>
          <div class="acc-line">
            <strong>{{ model.accuracy ? model.accuracy.toFixed(2) : '—' }}</strong>
            <span>% 准确率</span>
          </div>
          <dl class="meta">
            <div><dt>输入尺寸</dt><dd>{{ model.input_size }} × {{ model.input_size }}</dd></div>
            <div><dt>参数量</dt><dd>{{ formatParams(model.params) }}</dd></div>
            <div><dt>权重体积</dt><dd>{{ model.size_mb ? model.size_mb.toFixed(1) + ' MB' : '—' }}</dd></div>
            <div><dt>单张推理</dt><dd>{{ model.infer_ms ? model.infer_ms.toFixed(1) + ' ms' : '—' }}</dd></div>
            <div><dt>训练轮次</dt><dd>{{ model.epochs || '—' }}</dd></div>
            <div><dt>预训练</dt><dd>{{ model.pretrained ? '是（ImageNet）' : '否（从零）' }}</dd></div>
          </dl>
          <div class="per-class">
            <div v-for="(value, name) in model.per_class" :key="name" class="pc-item">
              <span class="pc-name">{{ name }}</span>
              <div class="bar-track"><div class="bar-fill" :style="{ width: value + '%' }"></div></div>
              <span class="pc-value">{{ value.toFixed(0) }}%</span>
            </div>
          </div>
        </article>
      </section>

      <!-- 结论 -->
      <section class="card">
        <h2 class="section-title">结论与说明</h2>
        <div class="grid grid-2 mt-12">
          <div class="note">
            <h3>预训练微调 vs 从零训练</h3>
            <p>
              同一个 ResNet50 结构，预训练微调 10 轮达到 96.05%，从零训练 20 轮只有 76.97%。
              训练数据仅 598 张，随机初始化的深层网络严重欠拟合，迁移学习带来的提升接近 20 个百分点。
            </p>
          </div>
          <div class="note">
            <h3>模型不是越大越好</h3>
            <p>
              AlexNet 参数量 5700 万、权重 652MB，准确率却只有 85.53%，低于参数量不到一半的
              ResNet18（96.71%）。残差结构与预训练权重比单纯堆参数更有效。
            </p>
          </div>
          <div class="note">
            <h3>自建 CNN 的定位</h3>
            <p>
              自建 CNN 只有 234 万参数、推理 2.7ms，准确率 79.61%，适合作为轻量基线；
              在 CPU 环境下比 ResNet50 快十几倍，可用于对实时性要求高的场景。
            </p>
          </div>
          <div class="note">
            <h3>如何使用这些模型</h3>
            <p>
              识别页的「识别模型」下拉框可以实时切换。默认推荐 ResNet18：准确率最高、
              权重仅 128MB、单张推理约 15ms。
            </p>
          </div>
        </div>
      </section>
    </template>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { errorText, modelApi } from '../api'

const models = ref([])
const loading = ref(true)
const error = ref('')

const sortedModels = computed(() =>
  [...models.value].sort((a, b) => (b.accuracy || 0) - (a.accuracy || 0))
)

function formatParams(value) {
  if (!value) return '—'
  if (value >= 1e6) return `${(value / 1e6).toFixed(2)} M`
  return `${(value / 1e3).toFixed(0)} K`
}

onMounted(async () => {
  try {
    const { data } = await modelApi.list()
    models.value = data.items
  } catch (e) {
    error.value = errorText(e)
  } finally {
    loading.value = false
  }
})
</script>

<style scoped>
.page-title { font-size: 27px; letter-spacing: .5px; color: var(--green-deep); }
.page-sub { font-size: 13.5px; color: var(--muted); margin-top: 4px; max-width: 760px; line-height: 1.8; }
.chart { display: flex; flex-direction: column; gap: 14px; }
.chart-row { display: grid; grid-template-columns: 168px minmax(0, 1fr); gap: 14px; align-items: center; }
.chart-name { font-size: 13px; font-weight: 600; color: var(--ink-soft); }
.chart-track { background: #eeebe0; border-radius: 999px; height: 26px; overflow: hidden; }
.chart-bar {
  height: 100%; border-radius: 999px; background: linear-gradient(90deg, var(--green), var(--lime));
  display: flex; align-items: center; justify-content: flex-end; padding-right: 10px;
  color: #fff; font-size: 11.5px; font-weight: 700; min-width: 60px; transition: width .6s ease;
  font-variant-numeric: tabular-nums;
}
.model-card { display: flex; flex-direction: column; gap: 12px; }
.model-card h3 { font-size: 15.5px; }
.acc-line { display: flex; align-items: baseline; gap: 6px; }
.acc-line strong { font-size: 30px; color: var(--green-deep); letter-spacing: .5px; }
.acc-line span { font-size: 12px; color: var(--muted); }
.meta { display: grid; grid-template-columns: 1fr 1fr; gap: 6px 12px; }
.meta div { display: flex; justify-content: space-between; font-size: 12px; gap: 6px; }
.meta dt { color: var(--muted); }
.meta dd { color: var(--ink-soft); font-weight: 600; text-align: right; }
.per-class { display: flex; flex-direction: column; gap: 6px; border-top: 1px dashed var(--line); padding-top: 12px; }
.pc-item { display: grid; grid-template-columns: 40px minmax(0, 1fr) 40px; gap: 8px; align-items: center; font-size: 11.5px; }
.pc-name { color: var(--muted); }
.pc-value { text-align: right; color: var(--ink-soft); font-variant-numeric: tabular-nums; }
.note h3 { font-size: 14px; margin-bottom: 6px; color: var(--green-deep); }
.note p { font-size: 13px; color: var(--ink-soft); line-height: 1.85; }
@media (max-width: 720px) {
  .chart-row { grid-template-columns: 1fr; gap: 6px; }
}
</style>
