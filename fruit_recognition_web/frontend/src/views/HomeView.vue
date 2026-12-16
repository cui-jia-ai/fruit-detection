<template>
  <div class="page">
    <!-- Hero -->
    <section class="hero">
      <div class="hero-text">
        <span class="eyebrow">毕业设计 · 深度学习图像分类</span>
        <h1>看一眼<br /><em>就知道是什么水果</em></h1>
        <p class="lead">
          本项目使用 PyTorch 训练了 5 个分类模型（自建 CNN、ResNet18、AlexNet、
          ResNet50 预训练微调、ResNet50 从零训练），对桃子、苹果、荔枝、香蕉四类水果
          进行识别，并提供上传识别、摄像头实时识别、历史记录与管理后台。
        </p>
        <div class="hero-actions">
          <router-link :to="isLoggedIn ? '/recognize' : '/login'" class="btn btn-primary">
            开始识别水果
          </router-link>
          <router-link to="/models" class="btn btn-ghost">查看模型对比</router-link>
        </div>
        <div class="hero-stats">
          <div v-for="item in heroStats" :key="item.label">
            <strong>{{ item.value }}</strong>
            <span>{{ item.label }}</span>
          </div>
        </div>
      </div>

      <div class="hero-fruits">
        <div
          v-for="(fruit, index) in fruits"
          :key="fruit.name"
          class="fruit-tile"
          :style="{ '--tile': fruit.color, animationDelay: `${index * 0.08}s` }"
        >
          <span class="fruit-char">{{ fruit.emoji }}</span>
          <div class="fruit-meta">
            <strong>{{ fruit.name }}</strong>
            <small>{{ fruit.season }}</small>
          </div>
        </div>
      </div>
    </section>

    <!-- 数据概览 -->
    <section class="grid grid-4 mb-16">
      <StatCard label="识别类别" value="4" unit="类" hint="桃子 / 苹果 / 荔枝 / 香蕉" accent="var(--green)" />
      <StatCard label="可选模型" :value="availableModels.length || 5" unit="个" hint="界面可实时切换" accent="var(--lime)" />
      <StatCard label="最佳准确率" :value="bestAccuracy" unit="%" hint="ResNet18 测试集表现" accent="var(--orange)" />
      <StatCard label="训练样本" value="598" unit="张" hint="测试集 152 张，四类均衡" accent="var(--gold)" />
    </section>

    <!-- 支持识别的水果 -->
    <section class="section">
      <div class="section-head">
        <div>
          <h2 class="section-title">支持识别的水果</h2>
          <p class="section-sub">每个类别都有独立的预处理与测试集，逐类准确率可在模型对比页查看</p>
        </div>
        <router-link to="/models" class="btn btn-ghost btn-sm">逐类表现</router-link>
      </div>
      <div class="grid grid-4">
        <article v-for="fruit in fruits" :key="fruit.name" class="card fruit-card">
          <div class="fruit-badge" :style="{ background: fruit.color + '22', color: fruit.color }">
            {{ fruit.emoji }}
          </div>
          <h3>{{ fruit.name }}</h3>
          <p class="desc">{{ fruit.desc }}</p>
          <span class="tag tag-muted">{{ fruit.season }} 上市</span>
        </article>
      </div>
    </section>

    <!-- 模型排行 -->
    <section class="section split">
      <div class="card">
        <div class="row-between mb-16">
          <div>
            <h2 class="section-title">模型准确率排行</h2>
            <p class="section-sub">同一测试集（152 张）下统一评估</p>
          </div>
          <span class="tag tag-lime">真实权重</span>
        </div>

        <div v-if="loadingModels" class="empty">
          <div class="spinner spinner-dark" style="margin: 0 auto 10px"></div>
          正在读取模型信息…
        </div>
        <div v-else class="rank-list">
          <div v-for="(model, index) in rankedModels" :key="model.key" class="rank-row">
            <div class="rank-head">
              <span class="rank-no" :class="{ first: index === 0 }">{{ index + 1 }}</span>
              <span class="rank-name">{{ model.label }}</span>
              <span class="tag tag-muted">{{ model.input_size }}×{{ model.input_size }}</span>
              <span class="spacer"></span>
              <strong class="rank-acc">{{ model.accuracy ? model.accuracy.toFixed(2) : '—' }}%</strong>
            </div>
            <div class="bar-track">
              <div class="rank-bar" :class="{ first: index === 0 }" :style="{ width: (model.accuracy || 0) + '%' }"></div>
            </div>
          </div>
        </div>
      </div>

      <div class="card">
        <h2 class="section-title">项目能力</h2>
        <p class="section-sub">从数据到部署的完整闭环</p>
        <ul class="ability">
          <li v-for="item in abilities" :key="item.title">
            <span class="ability-mark">{{ item.mark }}</span>
            <div>
              <strong>{{ item.title }}</strong>
              <p>{{ item.desc }}</p>
            </div>
          </li>
        </ul>
      </div>
    </section>

    <!-- CTA -->
    <section class="cta">
      <div>
        <h2>现在就上传一张水果图片试试</h2>
        <p>Top-3 概率、推理耗时、所用模型一目了然，每次识别都会自动存入历史记录。</p>
      </div>
      <router-link :to="isLoggedIn ? '/recognize' : '/login'" class="btn btn-lime">
        {{ isLoggedIn ? '进入识别页' : '登录后开始' }}
      </router-link>
    </section>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import StatCard from '../components/StatCard.vue'
import { modelApi } from '../api'
import { useAuth } from '../store/auth'

const { isLoggedIn } = useAuth()

const fruits = ref([])
const models = ref([])
const loadingModels = ref(true)

const abilities = [
  { mark: '01', title: '多模型可切换', desc: '5 个已训练模型随时切换，直观感受不同网络结构的效果差距。' },
  { mark: '02', title: '摄像头实时识别', desc: '浏览器调用摄像头，拍照即识别，适合现场演示。' },
  { mark: '03', title: '识别历史可追溯', desc: '每次识别保存图片、Top-3 概率、模型与耗时，可筛选、可删除。' },
  { mark: '04', title: '管理端数据看板', desc: '管理员可查看全站统计、管理用户与记录。' }
]

const rankedModels = computed(() =>
  [...models.value]
    .filter((m) => m.available && m.accuracy)
    .sort((a, b) => b.accuracy - a.accuracy)
)
const availableModels = computed(() => models.value.filter((m) => m.available))
const bestAccuracy = computed(() => {
  const top = rankedModels.value[0]
  return top ? top.accuracy.toFixed(2) : '96.71'
})

const heroStats = computed(() => [
  { value: availableModels.value.length || 5, label: '个模型' },
  { value: '4', label: '类水果' },
  { value: `${bestAccuracy.value}%`, label: '最高准确率' }
])

onMounted(async () => {
  try {
    const [fruitRes, modelRes] = await Promise.all([modelApi.fruits(), modelApi.list()])
    fruits.value = fruitRes.data.items
    models.value = modelRes.data.items
  } catch (e) {
    fruits.value = [
      { name: '桃子', emoji: '桃', season: '6-8 月', color: '#F3A5A5', desc: '果皮带绒毛、色泽粉嫩。' },
      { name: '苹果', emoji: '苹', season: '9-11 月', color: '#E4572E', desc: '表皮光滑有光泽。' },
      { name: '荔枝', emoji: '荔', season: '5-7 月', color: '#C1440E', desc: '外壳龟裂状纹理。' },
      { name: '香蕉', emoji: '蕉', season: '全年', color: '#E9C46A', desc: '长条弯曲、通体明黄。' }
    ]
  } finally {
    loadingModels.value = false
  }
})
</script>

<style scoped>
.hero {
  display: grid; grid-template-columns: minmax(0, 1.05fr) minmax(0, 0.95fr);
  gap: 32px; align-items: center; margin-bottom: 44px;
}
.eyebrow {
  display: inline-block; padding: 5px 13px; border-radius: 999px;
  background: var(--lime-soft); color: #5c7a1c; font-size: 12px; font-weight: 600; letter-spacing: .5px;
}
.hero h1 {
  font-size: 46px; line-height: 1.18; letter-spacing: 1px; margin: 16px 0 14px;
  color: var(--green-deep);
}
.hero h1 em { font-style: normal; color: var(--green); position: relative; }
.hero h1 em::after {
  content: ''; position: absolute; left: 0; right: 0; bottom: 4px; height: 10px;
  background: var(--lime); opacity: .35; border-radius: 4px; z-index: -1;
}
.lead { color: var(--ink-soft); font-size: 14.5px; line-height: 1.85; max-width: 520px; }
.hero-actions { display: flex; gap: 12px; margin-top: 24px; flex-wrap: wrap; }
.hero-stats { display: flex; gap: 34px; margin-top: 30px; }
.hero-stats strong { display: block; font-size: 24px; color: var(--green-deep); letter-spacing: .5px; }
.hero-stats span { font-size: 12.5px; color: var(--muted); }

.hero-fruits { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; }
.fruit-tile {
  background: var(--surface); border: 1px solid var(--line); border-radius: var(--radius-lg);
  padding: 20px; display: flex; flex-direction: column; gap: 14px;
  box-shadow: var(--shadow-sm); animation: rise .5s ease both;
}
.fruit-tile:nth-child(2) { margin-top: 22px; }
.fruit-tile:nth-child(4) { margin-top: 22px; }
.fruit-char {
  width: 54px; height: 54px; border-radius: 18px; background: var(--tile);
  color: rgba(255, 255, 255, .92); display: flex; align-items: center; justify-content: center;
  font-size: 22px; font-weight: 700; box-shadow: 0 8px 18px rgba(0, 0, 0, .08);
}
.fruit-meta strong { display: block; font-size: 15px; }
.fruit-meta small { color: var(--muted); font-size: 12px; }
@keyframes rise { from { opacity: 0; transform: translateY(14px); } to { opacity: 1; transform: none; } }

.fruit-card { display: flex; flex-direction: column; gap: 10px; }
.fruit-badge {
  width: 46px; height: 46px; border-radius: 14px; display: flex; align-items: center; justify-content: center;
  font-size: 18px; font-weight: 700;
}
.fruit-card h3 { font-size: 16px; }
.fruit-card .desc { font-size: 12.8px; color: var(--muted); line-height: 1.7; flex: 1; }

.rank-list { display: flex; flex-direction: column; gap: 16px; }
.rank-head { display: flex; align-items: center; gap: 8px; margin-bottom: 7px; font-size: 13.5px; }
.rank-no {
  width: 20px; height: 20px; border-radius: 7px; background: #f1efe6; color: var(--muted);
  display: inline-flex; align-items: center; justify-content: center; font-size: 11.5px; font-weight: 700;
}
.rank-no.first { background: var(--green); color: #fff; }
.rank-name { font-weight: 600; }
.rank-acc { font-variant-numeric: tabular-nums; color: var(--green-deep); }
.rank-bar { height: 100%; border-radius: 999px; background: #cfdac8; transition: width .6s ease; }
.rank-bar.first { background: linear-gradient(90deg, var(--green), var(--lime)); }

.ability { list-style: none; display: flex; flex-direction: column; gap: 18px; margin-top: 18px; }
.ability li { display: flex; gap: 14px; }
.ability-mark {
  width: 36px; height: 36px; flex: 0 0 36px; border-radius: 12px; background: var(--green-light);
  color: var(--green); font-size: 12px; font-weight: 700;
  display: flex; align-items: center; justify-content: center;
}
.ability strong { font-size: 14px; }
.ability p { font-size: 12.8px; color: var(--muted); line-height: 1.7; margin-top: 2px; }

.cta {
  margin-top: 8px; border-radius: var(--radius-lg); padding: 34px 36px;
  background: linear-gradient(120deg, var(--green-deep) 0%, var(--green) 100%);
  color: #fff; display: flex; align-items: center; justify-content: space-between; gap: 24px; flex-wrap: wrap;
  box-shadow: 0 18px 40px rgba(23, 57, 42, .22);
}
.cta h2 { font-size: 22px; letter-spacing: .5px; }
.cta p { font-size: 13.5px; color: rgba(255, 255, 255, .78); margin-top: 6px; }

@media (max-width: 1024px) {
  .hero { grid-template-columns: 1fr; }
  .hero h1 { font-size: 36px; }
  .hero-fruits { grid-template-columns: repeat(4, 1fr); }
  .fruit-tile:nth-child(2), .fruit-tile:nth-child(4) { margin-top: 0; }
}
@media (max-width: 720px) {
  .hero-fruits { grid-template-columns: repeat(2, 1fr); }
  .hero h1 { font-size: 29px; }
  .cta { padding: 24px; }
}
</style>
