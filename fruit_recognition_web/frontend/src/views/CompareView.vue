<template>
  <div class="page">
    <div class="page-head mb-16">
      <div>
        <h1 class="page-title">水果对比</h1>
        <p class="page-sub">任选两种水果，直观比较营养、食用注意点与挑选技巧。</p>
      </div>
      <span class="tag tag-lime">水果知识库</span>
    </div>

    <section class="card picker-card" aria-label="选择对比水果">
      <div class="picker">
        <label for="left-fruit">第一种水果</label>
        <select id="left-fruit" v-model="leftName" class="fruit-select" :disabled="loading">
          <option v-for="fruit in fruits" :key="fruit.name" :value="fruit.name">{{ fruit.name }}</option>
        </select>
      </div>
      <button type="button" class="btn btn-ghost swap-btn" :disabled="loading || !!error" @click="swapFruits">
        交换
      </button>
      <div class="picker">
        <label for="right-fruit">第二种水果</label>
        <select id="right-fruit" v-model="rightName" class="fruit-select" :disabled="loading">
          <option v-for="fruit in fruits" :key="fruit.name" :value="fruit.name">{{ fruit.name }}</option>
        </select>
      </div>
    </section>

    <div v-if="loading" class="card empty">
      <div class="spinner spinner-dark" style="margin: 0 auto 10px"></div>
      正在读取水果知识库…
    </div>
    <div v-else-if="error" class="card error-state">{{ error }}</div>
    <div v-else-if="sameFruit" class="card same-warning">
      <strong>请选择两种不同的水果</strong>
      <p>换一个选项，就能看到它们在营养和食用方式上的差异。</p>
    </div>

    <template v-else-if="leftFruit && rightFruit">
      <section class="compare-cards mb-16">
        <article
          v-for="fruit in [leftFruit, rightFruit]"
          :key="fruit.name"
          class="card fruit-summary"
          :style="{ borderTopColor: fruit.color }"
        >
          <div class="fruit-title">
            <span class="fruit-badge" :style="{ background: fruit.color + '22', color: fruit.color }">
              {{ fruit.emoji }}
            </span>
            <div class="fruit-name">
              <h2>{{ fruit.name }}</h2>
              <span>{{ fruit.alias }}</span>
            </div>
            <span class="tag tag-muted">{{ fruit.season }} 上市</span>
          </div>
          <p class="desc">{{ fruit.desc }}</p>
          <div class="nutrition-tags">
            <span v-for="item in fruit.nutrition" :key="item" class="tag tag-lime">{{ item }}</span>
          </div>
        </article>
      </section>

      <section class="card compare-table">
        <div class="compare-row compare-head">
          <strong :style="{ color: leftFruit.color }">{{ leftFruit.name }}</strong>
          <span class="compare-label">对比项目</span>
          <strong :style="{ color: rightFruit.color }">{{ rightFruit.name }}</strong>
        </div>

        <div class="compare-row">
          <div class="fruit-cell plain-value">{{ leftFruit.season }}</div>
          <div class="compare-label">应季时间</div>
          <div class="fruit-cell plain-value">{{ rightFruit.season }}</div>
        </div>

        <div class="compare-row">
          <div class="fruit-cell">
            <div class="nutrition-tags">
              <span v-for="item in leftFruit.nutrition" :key="item" class="tag tag-lime">{{ item }}</span>
            </div>
          </div>
          <div class="compare-label">营养标签</div>
          <div class="fruit-cell">
            <div class="nutrition-tags">
              <span v-for="item in rightFruit.nutrition" :key="item" class="tag tag-lime">{{ item }}</span>
            </div>
          </div>
        </div>

        <div class="compare-row">
          <div class="fruit-cell">
            <ul class="compare-list benefits">
              <li v-for="item in leftFruit.benefits" :key="item">{{ item }}</li>
            </ul>
          </div>
          <div class="compare-label">主要优点</div>
          <div class="fruit-cell">
            <ul class="compare-list benefits">
              <li v-for="item in rightFruit.benefits" :key="item">{{ item }}</li>
            </ul>
          </div>
        </div>

        <div class="compare-row">
          <div class="fruit-cell">
            <ul class="compare-list cautions">
              <li v-for="item in leftFruit.cautions" :key="item">{{ item }}</li>
            </ul>
          </div>
          <div class="compare-label">食用注意</div>
          <div class="fruit-cell">
            <ul class="compare-list cautions">
              <li v-for="item in rightFruit.cautions" :key="item">{{ item }}</li>
            </ul>
          </div>
        </div>

        <div class="compare-row">
          <div class="fruit-cell">
            <ul class="compare-list selection">
              <li v-for="item in leftFruit.selection" :key="item">{{ item }}</li>
            </ul>
          </div>
          <div class="compare-label">挑选技巧</div>
          <div class="fruit-cell">
            <ul class="compare-list selection">
              <li v-for="item in rightFruit.selection" :key="item">{{ item }}</li>
            </ul>
          </div>
        </div>
      </section>
    </template>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { errorText, modelApi } from '../api'

const fruits = ref([])
const leftName = ref('')
const rightName = ref('')
const loading = ref(true)
const error = ref('')

const leftFruit = computed(() => fruits.value.find((fruit) => fruit.name === leftName.value))
const rightFruit = computed(() => fruits.value.find((fruit) => fruit.name === rightName.value))
const sameFruit = computed(() => leftName.value && leftName.value === rightName.value)

function swapFruits() {
  const previousLeft = leftName.value
  leftName.value = rightName.value
  rightName.value = previousLeft
}

onMounted(async () => {
  try {
    const { data } = await modelApi.fruits()
    fruits.value = data.items
    if (fruits.value.length >= 2) {
      leftName.value = fruits.value[0].name
      rightName.value = fruits.value[1].name
    }
  } catch (e) {
    error.value = errorText(e)
  } finally {
    loading.value = false
  }
})
</script>

<style scoped>
.page-head { display: flex; align-items: center; justify-content: space-between; gap: 16px; }
.page-title { font-size: 27px; letter-spacing: .5px; color: var(--green-deep); }
.page-sub { font-size: 13.5px; color: var(--muted); margin-top: 4px; line-height: 1.8; }
.picker-card {
  display: grid; grid-template-columns: minmax(0, 1fr) auto minmax(0, 1fr);
  gap: 18px; align-items: end; margin-bottom: 16px;
}
.picker label { display: block; margin-bottom: 7px; font-size: 12.5px; font-weight: 600; color: var(--ink-soft); }
.fruit-select {
  width: 100%; padding: 11px 14px; border: 1px solid var(--line); border-radius: 12px;
  background: #fff; color: var(--ink); font-size: 14px; outline: none; cursor: pointer;
}
.fruit-select:focus { border-color: var(--green); box-shadow: 0 0 0 3px var(--green-light); }
.swap-btn { min-width: 66px; height: 45px; border-radius: 12px; }
.compare-cards { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
.fruit-summary { border-top: 3px solid transparent; }
.fruit-title { display: flex; align-items: center; gap: 12px; }
.fruit-badge {
  width: 50px; height: 50px; flex: 0 0 50px; border-radius: 15px;
  display: flex; align-items: center; justify-content: center; font-size: 19px; font-weight: 700;
}
.fruit-name { flex: 1; }
.fruit-name h2 { font-size: 20px; color: var(--green-deep); }
.fruit-name span { display: block; margin-top: 2px; font-size: 11px; color: var(--muted); text-transform: uppercase; letter-spacing: 1px; }
.desc { min-height: 44px; margin: 14px 0; color: var(--ink-soft); font-size: 13px; line-height: 1.75; }
.nutrition-tags { display: flex; flex-wrap: wrap; gap: 7px; }
.compare-table { padding: 0; overflow: hidden; }
.compare-row { display: grid; grid-template-columns: minmax(0, 1fr) 112px minmax(0, 1fr); }
.compare-row:not(:last-child) { border-bottom: 1px solid var(--line); }
.compare-head { background: #fbfaf5; }
.compare-head > strong { display: flex; align-items: center; justify-content: center; padding: 16px; font-size: 16px; }
.compare-label {
  display: flex; align-items: center; justify-content: center; padding: 18px 10px;
  background: #fbfaf5; border-left: 1px solid var(--line); border-right: 1px solid var(--line);
  color: var(--green-deep); font-size: 12.5px; font-weight: 700; text-align: center;
}
.fruit-cell { padding: 20px; }
.plain-value { display: flex; align-items: center; justify-content: center; color: var(--ink-soft); font-size: 14px; font-weight: 600; }
.compare-list { list-style: none; display: flex; flex-direction: column; gap: 10px; }
.compare-list li { position: relative; padding-left: 15px; color: var(--ink-soft); font-size: 13px; line-height: 1.75; }
.compare-list li::before {
  content: ''; position: absolute; left: 0; top: .72em; width: 6px; height: 6px;
  border-radius: 50%; background: var(--lime);
}
.compare-list.cautions li::before { background: #d98b45; }
.compare-list.selection li::before { background: #9eb44f; }
.error-state, .same-warning { padding: 36px; text-align: center; color: var(--muted); }
.same-warning strong { display: block; margin-bottom: 8px; color: var(--green-deep); font-size: 17px; }
.same-warning p { font-size: 13px; }
@media (max-width: 680px) {
  .page-head { align-items: flex-start; }
  .picker-card { gap: 9px; }
  .swap-btn { min-width: 54px; padding: 0 10px; }
  .compare-cards { grid-template-columns: 1fr; }
  .desc { min-height: 0; }
  .compare-row { grid-template-columns: minmax(0, 1fr) 78px minmax(0, 1fr); }
  .compare-label { padding: 14px 5px; font-size: 11.5px; }
  .fruit-cell { padding: 14px 11px; }
  .compare-list li { font-size: 12px; }
}
</style>
