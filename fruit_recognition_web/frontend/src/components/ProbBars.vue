<template>
  <div class="prob-list">
    <div v-for="(item, index) in items" :key="item.label" class="prob-row">
      <div class="prob-head">
        <span class="prob-name">
          <span class="rank" :class="{ top: index === 0 }">{{ index + 1 }}</span>
          {{ item.label }}
        </span>
        <span class="prob-value">{{ Number(item.probability).toFixed(2) }}%</span>
      </div>
      <div class="bar-track">
        <div
          class="bar-fill"
          :class="{ first: index === 0 }"
          :style="{ width: barWidth(item.probability) }"
        ></div>
      </div>
    </div>
  </div>
</template>

<script setup>
const props = defineProps({
  items: { type: Array, default: () => [] }
})

function barWidth(value) {
  const max = Math.max(...props.items.map((i) => Number(i.probability) || 0), 1)
  return `${Math.max((Number(value) || 0) / max * 100, 2)}%`
}
</script>

<style scoped>
.prob-list { display: flex; flex-direction: column; gap: 12px; }
.prob-row { display: flex; flex-direction: column; gap: 6px; }
.prob-head { display: flex; align-items: center; justify-content: space-between; font-size: 13px; }
.prob-name { display: flex; align-items: center; gap: 8px; color: var(--ink-soft); font-weight: 600; }
.rank {
  width: 18px; height: 18px; border-radius: 6px; background: #f1efe6; color: var(--muted);
  display: inline-flex; align-items: center; justify-content: center; font-size: 11px;
}
.rank.top { background: var(--green); color: #fff; }
.prob-value { font-variant-numeric: tabular-nums; color: var(--ink); font-weight: 700; }
.bar-fill { background: #cbd8cd; }
.bar-fill.first { background: linear-gradient(90deg, var(--green) 0%, var(--lime) 100%); }
</style>
