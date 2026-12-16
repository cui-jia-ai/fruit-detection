<template>
  <div class="stat-card" :style="{ '--accent': accent }">
    <div class="label">{{ label }}</div>
    <div class="value">
      {{ value }}<span v-if="unit" class="unit">{{ unit }}</span>
    </div>
    <div v-if="hint" class="hint">{{ hint }}</div>
  </div>
</template>

<script setup>
defineProps({
  label: { type: String, default: '' },
  value: { type: [String, Number], default: '—' },
  unit: { type: String, default: '' },
  hint: { type: String, default: '' },
  accent: { type: String, default: 'var(--green)' }
})
</script>

<style scoped>
.stat-card {
  background: var(--surface);
  border: 1px solid var(--line);
  border-radius: var(--radius);
  padding: 18px 20px;
  position: relative;
  overflow: hidden;
  box-shadow: var(--shadow-sm);
}
.stat-card::after {
  content: '';
  position: absolute; left: 0; top: 0; bottom: 0; width: 4px;
  background: var(--accent);
}
.label { font-size: 12.5px; color: var(--muted); }
.value {
  font-size: 28px; font-weight: 700; letter-spacing: .5px; margin-top: 4px;
  color: var(--ink); font-variant-numeric: tabular-nums;
}
.unit { font-size: 13px; font-weight: 600; color: var(--muted); margin-left: 3px; }
.hint { font-size: 12px; color: var(--muted); margin-top: 4px; }
</style>
