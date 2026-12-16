<template>
  <div class="empty">
    <div class="empty-mark">{{ mark }}</div>
    <p>{{ text }}</p>
    <slot />
  </div>
</template>

<script setup>
defineProps({
  mark: { type: String, default: '空' },
  text: { type: String, default: '暂无数据' }
})
</script>
