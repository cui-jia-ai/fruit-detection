<template>
  <footer class="app-footer">
    <div class="inner">
      <div>
        <strong>识果乐园</strong>
        <span class="sep">·</span>
        <span>基于 PyTorch 的桃子 / 苹果 / 荔枝 / 香蕉图像识别系统</span>
      </div>
      <div class="meta">
        <span>5 个模型可切换</span>
        <span class="dot"></span>
        <span>FastAPI + Vue 3</span>
        <span class="dot"></span>
        <span>2026 届毕业设计</span>
      </div>
    </div>
  </footer>
</template>

<style scoped>
.app-footer {
  border-top: 1px solid var(--line);
  background: #fbf9f2;
  margin-top: 40px;
}
.inner {
  max-width: 1180px; margin: 0 auto; padding: 22px 24px;
  display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap;
  font-size: 12.5px; color: var(--muted);
}
strong { color: var(--ink); letter-spacing: .5px; }
.sep { margin: 0 6px; }
.meta { display: flex; align-items: center; gap: 10px; }
.dot { width: 4px; height: 4px; border-radius: 50%; background: #cfd8c8; }
</style>
