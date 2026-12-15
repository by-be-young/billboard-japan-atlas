<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import SectionHeading from '@/components/SectionHeading.vue'
import MilestoneLadderScene from '@/components/MilestoneLadderScene.vue'
import MilestoneLadderList from '@/components/MilestoneLadderList.vue'
import { milestones, regimeMeta } from '@/lib/data'
import { formatDate, formatNumber } from '@/lib/format'
import type { FeaturedMilestone } from '@/lib/types'

type ThresholdFilter = 'all' | '1' | '2' | '3plus'
type RegimeId = 'S1' | 'S2' | 'S3'

const router = useRouter()
const thresholdFilter = ref<ThresholdFilter>('all')
const selected = ref<FeaturedMilestone | null>(
  milestones.featured.find((event) => event.title === 'アイドル') ?? milestones.featured[0] ?? null,
)
const hovered = ref<FeaturedMilestone | null>(null)
const statusQuery = ref('')
const statusThreshold = ref('all')
const statusPage = ref(1)
const pageSize = 18

const thresholdFilters: Array<{ value: ThresholdFilter; label: string }> = [
  { value: 'all', label: 'すべて' },
  { value: '1', label: '1億' },
  { value: '2', label: '2億' },
  { value: '3plus', label: '3億+' },
]

const visibleEvents = computed(() =>
  milestones.featured.filter((event) => {
    if (thresholdFilter.value === 'all') return true
    if (thresholdFilter.value === '3plus') return event.threshold >= 3
    return event.threshold === Number(thresholdFilter.value)
  }),
)

const displayEvent = computed(() => hovered.value ?? selected.value)

const groups = computed(() => {
  const order: RegimeId[] = ['S1', 'S2', 'S3']
  return order
    .map((id) => ({
      id,
      meta: regimeMeta[id],
      events: visibleEvents.value
        .filter((event) => event.regime === id)
        .sort((a, b) => a.weeks - b.weeks),
    }))
    .filter((group) => group.events.length > 0)
})

const maxCount = computed(() =>
  Math.max(...milestones.summary.distribution.map((item) => item.count), 1),
)

const filteredStatus = computed(() => {
  const q = statusQuery.value.normalize('NFKC').toLowerCase().trim()
  return milestones.status.filter((item) => {
    if (statusThreshold.value !== 'all' && item.highest !== Number(statusThreshold.value)) {
      return false
    }
    if (!q) return true
    return `${item.title} ${item.artist}`.normalize('NFKC').toLowerCase().includes(q)
  })
})

const statusPageCount = computed(() => Math.max(1, Math.ceil(filteredStatus.value.length / pageSize)))
const pagedStatus = computed(() => {
  const start = (statusPage.value - 1) * pageSize
  return filteredStatus.value.slice(start, start + pageSize)
})

watch([statusQuery, statusThreshold], () => {
  statusPage.value = 1
})

watch(visibleEvents, (events) => {
  if (!selected.value || !events.some((event) => event.song_id === selected.value?.song_id)) {
    selected.value = events[0] ?? null
  }
})

onMounted(() => {
  document.title = '流媒体里程碑 · J-Chart Atlas'
})

function openStatus(id: string) {
  router.push(`/songs/${id}`)
}

function barWidth(count: number) {
  return Math.max(2, Math.sqrt(count / maxCount.value) * 100)
}
</script>

<template>
  <div class="page milestones-page">
    <section class="milestone-hero">
      <div class="container">
        <div class="milestone-hero-grid">
          <div>
            <span class="eyebrow is-hot">STREAMING MILESTONES / 1億→13億</span>
            <h1 class="display-lg">
              1,050 首歌，<br />
              越过<span class="hot-text">1 億</span>。
            </h1>
            <p class="section-lede">
              官方专题页只告诉我们「到过几亿」，不告诉我们「什么时候到」。这里把两种事实分开：
              已核实的突破事件，和只证明最高档位的状态。
            </p>
          </div>
          <div class="milestone-hero-stats">
            <div>
              <span>MILESTONE SONGS</span>
              <strong>{{ formatNumber(milestones.summary.songs) }}</strong>
            </div>
            <div>
              <span>ARTISTS</span>
              <strong>{{ formatNumber(milestones.summary.artists) }}</strong>
            </div>
            <div>
              <span>HIGHEST</span>
              <strong>{{ milestones.summary.max_threshold }}<small>億</small></strong>
            </div>
            <div>
              <span>AS OF</span>
              <strong class="is-date">{{ formatDate(milestones.as_of) }}</strong>
            </div>
          </div>
        </div>
      </div>
    </section>

    <section class="scene-section">
      <div class="container">
        <div class="scene-panel panel">
          <div class="scene-topbar">
            <div>
              <span class="eyebrow">3D LADDER / SPATIAL INDEX</span>
              <h2>把「第几周」立起来</h2>
            </div>
            <div class="scene-filters">
              <button
                v-for="item in thresholdFilters"
                :key="item.value"
                type="button"
                class="filter-chip"
                :class="{ active: thresholdFilter === item.value }"
                @click="thresholdFilter = item.value"
              >
                {{ item.label }}
              </button>
            </div>
          </div>

          <div class="scene-wrap">
            <MilestoneLadderScene
              :events="visibleEvents"
              @select="selected = $event"
              @hover="hovered = $event"
            />

            <div class="scene-overlay">
              <template v-if="displayEvent">
                <div class="overlay-top">
                  <span class="overlay-threshold">{{ displayEvent.label }}</span>
                  <span class="badge">{{ displayEvent.regime }}</span>
                </div>
                <h3>{{ displayEvent.title }}</h3>
                <p class="overlay-artist">{{ displayEvent.artist }}</p>
                <div class="overlay-weeks">
                  <strong>{{ displayEvent.weeks }}</strong>
                  <span>週<br /><small>TO MILESTONE</small></span>
                </div>
                <p class="overlay-quote">「{{ displayEvent.official_text }}」</p>
                <div class="overlay-foot">
                  <span>{{ formatDate(displayEvent.date) }}</span>
                  <div class="overlay-links">
                    <a :href="displayEvent.source" target="_blank" rel="noreferrer">原文 ↗</a>
                    <RouterLink :to="`/songs/${displayEvent.song_id}`" class="link-arrow">
                      单曲档案
                      <svg viewBox="0 0 24 24" fill="none" aria-hidden="true">
                        <path d="M5 12h13M13 6l6 6-6 6" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" />
                      </svg>
                    </RouterLink>
                  </div>
                </div>
              </template>
              <template v-else>
                <span class="eyebrow">NO STEP SELECTED</span>
                <p>当前筛选下没有可展示的官方周数样本。</p>
              </template>
            </div>
          </div>

          <div class="scene-footnote">
            <span>3D 仅作空间索引，x 轴为周数、y 轴为阈值、z 轴为年份。</span>
            <span>跨 S1 / S2 / S3 不构成速度排名。</span>
          </div>
        </div>
      </div>
    </section>

    <section class="section-tight">
      <div class="container">
        <SectionHeading
          index="01"
          eyebrow="OFFICIAL WEEKS / GROUPED BY REGIME"
          tone="hot"
        >
          <template #title>
            同一口径，<br />
            才谈<span class="hot-text">速度</span>。
          </template>
          <template #description>
            官方文章明确写「チャートインN週目」的样本，按统计 regime 分组。组内按周数升序；组与组之间不做排名。
          </template>
        </SectionHeading>

        <div class="regime-groups">
          <article v-for="group in groups" :key="group.id" class="regime-group">
            <header class="regime-head">
              <div>
                <span class="regime-id">{{ group.id }}</span>
                <h3>{{ group.meta.label }}</h3>
              </div>
              <span>{{ group.meta.scope }}</span>
            </header>
            <p class="regime-note">{{ group.meta.note }} 组内按官方明示周数排序。</p>
            <MilestoneLadderList :events="group.events" />
          </article>
        </div>
      </div>
    </section>

    <section class="section distribution-section">
      <div class="container distribution-grid">
        <div>
          <span class="eyebrow is-hot">DISTRIBUTION / HIGHEST THRESHOLD</span>
          <h2 class="section-title">
            大多数歌，<br />
            停在<span class="amber-text">第一档</span>。
          </h2>
          <p class="section-lede">
            676 首歌最高只到 1 億，181 首到 2 億；越往上，样本越薄。条形长度使用平方根比例，
            数字是实际曲数——否则 1 億的 676 会把 13 億的 1 压成一条看不见的线。
          </p>
          <div class="distribution-source">
            <span>SOURCE</span>
            <a :href="milestones.source" target="_blank" rel="noreferrer">Billboard JAPAN 专题页 ↗</a>
            <span>AS OF {{ formatDate(milestones.as_of) }}</span>
          </div>
        </div>
        <div class="distribution-chart">
          <div
            v-for="item in milestones.summary.distribution"
            :key="item.threshold"
            class="distribution-row"
          >
            <span class="dist-label">{{ item.label }}</span>
            <span class="dist-bar"><i :style="{ width: `${barWidth(item.count)}%` }"></i></span>
            <strong>{{ formatNumber(item.count) }}</strong>
          </div>
        </div>
      </div>
    </section>

    <section class="section-tight status-section">
      <div class="container">
        <div class="status-heading">
          <div>
            <span class="eyebrow">STATUS INDEX / 1,050 SONGS</span>
            <h2 class="section-title">全量索引</h2>
            <p class="section-lede">
              专题页的每一首歌都在这里。点击进入单曲页；没有轨迹数据的曲目会显示「轨迹待接入」，而不是伪造一条线。
            </p>
          </div>
          <div class="status-controls">
            <label class="status-search">
              <svg viewBox="0 0 24 24" fill="none" aria-hidden="true">
                <circle cx="11" cy="11" r="6.5" stroke="currentColor" stroke-width="1.5" />
                <path d="m16 16 4 4" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" />
              </svg>
              <input v-model="statusQuery" type="search" placeholder="搜索 1,050 首曲目 / 艺人" />
            </label>
            <select v-model="statusThreshold" class="status-select" aria-label="按最高里程碑筛选">
              <option value="all">全部档位</option>
              <option v-for="item in milestones.summary.distribution" :key="item.threshold" :value="String(item.threshold)">
                {{ item.label }} · {{ item.count }}
              </option>
            </select>
          </div>
        </div>

        <div class="status-meta">
          <span>{{ formatNumber(filteredStatus.length) }} RESULTS</span>
          <span>PAGE {{ statusPage }} / {{ statusPageCount }}</span>
        </div>

        <div class="status-table panel-flat">
          <div class="status-row status-row-head">
            <span>SONG</span>
            <span>ARTIST</span>
            <span>HIGHEST</span>
            <span>DATA</span>
            <span></span>
          </div>
          <button
            v-for="item in pagedStatus"
            :key="item.id"
            type="button"
            class="status-row"
            @click="openStatus(item.id)"
          >
            <span class="status-song">
              <strong>{{ item.title }}</strong>
              <small v-if="item.featured">官方周数样本</small>
              <small v-else>状态索引</small>
            </span>
            <span class="status-artist">{{ item.artist }}</span>
            <span class="status-threshold">{{ item.label }}</span>
            <span class="status-data">
              <span v-if="item.in_seed_chart" class="badge badge-cold">本周在榜</span>
              <span v-else class="status-dim">—</span>
            </span>
            <svg class="status-arrow" viewBox="0 0 24 24" fill="none" aria-hidden="true">
              <path d="M5 12h13M13 6l6 6-6 6" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" />
            </svg>
          </button>
        </div>

        <div v-if="!filteredStatus.length" class="status-empty">
          没有匹配的曲目。试试更短的曲名，或切换档位。
        </div>

        <div class="status-pager">
          <button type="button" :disabled="statusPage <= 1" @click="statusPage -= 1">← PREV</button>
          <span>{{ statusPage }} / {{ statusPageCount }}</span>
          <button type="button" :disabled="statusPage >= statusPageCount" @click="statusPage += 1">NEXT →</button>
        </div>
      </div>
    </section>
  </div>
</template>

<style scoped>
.milestones-page {
  padding-top: 112px;
}

.milestone-hero {
  padding-top: clamp(34px, 5vw, 72px);
  padding-bottom: clamp(36px, 5vw, 68px);
}

.milestone-hero-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.18fr) minmax(320px, 0.82fr);
  gap: clamp(30px, 6vw, 96px);
  align-items: end;
}

.milestone-hero .display-lg {
  margin-top: 20px;
}

.milestone-hero .section-lede {
  margin-top: 24px;
}

.milestone-hero-stats {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 0;
  border-top: 1px solid var(--line);
  border-left: 1px solid var(--line);
}

.milestone-hero-stats > div {
  display: flex;
  flex-direction: column;
  gap: 5px;
  padding: 18px 20px;
  border-right: 1px solid var(--line);
  border-bottom: 1px solid var(--line);
}

.milestone-hero-stats span {
  color: var(--chrome-600);
  font-family: var(--font-mono);
  font-size: 8px;
  letter-spacing: 0.12em;
}

.milestone-hero-stats strong {
  color: var(--chrome-100);
  font-family: var(--font-mono);
  font-size: clamp(28px, 3.2vw, 44px);
  font-weight: 500;
  letter-spacing: -0.07em;
  line-height: 1;
}

.milestone-hero-stats strong small {
  color: var(--chrome-500);
  font-size: 11px;
}

.milestone-hero-stats .is-date {
  color: var(--chrome-300, var(--chrome-200));
  font-size: 17px;
  letter-spacing: -0.02em;
}

.scene-section {
  padding-bottom: clamp(48px, 7vw, 60px);
}

.scene-panel {
  padding: 0;
  overflow: hidden;
}

.scene-topbar {
  position: relative;
  z-index: 4;
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 24px;
  padding: 22px 26px;
  border-bottom: 1px solid var(--line-soft);
}

.scene-topbar h2 {
  margin-top: 10px;
  font-family: var(--font-display);
  font-size: clamp(24px, 3vw, 38px);
  font-weight: 700;
  letter-spacing: -0.04em;
}

.scene-filters {
  display: flex;
  gap: 4px;
  padding: 3px;
  border: 1px solid var(--line);
  border-radius: 999px;
  background: rgba(232, 236, 244, 0.02);
}

.filter-chip {
  min-height: 30px;
  padding: 0 11px;
  border-radius: 999px;
  color: var(--chrome-500);
  font-family: var(--font-mono);
  font-size: 9px;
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

.scene-wrap {
  position: relative;
  height: clamp(480px, 52vw, 620px);
}

.scene-overlay {
  position: absolute;
  z-index: 4;
  bottom: 22px;
  left: 22px;
  width: min(300px, calc(100% - 44px));
  padding: 18px;
  border: 1px solid rgba(232, 236, 244, 0.14);
  border-radius: 12px;
  background: rgba(7, 9, 16, 0.82);
  backdrop-filter: blur(14px);
  box-shadow: 0 18px 50px rgba(0, 0, 0, 0.3);
  pointer-events: auto;
}

.overlay-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
}

.overlay-threshold {
  color: var(--amber);
  font-family: var(--font-mono);
  font-size: 13px;
  font-weight: 600;
  letter-spacing: 0.04em;
}

.scene-overlay h3 {
  margin-top: 12px;
  font-family: var(--font-display);
  font-size: 25px;
  font-weight: 700;
  letter-spacing: -0.04em;
  line-height: 1.1;
}

.overlay-artist {
  margin-top: 4px;
  color: var(--chrome-500);
  font-size: 10px;
}

.overlay-weeks {
  display: flex;
  align-items: baseline;
  gap: 7px;
  margin-top: 16px;
}

.overlay-weeks strong {
  color: var(--chrome-100);
  font-family: var(--font-mono);
  font-size: 50px;
  font-weight: 500;
  letter-spacing: -0.08em;
  line-height: 0.8;
}

.overlay-weeks > span {
  color: var(--chrome-400);
  font-size: 11px;
  line-height: 1.2;
}

.overlay-weeks small {
  color: var(--chrome-600);
  font-family: var(--font-mono);
  font-size: 6px;
  letter-spacing: 0.1em;
}

.overlay-quote {
  margin-top: 14px;
  color: var(--chrome-500);
  font-size: 9px;
  line-height: 1.6;
}

.overlay-foot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  margin-top: 14px;
  padding-top: 12px;
  border-top: 1px solid var(--line-soft);
  color: var(--chrome-600);
  font-family: var(--font-mono);
  font-size: 8px;
}

.overlay-links {
  display: flex;
  align-items: center;
  gap: 10px;
}

.overlay-links > a {
  color: var(--chrome-500);
  font-size: 8px;
}

.overlay-links > a:hover {
  color: var(--cyan);
}

.overlay-foot .link-arrow {
  font-size: 8px;
}

.scene-footnote {
  display: flex;
  justify-content: space-between;
  gap: 20px;
  padding: 10px 26px;
  border-top: 1px solid var(--line-soft);
  color: var(--chrome-600);
  font-family: var(--font-mono);
  font-size: 8px;
  letter-spacing: 0.05em;
}

.regime-groups {
  display: grid;
  gap: 26px;
}

.regime-group {
  padding-top: 18px;
  border-top: 1px solid var(--line);
}

.regime-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 24px;
}

.regime-head > div {
  display: flex;
  align-items: baseline;
  gap: 12px;
}

.regime-id {
  color: var(--magenta-soft);
  font-family: var(--font-mono);
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 0.06em;
}

.regime-head h3 {
  font-family: var(--font-display);
  font-size: clamp(22px, 2.6vw, 32px);
  font-weight: 700;
  letter-spacing: -0.04em;
}

.regime-head > span {
  color: var(--chrome-500);
  font-family: var(--font-mono);
  font-size: 9px;
  letter-spacing: 0.08em;
}

.regime-note {
  margin: 8px 0 12px;
  color: var(--chrome-600);
  font-size: 10px;
  line-height: 1.6;
}

.distribution-section {
  border-top: 1px solid var(--line-soft);
  border-bottom: 1px solid var(--line-soft);
  background:
    radial-gradient(50% 90% at 90% 30%, rgba(255, 179, 71, 0.055), transparent 70%),
    rgba(7, 9, 16, 0.4);
}

.distribution-grid {
  display: grid;
  grid-template-columns: 0.85fr 1.15fr;
  gap: clamp(36px, 7vw, 120px);
  align-items: start;
}

.distribution-grid .section-title {
  margin-top: 20px;
}

.amber-text {
  color: var(--amber);
}

.distribution-grid .section-lede {
  margin-top: 22px;
  font-size: 13px;
}

.distribution-source {
  display: flex;
  flex-wrap: wrap;
  gap: 14px;
  margin-top: 28px;
  color: var(--chrome-600);
  font-family: var(--font-mono);
  font-size: 8px;
  letter-spacing: 0.06em;
}

.distribution-source span:first-child {
  color: var(--chrome-400);
}

.distribution-source a {
  color: var(--cyan);
}

.distribution-chart {
  display: flex;
  flex-direction: column;
  gap: 7px;
}

.distribution-row {
  display: grid;
  grid-template-columns: 44px minmax(0, 1fr) 48px;
  align-items: center;
  gap: 12px;
}

.dist-label {
  color: var(--chrome-400);
  font-family: var(--font-mono);
  font-size: 9px;
}

.dist-bar {
  height: 15px;
  background: rgba(232, 236, 244, 0.055);
  overflow: hidden;
}

.dist-bar i {
  display: block;
  height: 100%;
  background: linear-gradient(90deg, rgba(255, 179, 71, 0.4), var(--amber));
  box-shadow: 0 0 12px rgba(255, 179, 71, 0.18);
}

.distribution-row strong {
  color: var(--chrome-200);
  font-family: var(--font-mono);
  font-size: 11px;
  font-weight: 500;
  text-align: right;
}

.status-section {
  padding-top: clamp(52px, 7vw, 88px);
}

.status-heading {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 32px;
  margin-bottom: 26px;
}

.status-heading .section-title {
  margin-top: 12px;
  font-size: clamp(32px, 4vw, 52px);
}

.status-heading .section-lede {
  margin-top: 16px;
  font-size: 13px;
}

.status-controls {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}

.status-search {
  display: flex;
  align-items: center;
  gap: 8px;
  height: 40px;
  padding: 0 12px;
  border: 1px solid var(--line);
  border-radius: 999px;
  background: rgba(232, 236, 244, 0.025);
}

.status-search svg {
  width: 14px;
  height: 14px;
  color: var(--chrome-500);
}

.status-search input {
  width: 180px;
  border: 0;
  outline: 0;
  background: transparent;
  font-size: 11px;
}

.status-search input::placeholder {
  color: var(--chrome-600);
}

.status-select {
  height: 40px;
  padding: 0 12px;
  border: 1px solid var(--line);
  border-radius: 999px;
  outline: 0;
  background: var(--ink-900);
  color: var(--chrome-300, var(--chrome-200));
  font-family: var(--font-mono);
  font-size: 9px;
}

.status-meta {
  display: flex;
  justify-content: space-between;
  gap: 20px;
  padding: 0 4px 10px;
  color: var(--chrome-600);
  font-family: var(--font-mono);
  font-size: 8px;
  letter-spacing: 0.08em;
}

.status-table {
  overflow: hidden;
}

.status-row {
  display: grid;
  grid-template-columns: minmax(180px, 1.35fr) minmax(120px, 0.9fr) 70px 92px 18px;
  align-items: center;
  gap: 16px;
  width: 100%;
  min-height: 58px;
  padding: 8px 16px;
  border-bottom: 1px solid var(--line-soft);
  text-align: left;
  color: var(--chrome-200);
  transition: background var(--motion-fast);
}

button.status-row:hover {
  background: rgba(232, 236, 244, 0.03);
}

.status-row-head {
  min-height: 36px;
  border-bottom: 1px solid var(--line);
  background: rgba(232, 236, 244, 0.02);
  color: var(--chrome-600);
  font-family: var(--font-mono);
  font-size: 8px;
  letter-spacing: 0.1em;
}

.status-song {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
}

.status-song strong {
  overflow: hidden;
  font-size: 12px;
  font-weight: 500;
  line-height: 1.4;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.status-song small {
  color: var(--chrome-600);
  font-family: var(--font-mono);
  font-size: 7px;
  letter-spacing: 0.04em;
}

.status-artist {
  overflow: hidden;
  color: var(--chrome-500);
  font-size: 10px;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.status-threshold {
  color: var(--amber);
  font-family: var(--font-mono);
  font-size: 11px;
}

.status-data {
  display: flex;
  justify-content: flex-start;
}

.status-dim {
  color: var(--chrome-600);
  font-family: var(--font-mono);
  font-size: 9px;
}

.status-arrow {
  width: 13px;
  height: 13px;
  color: var(--chrome-600);
  opacity: 0;
  transition: opacity var(--motion-fast);
}

.status-row:hover .status-arrow {
  opacity: 1;
  color: var(--cyan);
}

.status-empty {
  padding: 44px 20px;
  text-align: center;
  color: var(--chrome-500);
  font-size: 12px;
}

.status-pager {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: 18px;
  padding-top: 16px;
}

.status-pager button {
  color: var(--chrome-400);
  font-family: var(--font-mono);
  font-size: 9px;
  letter-spacing: 0.08em;
  transition: color var(--motion-fast);
}

.status-pager button:hover:not(:disabled) {
  color: var(--cyan);
}

.status-pager button:disabled {
  color: var(--chrome-700, #363b48);
  cursor: not-allowed;
}

.status-pager > span {
  color: var(--chrome-600);
  font-family: var(--font-mono);
  font-size: 9px;
}

@media (max-width: 1000px) {
  .milestone-hero-grid,
  .distribution-grid {
    grid-template-columns: 1fr;
  }

  .milestone-hero-stats {
    max-width: 640px;
  }

  .status-heading {
    align-items: flex-start;
    flex-direction: column;
    gap: 20px;
  }
}

@media (max-width: 760px) {
  .scene-topbar,
  .scene-footnote {
    align-items: flex-start;
    flex-direction: column;
    gap: 14px;
  }

  .scene-wrap {
    height: 460px;
  }

  .scene-overlay {
    bottom: 14px;
    left: 14px;
    width: min(280px, calc(100% - 28px));
  }

  .regime-head {
    flex-direction: column;
    gap: 5px;
  }

  .status-controls,
  .status-search,
  .status-search input,
  .status-select {
    width: 100%;
  }

  .status-row {
    grid-template-columns: minmax(0, 1fr) 62px 18px;
    gap: 10px;
    padding-inline: 12px;
  }

  .status-row-head {
    display: none;
  }

  .status-artist,
  .status-data {
    display: none;
  }
}

@media (max-width: 520px) {
  .milestone-hero-stats {
    grid-template-columns: 1fr 1fr;
  }

  .milestone-hero-stats > div {
    padding: 14px;
  }

  .scene-wrap {
    height: 420px;
  }

  .scene-overlay {
    width: calc(100% - 28px);
  }

  .overlay-weeks strong {
    font-size: 42px;
  }
}
</style>
