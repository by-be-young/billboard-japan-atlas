<script setup lang="ts">
import { chart, milestones } from '@/lib/data'
import { formatDate } from '@/lib/format'
</script>

<template>
  <footer class="site-footer">
    <div class="container-wide footer-inner">
      <div class="footer-brand">
        <div class="footer-mark" aria-hidden="true">
          <span></span>
        </div>
        <div>
          <strong>J-CHART ATLAS</strong>
          <p>把榜单折叠成一片星系。</p>
        </div>
      </div>

      <div class="footer-columns">
        <div class="footer-column">
          <span class="footer-label">Explore</span>
          <RouterLink to="/charts">周榜 / Charts</RouterLink>
          <RouterLink to="/artists">艺人 / Artists</RouterLink>
          <RouterLink to="/milestones">里程碑 / Milestones</RouterLink>
          <RouterLink to="/methodology">口径 / Method</RouterLink>
        </div>
        <div class="footer-column">
          <span class="footer-label">Source</span>
          <a href="https://www.billboard-japan.com/charts/" target="_blank" rel="noreferrer">
            Billboard JAPAN Charts
          </a>
          <a
            href="https://www.billboard-japan.com/special/detail/5087"
            target="_blank"
            rel="noreferrer"
          >
            ストリーミング1億回突破曲一覧
          </a>
          <a href="https://github.com/by-be-young/billboard-japan-atlas" target="_blank" rel="noreferrer">
            GitHub / Source
          </a>
        </div>
        <div class="footer-column footer-status">
          <span class="footer-label">Status</span>
          <span>CHART {{ formatDate(chart.date) }}</span>
          <span>MILESTONE {{ formatDate(milestones.as_of) }}</span>
          <span>WINDOW / {{ chart.coverage.weeks_in_window }} WEEKS</span>
        </div>
      </div>
    </div>

    <div class="container-wide footer-bottom">
      <p>
        非商业性粉丝项目。Billboard JAPAN 名称、榜单与相关数据版权归其权利人所有；本站展示可复核的事实字段与短引，
        署名 Billboard JAPAN。
      </p>
      <span>Vue 3 · Three.js · Static-first / v0.11.0</span>
    </div>
  </footer>
</template>

<style scoped>
.site-footer {
  position: relative;
  z-index: 2;
  border-top: 1px solid var(--line-soft);
  background:
    linear-gradient(180deg, transparent, var(--panel-2) 30%),
    var(--panel-2);
}

.footer-inner {
  display: flex;
  justify-content: space-between;
  gap: 60px;
  padding-top: 64px;
  padding-bottom: 52px;
}

.footer-brand {
  display: flex;
  gap: 16px;
  align-items: flex-start;
  max-width: 320px;
}

.footer-mark {
  position: relative;
  flex: 0 0 auto;
  width: 42px;
  height: 42px;
  border: 1px solid var(--line-strong);
  border-radius: 50%;
}

.footer-mark::before,
.footer-mark::after {
  content: "";
  position: absolute;
  border-radius: 50%;
}

.footer-mark::before {
  inset: 9px;
  border: 1px solid rgba(53, 230, 255, 0.55);
}

.footer-mark::after {
  top: 50%;
  left: 50%;
  width: 7px;
  height: 7px;
  background: var(--magenta);
  transform: translate(-50%, -50%);
  box-shadow: 0 0 12px rgba(255, 45, 111, 0.8);
}

.footer-brand strong {
  display: block;
  font-family: var(--font-mono);
  font-size: 13px;
  letter-spacing: 0.14em;
}

.footer-brand p {
  margin-top: 8px;
  color: var(--chrome-500);
  font-size: 12px;
  line-height: 1.7;
}

.footer-columns {
  display: grid;
  grid-template-columns: repeat(3, minmax(150px, auto));
  gap: clamp(32px, 5vw, 80px);
}

.footer-column {
  display: flex;
  flex-direction: column;
  gap: 8px;
  color: var(--chrome-400);
  font-size: 11px;
  line-height: 1.5;
}

.footer-label {
  margin-bottom: 6px;
  color: var(--chrome-600);
  font-family: var(--font-mono);
  font-size: 9px;
  letter-spacing: 0.16em;
  text-transform: uppercase;
}

.footer-column a {
  transition: color var(--motion-fast);
}

.footer-column a:hover {
  color: var(--cyan);
}

.footer-status span:not(.footer-label) {
  color: var(--chrome-500);
  font-family: var(--font-mono);
  font-size: 9px;
  letter-spacing: 0.08em;
}

.footer-bottom {
  display: flex;
  justify-content: space-between;
  gap: 32px;
  padding-top: 22px;
  padding-bottom: 30px;
  border-top: 1px solid var(--line-soft);
  color: var(--chrome-600);
  font-size: 10px;
  line-height: 1.7;
}

.footer-bottom p {
  max-width: 820px;
}

.footer-bottom > span {
  flex: 0 0 auto;
  font-family: var(--font-mono);
  font-size: 9px;
  letter-spacing: 0.08em;
}

@media (max-width: 900px) {
  .footer-inner {
    flex-direction: column;
    gap: 40px;
    padding-top: 48px;
  }

  .footer-columns {
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 30px;
  }

  .footer-bottom {
    flex-direction: column;
    gap: 12px;
  }
}

@media (max-width: 520px) {
  .footer-columns {
    grid-template-columns: 1fr;
  }
}
</style>