<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import SongCover from '@/components/SongCover.vue'
import RankSparkline from '@/components/RankSparkline.vue'
import DeltaBadge from '@/components/DeltaBadge.vue'
import { chart } from '@/lib/data'
import { formatDate, formatNumber, isoWeekNumber } from '@/lib/format'

type Filter = 'all' | 'points' | 'new'

const query = ref('')
const filter = ref<Filter>('all')

const filtered = computed(() => {
  const q = query.value.normalize('NFKC').toLowerCase().trim()
  return chart.entries.filter((entry) => {
    if (filter.value === 'points' && entry.points === null) return false
    if (filter.value === 'new' && !entry.is_new) return false
    if (!q) return true
    return `${entry.title} ${entry.artist}`.normalize('NFKC').toLowerCase().includes(q)
  })
})

const filters = computed<Array<{ value: Filter; label: string }>>(() => [
  { value: 'all', label: `全部 ${chart.coverage.entries}` },
  { value: 'points', label: `有点数 ${chart.coverage.points_published}` },
  { value: 'new', label: `新进 ${chart.summary.new}` },
])

const pointsPercent = computed(() => chart.coverage.points_ratio * 100)

const weekNumber = computed(() => isoWeekNumber(chart.date))

onMounted(() => {
  document.title = `Hot 100 · ${chart.date} · J-Chart Atlas`
})
</script>

<template>
  <div class="page charts-page">
    <section class="chart-hero">
      <div class="container">
        <div class="chart-hero-grid">
          <div class="chart-hero-copy">
            <span class="eyebrow is-hot">WEEKLY CHART / JAPAN HOT 100</span>
            <h1 class="display-lg">
              本周<span class="hot-text">100</span><br />
              个位置。
            </h1>
            <p class="section-lede">
              100 首歌进入榜单，只有前 50 名公开综合点数。名次是完整的，点数是局部的；
              我们把这条边界画出来，而不是把空白填成零。
            </p>
            <div class="hero-actions">
              <RouterLink to="/methodology" class="btn btn-ghost">为什么只有 50 组点数</RouterLink>
              <a :href="chart.source" target="_blank" rel="noreferrer" class="link-arrow">
                官方原始页
                <svg viewBox="0 0 24 24" fill="none" aria-hidden="true">
                  <path d="M5 12h13M13 6l6 6-6 6" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" />
                </svg>
              </a>
            </div>
          </div>

          <aside class="chart-date-card panel">
            <span class="eyebrow">PUBLISHED</span>
            <strong class="date-big">{{ formatDate(chart.date) }}</strong>
            <span class="date-sub">第 {{ weekNumber }} 周 · 集计周 · Billboard JAPAN</span>
            <div class="date-rule"></div>
            <div class="date-meta">
              <span><small>ENTRIES</small>{{ chart.coverage.entries }}</span>
              <span><small>POINTS</small>{{ chart.coverage.points_published }}</span>
              <span><small>NEW</small>{{ chart.summary.new }}</span>
              <span><small>WEEKS</small>{{ chart.coverage.weeks_in_window }}</span>
            </div>
            <span class="source-stamp">SOURCE / BILLBOARD JAPAN</span>
          </aside>
        </div>

        <div class="chart-summary">
          <div class="summary-item">
            <span>NEW ENTRIES</span>
            <strong>{{ chart.summary.new }}</strong>
            <small>首新进</small>
          </div>
          <div class="summary-item">
            <span>EXITS</span>
            <strong>{{ chart.summary.exits }}</strong>
            <small>首离开</small>
          </div>
          <div class="summary-item">
            <span>TOP 10 RETENTION</span>
            <strong>{{ chart.summary.top10_retention }}<small>/10</small></strong>
            <small>席留存</small>
          </div>
          <div class="summary-item">
            <span>POINTS COVERAGE</span>
            <strong>{{ chart.coverage.points_published }}<small>/100</small></strong>
            <small>组公开</small>
          </div>
          <div class="coverage-bar">
            <span>0</span>
            <div><i :style="{ width: `${pointsPercent}%` }"></i></div>
            <span>100</span>
          </div>
        </div>
      </div>
    </section>

    <section class="section-tight">
      <div class="container">
        <div class="skyline panel">
          <div class="skyline-head">
            <div>
              <span class="eyebrow">RANK SKYLINE</span>
              <h2>100 个位置的形状</h2>
            </div>
            <div class="skyline-legend">
              <span><i class="is-points"></i> 点数公开</span>
              <span><i class="is-hidden"></i> 点数未公开</span>
            </div>
          </div>
          <div class="skyline-bars" role="img" aria-label="本周 Hot 100 名次结构">
            <RouterLink
              v-for="entry in chart.entries"
              :key="entry.id"
              :to="`/songs/${entry.id}`"
              class="skyline-bar"
              :class="{ 'has-points': entry.points !== null, 'is-top': entry.rank <= 10 }"
              :style="{ height: `${Math.max(5, 100 - entry.rank)}%` }"
              :title="`#${entry.rank} ${entry.title} / ${entry.artist}${entry.points ? ` / ${formatNumber(entry.points)} pts` : ' / points not published'}`"
            ></RouterLink>
          </div>
          <div class="skyline-axis">
            <span>#1</span>
            <span>#50 / points boundary</span>
            <span>#100</span>
          </div>
        </div>
      </div>
    </section>

    <section class="section-tight table-section">
      <div class="container">
        <div class="table-toolbar">
          <div>
            <span class="eyebrow">FULL TABLE / 100 ROWS</span>
            <h2 class="table-title">完整周榜</h2>
          </div>
          <div class="table-controls">
            <label class="search-box">
              <svg viewBox="0 0 24 24" fill="none" aria-hidden="true">
                <circle cx="11" cy="11" r="6.5" stroke="currentColor" stroke-width="1.5" />
                <path d="m16 16 4 4" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" />
              </svg>
              <input v-model="query" type="search" placeholder="筛选曲名 / 歌手" />
            </label>
            <div class="filter-group">
              <button
                v-for="item in filters"
                :key="item.value"
                type="button"
                class="filter-chip"
                :class="{ active: filter === item.value }"
                @click="filter = item.value"
              >
                {{ item.label }}
              </button>
            </div>
          </div>
        </div>

        <div class="table-meta">
          <span>SHOWING {{ filtered.length }} / {{ chart.coverage.entries }}</span>
          <span>51–100 名点数未公开 · 显示 —</span>
        </div>

        <div class="rank-table-wrap panel-flat">
          <div class="rank-table">
            <div class="rank-head">
              <span>RANK</span>
              <span></span>
              <span>SONG / ARTIST</span>
              <span>WEEKS</span>
              <span class="align-right">POINTS</span>
              <span class="align-right">MOVE</span>
              <span>{{ chart.coverage.weeks_in_window }}W TRACE</span>
            </div>
            <RouterLink
              v-for="entry in filtered"
              :key="entry.id"
              :to="`/songs/${entry.id}`"
              class="rank-row"
            >
              <span class="rank-number" :class="{ first: entry.rank === 1 }">
                {{ String(entry.rank).padStart(2, '0') }}
              </span>
              <SongCover :title="entry.title" :artist="entry.artist" size="sm" :rank="entry.rank" />
              <span class="rank-song">
                <strong>{{ entry.title }}</strong>
                <small>{{ entry.artist }}</small>
              </span>
              <span class="rank-weeks">
                <strong>{{ entry.weeks_on_chart ?? '—' }}</strong>
                <small>WKS</small>
              </span>
              <span class="rank-points">
                <strong :class="{ muted: entry.points === null }">{{ formatNumber(entry.points) }}</strong>
                <small>{{ entry.points === null ? 'NOT PUBLISHED' : 'PTS' }}</small>
              </span>
              <DeltaBadge :delta="entry.delta" :is-new="entry.is_new" compact />
              <span class="rank-trace">
                <RankSparkline
                  :values="entry.sparkline"
                  :width="96"
                  :height="26"
                  :color="entry.rank === 1 ? 'var(--magenta)' : 'var(--cyan)'"
                />
              </span>
            </RouterLink>
          </div>
        </div>

        <div v-if="!filtered.length" class="empty-state panel-flat">
          <span>NO MATCH</span>
          <p>没有符合条件的曲目。试试清空搜索，或切换到「全部 100」。</p>
        </div>

        <div class="table-note">
          <span>注：</span>
          <p>
            本页是 {{ chart.date }} 公开周的静态数据；右侧 {{ chart.coverage.weeks_in_window }}W TRACE
            覆盖 {{ chart.coverage.window_from }} → {{ chart.coverage.window_to }} 共
            {{ chart.coverage.weeks_in_window }} 个公开周。名次来自官方 Hot 100 页面；点数仅取前 50 名公开值，
            未公开处保留 <code>null</code>，不插值、不补零。完整口径与周更流程见
            <RouterLink to="/methodology">方法页</RouterLink>。
          </p>
        </div>
      </div>
    </section>
  </div>
</template>

<style scoped>
.charts-page {
  padding-top: 118px;
}

.chart-hero {
  padding-top: clamp(40px, 6vw, 90px);
  padding-bottom: clamp(36px, 5vw, 64px);
}

.chart-hero-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.18fr) minmax(300px, 0.82fr);
  gap: clamp(32px, 6vw, 96px);
  align-items: end;
}

.chart-hero-copy .display-lg {
  margin-top: 20px;
}

.chart-hero-copy .section-lede {
  margin-top: 24px;
}

.hero-actions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 22px;
  margin-top: 30px;
}

.chart-date-card {
  padding: 26px 26px 22px;
}

.chart-date-card .eyebrow {
  margin-bottom: 20px;
}

.date-big {
  display: block;
  color: var(--chrome-100);
  font-family: var(--font-mono);
  font-size: clamp(36px, 4vw, 58px);
  font-weight: 500;
  letter-spacing: -0.07em;
  line-height: 1;
}

.date-sub {
  display: block;
  margin-top: 8px;
  color: var(--chrome-500);
  font-size: 10px;
}

.date-rule {
  height: 1px;
  margin: 22px 0;
  background: linear-gradient(90deg, var(--line-strong), transparent);
}

.date-meta {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 10px;
}

.date-meta span {
  display: flex;
  flex-direction: column;
  gap: 4px;
  color: var(--chrome-100);
  font-family: var(--font-mono);
  font-size: clamp(20px, 2vw, 24px);
  line-height: 1;
}

.date-meta small {
  color: var(--chrome-600);
  font-size: 7px;
  letter-spacing: 0.12em;
}

.source-stamp {
  display: block;
  margin-top: 24px;
  color: var(--chrome-600);
  font-family: var(--font-mono);
  font-size: 7px;
  letter-spacing: 0.12em;
}

.chart-summary {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr)) minmax(160px, 0.8fr);
  gap: 20px;
  align-items: end;
  margin-top: clamp(44px, 6vw, 80px);
  padding-top: 22px;
  border-top: 1px solid var(--line);
}

.summary-item {
  display: flex;
  flex-direction: column;
  gap: 3px;
}

.summary-item > span {
  color: var(--chrome-600);
  font-family: var(--font-mono);
  font-size: 8px;
  letter-spacing: 0.12em;
}

.summary-item > strong {
  color: var(--chrome-100);
  font-family: var(--font-mono);
  font-size: 34px;
  font-weight: 500;
  letter-spacing: -0.06em;
  line-height: 1;
}

.summary-item > strong small {
  color: var(--chrome-600);
  font-size: 11px;
}

.summary-item > small {
  color: var(--chrome-500);
  font-size: 9px;
}

.coverage-bar {
  display: flex;
  align-items: center;
  gap: 8px;
  padding-bottom: 3px;
}

.coverage-bar > span {
  color: var(--chrome-600);
  font-family: var(--font-mono);
  font-size: 8px;
}

.coverage-bar > div {
  flex: 1;
  height: 3px;
  background: rgba(232, 236, 244, 0.08);
}

.coverage-bar i {
  display: block;
  height: 100%;
  background: linear-gradient(90deg, var(--cyan), var(--magenta));
  box-shadow: 0 0 12px rgba(255, 45, 111, 0.4);
}

.skyline {
  padding: clamp(22px, 3vw, 34px);
}

.skyline-head {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 24px;
  margin-bottom: 22px;
}

.skyline-head h2 {
  margin-top: 10px;
  font-family: var(--font-display);
  font-size: clamp(24px, 3vw, 36px);
  font-weight: 700;
  letter-spacing: -0.04em;
}

.skyline-legend {
  display: flex;
  gap: 16px;
  color: var(--chrome-500);
  font-family: var(--font-mono);
  font-size: 8px;
  letter-spacing: 0.06em;
}

.skyline-legend span {
  display: inline-flex;
  align-items: center;
  gap: 6px;
}

.skyline-legend i {
  width: 7px;
  height: 7px;
  border-radius: 1px;
}

.skyline-legend .is-points {
  background: var(--cyan);
  box-shadow: 0 0 8px var(--cyan);
}

.skyline-legend .is-hidden {
  background: #2b3140;
}

.skyline-bars {
  display: flex;
  align-items: flex-end;
  gap: 2px;
  height: 132px;
  padding: 0 2px;
  border-bottom: 1px solid rgba(232, 236, 244, 0.12);
}

.skyline-bar {
  flex: 1;
  min-width: 1px;
  background: #252b38;
  transition:
    background var(--motion-fast),
    filter var(--motion-fast),
    transform var(--motion-fast);
}

.skyline-bar:hover {
  transform: scaleY(1.04);
  transform-origin: bottom;
  filter: brightness(1.8);
}

.skyline-bar.has-points {
  background: linear-gradient(180deg, var(--cyan), rgba(53, 230, 255, 0.2));
}

.skyline-bar.is-top {
  background: linear-gradient(180deg, var(--magenta), rgba(255, 45, 111, 0.2));
}

.skyline-axis {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  margin-top: 8px;
  color: var(--chrome-600);
  font-family: var(--font-mono);
  font-size: 8px;
  letter-spacing: 0.08em;
}

.table-section {
  padding-top: 20px;
}

.table-toolbar {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 28px;
  margin-bottom: 24px;
}

.table-title {
  margin-top: 10px;
  font-family: var(--font-display);
  font-size: clamp(32px, 4vw, 48px);
  font-weight: 800;
  letter-spacing: -0.045em;
}

.table-controls {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
}

.search-box {
  display: flex;
  align-items: center;
  gap: 8px;
  height: 40px;
  padding: 0 12px;
  border: 1px solid var(--line);
  border-radius: 999px;
  background: rgba(232, 236, 244, 0.025);
}

.search-box svg {
  width: 14px;
  height: 14px;
  color: var(--chrome-500);
}

.search-box input {
  width: 170px;
  border: 0;
  outline: 0;
  background: transparent;
  color: var(--chrome-100);
  font-size: 11px;
}

.search-box input::placeholder {
  color: var(--chrome-600);
}

.filter-group {
  display: flex;
  gap: 4px;
  padding: 3px;
  border: 1px solid var(--line);
  border-radius: 999px;
  background: rgba(232, 236, 244, 0.02);
}

.filter-chip {
  min-height: 32px;
  padding: 0 12px;
  border-radius: 999px;
  color: var(--chrome-500);
  font-family: var(--font-mono);
  font-size: 9px;
  letter-spacing: 0.04em;
  transition:
    background var(--motion-fast),
    color var(--motion-fast);
}

.filter-chip:hover {
  color: var(--chrome-100);
}

.filter-chip.active {
  background: rgba(232, 236, 244, 0.1);
  color: var(--chrome-100);
}

.table-meta {
  display: flex;
  justify-content: space-between;
  gap: 20px;
  padding: 0 4px 10px;
  color: var(--chrome-600);
  font-family: var(--font-mono);
  font-size: 8px;
  letter-spacing: 0.08em;
}

.rank-table-wrap {
  overflow: hidden;
}

.rank-head,
.rank-row {
  display: grid;
  grid-template-columns: 54px 42px minmax(0, 1fr) 60px 110px 62px 104px;
  align-items: center;
  gap: 12px;
}

.rank-head {
  position: sticky;
  top: 84px;
  z-index: 5;
  padding: 12px 16px;
  border-bottom: 1px solid var(--line);
  background: rgba(11, 13, 20, 0.92);
  backdrop-filter: blur(16px);
  color: var(--chrome-600);
  font-family: var(--font-mono);
  font-size: 8px;
  letter-spacing: 0.12em;
}

.rank-head .align-right {
  text-align: right;
}

.rank-row {
  min-height: 64px;
  padding: 7px 16px;
  border-bottom: 1px solid var(--line-soft);
  transition: background var(--motion-fast);
}

.rank-row:hover {
  background: rgba(232, 236, 244, 0.03);
}

.rank-number {
  color: var(--chrome-500);
  font-family: var(--font-mono);
  font-size: 18px;
  letter-spacing: -0.05em;
}

.rank-number.first {
  color: var(--magenta-soft);
}

.rank-song {
  display: flex;
  flex-direction: column;
  gap: 1px;
  min-width: 0;
}

.rank-song strong {
  overflow: hidden;
  font-size: 13px;
  font-weight: 500;
  line-height: 1.4;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.rank-song small {
  overflow: hidden;
  color: var(--chrome-500);
  font-size: 10px;
  line-height: 1.3;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.rank-weeks,
.rank-points {
  display: flex;
  flex-direction: column;
  gap: 1px;
}

.rank-weeks strong,
.rank-points strong {
  color: var(--chrome-200);
  font-family: var(--font-mono);
  font-size: 12px;
  font-weight: 500;
  line-height: 1.2;
}

.rank-points {
  align-items: flex-end;
  text-align: right;
}

.rank-points strong.muted {
  color: var(--chrome-600);
}

.rank-weeks small,
.rank-points small {
  color: var(--chrome-600);
  font-family: var(--font-mono);
  font-size: 7px;
  letter-spacing: 0.08em;
}

.rank-trace {
  display: flex;
  justify-content: flex-end;
}

.empty-state {
  padding: 56px 24px;
  text-align: center;
}

.empty-state span {
  color: var(--magenta-soft);
  font-family: var(--font-mono);
  font-size: 9px;
  letter-spacing: 0.18em;
}

.empty-state p {
  margin-top: 10px;
  color: var(--chrome-500);
  font-size: 12px;
}

.table-note {
  display: flex;
  gap: 8px;
  margin-top: 18px;
  padding: 0 4px;
  color: var(--chrome-600);
  font-size: 10px;
  line-height: 1.7;
}

.table-note > span {
  flex: 0 0 auto;
  color: var(--chrome-400);
  font-family: var(--font-mono);
  font-size: 9px;
}

.table-note p {
  max-width: 920px;
}

.table-note code {
  padding: 1px 4px;
  border: 1px solid var(--line-soft);
  border-radius: 3px;
  color: var(--cyan-soft);
  font-family: var(--font-mono);
  font-size: 9px;
}

.table-note a {
  color: var(--cyan);
}

@media (max-width: 1100px) {
  .chart-hero-grid {
    grid-template-columns: 1fr;
  }

  .chart-date-card {
    max-width: 520px;
  }

  .chart-summary {
    grid-template-columns: repeat(4, minmax(0, 1fr));
  }

  .coverage-bar {
    grid-column: 1 / -1;
  }
}

@media (max-width: 900px) {
  .charts-page {
    padding-top: 98px;
  }

  .skyline-head,
  .table-toolbar {
    align-items: flex-start;
    flex-direction: column;
  }

  .rank-head,
  .rank-row {
    grid-template-columns: 46px 38px minmax(0, 1fr) 52px 92px 54px;
  }

  .rank-head span:last-child,
  .rank-row .rank-trace {
    display: none;
  }

  .rank-head {
    top: 72px;
  }
}

@media (max-width: 620px) {
  .chart-summary {
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 18px;
  }

  .date-meta span {
    font-size: 20px;
  }

  .skyline-bars {
    height: 96px;
    gap: 1px;
  }

  .skyline-legend {
    flex-direction: column;
    gap: 6px;
  }

  .table-controls,
  .search-box,
  .search-box input {
    width: 100%;
  }

  .filter-group {
    width: 100%;
  }

  .filter-chip {
    flex: 1;
  }

  .table-meta {
    flex-direction: column;
    gap: 4px;
  }

  .rank-head {
    display: none;
  }

  .rank-row {
    grid-template-columns: 38px 34px minmax(0, 1fr) 54px;
    gap: 8px;
    min-height: 60px;
    padding: 7px 10px;
  }

  .rank-row .rank-weeks,
  .rank-row .delta,
  .rank-row .rank-points {
    display: none;
  }

  .rank-number {
    font-size: 15px;
  }

  .rank-song strong {
    font-size: 12px;
  }
}
</style>