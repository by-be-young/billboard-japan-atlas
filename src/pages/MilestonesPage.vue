<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import SectionHeading from '@/components/SectionHeading.vue'
import MilestoneLadderScene from '@/components/MilestoneLadderScene.vue'
import MilestoneLadderList from '@/components/MilestoneLadderList.vue'
import RankBoard from '@/components/RankBoard.vue'
import { milestones, regimeMeta } from '@/lib/data'
import { artistByName } from '@/lib/artists'
import { formatDate, formatNumber } from '@/lib/format'
import type { MilestoneEvent, RankBoardRow, RankBoardTab, ResolvedMilestone } from '@/lib/types'

type ThresholdFilter = 'all' | '1' | '2' | '3plus'
type RegimeId = 'S1' | 'S2' | 'S3'
type BasisFilter = 'all' | 'official' | 'computed' | 'unresolved'
type LadderBasisFilter = 'all' | 'official' | 'stated' | 'computed'
type RegimeFilter = 'all' | RegimeId

const router = useRouter()
const thresholdFilter = ref<ThresholdFilter>('all')
const ladderBasis = ref<LadderBasisFilter>('all')
const selected = ref<ResolvedMilestone | null>(
  milestones.featured.find((event) => event.title === 'アイドル') ?? milestones.featured[0] ?? null,
)
const hovered = ref<ResolvedMilestone | null>(null)
const statusQuery = ref('')
const statusThreshold = ref('all')
const statusPage = ref(1)
const pageSize = 18

const eventsQuery = ref('')
const eventsBasis = ref<BasisFilter>('official')
const eventsThreshold = ref('all')
const eventsRegime = ref<RegimeFilter>('all')
const eventsPage = ref(1)
const eventsPageSize = 16

const thresholdFilters: Array<{ value: ThresholdFilter; label: string }> = [
  { value: 'all', label: 'すべて' },
  { value: '1', label: '1億' },
  { value: '2', label: '2億' },
  { value: '3plus', label: '3億+' },
]

const basisFilters: Array<{ value: BasisFilter; label: string }> = [
  { value: 'all', label: '全部事件' },
  { value: 'official', label: '官方证据' },
  { value: 'computed', label: '在榜周推算' },
  { value: 'unresolved', label: '无周数' },
]

/** Every dated event whose weeks-to-milestone resolved: official-stated, official chart-in, or computed chart-in. */
const resolvedEvents = computed(() =>
  milestones.events.filter(
    (event): event is ResolvedMilestone =>
      event.weeks !== null && event.basis !== null && event.family !== null,
  ),
)

const basisCounts = computed(() => {
  const stated = resolvedEvents.value.filter((event) => event.basis === 'official_stated').length
  const computedCount = resolvedEvents.value.filter((event) => event.basis === 'computed_chart').length
  return { stated, official: resolvedEvents.value.length - computedCount, computed: computedCount }
})

const ladderBasisFilters = computed<Array<{ value: LadderBasisFilter; label: string }>>(() => [
  { value: 'all', label: `全部 ${resolvedEvents.value.length}` },
  { value: 'official', label: `官方证据 ${basisCounts.value.official}` },
  { value: 'stated', label: `官方明示 ${basisCounts.value.stated}` },
  { value: 'computed', label: `在榜推算 ${basisCounts.value.computed}` },
])

const visibleEvents = computed(() =>
  resolvedEvents.value.filter((event) => {
    if (ladderBasis.value === 'stated' && event.basis !== 'official_stated') return false
    if (ladderBasis.value === 'official' && event.basis === 'computed_chart') return false
    if (ladderBasis.value === 'computed' && event.basis !== 'computed_chart') return false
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

function distCount(threshold: number) {
  return milestones.summary.distribution.find((item) => item.threshold === threshold)?.count ?? 0
}

const filteredEvents = computed(() => {
  const q = eventsQuery.value.normalize('NFKC').toLowerCase().trim()
  return milestones.events.filter((event) => {
    if (eventsBasis.value === 'official') {
      if (event.basis !== 'official_stated' && event.basis !== 'official_chart') return false
    } else if (eventsBasis.value === 'computed') {
      if (event.basis !== 'computed_chart') return false
    } else if (eventsBasis.value === 'unresolved') {
      if (event.weeks !== null) return false
    }
    if (eventsThreshold.value !== 'all' && event.threshold !== Number(eventsThreshold.value)) {
      return false
    }
    if (eventsRegime.value !== 'all' && event.regime !== eventsRegime.value) return false
    if (!q) return true
    return `${event.title} ${event.artist}`.normalize('NFKC').toLowerCase().includes(q)
  })
})

const eventsPageCount = computed(() =>
  Math.max(1, Math.ceil(filteredEvents.value.length / eventsPageSize)),
)
const pagedEvents = computed(() => {
  const start = (eventsPage.value - 1) * eventsPageSize
  return filteredEvents.value.slice(start, start + eventsPageSize)
})

watch([eventsQuery, eventsBasis, eventsThreshold, eventsRegime], () => {
  eventsPage.value = 1
})

function eventBasisTone(event: MilestoneEvent) {
  if (event.basis === 'official_stated') return 'badge-amber'
  if (event.basis === 'official_chart') return 'badge-cold'
  if (event.basis === 'computed_chart') return 'badge-mint'
  return ''
}

function eventBasisText(event: MilestoneEvent) {
  if (event.basis === 'official_stated') return '官方明示'
  if (event.basis === 'official_chart') return '在榜数'
  if (event.basis === 'computed_chart') return '推算'
  return '无周数'
}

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

// ---- cross-sectional comparison: speed matrix / yearly breakdown / artists ----

const regimeIds: RegimeId[] = ['S1', 'S2', 'S3']

const speedMatrix = computed(() => {
  const thresholds = Array.from({ length: milestones.summary.max_threshold }, (_, index) => index + 1)
  return thresholds.map((threshold) => ({
    threshold,
    cells: regimeIds.map((regime) => {
      const values = resolvedEvents.value
        .filter((event) => event.threshold === threshold && event.regime === regime)
        .map((event) => event.weeks)
        .sort((a, b) => a - b)
      const count = values.length
      if (!count) return { regime, count: 0, median: 0, min: 0 }
      const middle = Math.floor(count / 2)
      const median =
        count % 2 === 1
          ? values[middle]!
          : Math.round(((values[middle - 1] ?? 0) + (values[middle] ?? 0)) / 2)
      return { regime, count, median, min: values[0] ?? 0 }
    }),
  }))
})

const yearlyDistribution = computed(() => {
  const years = Array.from(new Set(milestones.events.map((event) => event.date.slice(0, 4)))).sort()
  return years.map((year) => {
    const all = milestones.events.filter((event) => event.date.startsWith(year))
    const resolved = all.filter((event) => event.weeks !== null)
    return {
      year,
      total: all.length,
      resolved: resolved.length,
      maxThreshold: all.reduce((max, event) => Math.max(max, event.threshold), 0),
    }
  })
})

const maxYearTotal = computed(() => Math.max(...yearlyDistribution.value.map((item) => item.total), 1))

interface MilestoneArtistAgg {
  name: string
  events: number
  songs: Set<string>
  maxThreshold: number
  fastest1: { weeks: number; title: string } | null
}

const milestoneArtists = computed(() => {
  const map = new Map<string, MilestoneArtistAgg>()
  for (const event of resolvedEvents.value) {
    let agg = map.get(event.artist)
    if (!agg) {
      agg = { name: event.artist, events: 0, songs: new Set(), maxThreshold: 0, fastest1: null }
      map.set(event.artist, agg)
    }
    agg.events += 1
    agg.songs.add(event.song_id)
    agg.maxThreshold = Math.max(agg.maxThreshold, event.threshold)
    if (event.threshold === 1 && (!agg.fastest1 || event.weeks < agg.fastest1.weeks)) {
      agg.fastest1 = { weeks: event.weeks, title: event.title }
    }
  }
  return Array.from(map.values())
})

function artistHref(name: string): string | undefined {
  const profile = artistByName.get(name)
  return profile ? `/artists/${profile.id}` : undefined
}

const milestoneArtistTabs = computed<RankBoardTab[]>(() => {
  const list = milestoneArtists.value

  const highest = [...list]
    .sort((a, b) => b.maxThreshold - a.maxThreshold || b.events - a.events || b.songs.size - a.songs.size)
    .slice(0, 60)
    .map<RankBoardRow>((agg) => ({
      id: agg.name,
      title: agg.name,
      subtitle: `${agg.songs.size} 首曲目 · ${agg.events} 条周数事件`,
      value: agg.maxThreshold,
      display: `${agg.maxThreshold}億`,
      note: agg.fastest1 ? `最快 1億 · ${agg.fastest1.weeks} 週` : '—',
      href: artistHref(agg.name),
    }))

  const mostEvents = [...list]
    .sort((a, b) => b.events - a.events || b.maxThreshold - a.maxThreshold)
    .slice(0, 60)
    .map<RankBoardRow>((agg) => ({
      id: agg.name,
      title: agg.name,
      subtitle: `最高 ${agg.maxThreshold}億 · ${agg.songs.size} 首曲目`,
      value: agg.events,
      display: `${agg.events} 条`,
      note: agg.fastest1 ? `最快 1億 · ${agg.fastest1.weeks} 週` : '—',
      href: artistHref(agg.name),
    }))

  const mostSongs = [...list]
    .sort((a, b) => b.songs.size - a.songs.size || b.events - a.events)
    .slice(0, 60)
    .map<RankBoardRow>((agg) => ({
      id: agg.name,
      title: agg.name,
      subtitle: `最高 ${agg.maxThreshold}億 · ${agg.events} 条周数事件`,
      value: agg.songs.size,
      display: `${agg.songs.size} 首`,
      note: `平均每首 ${(agg.events / agg.songs.size).toFixed(1)} 条`,
      href: artistHref(agg.name),
    }))

  const fastest = list
    .filter(
      (agg): agg is MilestoneArtistAgg & { fastest1: { weeks: number; title: string } } =>
        agg.fastest1 !== null,
    )
    .sort((a, b) => a.fastest1.weeks - b.fastest1.weeks || b.maxThreshold - a.maxThreshold)
    .slice(0, 60)
    .map<RankBoardRow>((agg) => ({
      id: agg.name,
      title: agg.name,
      subtitle: `${agg.fastest1.title} · 1億突破`,
      value: agg.fastest1.weeks,
      display: `${agg.fastest1.weeks} 周`,
      note: `最高 ${agg.maxThreshold}億 · ${agg.events} 条周数事件`,
      href: artistHref(agg.name),
    }))

  return [
    {
      key: 'highest',
      label: '最高档位',
      en: 'HIGHEST TIER',
      description: `按艺人聚合已算出周数的突破事件 · 共 ${list.length} 位艺人`,
      rows: highest,
    },
    {
      key: 'events',
      label: '周数事件',
      en: 'RESOLVED EVENTS',
      description: '按已算出周数的突破事件条数排序',
      rows: mostEvents,
    },
    {
      key: 'songs',
      label: '突破曲目',
      en: 'MILESTONE SONGS',
      description: '拥有周数突破事件的曲目数',
      rows: mostSongs,
    },
    {
      key: 'fastest',
      label: '最快破亿',
      en: 'FASTEST TO 1億',
      description: '各艺人最快的一次 1億 突破（周数升序，仅计已有周数依据的事件）',
      rows: fastest,
    },
  ]
})
</script>

<template>
  <div class="page milestones-page">
    <section class="milestone-hero">
      <div class="container">
        <div class="milestone-hero-grid">
          <div>
            <span class="eyebrow is-hot">STREAMING MILESTONES / 1億→13億</span>
            <h1 class="display-lg">
              流媒体<span class="hot-text">里程碑索引</span>
            </h1>
            <p class="section-lede">
              专题索引记录各曲最高里程碑档位；突破事件库收录带日期的里程碑记录（{{
                formatNumber(milestones.summary.events)
              }} 条带日期，其中 {{ formatNumber(milestones.summary.events_with_weeks) }} 条算出周数），全部进入下方三维阶梯与同制度排序。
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
              <span>DATED EVENTS</span>
              <strong>{{ formatNumber(milestones.summary.events) }}</strong>
            </div>
            <div>
              <span>WITH WEEKS</span>
              <strong>{{ formatNumber(milestones.summary.events_with_weeks) }}</strong>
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
              <h2>周数<span class="cold-text">三维索引</span></h2>
            </div>
            <div class="scene-filter-stack">
              <div class="scene-filters" aria-label="按周数依据筛选">
                <button
                  v-for="item in ladderBasisFilters"
                  :key="item.value"
                  type="button"
                  class="filter-chip"
                  :class="{ active: ladderBasis === item.value }"
                  @click="ladderBasis = item.value"
                >
                  {{ item.label }}
                </button>
              </div>
              <div class="scene-filters" aria-label="按阈值档位筛选">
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
                  <span class="overlay-badges">
                    <span class="badge" :class="eventBasisTone(displayEvent)">{{ eventBasisText(displayEvent) }}</span>
                    <span class="badge">{{ displayEvent.regime }}</span>
                  </span>
                </div>
                <h3>{{ displayEvent.title }}</h3>
                <p class="overlay-artist">{{ displayEvent.artist }}</p>
                <div class="overlay-weeks">
                  <strong>{{ displayEvent.weeks }}</strong>
                  <span>週<br /><small>TO MILESTONE</small></span>
                </div>
                <p v-if="displayEvent.official_text" class="overlay-quote">「{{ displayEvent.official_text }}」</p>
                <p v-else class="overlay-quote">
                  {{
                    displayEvent.basis === 'official_chart'
                      ? '突破周官方 Streaming Songs chart-in 周数。'
                      : '按突破前最近官方在榜周的 chart-in 推算周数。'
                  }}
                </p>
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
                <span class="eyebrow">STEP PREVIEW</span>
                <p>调整筛选条件后，周数事件将在此展示。</p>
              </template>
            </div>
          </div>

          <div class="scene-footnote">
            <span>
              3D 空间索引：x 轴为周数、y 轴为阈值、z 轴为年份；当前显示
              {{ formatNumber(visibleEvents.length) }} / {{ formatNumber(resolvedEvents.length) }} 条。
            </span>
            <span>S1 / S2 / S3 分属不同统计制度。</span>
          </div>
        </div>
      </div>
    </section>

    <section class="section-tight">
      <div class="container">
        <SectionHeading
          index="01"
          eyebrow="WEEKS TO MILESTONE / GROUPED BY REGIME"
          tone="hot"
        >
          <template #title>
            同制度<br />
            <span class="hot-text">周数排序</span>
          </template>
          <template #description>
            {{ formatNumber(resolvedEvents.length) }} 条已算出周数的突破事件按统计 regime 分组，组内按周数升序；S1 / S2 / S3 分别成组，列表与上方三维阶梯联动（当前 {{ formatNumber(visibleEvents.length) }} 条）。
          </template>
        </SectionHeading>

        <div class="regime-groups">
          <article v-for="group in groups" :key="group.id" class="regime-group">
            <header class="regime-head">
              <div>
                <span class="regime-id">{{ group.id }}</span>
                <h3>{{ group.meta.label }}</h3>
              </div>
              <span>{{ group.events.length }} 首 · {{ group.meta.scope }}</span>
            </header>
            <p class="regime-note">{{ group.meta.note }} 组内按周数升序，周数依据随行标注。</p>
            <MilestoneLadderList :events="group.events" scrollable />
          </article>
        </div>
      </div>
    </section>

    <section class="section-tight compare-section">
      <div class="container">
        <SectionHeading index="02" eyebrow="CROSS-SECTION / SPEED · YEARS · ARTISTS" tone="hot">
          <template #title>
            横向<span class="hot-text">对照</span>
          </template>
          <template #description>
            同一把尺子横着看：各档位在 S1 / S2 / S3 三种统计制度下的中位与最快周数、逐年突破节奏，以及按艺人聚合的最高档位、周数事件、突破曲目与最快破亿。
          </template>
        </SectionHeading>

        <div class="compare-grid">
          <div class="compare-card panel">
            <div class="compare-card-head">
              <div>
                <span class="eyebrow">SPEED MATRIX / MEDIAN WEEKS</span>
                <h3>档位速度对照</h3>
              </div>
              <span class="compare-note">单元格 = 中位周数 · 下方为样本数与最快周数</span>
            </div>
            <div class="matrix-wrap">
              <table class="speed-matrix">
                <thead>
                  <tr>
                    <th>档位</th>
                    <th v-for="id in regimeIds" :key="id">
                      {{ id }}
                      <small>{{ regimeMeta[id].scope }}</small>
                    </th>
                  </tr>
                </thead>
                <tbody>
                  <tr v-for="row in speedMatrix" :key="row.threshold">
                    <th>{{ row.threshold }}億</th>
                    <td v-for="cell in row.cells" :key="cell.regime" :class="{ empty: cell.count === 0 }">
                      <template v-if="cell.count">
                        <strong>{{ cell.median }}<small>週</small></strong>
                        <span>n={{ cell.count }} · 最快 {{ cell.min }}</span>
                      </template>
                      <template v-else>—</template>
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>

          <div class="compare-card panel">
            <div class="compare-card-head">
              <div>
                <span class="eyebrow">YEARLY BREAKTHROUGHS / DATED EVENTS</span>
                <h3>年度突破分布</h3>
              </div>
              <span class="compare-note">深色 = 已算出周数 · 浅色 = 待补周数</span>
            </div>
            <div class="year-bars" role="img" aria-label="年度里程碑突破事件数">
              <div v-for="item in yearlyDistribution" :key="item.year" class="year-col">
                <strong class="year-count">{{ formatNumber(item.total) }}</strong>
                <div class="year-bar-track">
                  <i
                    class="year-bar-resolved"
                    :style="{ height: `${(item.resolved / maxYearTotal) * 100}%` }"
                  ></i>
                  <i
                    class="year-bar-unresolved"
                    :style="{ height: `${((item.total - item.resolved) / maxYearTotal) * 100}%` }"
                  ></i>
                </div>
                <span class="year-label">{{ item.year }}</span>
                <small>最高 {{ item.maxThreshold }}億</small>
              </div>
            </div>
            <div class="year-summary">
              <div>
                <span>带日期事件</span>
                <strong>{{ formatNumber(milestones.summary.events) }}</strong>
              </div>
              <div>
                <span>已算出周数</span>
                <strong>{{ formatNumber(resolvedEvents.length) }}</strong>
              </div>
              <div>
                <span>峰值年份</span>
                <strong>{{ yearlyDistribution.reduce((best, item) => (item.total > best.total ? item : best), yearlyDistribution[0] ?? { year: '—', total: 0, resolved: 0, maxThreshold: 0 }).year }}</strong>
              </div>
            </div>
            <p class="year-note">截至 {{ formatDate(milestones.as_of) }}；2026 年为年内累计。</p>
          </div>
        </div>

        <div class="compare-card panel artist-board-card">
          <div class="compare-card-head">
            <div>
              <span class="eyebrow">ARTIST BOARDS / RESOLVED EVENTS</span>
              <h3>艺人横向榜</h3>
            </div>
            <span class="compare-note">按艺人聚合 {{ formatNumber(resolvedEvents.length) }} 条周数事件 · 切换维度查看排行</span>
          </div>
          <RankBoard :tabs="milestoneArtistTabs" />
        </div>
      </div>
    </section>

    <section class="section-tight events-section">
      <div class="container">
        <SectionHeading
          index="03"
          eyebrow="WEEKS TO MILESTONE / EVENT INDEX"
          tone="hot"
        >
          <template #title>
            周数<span class="hot-text">事件库</span>
          </template>
          <template #description>
            每一条都来自 Billboard JAPAN 周报《ストリーミングまとめ》里宣布的突破事件。周数优先取官方明示，其次取突破周
            Streaming Songs 周榜的「チャートイン」，再次沿用最近一次官方在榜周的 chart-in（chart-in 只在在榜周递增）。
          </template>
        </SectionHeading>

        <div class="threshold-strip panel-flat" aria-label="各阈值档位的周数覆盖率">
          <div v-for="row in milestones.summary.thresholds" :key="row.threshold" class="threshold-cell">
            <span class="threshold-label">{{ row.label }}</span>
            <strong>{{ row.with_weeks }}<small>/{{ row.events }}</small></strong>
            <span class="threshold-bar">
              <i :style="{ width: `${(row.with_weeks / Math.max(row.events, 1)) * 100}%` }"></i>
            </span>
            <small class="threshold-meta">官方 {{ row.official }} · 推算 {{ row.computed }} · 无周数 {{ row.unresolved }}</small>
          </div>
        </div>

        <div class="events-toolbar">
          <label class="status-search">
            <svg viewBox="0 0 24 24" fill="none" aria-hidden="true">
              <circle cx="11" cy="11" r="6.5" stroke="currentColor" stroke-width="1.5" />
              <path d="m16 16 4 4" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" />
            </svg>
            <input v-model="eventsQuery" type="search" placeholder="筛选曲名 / 艺人" />
          </label>
          <div class="scene-filters">
            <button
              v-for="item in basisFilters"
              :key="item.value"
              type="button"
              class="filter-chip"
              :class="{ active: eventsBasis === item.value }"
              @click="eventsBasis = item.value"
            >
              {{ item.label }}
            </button>
          </div>
          <select v-model="eventsThreshold" class="status-select" aria-label="按阈值筛选">
            <option value="all">全部阈值</option>
            <option v-for="row in milestones.summary.thresholds" :key="row.threshold" :value="String(row.threshold)">
              {{ row.label }} · {{ row.events }}
            </option>
          </select>
          <select v-model="eventsRegime" class="status-select" aria-label="按 regime 筛选">
            <option value="all">全部 regime</option>
            <option value="S1">S1 · Top 100</option>
            <option value="S2">S2 · Top 300</option>
            <option value="S3">S3 · Top 300+</option>
          </select>
        </div>

        <div class="status-meta">
          <span>{{ formatNumber(filteredEvents.length) }} EVENTS</span>
          <span>PAGE {{ eventsPage }} / {{ eventsPageCount }}</span>
        </div>

        <div class="events-table panel-flat">
          <div class="ev-row ev-head">
            <span>DATE</span>
            <span>SONG / ARTIST</span>
            <span>LEVEL</span>
            <span>WEEKS</span>
            <span>BASIS</span>
            <span>REGIME</span>
            <span>SOURCE</span>
          </div>
          <div
            v-for="event in pagedEvents"
            :key="`${event.song_id}-${event.threshold}-${event.date}`"
            class="ev-row"
          >
            <span class="ev-date">{{ formatDate(event.date) }}</span>
            <RouterLink :to="`/songs/${event.song_id}`" class="ev-song">
              <strong>{{ event.title }}</strong>
              <small>{{ event.artist }}</small>
            </RouterLink>
            <span class="ev-level">{{ event.label }}</span>
            <span class="ev-weeks" :class="{ muted: event.weeks === null }">{{ event.weeks ?? '—' }}</span>
            <span class="ev-basis">
              <span class="badge" :class="eventBasisTone(event)">{{ eventBasisText(event) }}</span>
            </span>
            <span class="ev-regime">{{ event.regime }}</span>
            <a :href="event.source" target="_blank" rel="noreferrer" class="ev-source">原文 ↗</a>
          </div>
        </div>

        <div v-if="!filteredEvents.length" class="status-empty">
          调整筛选条件，或清空搜索后浏览完整事件库。
        </div>

        <div class="status-pager">
          <button type="button" :disabled="eventsPage <= 1" @click="eventsPage -= 1">← PREV</button>
          <span>{{ eventsPage }} / {{ eventsPageCount }}</span>
          <button type="button" :disabled="eventsPage >= eventsPageCount" @click="eventsPage += 1">NEXT →</button>
        </div>
      </div>
    </section>

    <section class="section distribution-section">
      <div class="container distribution-grid">
        <div>
          <span class="eyebrow is-hot">DISTRIBUTION / HIGHEST THRESHOLD</span>
          <h2 class="section-title">
            档位<span class="amber-text">分布</span>
          </h2>
          <p class="section-lede">
            {{ formatNumber(distCount(1)) }} 首歌最高到 1 億，{{ formatNumber(distCount(2)) }} 首到 2 億；越往上，样本越薄。
            条形长度使用平方根比例，数字是实际曲数。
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
            <span class="eyebrow">STATUS INDEX / {{ formatNumber(milestones.summary.songs) }} SONGS</span>
            <h2 class="section-title">全量索引</h2>
            <p class="section-lede">
              专题页收录的每一首歌都在这里。点击进入单曲页；窗口内上榜曲目附 Hot 100 轨迹徽标。
            </p>
          </div>
          <div class="status-controls">
            <label class="status-search">
              <svg viewBox="0 0 24 24" fill="none" aria-hidden="true">
                <circle cx="11" cy="11" r="6.5" stroke="currentColor" stroke-width="1.5" />
                <path d="m16 16 4 4" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" />
              </svg>
              <input
                v-model="statusQuery"
                type="search"
                :placeholder="`搜索 ${formatNumber(milestones.summary.songs)} 首曲目 / 艺人`"
              />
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
              <small v-if="item.featured">官方明示样本</small>
              <small v-else-if="item.event_count">有突破事件 · {{ item.event_count }} 条</small>
              <small v-else>状态索引</small>
            </span>
            <span class="status-artist">{{ item.artist }}</span>
            <span class="status-threshold">{{ item.label }}</span>
            <span class="status-data">
              <span v-if="item.in_window_chart" class="badge badge-cold">窗口内上榜</span>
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
  grid-template-columns: repeat(3, minmax(0, 1fr));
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

.scene-filter-stack {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 8px;
}

.scene-filters {
  display: flex;
  flex-wrap: wrap;
  justify-content: flex-end;
  gap: 4px;
  padding: 3px;
  border: 1px solid var(--line);
  border-radius: 999px;
  background: var(--panel-2);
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
  background: var(--chip);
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
  border: 1px solid var(--line);
  border-radius: 12px;
  background: var(--overlay);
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

.overlay-badges {
  display: flex;
  align-items: center;
  gap: 4px;
}

.overlay-badges .badge {
  min-height: 18px;
  padding: 0 6px;
  font-size: 8px;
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
    var(--panel-2);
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
  background: var(--track);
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
  background: var(--panel-2);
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
  background: var(--hover);
}

.status-row-head {
  min-height: 36px;
  border-bottom: 1px solid var(--line);
  background: var(--panel-2);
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
  color: var(--chrome-700, var(--chrome-600));
  cursor: not-allowed;
}

.status-pager > span {
  color: var(--chrome-600);
  font-family: var(--font-mono);
  font-size: 9px;
}

/* ---- v0.4: weeks-to-milestone event index ---- */
.threshold-strip {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(108px, 1fr));
  overflow: hidden;
  margin-bottom: 22px;
}

.threshold-cell {
  display: flex;
  flex-direction: column;
  gap: 5px;
  padding: 14px 14px 12px;
  border-right: 1px solid var(--line-soft);
  border-bottom: 1px solid var(--line-soft);
}

.threshold-label {
  color: var(--amber);
  font-family: var(--font-mono);
  font-size: 10px;
  letter-spacing: 0.02em;
}

.threshold-cell strong {
  color: var(--chrome-100);
  font-family: var(--font-mono);
  font-size: 22px;
  font-weight: 500;
  letter-spacing: -0.05em;
  line-height: 1;
}

.threshold-cell strong small {
  color: var(--chrome-600);
  font-size: 10px;
  letter-spacing: 0;
}

.threshold-bar {
  display: block;
  height: 3px;
  border-radius: 999px;
  background: var(--track);
  overflow: hidden;
}

.threshold-bar i {
  display: block;
  height: 100%;
  border-radius: inherit;
  background: linear-gradient(90deg, var(--cyan), var(--magenta));
}

.threshold-meta {
  color: var(--chrome-600);
  font-family: var(--font-mono);
  font-size: 7px;
  line-height: 1.4;
  letter-spacing: 0.02em;
}

.events-toolbar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 10px;
  margin-bottom: 16px;
}

.events-toolbar .status-search {
  flex: 1 1 200px;
  min-width: 180px;
}

.events-toolbar .scene-filters {
  flex-wrap: wrap;
  border-radius: 999px;
}

.events-table {
  overflow: hidden;
}

.ev-row {
  display: grid;
  grid-template-columns: 96px minmax(160px, 1.5fr) 48px 62px 92px 44px 52px;
  align-items: center;
  gap: 14px;
  min-height: 54px;
  padding: 8px 16px;
  border-bottom: 1px solid var(--line-soft);
  color: var(--chrome-200);
  transition: background var(--motion-fast);
}

.ev-row:hover {
  background: var(--hover);
}

.ev-head {
  min-height: 34px;
  color: var(--chrome-600);
  font-family: var(--font-mono);
  font-size: 8px;
  letter-spacing: 0.1em;
}

.ev-head:hover {
  background: transparent;
}

.ev-date {
  color: var(--chrome-500);
  font-family: var(--font-mono);
  font-size: 10px;
}

.ev-song {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
  color: inherit;
}

.ev-song:hover strong {
  color: var(--cyan);
}

.ev-song strong {
  overflow: hidden;
  font-size: 12px;
  font-weight: 500;
  line-height: 1.4;
  text-overflow: ellipsis;
  white-space: nowrap;
  transition: color var(--motion-fast);
}

.ev-song small {
  overflow: hidden;
  color: var(--chrome-500);
  font-size: 9px;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.ev-level {
  color: var(--amber);
  font-family: var(--font-mono);
  font-size: 11px;
}

.ev-weeks {
  color: var(--chrome-100);
  font-family: var(--font-mono);
  font-size: 17px;
  letter-spacing: -0.04em;
}

.ev-weeks.muted {
  color: var(--chrome-600);
}

.ev-basis {
  display: flex;
}

.ev-basis .badge {
  white-space: nowrap;
}

.ev-regime {
  color: var(--chrome-500);
  font-family: var(--font-mono);
  font-size: 9px;
}

.ev-source {
  color: var(--chrome-500);
  font-family: var(--font-mono);
  font-size: 8px;
  letter-spacing: 0.04em;
  white-space: nowrap;
  transition: color var(--motion-fast);
}

.ev-source:hover {
  color: var(--cyan);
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

.compare-section {
  padding-top: 10px;
}

.compare-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.08fr) minmax(0, 0.92fr);
  gap: 18px;
  align-items: start;
}

.compare-card {
  padding: clamp(18px, 2.4vw, 28px);
  min-width: 0;
}

.compare-card-head {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 18px;
  margin-bottom: 16px;
}

.compare-card-head h3 {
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
  line-height: 1.6;
  text-align: right;
}

.matrix-wrap {
  overflow-x: auto;
}

.speed-matrix {
  width: 100%;
  border-collapse: collapse;
  font-family: var(--font-mono);
}

.speed-matrix th,
.speed-matrix td {
  padding: 7px 8px;
  border-bottom: 1px solid var(--line-soft);
  text-align: left;
  vertical-align: middle;
}

.speed-matrix thead th {
  padding-top: 0;
  color: var(--chrome-600);
  font-size: 8px;
  font-weight: 500;
  letter-spacing: 0.08em;
  white-space: nowrap;
}

.speed-matrix thead th:first-child,
.speed-matrix tbody th {
  color: var(--chrome-400);
  font-size: 10px;
  font-weight: 500;
  white-space: nowrap;
}

.speed-matrix thead th small {
  display: block;
  margin-top: 2px;
  color: var(--chrome-600);
  font-size: 7px;
  letter-spacing: 0.02em;
}

.speed-matrix td strong {
  display: inline-flex;
  align-items: baseline;
  gap: 2px;
  color: var(--chrome-100);
  font-size: 13px;
  font-weight: 500;
  line-height: 1.2;
}

.speed-matrix td strong small {
  color: var(--chrome-500);
  font-size: 8px;
  font-weight: 400;
}

.speed-matrix td span {
  display: block;
  margin-top: 1px;
  color: var(--chrome-600);
  font-size: 8px;
  white-space: nowrap;
}

.speed-matrix td.empty {
  color: var(--chrome-600);
  font-size: 11px;
}

.year-bars {
  display: grid;
  grid-template-columns: repeat(8, minmax(0, 1fr));
  gap: 8px;
  align-items: end;
  padding: 4px 0 6px;
}

.year-col {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
  min-width: 0;
}

.year-count {
  color: var(--chrome-300, var(--chrome-200));
  font-family: var(--font-mono);
  font-size: 10px;
  font-weight: 500;
}

.year-bar-track {
  display: flex;
  flex-direction: column-reverse;
  width: 100%;
  max-width: 34px;
  height: 150px;
  border-radius: 4px 4px 2px 2px;
  background: var(--panel-2);
  overflow: hidden;
}

.year-bar-resolved {
  display: block;
  width: 100%;
  background: linear-gradient(180deg, var(--magenta), rgba(255, 45, 111, 0.25));
}

.year-bar-unresolved {
  display: block;
  width: 100%;
  background: var(--track);
}

.year-label {
  color: var(--chrome-500);
  font-family: var(--font-mono);
  font-size: 8px;
  letter-spacing: 0.04em;
}

.year-col small {
  color: var(--chrome-600);
  font-family: var(--font-mono);
  font-size: 7px;
  white-space: nowrap;
}

.year-summary {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 10px;
  margin-top: 14px;
  padding-top: 14px;
  border-top: 1px solid var(--line-soft);
}

.year-summary div {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.year-summary span {
  color: var(--chrome-600);
  font-family: var(--font-mono);
  font-size: 8px;
  letter-spacing: 0.04em;
}

.year-summary strong {
  color: var(--chrome-100);
  font-family: var(--font-mono);
  font-size: 16px;
  font-weight: 500;
}

.year-note {
  margin-top: 12px;
  color: var(--chrome-600);
  font-size: 9px;
  line-height: 1.6;
}

.artist-board-card {
  margin-top: 18px;
}

@media (max-width: 1040px) {
  .compare-grid {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 720px) {
  .compare-card-head {
    align-items: flex-start;
    flex-direction: column;
    gap: 8px;
  }

  .compare-note {
    text-align: left;
  }

  .year-bar-track {
    height: 110px;
  }

  .year-col small {
    display: none;
  }
}

@media (max-width: 760px) {
  .scene-topbar,
  .scene-footnote {
    align-items: flex-start;
    flex-direction: column;
    gap: 14px;
  }

  .scene-filter-stack {
    align-items: flex-start;
  }

  .scene-filters {
    justify-content: flex-start;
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

  .ev-row {
    grid-template-columns: minmax(0, 1.5fr) 42px 50px 80px;
    gap: 10px;
    padding-inline: 12px;
  }

  .ev-head,
  .ev-date,
  .ev-regime,
  .ev-source {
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
