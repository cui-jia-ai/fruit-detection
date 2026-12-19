<template>
  <div class="page quiz-page">
    <div class="page-head mb-16">
      <div>
        <h1 class="page-title">水果知识小测验</h1>
        <p class="page-sub">每次随机抽取 5 道题，看看你对水果的食用知识了解多少。</p>
      </div>
      <span class="tag tag-lime">无需登录</span>
    </div>

    <section v-if="!finished && currentQuestion" class="card quiz-card">
      <div class="quiz-meta">
        <span>第 {{ currentIndex + 1 }} / {{ questions.length }} 题</span>
        <span>当前答对 {{ score }} 题</span>
      </div>
      <div class="progress-track">
        <div class="progress-bar" :style="{ width: progress + '%' }"></div>
      </div>

      <div class="question-block">
        <span class="question-type">水果知识</span>
        <h2>{{ currentQuestion.question }}</h2>
      </div>

      <div class="options">
        <button
          v-for="(option, index) in currentQuestion.options"
          :key="option"
          type="button"
          class="option"
          :class="optionClass(index)"
          :disabled="selected !== null"
          @click="choose(index)"
        >
          <span class="option-letter">{{ letters[index] }}</span>
          <span>{{ option }}</span>
          <span v-if="selected !== null && index === currentQuestion.answer" class="option-state">正确答案</span>
          <span v-else-if="selected === index" class="option-state">你的选择</span>
        </button>
      </div>

      <div v-if="selected !== null" class="explanation" :class="{ wrong: selected !== currentQuestion.answer }">
        <strong>{{ selected === currentQuestion.answer ? '回答正确' : '回答错误' }}</strong>
        <p>{{ currentQuestion.explanation }}</p>
      </div>

      <div class="quiz-footer">
        <span class="hint">{{ selected === null ? '请选择一个答案' : '答案已锁定，查看解析后继续' }}</span>
        <button type="button" class="btn btn-primary" :disabled="selected === null" @click="next">
          {{ isLast ? '查看成绩' : '下一题' }}
        </button>
      </div>
    </section>

    <section v-else-if="finished" class="card result-card">
      <span class="result-kicker">本轮测验完成</span>
      <div class="score-ring">
        <strong>{{ score }}</strong>
        <span>/ {{ questions.length }} 题</span>
      </div>
      <h2>{{ resultTitle }}</h2>
      <p class="result-message">正确率 {{ resultPercent }}%，{{ resultMessage }}</p>
      <div class="result-actions">
        <button type="button" class="btn btn-primary" @click="startQuiz">再测一次</button>
        <router-link to="/compare" class="btn btn-ghost">去水果对比复习</router-link>
      </div>

      <div class="review">
        <h3>答题回顾</h3>
        <div v-for="(question, index) in questions" :key="question.question" class="review-item">
          <div class="review-head">
            <span>第 {{ index + 1 }} 题</span>
            <strong class="review-status" :class="answers[index] === question.answer ? 'correct' : 'wrong'">
              {{ answers[index] === question.answer ? '回答正确' : '回答错误' }}
            </strong>
          </div>
          <p>{{ question.question }}</p>
          <small>
            正确答案：{{ question.options[question.answer] }}
            <template v-if="answers[index] !== question.answer">
              ；你的选择：{{ question.options[answers[index]] }}
            </template>
          </small>
        </div>
      </div>
    </section>
  </div>
</template>

<script setup>
import { computed, ref } from 'vue'

const letters = ['A', 'B', 'C', 'D']
const questionPool = [
  {
    question: '荔枝性温热且糖分较高，建议一次食用不超过多少颗？',
    options: ['5 颗', '10 颗', '30 颗', '不设限制'],
    answer: 1,
    explanation: '荔枝吃多了容易口干上火，建议一次不超过 10 颗，儿童尤其不要空腹大量食用未成熟荔枝。'
  },
  {
    question: '哪种水果富含钾，有助于维持血压稳定与肌肉正常功能？',
    options: ['苹果', '桃子', '香蕉', '荔枝'],
    answer: 2,
    explanation: '香蕉富含钾元素，但肾功能不全者需要控制钾的摄入量，不宜多吃。'
  },
  {
    question: '吃苹果时，哪个部分不建议吞食？',
    options: ['果皮', '果肉', '果核', '果汁'],
    answer: 2,
    explanation: '苹果核含微量氰苷，不要吞食果核；果皮营养较高，洗净后可以食用。'
  },
  {
    question: '通常哪种状态的香蕉最香甜？',
    options: ['完全青绿', '金黄并带少许褐色小点', '表皮大面积破损', '果肉变黑变软'],
    answer: 1,
    explanation: '表皮金黄、带少许褐色小点的香蕉通常最香甜；果肉变黑变软则不宜再吃。'
  },
  {
    question: '吃桃子前建议搓洗干净或去皮，主要是为了减少什么？',
    options: ['桃毛引起的瘙痒或过敏', '果肉中的维生素', '果皮中的果胶', '桃子的甜味'],
    answer: 0,
    explanation: '桃毛容易引起皮肤瘙痒或过敏，建议搓洗干净或去皮后食用。'
  },
  {
    question: '为什么未熟透的香蕉反而可能加重便秘？',
    options: ['水分太多', '鞣酸较多', '果胶太多', '维生素 C 太多'],
    answer: 1,
    explanation: '未熟透的香蕉鞣酸较多，可能加重便秘；成熟香蕉的膳食纤维与果胶更有助于促进排便。'
  },
  {
    question: '苹果中的哪类成分有助于调节肠道菌群、促进消化？',
    options: ['果胶', '咖啡因', '鞣酸', '辣椒素'],
    answer: 0,
    explanation: '苹果富含果胶，有助于调节肠道菌群、促进消化，同时热量较低、饱腹感较强。'
  },
  {
    question: '挑选桃子时，轻按果皮以哪种手感为佳？',
    options: ['非常坚硬', '软烂凹陷', '有弹性', '完全干瘪'],
    answer: 2,
    explanation: '轻按有弹性的桃子通常成熟度较好；过软说明过熟，过硬则可能尚未熟透。'
  }
]

const questions = ref([])
const answers = ref([])
const currentIndex = ref(0)
const selected = ref(null)
const score = ref(0)
const finished = ref(false)

const currentQuestion = computed(() => questions.value[currentIndex.value] || null)
const isLast = computed(() => currentIndex.value === questions.value.length - 1)
const progress = computed(() => {
  if (finished.value) return 100
  if (!questions.value.length) return 0
  return ((currentIndex.value + (selected.value !== null ? 1 : 0)) / questions.value.length) * 100
})
const resultPercent = computed(() => Math.round((score.value / questions.value.length) * 100))
const resultTitle = computed(() => {
  if (resultPercent.value === 100) return '满分！你是水果小达人'
  if (resultPercent.value >= 60) return '不错，继续加油'
  return '再复习一下吧'
})
const resultMessage = computed(() => {
  if (resultPercent.value === 100) return '这些水果知识你都掌握了。'
  if (resultPercent.value >= 60) return '再回顾一下答错的知识，下次会更好。'
  return '可以去水果对比页复习，再来挑战一次。'
})

function startQuiz() {
  questions.value = [...questionPool].sort(() => Math.random() - 0.5).slice(0, 5)
  answers.value = []
  currentIndex.value = 0
  selected.value = null
  score.value = 0
  finished.value = false
}

function optionClass(index) {
  if (selected.value === null) return ''
  if (index === currentQuestion.value.answer) return 'is-correct'
  if (index === selected.value) return 'is-wrong'
  return 'is-dimmed'
}

function choose(index) {
  if (selected.value !== null) return
  selected.value = index
  answers.value[currentIndex.value] = index
  if (index === currentQuestion.value.answer) score.value += 1
}

function next() {
  if (selected.value === null) return
  if (isLast.value) {
    finished.value = true
    return
  }
  currentIndex.value += 1
  selected.value = null
}

startQuiz()
</script>

<style scoped>
.quiz-page { max-width: 900px; }
.page-head { display: flex; align-items: center; justify-content: space-between; gap: 16px; }
.page-title { font-size: 27px; letter-spacing: .5px; color: var(--green-deep); }
.page-sub { font-size: 13.5px; color: var(--muted); margin-top: 4px; line-height: 1.8; }
.quiz-card { padding: 28px; }
.quiz-meta { display: flex; justify-content: space-between; gap: 12px; color: var(--muted); font-size: 12.5px; font-weight: 600; }
.progress-track { height: 8px; margin-top: 12px; border-radius: 999px; background: #ecefe4; overflow: hidden; }
.progress-bar { height: 100%; border-radius: 999px; background: linear-gradient(90deg, var(--green), var(--lime)); transition: width .25s ease; }
.question-block { margin: 28px 0 20px; }
.question-type { display: inline-block; margin-bottom: 10px; color: #6c852d; font-size: 12px; font-weight: 700; letter-spacing: 1px; }
.question-block h2 { color: var(--green-deep); font-size: 22px; line-height: 1.55; }
.options { display: grid; gap: 12px; }
.option {
  width: 100%; display: flex; align-items: center; gap: 12px; padding: 14px 16px;
  border: 1px solid var(--line); border-radius: 14px; background: #fff; color: var(--ink-soft);
  text-align: left; font-size: 14px; cursor: pointer; transition: border-color .15s ease, background .15s ease, transform .15s ease;
}
.option:hover:not(:disabled) { border-color: var(--green); background: var(--green-light); transform: translateY(-1px); }
.option:disabled { cursor: default; opacity: 1; }
.option-letter {
  width: 30px; height: 30px; flex: 0 0 30px; display: flex; align-items: center; justify-content: center;
  border-radius: 9px; background: #f1f2eb; color: var(--muted); font-size: 12px; font-weight: 700;
}
.option-state { margin-left: auto; font-size: 12px; font-weight: 700; white-space: nowrap; }
.option.is-correct { border-color: #8cab6d; background: #f0f7e9; color: #375923; }
.option.is-correct .option-letter { background: #789d53; color: #fff; }
.option.is-wrong { border-color: #d89a6a; background: #fff4eb; color: #8a4b22; }
.option.is-wrong .option-letter { background: #c97b42; color: #fff; }
.option.is-dimmed { opacity: .55; }
.explanation { margin-top: 18px; padding: 16px 18px; border-left: 3px solid #7f9f52; border-radius: 12px; background: #f2f7eb; }
.explanation.wrong { border-left-color: #d98b45; background: #fff6ee; }
.explanation strong { color: var(--green-deep); font-size: 13.5px; }
.explanation.wrong strong { color: #9a5425; }
.explanation p { margin-top: 5px; color: var(--ink-soft); font-size: 13px; line-height: 1.8; }
.quiz-footer { display: flex; align-items: center; justify-content: space-between; gap: 16px; margin-top: 24px; }
.hint { color: var(--muted); font-size: 12.5px; }
.result-card { padding: 34px; text-align: center; }
.result-kicker { color: #6c852d; font-size: 12px; font-weight: 700; letter-spacing: 1px; }
.score-ring {
  width: 132px; height: 132px; margin: 20px auto; border: 8px solid var(--lime-soft); border-radius: 50%;
  background: var(--green-light); display: flex; flex-direction: column; align-items: center; justify-content: center;
}
.score-ring strong { color: var(--green-deep); font-size: 44px; line-height: 1; }
.score-ring span { margin-top: 6px; color: var(--muted); font-size: 12px; }
.result-card h2 { color: var(--green-deep); font-size: 24px; }
.result-message { margin-top: 8px; color: var(--muted); font-size: 13.5px; }
.result-actions { display: flex; justify-content: center; gap: 12px; flex-wrap: wrap; margin-top: 22px; }
.review { margin-top: 30px; padding-top: 24px; border-top: 1px solid var(--line); text-align: left; }
.review h3 { margin-bottom: 14px; color: var(--green-deep); font-size: 16px; }
.review-item { padding: 14px 16px; border-radius: 12px; background: #fbfaf5; }
.review-item + .review-item { margin-top: 10px; }
.review-head { display: flex; justify-content: space-between; gap: 12px; color: var(--muted); font-size: 12px; }
.review-status.correct { color: #668b3e; }
.review-status.wrong { color: #b5651d; }
.review-item p { margin: 7px 0 5px; color: var(--ink-soft); font-size: 13px; line-height: 1.65; }
.review-item small { color: var(--muted); font-size: 12px; line-height: 1.65; }
@media (max-width: 600px) {
  .quiz-card, .result-card { padding: 20px; }
  .question-block h2 { font-size: 19px; }
  .option { padding: 12px; font-size: 13px; }
  .option-state { display: none; }
  .quiz-footer { align-items: flex-end; }
}
</style>
