<template>
  <div
    class="dropzone"
    :class="{ dragging, filled }"
    @click="$refs.input.click()"
    @dragover.prevent="dragging = true"
    @dragleave.prevent="dragging = false"
    @drop.prevent="onDrop"
  >
    <input ref="input" type="file" accept="image/*" hidden @change="onPick" />

    <template v-if="preview">
      <img :src="preview" alt="待识别图片" class="preview" />
      <div class="preview-mask">
        <span class="btn btn-ghost btn-sm">重新选择图片</span>
      </div>
    </template>
    <template v-else>
      <div class="drop-mark">+</div>
      <p class="drop-title">把水果图片拖进来，或点击选择</p>
      <p class="drop-hint">支持 JPG / PNG / WEBP，单张不超过 10MB</p>
    </template>
  </div>
</template>

<script setup>
import { ref, watch } from 'vue'

const props = defineProps({
  modelValue: { type: Object, default: null }
})
const emit = defineEmits(['update:modelValue'])

const input = ref(null)
const dragging = ref(false)
const preview = ref('')
const filled = ref(false)

watch(
  () => props.modelValue,
  (file) => {
    filled.value = Boolean(file)
    if (preview.value && !file) {
      URL.revokeObjectURL(preview.value)
      preview.value = ''
    }
  }
)

function accept(file) {
  if (!file) return
  if (!file.type.startsWith('image/')) {
    emit('error', '请选择图片文件')
    return
  }
  if (preview.value) URL.revokeObjectURL(preview.value)
  preview.value = URL.createObjectURL(file)
  emit('update:modelValue', file)
  emit('change', file)
}

function onPick(event) {
  accept(event.target.files?.[0])
  event.target.value = ''
}

function onDrop(event) {
  dragging.value = false
  accept(event.dataTransfer?.files?.[0])
}
</script>

<style scoped>
.dropzone {
  position: relative;
  border: 2px dashed #d5dccb;
  border-radius: var(--radius);
  background: #fcfbf5;
  min-height: 300px;
  display: flex; flex-direction: column; align-items: center; justify-content: center;
  padding: 24px; cursor: pointer; transition: border-color .18s ease, background .18s ease;
  overflow: hidden;
}
.dropzone:hover { border-color: var(--green); background: #f8f9ef; }
.dropzone.dragging { border-color: var(--lime); background: var(--lime-soft); }
.drop-mark {
  width: 54px; height: 54px; border-radius: 50%; background: var(--green-light);
  color: var(--green); font-size: 26px; font-weight: 300;
  display: flex; align-items: center; justify-content: center; margin-bottom: 14px;
}
.drop-title { font-size: 14.5px; font-weight: 600; color: var(--ink); }
.drop-hint { font-size: 12.5px; color: var(--muted); margin-top: 6px; }
.preview { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: contain; background: #141a16; }
.preview-mask {
  position: absolute; inset: auto 0 0 0; padding: 12px; display: flex; justify-content: center;
  background: linear-gradient(180deg, transparent, rgba(0, 0, 0, .45));
}
</style>
