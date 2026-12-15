<script setup lang="ts">
import { onMounted } from 'vue'

onMounted(() => {
  document.title = '404 · J-Chart Atlas'
})
</script>

<template>
  <div class="page not-found-page">
    <div class="not-found-orbit" aria-hidden="true">
      <span class="ring ring-a"></span>
      <span class="ring ring-b"></span>
      <span class="ring ring-c"></span>
      <span class="core"></span>
    </div>
    <div class="container not-found-inner">
      <span class="eyebrow is-hot">404 / OFF THE CHART</span>
      <p class="error-code">404</p>
      <h1 class="display-lg">
        这条轨道<br />
        <span class="cold-text">没有数据。</span>
      </h1>
      <p class="section-lede">
        你访问的页面不在当前图谱里。可能链接有误，也可能它还没有被收进这版种子数据。
      </p>
      <div class="hero-actions">
        <RouterLink to="/" class="btn btn-primary">回到首页</RouterLink>
        <RouterLink to="/charts" class="btn btn-ghost">打开周榜</RouterLink>
        <RouterLink to="/milestones" class="btn btn-ghost">浏览里程碑</RouterLink>
      </div>
      <div class="not-found-links">
        <span>TRY</span>
        <RouterLink to="/methodology">统计口径</RouterLink>
        <RouterLink to="/charts">2026.12.09 周榜</RouterLink>
        <RouterLink to="/milestones">1,050 首里程碑</RouterLink>
      </div>
    </div>
  </div>
</template>

<style scoped>
.not-found-page {
  position: relative;
  display: grid;
  align-items: center;
  min-height: 100vh;
  padding-top: 110px;
  overflow: hidden;
}

.not-found-inner {
  position: relative;
  z-index: 2;
  padding-block: clamp(50px, 8vw, 100px);
}

.error-code {
  margin-top: 26px;
  color: rgba(232, 236, 244, 0.055);
  font-family: var(--font-mono);
  font-size: clamp(100px, 22vw, 280px);
  font-weight: 600;
  letter-spacing: -0.12em;
  line-height: 0.7;
  pointer-events: none;
  user-select: none;
}

.not-found-inner h1 {
  margin-top: -10px;
  max-width: 780px;
}

.not-found-inner .section-lede {
  max-width: 520px;
  margin-top: 26px;
}

.hero-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  margin-top: 30px;
}

.not-found-links {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 16px;
  margin-top: 38px;
  padding-top: 16px;
  border-top: 1px solid var(--line-soft);
  color: var(--chrome-600);
  font-family: var(--font-mono);
  font-size: 8px;
  letter-spacing: 0.08em;
}

.not-found-links span {
  color: var(--chrome-400);
}

.not-found-links a {
  color: var(--chrome-500);
  transition: color var(--motion-fast);
}

.not-found-links a:hover {
  color: var(--cyan);
}

.not-found-orbit {
  position: absolute;
  z-index: 0;
  top: 12%;
  right: -8%;
  width: min(58vw, 720px);
  aspect-ratio: 1;
  opacity: 0.7;
  pointer-events: none;
}

.ring {
  position: absolute;
  top: 50%;
  left: 50%;
  border: 1px solid rgba(232, 236, 244, 0.09);
  border-radius: 50%;
  transform: translate(-50%, -50%);
}

.ring-a {
  width: 100%;
  height: 38%;
  border-color: rgba(53, 230, 255, 0.16);
  transform: translate(-50%, -50%) rotate(-26deg);
}

.ring-b {
  width: 78%;
  height: 30%;
  border-color: rgba(255, 45, 111, 0.14);
  transform: translate(-50%, -50%) rotate(34deg);
}

.ring-c {
  width: 52%;
  height: 52%;
  border-style: dashed;
  border-color: rgba(232, 236, 244, 0.12);
  animation: slow-spin 40s linear infinite;
}

.core {
  position: absolute;
  top: 50%;
  left: 50%;
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--magenta);
  transform: translate(-50%, -50%);
  box-shadow:
    0 0 22px rgba(255, 45, 111, 0.8),
    0 0 70px rgba(255, 45, 111, 0.35);
}

@keyframes slow-spin {
  to {
    transform: translate(-50%, -50%) rotate(360deg);
  }
}

@media (max-width: 700px) {
  .not-found-orbit {
    top: 6%;
    right: -32%;
    width: 92vw;
    opacity: 0.45;
  }

  .error-code {
    margin-top: 38px;
  }

  .not-found-inner h1 {
    margin-top: 0;
  }
}

@media (prefers-reduced-motion: reduce) {
  .ring-c {
    animation: none;
  }
}
</style>