<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch, watchEffect } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import SongCover from '@/components/SongCover.vue'
import RankSparkline from '@/components/RankSparkline.vue'
import DeltaBadge from '@/components/DeltaBadge.vue'
import RankBoard from '@/components/RankBoard.vue'
import MoversGrid from '@/components/MoversGrid.vue'
import {
  latestStreamingIndex,
  maxStreamingNewEntries,
  streaming,
  streamingDates,
  streamingRankBoards,
  streamingWeekAt,
  type StreamingWeek,
} from '@/lib/streaming'
import { formatDate, formatNumber, isoWeekNumber } from '@/lib/format'
import type { MoverColumn, MoverItem } from '@/lib/types'

type Filter = 'all' | 'top10' | 'new'

const route = useRoute()
const router = useRouter()

const pulseByDate = new Map(streaming.weekly.map((pulse) => [pulse.date, pulse]))

/** Rail ticks come straight from the compact weekly pulses (no week assembly). */
const railTicks = streamingDates.map((date, index) => {
  const pulse = pulseByDate.get(date)
  if (pulse) return { date, newCount: pulse.new, exits: pulse.exits, retention: pulse.top10_retention }
  const rows = streaming.archive.weeks[index] ?? []
  return {
    date,
    newCount: rows.filter((row) => row[3] === 1).length,
    exits: null as number | null,
    retention: null as number | null,
  }
})

const monthSegments = (() => {
  const segments: Array<{ label: string; span: number; visible: boolean }> = []
  for (const date of streamingDates) {
    const label = date.slice(0, 7).replace('-', '.')
    const last = segments[segments.length - 1]
    if (last && last.label === label) last.span += 1
    else segments.push({ label, span: 1, visible: segments.length % 6 === 0 })
  }
  return segments
})()

function indexFromQuery(raw: unknown): number {
  if (typeof raw !== 'string') return latestStreamingIndex
  const found = streamingDates.indexOf(raw)
  return found >= 0 ? found : latestStreamingIndex
}

/** Local source of truth so the UI switches weeks synchronously; URL hash mirrors it. */
const selectedIndex = ref(indexFromQuery(route.query.week))

watch(
  () => route.query.week,
  (raw) => {
    const target = indexFromQuery(raw)
    if (target !== selectedIndex.value) selectedIndex.value = target
  },
)

const weekIndex = computed(() => selectedIndex.value)
const week = computed<StreamingWeek>(() => streamingWeekAt(weekIndex.value))
const isLatest = computed(() => weekIndex.value === latestStreamingIndex)
const weekNumber = computed(() => isoWeekNumber(week.value.date))
const turnoverPct = computed(() => Math.round((week.value.summary.turnover ?? 0) * 100))

const keyword = ref('')
const filter = ref<Filter>('all')

// ---- bounded table viewport: reset its scroll on week / filter change -----
const tableScroll = ref<HTMLElement | null>(null)

watch([weekIndex, keyword, filter], () => {
  void nextTick(() => {
    if (tableScroll.value) tableScroll.value.scrollTop = 0
  })
})

const filtered = computed(() => {
  const q = keyword.value.normalize('NFKC').toLowerCase().trim()
  return week.value.entries.filter((entry) => {
    if (filter.value === 'top10' && entry.rank > 10) return false
    if (filter.value === 'new' && !entry.is_new) return false
    if (!q) return true
    return `${entry.title} ${entry.artist}`.normalize('NFKC').toLowerCase().includes(q)
  })
})

const filters = computed<Array<{ value: Filter; label: string }>>(() => [
  { value: 'all', label: `全部 ${week.value.entries.length}` },
  { value: 'top10', label: '前十 10' },
  { value: 'new', label: `新进 ${week.value.summary.new ?? 0}` },
])

const retentionPercent = computed(() => (week.value.summary.top10_retention ?? 0) * 10)

/** Official archive page URL for the selected week (selector params = chart Wednesday + 5 days). */
const sourceUrl = computed(() => {
  if (isLatest.value) return streaming.source
  const [year, month, day] = week.value.date.split('-').map(Number)
  const monday = new Date(Date.UTC(year ?? 2025, (month ?? 1) - 1, (day ?? 1) + 5))
  return `${streaming.source_root}&year=${monday.getUTCFullYear()}&month=${monday.getUTCMonth() + 1}&day=${monday.getUTCDate()}`
})

function selectWeek(index: number) {
  const clamped = Math.min(latestStreamingIndex, Math.max(0, index))
  selectedIndex.value = clamped
  const nextQuery = { ...route.query }
  if (clamped === latestStreamingIndex) delete nextQuery.week
  else nextQuery.week = streamingDates[clamped]
  void router.replace({ path: '/streaming', query: nextQuery })
}

function stepWeek(delta: number) {
  selectWeek(weekIndex.value + delta)
}

function tickHeight(item: { newCount: number }): number {
  if (!maxStreamingNewEntries) return 14
  return Math.round(22 + (item.newCount / maxStreamingNewEntries) * 78)
}

// ---- rail auto-centering -------------------------------------------------
const railScroll = ref<HTMLElement | null>(null)
const tickRefs: Array<HTMLButtonElement | null> = []

function registerTick(el: unknown, index: number) {
  tickRefs[index] = el instanceof HTMLButtonElement ? el : null
}

function centerTick(index: number, smooth = true) {
  requestAnimationFrame(() => {
    const box = railScroll.value
    const el = tickRefs[index]
    if (!box || !el) return
    const left = el.offsetLeft - box.clientWidth / 2 + el.offsetWidth / 2
    box.scrollTo({ left: Math.max(0, left), behavior: smooth ? 'smooth' : 'auto' })
  })
}

watch(weekIndex, (index) => centerTick(index))

// ---- keyboard: ← / → switch weeks ---------------------------------------
function onKeydown(event: KeyboardEvent) {
  if (event.metaKey || event.ctrlKey || event.altKey) return
  const target = event.target as HTMLElement | null
  if (target && ['INPUT', 'TEXTAREA', 'SELECT'].includes(target.tagName)) return
  if (event.key === 'ArrowLeft') {
    event.preventDefault()
    stepWeek(-1)
  } else if (event.key === 'ArrowRight') {
    event.preventDefault()
    stepWeek(1)
  }
}

onMounted(() => {
  window.addEventListener('keydown', onKeydown)
  centerTick(weekIndex.value, false)
})

onBeforeUnmount(() => {
  window.removeEventListener('keydown', onKeydown)
})

watchEffect(() => {
  document.title = `Streaming Songs · ${week.value.date} · J-Chart Atlas`
})

// ---- cross-sectional comparison & leaderboards ---------------------------

const weekMood = computed(() => {
  let up = 0
  let down = 0
  let flat = 0
  let fresh = 0
  for (const entry of week.value.entries) {
    if (entry.is_new) fresh += 1
    else if (entry.delta !== null && entry.delta > 0) up += 1
    else if (entry.delta !== null && entry.delta < 0) down += 1
    else flat += 1
  }
  return { up, down, flat, fresh }
})

const moverColumns = computed<MoverColumn[]>(() => {
  const entries = week.value.entries
  const limited = <T,>(items: T[], count = 5) => items.slice(0, count)

  const gainers = limited(
    [...entries]
      .filter((entry) => entry.delta !== null && entry.delta > 0)
      .sort((a, b) => (b.delta as number) - (a.delta as number) || a.rank - b.rank),
  ).map<MoverItem>((entry) => ({
    id: entry.id,
    title: entry.title,
    artist: entry.artist,
    badge: `+${entry.delta}`,
    meta: `#${entry.rank}`,
  }))

  const fallers = limited(
    [...entries]
      .filter((entry) => entry.delta !== null && entry.delta < 0)
      .sort((a, b) => (a.delta as number) - (b.delta as number) || a.rank - b.rank),
  ).map<MoverItem>((entry) => ({
    id: entry.id,
    title: entry.title,
    artist: entry.artist,
    badge: `${entry.delta}`,
    meta: `#${entry.rank}`,
  }))

  const newEntries = limited(
    [...entries].filter((entry) => entry.is_new).sort((a, b) => a.rank - b.rank),
  ).map<MoverItem>((entry) => ({
    id: entry.id,
    title: entry.title,
    artist: entry.artist,
    badge: 'NEW',
    meta: `#${entry.rank}`,
  }))

  const previous = weekIndex.value > 0 ? streamingWeekAt(weekIndex.value - 1) : null
  const exits: MoverItem[] = []
  if (previous) {
    const currentIds = new Set(entries.map((entry) => entry.id))
    for (const entry of previous.entries) {
      if (currentIds.has(entry.id)) continue
      exits.push({
        id: entry.id,
        title: entry.title,
        artist: entry.artist,
        badge: `#${entry.rank}`,
        meta: '上期在榜',
      })
      if (exits.length >= 5) break
    }
  }

  const longest = limited(
    [...entries]
      .filter((entry) => entry.weeks_on_chart !== null)
      .sort((a, b) => (b.weeks_on_chart as number) - (a.weeks_on_chart as number) || a.rank - b.rank),
  ).map<MoverItem>((entry) => ({
    id: entry.id,
    title: entry.title,
    artist: entry.artist,
    badge: `${entry.weeks_on_chart} WKS`,
    meta: `#${entry.rank}`,
  }))

  return [
    { key: 'gainers', label: '最大升幅', en: 'GAINERS', tone: 'up', items: gainers },
    { key: 'fallers', label: '最大跌幅', en: 'FALLERS', tone: 'down', items: fallers },
    { key: 'new', label: '最高新进', en: 'NEW ENTRIES', tone: 'new', items: newEntries },
    { key: 'exits', label: '离开榜单', en: 'EXITS', tone: 'out', items: exits },
    { key: 'longest', label: '最久在榜', en: 'LONGEST RUN', tone: 'hold', items: longest },
  ]
})
</script>

<template>
  <div class="page streaming-page">
    <section class="chart-hero">
      <div class="container">
        <div class="chart-hero-grid">
          <div class="chart-hero-copy">
            <span class="eyebrow">WEEKLY CHART / TOP STREAMING SONGS</span>
            <h1 class="display-lg">
              <template v-if="isLatest">本周 <span class="cold-text">Streaming Songs</span></template>
              <template v-else>归档周 · 第 {{ weekNumber }} 周 <span class="cold-text">Streaming Songs</span></template>
            </h1>
            <p class="section-lede">
              Billboard JAPAN Top Streaming Songs 周榜：每首歌的名次、上期排位、新进标记、官方 chart-in 与窗口轨迹，在
              {{ streaming.coverage.weeks_in_window }} 周归档间自由切换。
            </p>
            <div class="hero-actions">
              <RouterLink to="/methodology" class="btn btn-ghost">统计口径</RouterLink>
              <a :href="sourceUrl" target="_blank" rel="noreferrer" class="link-arrow">
                官方原始页
                <svg viewBox="0 0 24 24" fill="none" aria-hidden="true">
                  <path d="M5 12h13M13 6l6 6-6 6" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" />
                </svg>
              </a>
            </div>
          </div>

          <aside class="chart-date-card panel">
            <div class="date-card-top">
              <span class="eyebrow">{{ isLatest ? 'PUBLISHED' : 'ARCHIVE WEEK' }}</span>
              <div class="week-nav">
                <button
                  type="button"
                  class="week-step"
                  :disabled="weekIndex === 0"
                  aria-label="上一周"
                  @click="stepWeek(-1)"
                >
                  ←
                </button>
                <button
                  type="button"
                  class="week-step"
                  :disabled="isLatest"
                  aria-label="下一周"
                  @click="stepWeek(1)"
                >
                  →
                </button>
              </div>
            </div>
            <strong :key="week.date" class="date-big">{{ formatDate(week.date) }}</strong>
            <div class="date-sub-row">
              <span class="date-sub">第 {{ weekNumber }} 周 · 集计周 · Billboard JAPAN</span>
              <button v-if="!isLatest" type="button" class="latest-reset" @click="selectWeek(latestStreamingIndex)">
                回到最新 ↩
              </button>
            </div>
            <div class="date-rule"></div>
            <div class="date-meta">
              <span><small>ENTRIES</small>{{ week.entries.length }}</span>
              <span><small>NEW</small>{{ week.summary.new ?? '—' }}</span>
              <span><small>TOP 10</small>{{ week.summary.top10_retention ?? '—' }}</span>
              <span><small>WEEKS</small>{{ streamingDates.length }}</span>
            </div>
            <span class="source-stamp">SOURCE / BILLBOARD JAPAN</span>
          </aside>
        </div>

        <div :key="week.date" class="chart-summary">
          <div class="summary-item">
            <span>NEW ENTRIES</span>
            <strong>{{ week.summary.new ?? '—' }}</strong>
            <small>首新进</small>
          </div>
          <div class="summary-item">
            <span>EXITS</span>
            <strong>{{ week.summary.exits ?? '—' }}</strong>
            <small>首离开</small>
          </div>
          <div class="summary-item">
            <span>TOP 10 RETENTION</span>
            <strong v-if="week.summary.top10_retention !== null">
              {{ week.summary.top10_retention }}<small>/10</small>
            </strong>
            <strong v-else>—</strong>
            <small>席留存</small>
          </div>
          <div class="summary-item">
            <span>TURNOVER</span>
            <strong>{{ turnoverPct }}<small>%</small></strong>
            <small>百席换手率</small>
          </div>
          <div class="coverage-bar">
            <span>0</span>
            <div><i :style="{ width: `${retentionPercent}%` }"></i></div>
            <span>10</span>
          </div>
        </div>

        <div class="week-rail panel-flat">
          <div class="rail-head">
            <span class="eyebrow">WEEK ARCHIVE / {{ streamingDates.length }} WEEKS</span>
            <span class="rail-count"><b>{{ week.date }}</b> · {{ weekIndex + 1 }} / {{ streamingDates.length }}</span>
          </div>
          <div ref="railScroll" class="rail-scroll">
            <div class="rail-inner">
              <div class="rail-ticks">
                <button
                  v-for="(item, i) in railTicks"
                  :key="item.date"
                  :ref="(el) => registerTick(el, i)"
                  type="button"
                  class="rail-tick"
                  :class="{ active: i === weekIndex, empty: item.exits === null && item.newCount === 0, latest: i === latestStreamingIndex }"
                  :style="{ height: `${tickHeight(item)}%` }"
                  :title="`${item.date} · 新进 ${item.newCount}${item.exits !== null ? ` · 离开 ${item.exits}` : ''}`"
                  :aria-label="`切换到 ${item.date}`"
                  :aria-pressed="i === weekIndex"
                  @click="selectWeek(i)"
                ></button>
              </div>
              <div class="rail-months">
                <span
                  v-for="segment in monthSegments"
                  :key="segment.label"
                  :style="{ flexGrow: segment.span, flexBasis: 0 }"
                >
                  {{ segment.visible ? segment.label : '' }}
                </span>
              </div>
            </div>
          </div>
          <div class="rail-foot">
            <span>柱高 = 当周新进曲数 · 青色标记 = 最新周</span>
            <span class="rail-hint">← → 键盘切换 · 点任意柱跳到该周</span>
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
              <h2>{{ week.date }} · 名次轮廓</h2>
            </div>
            <div class="skyline-legend">
              <span><i class="is-top"></i> TOP 10</span>
              <span><i class="is-points"></i> TOP 100</span>
            </div>
          </div>
          <div :key="week.date" class="skyline-bars" role="img" :aria-label="`${week.date} Streaming Songs 名次结构`">
            <RouterLink
              v-for="entry in week.entries"
              :key="entry.id"
              :to="`/songs/${entry.id}`"
              class="skyline-bar"
              :class="{ 'has-points': entry.rank > 10, 'is-top': entry.rank <= 10 }"
              :style="{ height: `${Math.max(5, 100 - entry.rank)}%` }"
              :title="`#${entry.rank} ${entry.title} / ${entry.artist} / 在榜 ${entry.weeks_on_chart ?? '—'} 周`"
            ></RouterLink>
          </div>
          <div class="skyline-axis">
            <span>#1</span>
            <span>#50</span>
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
              <input v-model="keyword" type="search" placeholder="筛选曲名 / 歌手" />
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
          <span>{{ week.date }} · SHOWING {{ filtered.length }} / {{ week.entries.length }}</span>
        </div>

        <div ref="tableScroll" class="rank-table-wrap panel-flat">
          <div :key="week.date" class="rank-table">
            <div class="rank-head">
              <span>RANK</span>
              <span></span>
              <span>SONG / ARTIST</span>
              <span>PEAK</span>
              <span class="align-right">WEEKS</span>
              <span class="align-right">MOVE</span>
              <span>{{ streaming.coverage.weeks_in_window }}W TRACE</span>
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
              <span class="rank-peak">
                <strong :class="{ first: entry.peak === 1 }">#{{ entry.peak }}</strong>
                <small>{{ entry.top10_weeks }}W TOP10</small>
              </span>
              <span class="rank-weeks">
                <strong>{{ entry.weeks_on_chart ?? '—' }}</strong>
                <small>WKS</small>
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
          <span>EMPTY RESULT</span>
          <p>调整筛选条件，或清空搜索后浏览完整榜单。</p>
        </div>

        <div class="table-note">
          <span>注：</span>
          <p>
            本页显示 {{ week.date }}（窗口第 {{ weekIndex + 1 }} / {{ streamingDates.length }} 周）的 Streaming Songs 周榜，名次、上期排位、NEW
            标记与 WKS（官方 chart-in 累计周数）均取自官方该周页面；PEAK 为该曲在
            {{ streaming.coverage.window_from }} → {{ streaming.coverage.window_to }} 归档窗口内的最高名次，{{ streaming.coverage.weeks_in_window }}W TRACE
            覆盖同一窗口的全部公开周。完整口径与周更流程见
            <RouterLink to="/methodology">方法页</RouterLink>。
          </p>
        </div>
      </div>
    </section>

    <section class="section-tight compare-section">
      <div class="container">
        <div class="compare-head">
          <div>
            <span class="eyebrow">CROSS-SECTION / WEEKLY MOVERS + ALL-TIME</span>
            <h2 class="table-title">横向对比<span class="cold-text">与排行</span></h2>
          </div>
          <p class="compare-lede">
            {{ week.date }} 当周的升幅、跌幅、新进、离榜与最久在榜；再拉远到 {{ streaming.coverage.weeks_in_window }} 周窗口，
            按冠军周数、在榜周数、最长连续、TOP 10 / TOP 3 周数与回榜次数横向对照。
          </p>
        </div>

        <div class="compare-panel panel">
          <div class="compare-panel-head">
            <div>
              <span class="eyebrow">WEEK MOVERS / {{ week.date }}</span>
              <h3>本周之最</h3>
            </div>
            <div class="mood-row" aria-label="本周名次升降分布">
              <span class="mood is-up">↑ {{ weekMood.up }} 上升</span>
              <span class="mood is-down">↓ {{ weekMood.down }} 下降</span>
              <span class="mood is-flat">→ {{ weekMood.flat }} 持平</span>
              <span class="mood is-new">✦ {{ weekMood.fresh }} 新进</span>
            </div>
          </div>
          <MoversGrid :columns="moverColumns" />
        </div>

        <div class="compare-panel panel">
          <div class="compare-panel-head">
            <div>
              <span class="eyebrow">ALL-TIME BOARDS / {{ streaming.coverage.weeks_in_window }}W WINDOW</span>
              <h3>流媒历史总榜</h3>
            </div>
            <span class="compare-note">按歌曲聚合 · 切换维度查看不同排行</span>
          </div>
          <RankBoard :tabs="streamingRankBoards" />
        </div>
      </div>
    </section>

    <section class="section-tight streaming-foot">
      <div class="container">
        <div class="foot-strip panel-flat">
          <div>
            <span class="eyebrow">ARCHIVE FACTS</span>
            <p>
              {{ streaming.coverage.window_from }} → {{ streaming.coverage.window_to }} 共
              {{ streaming.coverage.weeks_in_window }} 周 · {{ formatNumber(streaming.coverage.songs) }} 首上榜曲目 ·
              每周 100 行完整收录
            </p>
          </div>
          <RouterLink to="/charts" class="link-arrow">
            浏览 Hot 100 周榜
            <svg viewBox="0 0 24 24" fill="none" aria-hidden="true">
              <path d="M5 12h13M13 6l6 6-6 6" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" />
            </svg>
          </RouterLink>
        </div>
      </div>
    </section>
  </div>
</template>

<style scoped>
.streaming-page {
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

.chart-date-card .date-card-top .eyebrow {
  margin-bottom: 0;
}

.date-card-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 18px;
}

.week-nav {
  display: flex;
  gap: 6px;
}

.week-step {
  width: 30px;
  height: 30px;
  border: 1px solid var(--line-strong);
  border-radius: 999px;
  background: var(--panel-2);
  color: var(--chrome-200);
  font-family: var(--font-mono);
  font-size: 12px;
  line-height: 1;
  cursor: pointer;
  transition:
    background var(--motion-fast),
    color var(--motion-fast),
    border-color var(--motion-fast),
    opacity var(--motion-fast);
}

.week-step:hover:not(:disabled) {
  border-color: var(--line-strong);
  background: var(--hover);
  color: var(--chrome-100);
}

.week-step:disabled {
  opacity: 0.28;
  cursor: default;
}

.date-big {
  display: block;
  color: var(--chrome-100);
  font-family: var(--font-mono);
  font-size: clamp(36px, 4vw, 58px);
  font-weight: 500;
  letter-spacing: -0.07em;
  line-height: 1;
  animation: dateIn 0.32s var(--ease-out, ease) both;
}

.date-sub-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  margin-top: 8px;
}

.date-sub {
  display: block;
  color: var(--chrome-500);
  font-size: 10px;
}

.latest-reset {
  flex: 0 0 auto;
  padding: 0;
  border: 0;
  background: none;
  color: var(--magenta-soft);
  font-family: var(--font-mono);
  font-size: 9px;
  letter-spacing: 0.06em;
  cursor: pointer;
  transition: color var(--motion-fast);
}

.latest-reset:hover {
  color: var(--chrome-100);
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
  animation: fadeIn 0.35s ease both;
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
  background: var(--track);
}

.coverage-bar i {
  display: block;
  height: 100%;
  background: linear-gradient(90deg, var(--cyan), var(--magenta));
  box-shadow: 0 0 12px rgba(255, 45, 111, 0.4);
  transition: width 0.4s ease;
}

/* ---- week archive rail ------------------------------------------------ */
.week-rail {
  margin-top: clamp(26px, 3vw, 38px);
  padding: 16px 22px 12px;
  animation: fadeIn 0.4s ease both;
}

.rail-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  margin-bottom: 10px;
}

.rail-count {
  color: var(--chrome-500);
  font-family: var(--font-mono);
  font-size: 9px;
  letter-spacing: 0.08em;
}

.rail-count b {
  color: var(--chrome-100);
  font-weight: 500;
}

.rail-scroll {
  overflow-x: auto;
  overflow-y: hidden;
  padding-bottom: 4px;
  scrollbar-width: thin;
  scrollbar-color: var(--thumb) transparent;
}

.rail-scroll::-webkit-scrollbar {
  height: 4px;
}

.rail-scroll::-webkit-scrollbar-thumb {
  border-radius: 999px;
  background: var(--thumb);
}

.rail-inner {
  position: relative;
  min-width: 1040px;
}

.rail-ticks {
  display: flex;
  align-items: flex-end;
  gap: 2px;
  height: 54px;
  padding: 0 1px;
  border-bottom: 1px solid var(--line-soft);
}

.rail-tick {
  flex: 1 1 0;
  min-width: 2px;
  padding: 0;
  border: 0;
  border-radius: 2px 2px 0 0;
  background: var(--chip);
  cursor: pointer;
  transition:
    background var(--motion-fast),
    transform var(--motion-fast),
    box-shadow var(--motion-fast);
}

.rail-tick:hover {
  background: var(--cyan-soft);
  transform: scaleY(1.06);
  transform-origin: bottom;
}

.rail-tick.empty {
  background: var(--track);
}

.rail-tick.latest:not(.active) {
  background: rgba(53, 230, 255, 0.6);
}

.rail-tick.active {
  background: linear-gradient(180deg, var(--magenta), rgba(255, 45, 111, 0.35));
  box-shadow: 0 0 14px rgba(255, 45, 111, 0.45);
}

.rail-months {
  display: flex;
  margin-top: 6px;
  overflow: hidden;
  color: var(--chrome-600);
  font-family: var(--font-mono);
  font-size: 8px;
  letter-spacing: 0.06em;
  white-space: nowrap;
}

.rail-months span {
  min-width: 0;
  overflow: hidden;
}

.rail-foot {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  margin-top: 8px;
  color: var(--chrome-600);
  font-family: var(--font-mono);
  font-size: 8px;
  letter-spacing: 0.06em;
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

.skyline-legend .is-top {
  background: var(--magenta);
  box-shadow: 0 0 8px var(--magenta);
}

.skyline-bars {
  display: flex;
  align-items: flex-end;
  gap: 2px;
  height: 132px;
  padding: 0 2px;
  border-bottom: 1px solid var(--line-soft);
  animation: skylineIn 0.42s var(--ease-out, ease) both;
}

.skyline-bar {
  flex: 1;
  min-width: 1px;
  background: var(--track);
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
  background: var(--panel-2);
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
  background: var(--panel-2);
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
  background: var(--chip);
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
  /* Bounded viewport: the 100-row table scrolls inside the panel and the
     column header sticks to the top of this scroll container. */
  max-height: clamp(420px, 72vh, 760px);
  overflow-y: auto;
  overflow-x: clip;
  overscroll-behavior: contain;
  scrollbar-gutter: stable;
}

.rank-table-wrap::-webkit-scrollbar {
  width: 8px;
}

.rank-table-wrap::-webkit-scrollbar-thumb {
  border: 2px solid transparent;
  border-radius: 999px;
  background: var(--thumb);
  background-clip: padding-box;
}

.rank-table-wrap::-webkit-scrollbar-track {
  background: transparent;
}

.rank-table {
  animation: fadeIn 0.36s ease both;
}

.rank-head,
.rank-row {
  display: grid;
  grid-template-columns: 54px 42px minmax(0, 1fr) 88px 62px 62px 104px;
  align-items: center;
  gap: 12px;
}

.rank-head {
  position: sticky;
  top: 0;
  z-index: 5;
  padding: 12px 16px;
  border-bottom: 1px solid var(--line);
  background: var(--panel-solid);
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
  background: var(--hover);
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

.rank-peak,
.rank-weeks {
  display: flex;
  flex-direction: column;
  gap: 1px;
}

.rank-peak strong,
.rank-weeks strong {
  color: var(--chrome-200);
  font-family: var(--font-mono);
  font-size: 12px;
  font-weight: 500;
  line-height: 1.2;
}

.rank-peak strong.first {
  color: var(--magenta-soft);
}

.rank-weeks {
  align-items: flex-end;
  text-align: right;
}

.rank-peak small,
.rank-weeks small {
  color: var(--chrome-600);
  font-family: var(--font-mono);
  font-size: 7px;
  letter-spacing: 0.08em;
  white-space: nowrap;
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

.table-note a {
  color: var(--cyan);
}

.streaming-foot {
  padding-top: 8px;
  padding-bottom: clamp(48px, 6vw, 88px);
}

.compare-section {
  padding-top: 10px;
}

.compare-head {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 28px;
  margin-bottom: 24px;
}

.compare-lede {
  max-width: 560px;
  color: var(--chrome-500);
  font-size: 11px;
  line-height: 1.8;
}

.compare-panel {
  padding: clamp(18px, 2.4vw, 28px);
  margin-top: 18px;
}

.compare-panel-head {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 18px;
  margin-bottom: 16px;
}

.compare-panel-head h3 {
  margin-top: 8px;
  font-family: var(--font-display);
  font-size: clamp(20px, 2.4vw, 28px);
  font-weight: 700;
  letter-spacing: -0.03em;
}

.compare-note {
  color: var(--chrome-600);
  font-family: var(--font-mono);
  font-size: 8px;
  letter-spacing: 0.04em;
}

.mood-row {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.mood {
  padding: 4px 10px;
  border: 1px solid var(--line-soft);
  border-radius: 999px;
  font-family: var(--font-mono);
  font-size: 8px;
  letter-spacing: 0.04em;
  white-space: nowrap;
}

.mood.is-up {
  color: var(--magenta-soft);
}

.mood.is-down {
  color: var(--cyan-soft);
}

.mood.is-flat {
  color: var(--chrome-500);
}

.mood.is-new {
  color: var(--mint);
}

.foot-strip {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 24px;
  padding: 22px 26px;
}

.foot-strip p {
  margin-top: 8px;
  color: var(--chrome-400);
  font-size: 11px;
  line-height: 1.7;
}

@keyframes dateIn {
  from {
    opacity: 0;
    transform: translateY(6px);
  }
  to {
    opacity: 1;
    transform: none;
  }
}

@keyframes fadeIn {
  from {
    opacity: 0;
  }
  to {
    opacity: 1;
  }
}

@keyframes skylineIn {
  from {
    opacity: 0.3;
    transform: scaleY(0.9);
    transform-origin: bottom;
  }
  to {
    opacity: 1;
    transform: none;
  }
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
  .streaming-page {
    padding-top: 98px;
  }

  .skyline-head,
  .table-toolbar,
  .compare-head,
  .compare-panel-head {
    align-items: flex-start;
    flex-direction: column;
  }

  .rank-head,
  .rank-row {
    grid-template-columns: 46px 38px minmax(0, 1fr) 78px 52px 54px;
  }

  .rank-head span:last-child,
  .rank-row .rank-trace {
    display: none;
  }

  .rank-head span:nth-child(5),
  .rank-row .rank-weeks {
    display: none;
  }

  .rail-hint {
    display: none;
  }

  .foot-strip {
    flex-direction: column;
    align-items: flex-start;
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

  .week-rail {
    padding: 14px 14px 10px;
  }

  .rail-head {
    flex-direction: column;
    align-items: flex-start;
    gap: 4px;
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
    grid-template-columns: 38px 34px minmax(0, 1fr) 56px;
    gap: 8px;
    min-height: 60px;
    padding: 7px 10px;
  }

  .rank-row .rank-peak,
  .rank-row .rank-weeks,
  .rank-row .delta {
    display: none;
  }

  .rank-number {
    font-size: 15px;
  }

  .rank-song strong {
    font-size: 12px;
  }
}

@media (prefers-reduced-motion: reduce) {
  .date-big,
  .chart-summary,
  .week-rail,
  .skyline-bars,
  .rank-table {
    animation: none;
  }

  .rail-tick,
  .coverage-bar i {
    transition: none;
  }
}
</style>