<script setup lang="ts">
import { computed, onMounted, watchEffect } from 'vue'
import { useRoute } from 'vue-router'
import SongCover from '@/components/SongCover.vue'
import RankHelixScene from '@/components/RankHelixScene.vue'
import TrajectoryView from '@/components/TrajectoryView.vue'
import DeltaBadge from '@/components/DeltaBadge.vue'
import { basisLabel, chart, chartedSongCount, milestones, regimeMeta, songList, songMap, statusById } from '@/lib/data'
import { artistByName } from '@/lib/artists'
import { sameDebutCount, sameDebutPeers, songNo1Weeks, songStanding } from '@/lib/rankings'
import { streaming, streamingFact, streamingTrace } from '@/lib/streaming'
import { formatDate, formatNumber } from '@/lib/format'
import type { MilestoneEvent } from '@/lib/types'

const route = useRoute()
const id = computed(() => String(route.params.id ?? ''))
const song = computed(() => songMap[id.value])
const status = computed(() => statusById.get(id.value))
const sFact = computed(() => streamingFact(id.value))
const hasStreaming = computed(() => Boolean(sFact.value))
const sTrace = computed(() => (hasStreaming.value ? streamingTrace(id.value) : null))
const sRows = computed(() => sTrace.value?.rows ?? [])
const sOnLatest = computed(() => sFact.value?.last_date === streaming.date)
const title = computed(
  () => song.value?.title ?? sFact.value?.title ?? status.value?.title ?? '未知曲目',
)
const artist = computed(
  () => song.value?.artist ?? sFact.value?.artist ?? status.value?.artist ?? '—',
)
const events = computed<MilestoneEvent[]>(() =>
  [...(song.value?.events ?? [])].sort(
    (a, b) => b.date.localeCompare(a.date) || b.threshold - a.threshold,
  ),
)
const weeksEvents = computed(() => events.value.filter((event) => event.weeks !== null))
const artistProfile = computed(() => artistByName.get(artist.value))
const hasHistory = computed(() => Boolean(song.value?.has_history))
const highest = computed(() => song.value?.status_highest ?? status.value?.highest ?? null)
const highestLabel = computed(() => (highest.value ? `${highest.value}億` : null))
const onLatestChart = computed(() => Boolean(song.value?.last_date === chart.date))

/** HOT 100 facts when available; Streaming Songs facts for streaming-only files. */
const heroStats = computed(() => {
  if (hasHistory.value && song.value) {
    return {
      source: 'HOT 100',
      latest: onLatestChart.value ? (song.value.latest_rank ?? null) : null,
      peak: song.value.peak,
      weeks: song.value.weeks_in_window,
      top10: song.value.top10_weeks,
    }
  }
  const fact = sFact.value
  if (!fact) return null
  return {
    source: 'STREAMING SONGS',
    latest: sOnLatest.value ? fact.latest_rank : null,
    peak: fact.peak,
    weeks: fact.weeks_in_window,
    top10: fact.top10_weeks,
  }
})

const sPoints = computed<Array<number | null>>(() =>
  sTrace.value ? sTrace.value.ranks.map(() => null) : [],
)

const streamingWeekRows = computed(() =>
  sRows.value
    .map((row) => ({
      date: row.date,
      rank: row.rank,
      previous: row.previous_rank,
      delta: row.delta,
      isNew: row.is_new,
      weeksOnChart: row.weeks_on_chart,
      isPeak: row.rank === sFact.value?.peak,
    }))
    .reverse(),
)

const statusSteps = computed(() =>
  Array.from({ length: highest.value ?? 0 }, (_, index) => ({
    threshold: index + 1,
    label: `${index + 1}億`,
  })),
)

const weekRows = computed(() => {
  if (!song.value) return []
  const current = song.value
  return current.dates
    .map((date, index) => {
      const rank = current.ranks[index] ?? null
      const points = current.points[index] ?? null
      const previous = index > 0 ? (current.ranks[index - 1] ?? null) : null
      return {
        date,
        rank,
        points,
        delta: rank !== null && previous !== null ? previous - rank : null,
        isNew: rank !== null && current.weeks_on_chart === 1 && index === current.dates.length - 1,
        isPeak: rank !== null && rank === current.peak,
      }
    })
    .filter((row) => row.rank !== null)
    .reverse()
})

function eventTone(event: MilestoneEvent) {
  if (event.basis === 'official_stated') return 'badge-amber'
  if (event.basis === 'official_chart') return 'badge-cold'
  if (event.basis === 'computed_chart') return 'badge-mint'
  return ''
}

function eventSourceLabel(event: MilestoneEvent) {
  return event.source_type === 'weekly_summary' ? '周报' : '单曲稿'
}

const related = computed(() => {
  const currentId = id.value
  const pool: Array<{ id: string; title: string; artist: string; rank: number; label: string }> = []
  for (const item of songList) {
    if (item.id === currentId) continue
    pool.push({
      id: item.id,
      title: item.title,
      artist: item.artist,
      rank: item.latest_rank ?? 999,
      label: item.latest_rank ? `#${item.latest_rank}` : (item.status_label ?? '—'),
    })
  }
  for (const [sid, fact] of Object.entries(streaming.songs)) {
    if (sid === currentId || songMap[sid]) continue
    const onLatest = fact.last_date === streaming.date
    pool.push({
      id: sid,
      title: fact.title,
      artist: fact.artist,
      rank: onLatest ? fact.latest_rank : 999,
      label: onLatest ? `#${fact.latest_rank}` : `PEAK #${fact.peak}`,
    })
  }
  return pool
    .sort((a, b) => {
      const artistA = a.artist === artist.value ? 0 : 1
      const artistB = b.artist === artist.value ? 0 : 1
      if (artistA !== artistB) return artistA - artistB
      return a.rank - b.rank
    })
    .slice(0, 3)
})

const exists = computed(() =>
  Boolean(song.value || status.value || events.value.length || sFact.value),
)

// ---- cross-sectional context: standing / same-artist / debut cohort / dual chart ----

const standingRows = computed(() =>
  song.value && hasHistory.value ? songStanding(song.value) : [],
)

const no1Weeks = computed(() => (song.value && hasHistory.value ? songNo1Weeks(song.value) : 0))

const artistChartTotal = computed(() => artistProfile.value?.charted.length ?? 0)

const artistSongRanking = computed(() => {
  const profile = artistProfile.value
  const currentId = song.value?.id
  if (!profile || !hasHistory.value || !currentId) return []
  const sorted = [...profile.charted].sort(
    (a, b) =>
      (b.weeks_in_window ?? 0) - (a.weeks_in_window ?? 0) ||
      (a.peak ?? 999) - (b.peak ?? 999) ||
      a.title.localeCompare(b.title, 'ja'),
  )
  const top = sorted
    .slice(0, 5)
    .map((item, index) => ({ song: item, rank: index + 1 }))
  if (!top.some((entry) => entry.song.id === currentId)) {
    const index = sorted.findIndex((item) => item.id === currentId)
    if (index >= 0) top.push({ song: sorted[index]!, rank: index + 1 })
  }
  return top
})

const debutRows = computed(() => {
  const current = song.value
  if (!current || !hasHistory.value) return []
  return [current, ...sameDebutPeers(current, 5)]
})

const debutCount = computed(() =>
  song.value && hasHistory.value ? sameDebutCount(song.value) : 0,
)

const dualRows = computed(() => {
  const s = song.value
  const f = sFact.value
  if (!s || !f || !hasHistory.value) return []
  return [
    { key: 'peak', label: '峰值名次', en: 'PEAK', hot: `#${s.peak}`, stream: `#${f.peak}` },
    { key: 'weeks', label: '窗口内在榜', en: 'WEEKS', hot: `${s.weeks_in_window} 周`, stream: `${f.weeks_in_window} 周` },
    { key: 'top10', label: 'TOP 10 周数', en: 'TOP 10', hot: `${s.top10_weeks} 周`, stream: `${f.top10_weeks} 周` },
    { key: 'top3', label: 'TOP 3 周数', en: 'TOP 3', hot: `${s.top3_weeks} 周`, stream: `${f.top3_weeks} 周` },
    { key: 'streak', label: '最长连续在榜', en: 'LONGEST RUN', hot: `${s.longest_run} 周`, stream: `${f.longest_run} 周` },
    { key: 'reentries', label: '回榜次数', en: 'RE-ENTRIES', hot: `${s.reentries} 次`, stream: `${f.reentries} 次` },
    { key: 'first', label: '窗口内首次在榜', en: 'FIRST', hot: formatDate(s.first_date), stream: formatDate(f.first_date) },
    { key: 'latest', label: '窗口内最近在榜', en: 'LATEST', hot: formatDate(s.last_date), stream: formatDate(f.last_date) },
  ]
})

watchEffect(() => {
  if (exists.value) document.title = `${title.value} · ${artist.value} · J-Chart Atlas`
})

onMounted(() => {
  if (!exists.value) document.title = '未找到单曲 · J-Chart Atlas'
})
</script>

<template>
  <div v-if="exists" class="page song-page">
    <section class="song-hero">
      <div class="container">
        <div class="song-breadcrumb">
          <RouterLink to="/charts">HOT 100</RouterLink>
          <span>/</span>
          <RouterLink to="/streaming">STREAMING SONGS</RouterLink>
          <span>/</span>
          <span>SONG FILE</span>
          <span>/</span>
          <span class="mono">{{ id }}</span>
        </div>

        <div class="song-hero-grid">
          <div class="song-identity">
            <div class="cover-wrap">
              <SongCover :title="title" :artist="artist" size="lg" :rank="heroStats?.latest ?? undefined" />
              <span class="cover-note">ABSTRACT SLEEVE</span>
            </div>

            <div class="song-copy">
              <div class="song-badges">
                <span v-if="heroStats?.latest && heroStats.source === 'HOT 100'" class="badge badge-hot">RANK #{{ heroStats.latest }}</span>
                <span v-if="heroStats?.latest && heroStats.source === 'STREAMING SONGS'" class="badge badge-cold">STREAMING #{{ heroStats.latest }}</span>
                <span v-if="highestLabel" class="badge badge-amber">{{ highestLabel }} MILESTONE</span>
                <span v-if="events.length" class="badge badge-mint">{{ events.length }} DATED EVENTS</span>
                <span v-if="!hasHistory && hasStreaming" class="badge badge-mint">STREAMING SONGS</span>
                <span v-if="!hasHistory && !hasStreaming" class="badge">MILESTONE FILE</span>
                <span class="badge badge-cold">ALT / ID {{ id.replace('s_', '').slice(0, 6) }}</span>
              </div>
              <h1>{{ title }}</h1>
              <p class="song-artist">
                <RouterLink
                  v-if="artistProfile"
                  :to="`/artists/${artistProfile.id}`"
                  class="artist-link"
                >{{ artist }}</RouterLink>
                <template v-else>{{ artist }}</template>
              </p>

              <div class="song-stat-grid">
                <div>
                  <span>LATEST / {{ heroStats?.source ?? 'HOT 100' }}</span>
                  <strong>{{ heroStats?.latest ? `#${heroStats.latest}` : '—' }}</strong>
                </div>
                <div>
                  <span>PEAK</span>
                  <strong>{{ heroStats?.peak ? `#${heroStats.peak}` : '—' }}</strong>
                </div>
                <div>
                  <span>WEEKS</span>
                  <strong>{{ heroStats ? heroStats.weeks : '—' }}</strong>
                </div>
                <div>
                  <span>TOP 10 WKS</span>
                  <strong>{{ heroStats ? heroStats.top10 : '—' }}</strong>
                </div>
                <div>
                  <span>STREAMING</span>
                  <strong class="is-amber">{{ highestLabel ?? '—' }}</strong>
                </div>
              </div>

              <div class="song-actions">
                <RouterLink v-if="artistProfile" :to="`/artists/${artistProfile.id}`" class="btn btn-ghost">艺人主页</RouterLink>
                <RouterLink to="/charts" class="btn btn-ghost">Hot 100 周榜</RouterLink>
                <RouterLink to="/streaming" class="btn btn-ghost">流媒周榜</RouterLink>
                <a v-if="song?.source" :href="song.source" target="_blank" rel="noreferrer" class="link-arrow">
                  官方来源
                  <svg viewBox="0 0 24 24" fill="none" aria-hidden="true">
                    <path d="M5 12h13M13 6l6 6-6 6" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" />
                  </svg>
                </a>
              </div>
            </div>
          </div>

          <div class="song-visual panel">
            <template v-if="hasHistory">
              <RankHelixScene
                :ranks="song?.ranks ?? []"
                :points="song?.points ?? []"
                :dates="song?.dates ?? []"
              />
              <div class="visual-stat">
                <span>PEAK / {{ chart.coverage.weeks_in_window }}W WINDOW</span>
                <strong>#{{ song?.peak }}</strong>
                <small>名次越低越靠近核心</small>
              </div>
            </template>
            <template v-else-if="sTrace && sFact">
              <RankHelixScene
                :ranks="sTrace.ranks"
                :points="sPoints"
                :dates="sTrace.dates"
              />
              <div class="visual-stat">
                <span>PEAK / {{ streaming.coverage.weeks_in_window }}W STREAMING</span>
                <strong>#{{ sFact.peak }}</strong>
                <small>名次越低越靠近核心</small>
              </div>
            </template>
            <template v-else>
              <div class="visual-empty">
                <span class="orbit orbit-one"></span>
                <span class="orbit orbit-two"></span>
                <span class="empty-core"></span>
                <div>
                  <span class="eyebrow">MILESTONE FILE</span>
                  <h3>里程碑档案</h3>
                  <p>
                    里程碑事实以专题状态呈现，单曲档案随归档扩展在此充实。
                  </p>
                </div>
              </div>
            </template>
          </div>
        </div>
      </div>
    </section>

    <section v-if="hasHistory" class="section-tight">
      <div class="container">
        <div class="section-mini-head">
          <div>
            <span class="eyebrow is-hot">TRAJECTORY / SELF ONLY</span>
            <h2>自身名次轨迹</h2>
          </div>
          <span class="badge badge-cold">{{ chart.coverage.weeks_in_window }} WEEKS</span>
        </div>

        <div class="trajectory-panel panel">
          <TrajectoryView
            :dates="song?.dates ?? []"
            :ranks="song?.ranks ?? []"
            :points="song?.points ?? []"
            :show-points="(song?.points_available_weeks ?? 0) > 0"
            kicker="HOT 100 名次轨迹"
            hint="Y 轴 1—100 反向排列；默认裁剪到在榜区间，离榜空窗以虚线桥接并标注「离榜 N 周」。"
            :foot-left="`POINTS TRACKED · ${song?.points_available_weeks ?? 0} / ${weekRows.length} WEEKS`"
            foot-right="自身轨迹点数周"
          />
        </div>
      </div>
    </section>

    <section v-if="hasStreaming && sFact && sTrace" class="section-tight streaming-detail">
      <div class="container">
        <div class="section-mini-head">
          <div>
            <span class="eyebrow">TOP STREAMING SONGS / SELF ONLY</span>
            <h2>流媒体周榜轨迹</h2>
          </div>
          <span class="badge badge-cold">{{ streaming.coverage.weeks_in_window }} WEEKS</span>
        </div>

        <div class="song-lower-grid">
          <div class="streaming-main">
            <div class="trajectory-panel panel">
              <TrajectoryView
                :dates="sTrace.dates"
                :ranks="sTrace.ranks"
                :show-points="false"
                kicker="STREAMING SONGS 名次轨迹"
                hint="Y 轴 1—100 反向排列；默认裁剪到在榜区间，可在下方全窗口缩略条上拖动选区。"
                :foot-left="`STREAMING SONGS · ${sFact.weeks_in_window} WEEKS IN WINDOW`"
                :foot-right="`最高 #${sFact.peak} · ${formatDate(sFact.peak_date)}`"
              />
            </div>

            <div class="week-table-panel">
              <div class="section-mini-head compact">
                <div>
                  <span class="eyebrow">STREAMING WEEK LOG</span>
                  <h2>流媒体周记录</h2>
                </div>
                <span class="mono dim">{{ streamingWeekRows.length }} WEEKS · 最新在上</span>
              </div>
              <div :key="`s-${id}`" class="week-table panel-flat">
                <div class="week-head">
                  <span>DATE</span>
                  <span>RANK</span>
                  <span>MOVE</span>
                  <span>CHART-IN</span>
                </div>
                <div
                  v-for="row in streamingWeekRows"
                  :key="row.date"
                  class="week-row"
                  :class="{ peak: row.isPeak }"
                >
                  <span class="week-date">{{ formatDate(row.date) }}</span>
                  <span class="week-rank" :class="{ first: row.rank === 1 }">#{{ row.rank }}</span>
                  <DeltaBadge :delta="row.delta" :is-new="row.isNew" compact />
                  <span class="week-points">{{ row.weeksOnChart ?? '—' }}</span>
                </div>
              </div>
            </div>
          </div>

          <aside class="song-side">
            <div class="side-card">
              <span class="eyebrow">STREAMING SONGS / FACTS</span>
              <dl>
                <div><dt>流媒体榜最高名次</dt><dd class="amber">#{{ sFact.peak }}</dd></div>
                <div>
                  <dt>峰值周</dt>
                  <dd>
                    {{ formatDate(sFact.peak_date) }}
                    <RouterLink
                      class="fact-week-link"
                      :to="{ path: '/streaming', query: { week: sFact.peak_date } }"
                    >
                      看该周榜 →
                    </RouterLink>
                  </dd>
                </div>
                <div><dt>窗口内首次在榜</dt><dd>{{ formatDate(sFact.first_date) }}</dd></div>
                <div><dt>最近在榜</dt><dd>{{ formatDate(sFact.last_date) }} · #{{ sFact.latest_rank }}</dd></div>
                <div><dt>窗口内在榜</dt><dd>{{ sFact.weeks_in_window }} 周</dd></div>
                <div><dt>官方 chart-in（最近在榜）</dt><dd>{{ sFact.weeks_on_chart ?? '—' }}</dd></div>
                <div><dt>最长连续在榜</dt><dd>{{ sFact.longest_run }} 周</dd></div>
                <div><dt>回榜次数</dt><dd>{{ sFact.reentries }}</dd></div>
                <div><dt>Top 3 / Top 10</dt><dd>{{ sFact.top3_weeks }} / {{ sFact.top10_weeks }} 周</dd></div>
              </dl>
            </div>
            <div class="side-card side-note">
              <span class="eyebrow">READING NOTE</span>
              <p>
                流媒体周榜名次沿单曲自身轨迹展开；周记录中的 CHART-IN 为官方页面标注的累计在榜周数。
              </p>
            </div>
          </aside>
        </div>
      </div>
    </section>

    <section v-if="hasHistory" class="section-tight">
      <div class="container song-lower-grid">
        <div class="week-table-panel">
          <div class="section-mini-head compact">
            <div>
              <span class="eyebrow">WEEK LOG</span>
              <h2>周记录</h2>
            </div>
            <span class="mono dim">{{ weekRows.length }} WEEKS · 最新在上</span>
          </div>
          <div :key="`h-${id}`" class="week-table panel-flat">
            <div class="week-head">
              <span>DATE</span>
              <span>RANK</span>
              <span>MOVE</span>
              <span>POINTS</span>
            </div>
            <div v-for="row in weekRows" :key="row.date" class="week-row" :class="{ peak: row.isPeak }">
              <span class="week-date">{{ formatDate(row.date) }}</span>
              <span class="week-rank" :class="{ first: row.rank === 1 }">#{{ row.rank }}</span>
              <DeltaBadge :delta="row.delta" :is-new="row.isNew" compact />
              <span class="week-points" :class="{ muted: row.points === null }">
                {{ formatNumber(row.points) }}
              </span>
            </div>
          </div>
        </div>

        <aside class="song-side">
          <div class="side-card">
            <span class="eyebrow">FACTS / WINDOW + OFFICIAL</span>
            <dl>
              <div><dt>最高里程碑</dt><dd class="amber">{{ highestLabel ?? '—' }}</dd></div>
              <template v-if="hasHistory">
                <div><dt>窗口内首次在榜</dt><dd>{{ formatDate(song?.first_date) }}</dd></div>
                <div><dt>窗口内最近在榜</dt><dd>{{ formatDate(song?.last_date) }}</dd></div>
                <div>
                  <dt>峰值周</dt>
                  <dd>
                    {{ formatDate(song?.peak_date) }}
                    <RouterLink
                      v-if="song?.peak_date"
                      class="fact-week-link"
                      :to="{ path: '/charts', query: { week: song.peak_date } }"
                    >
                      看该周榜 →
                    </RouterLink>
                  </dd>
                </div>
                <div><dt>窗口内在榜</dt><dd>{{ song?.weeks_in_window }} 周</dd></div>
                <div><dt>官方 chart-in（最近在榜）</dt><dd>{{ song?.weeks_on_chart ?? '—' }}</dd></div>
                <div><dt>最长连续在榜</dt><dd>{{ song?.longest_run }} 周</dd></div>
                <div><dt>回榜次数</dt><dd>{{ song?.reentries }}</dd></div>
                <div><dt>Top 3 / Top 10</dt><dd>{{ song?.top3_weeks }} / {{ song?.top10_weeks }} 周</dd></div>
                <div><dt>最高周点数</dt><dd>{{ formatNumber(song?.points_max) }}</dd></div>
                <div><dt>点数覆盖</dt><dd>{{ song?.points_available_weeks ?? 0 }} 周</dd></div>
              </template>
              <template v-else>
                <div><dt>Hot 100 轨迹</dt><dd>窗口外</dd></div>
                <div><dt>已核实突破事件</dt><dd>{{ events.length }} 条</dd></div>
              </template>
            </dl>
          </div>
          <div class="side-card side-note">
            <span class="eyebrow">READING NOTE</span>
            <p>
              本页点数沿单曲自身轨迹展开；首周指数用于呈现走势形状。
            </p>
          </div>
        </aside>
      </div>
    </section>

    <section v-if="hasHistory && song" class="section-tight song-compare-section">
      <div class="container">
        <div class="section-mini-head">
          <div>
            <span class="eyebrow is-hot">CROSS-SECTION / STANDING · PEERS · DUAL CHART</span>
            <h2>横向对比</h2>
          </div>
          <span class="badge badge-cold">{{ chartedSongCount }} 首有轨迹曲目 · {{ chart.coverage.weeks_in_window }} 周窗口</span>
        </div>

        <div class="song-compare-grid">
          <div class="compare-card panel standing-card">
            <div class="compare-card-head">
              <div>
                <span class="eyebrow">HISTORICAL STANDING</span>
                <h3>历史位置</h3>
              </div>
              <span class="compare-note">在窗口内 {{ chartedSongCount }} 首有轨迹曲目中的排名</span>
            </div>
            <div class="standing-list">
              <div v-for="item in standingRows" :key="item.key" class="standing-row">
                <div class="standing-head">
                  <span class="standing-label">{{ item.label }}<small>{{ item.en }}</small></span>
                  <span class="standing-value">{{ item.display }}</span>
                </div>
                <div class="standing-bar-row">
                  <div class="standing-bar"><i :style="{ width: `${item.bar}%` }"></i></div>
                  <span class="standing-rank">#{{ item.rank }}<small>/ {{ item.total }}</small></span>
                </div>
              </div>
              <p v-if="!standingRows.length" class="compare-empty">暂无可比的历史位置数据。</p>
            </div>
            <p v-if="no1Weeks" class="compare-foot">窗口内累计登顶 #1 共 {{ no1Weeks }} 周。</p>
          </div>

          <div v-if="dualRows.length" class="compare-card panel dual-card">
            <div class="compare-card-head">
              <div>
                <span class="eyebrow">HOT 100 × STREAMING SONGS</span>
                <h3>双榜对照</h3>
              </div>
              <span class="compare-note">同一窗口内两套榜单的口径差异</span>
            </div>
            <div class="dual-table">
              <div class="dual-row dual-head">
                <span>指标</span>
                <span class="align-right">HOT 100</span>
                <span class="align-right">STREAMING</span>
              </div>
              <div v-for="row in dualRows" :key="row.key" class="dual-row">
                <span class="dual-label">{{ row.label }}<small>{{ row.en }}</small></span>
                <span class="align-right dual-num is-hot">{{ row.hot }}</span>
                <span class="align-right dual-num is-cold">{{ row.stream }}</span>
              </div>
            </div>
          </div>

          <div class="compare-card panel artist-rank-card">
            <div class="compare-card-head">
              <div>
                <span class="eyebrow">SAME ARTIST / TOP TRACKS</span>
                <h3>同艺人曲目排行</h3>
              </div>
              <RouterLink
                v-if="artistProfile"
                :to="`/artists/${artistProfile.id}`"
                class="compare-note compare-link"
              >
                {{ artist }} · {{ artistChartTotal }} 首在榜 →
              </RouterLink>
              <span v-else class="compare-note">按在榜周数排序</span>
            </div>
            <div v-if="artistSongRanking.length" class="artist-rank-list">
              <RouterLink
                v-for="entry in artistSongRanking"
                :key="entry.song.id"
                :to="`/songs/${entry.song.id}`"
                class="artist-rank-row"
                :class="{ 'is-current': entry.song.id === song.id }"
                :aria-current="entry.song.id === song.id ? 'page' : undefined"
              >
                <span class="artist-rank-no">{{ String(entry.rank).padStart(2, '0') }}</span>
                <span class="artist-rank-copy">
                  <strong>{{ entry.song.title }}</strong>
                  <small>PEAK #{{ entry.song.peak }} · 最长连续 {{ entry.song.longest_run }} 周</small>
                </span>
                <span class="artist-rank-value">{{ entry.song.weeks_in_window }}<small>周</small></span>
              </RouterLink>
            </div>
            <p v-else class="compare-empty">暂无同艺人 Hot 100 曲目数据。</p>
          </div>

          <div class="compare-card panel debut-card">
            <div class="compare-card-head">
              <div>
                <span class="eyebrow">SAME-WEEK DEBUTS</span>
                <h3>同期首进</h3>
              </div>
              <RouterLink
                v-if="song.first_date"
                :to="{ path: '/charts', query: { week: song.first_date } }"
                class="compare-note compare-link"
              >
                {{ formatDate(song.first_date) }} 首进 · 同周共 {{ debutCount }} 首 →
              </RouterLink>
            </div>
            <div class="debut-list">
              <RouterLink
                v-for="peer in debutRows"
                :key="peer.id"
                :to="`/songs/${peer.id}`"
                class="debut-row"
                :class="{ 'is-current': peer.id === song.id }"
                :aria-current="peer.id === song.id ? 'page' : undefined"
              >
                <span class="debut-copy">
                  <strong>{{ peer.title }}</strong>
                  <small>{{ peer.artist }}</small>
                </span>
                <span class="debut-meta">
                  <b>#{{ peer.peak }}</b>
                  <small>{{ peer.weeks_in_window }} 周</small>
                </span>
              </RouterLink>
              <p v-if="debutCount <= 1" class="compare-empty">本曲是该周唯一首进的新曲。</p>
            </div>
            <p v-if="debutCount > debutRows.length" class="compare-foot">
              仅列出当前曲目与同周首进中在榜周数最高的 {{ debutRows.length - 1 }} 首，共 {{ debutCount }} 首。
            </p>
          </div>
        </div>
      </div>
    </section>

    <section class="section milestone-detail">
      <div class="container">
        <div class="section-mini-head">
          <div>
            <span class="eyebrow is-hot">STREAMING MILESTONES</span>
            <h2>流媒体阶梯</h2>
          </div>
          <span class="badge badge-amber">{{ highestLabel ?? '—' }}</span>
        </div>

        <div v-if="events.length" class="milestone-detail-grid">
          <div>
            <div class="event-list">
              <a
                v-for="event in events"
                :key="`${event.date}-${event.threshold}`"
                :href="event.source"
                target="_blank"
                rel="noreferrer"
                class="event-row"
              >
                <span class="event-threshold">{{ event.label }}</span>
                <span class="event-weeks">
                  <strong>{{ event.weeks ?? '—' }}</strong>
                  <small>{{ event.weeks === null ? '—' : '週' }}</small>
                </span>
                <span class="event-copy">
                  <strong>{{ formatDate(event.date) }}</strong>
                  <small>
                    {{ event.basis ? basisLabel[event.basis] : '—' }} ·
                    {{ regimeMeta[event.regime].scope }}
                  </small>
                </span>
                <span class="badge" :class="eventTone(event)">{{ eventSourceLabel(event) }}</span>
              </a>
            </div>
            <div class="milestone-context panel-flat">
              <span class="eyebrow">HOW THESE WEEKS ARE COUNTED</span>
              <p>
                周数按证据优先级取值：单曲稿「チャートインN週目」→ 突破周 Streaming Songs 周榜的
                「チャートイン」→ 该曲最近一次官方在榜周的 chart-in，chart-in 随在榜周递增。
              </p>
            </div>
            <p class="milestone-caveat">
              同一首歌的多次突破按 regime / basis 分别记录。
              来源：Billboard JAPAN 周报《ストリーミングまとめ》与单曲里程碑文章。
            </p>
          </div>
          <aside class="milestone-summary panel">
            <span class="eyebrow">HIGHEST STATUS</span>
            <div class="highest-number">{{ highestLabel ?? '—' }}</div>
            <p>官方专题页记录的最高里程碑档位。</p>
            <div class="milestone-basis-list">
              <div v-for="event in weeksEvents" :key="`${event.date}-${event.threshold}`">
                <span>{{ event.label }}</span>
                <strong>{{ event.weeks }} 週</strong>
                <small>{{ event.basis ? basisLabel[event.basis] : '' }} · {{ regimeMeta[event.regime].scope }}</small>
              </div>
            </div>
            <p v-if="!weeksEvents.length" class="milestone-no-weeks">
              周数记录随事件补全后在此展示。
            </p>
            <a
              v-if="events[0]"
              :href="events[0].source"
              target="_blank"
              rel="noreferrer"
              class="link-arrow milestone-source"
            >
              官方原文
              <svg viewBox="0 0 24 24" fill="none" aria-hidden="true">
                <path d="M5 12h13M13 6l6 6-6 6" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" />
              </svg>
            </a>
          </aside>
        </div>

        <div v-else-if="highest" class="hollow-ladder panel">
          <div class="hollow-copy">
            <span class="eyebrow">STATUS ONLY</span>
            <h3>最高里程碑 {{ highestLabel }}</h3>
            <p>
              收录于官方 {{ formatNumber(milestones.summary.songs) }} 首专题索引，以空心阶梯呈现最高档位。
            </p>
          </div>
          <div class="hollow-steps" aria-label="最高里程碑档位">
            <span
              v-for="step in statusSteps"
              :key="step.threshold"
              class="hollow-step"
              :class="{ filled: step.threshold < highest, current: step.threshold === highest }"
            >
              <i></i>
              <small>{{ step.label }}</small>
            </span>
          </div>
        </div>

        <div v-else class="no-milestone panel-flat">
          <span class="eyebrow">STREAMING LADDER</span>
          <p>后续流媒体档位更新时，阶梯将在此展开。</p>
        </div>
      </div>
    </section>

    <section v-if="related.length" class="section-tight related-section">
      <div class="container">
        <div class="section-mini-head">
          <div>
            <span class="eyebrow">NEXT FILES</span>
            <h2>继续浏览</h2>
          </div>
          <RouterLink to="/milestones" class="link-arrow">
            全部里程碑
            <svg viewBox="0 0 24 24" fill="none" aria-hidden="true">
              <path d="M5 12h13M13 6l6 6-6 6" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" />
            </svg>
          </RouterLink>
        </div>
        <div class="related-grid">
          <RouterLink
            v-for="item in related"
            :key="item.id"
            :to="`/songs/${item.id}`"
            class="related-card panel-flat"
          >
            <SongCover :title="item.title" :artist="item.artist" size="md" />
            <span class="related-copy">
              <strong>{{ item.title }}</strong>
              <small>{{ item.artist }}</small>
            </span>
            <span class="related-rank">{{ item.label }}</span>
          </RouterLink>
        </div>
      </div>
    </section>
  </div>

  <div v-else class="page not-found-page">
    <div class="container">
      <div class="not-found panel">
        <span class="eyebrow is-hot">404 / ATLAS</span>
        <h1 class="display-md">未找到<br />曲目</h1>
        <p>没有找到 ID 为 <code>{{ id }}</code> 的单曲。请检查链接，或从周榜重新进入。</p>
        <div class="hero-actions">
          <RouterLink to="/charts" class="btn btn-primary">回到周榜</RouterLink>
          <RouterLink to="/streaming" class="btn btn-ghost">流媒周榜</RouterLink>
          <RouterLink to="/milestones" class="btn btn-ghost">浏览里程碑</RouterLink>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.song-page {
  padding-top: 110px;
}

.song-hero {
  padding-top: clamp(28px, 4vw, 52px);
  padding-bottom: clamp(36px, 6vw, 76px);
}

.song-breadcrumb {
  display: flex;
  align-items: center;
  gap: 10px;
  color: var(--chrome-600);
  font-family: var(--font-mono);
  font-size: 8px;
  letter-spacing: 0.1em;
}

.song-breadcrumb a {
  color: var(--chrome-400);
}

.song-breadcrumb a:hover {
  color: var(--cyan);
}

.song-breadcrumb .mono {
  color: var(--chrome-600);
}

.song-hero-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.1fr) minmax(360px, 0.9fr);
  gap: clamp(28px, 5vw, 80px);
  align-items: stretch;
  margin-top: 22px;
}

.song-identity {
  display: grid;
  grid-template-columns: clamp(150px, 18vw, 230px) minmax(0, 1fr);
  gap: clamp(24px, 4vw, 48px);
  align-items: start;
}

.cover-wrap {
  position: relative;
}

.cover-note {
  display: block;
  margin-top: 10px;
  color: var(--chrome-600);
  font-family: var(--font-mono);
  font-size: 7px;
  letter-spacing: 0.06em;
  line-height: 1.5;
}

.song-copy {
  min-width: 0;
  padding-top: 2px;
}

.song-badges {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-bottom: 18px;
}

.song-copy h1 {
  max-width: 840px;
  font-family: var(--font-display);
  font-size: clamp(42px, 6vw, 84px);
  font-weight: 800;
  letter-spacing: -0.06em;
  line-height: 0.98;
  overflow-wrap: anywhere;
}

.song-artist {
  margin-top: 12px;
  color: var(--chrome-400);
  font-size: clamp(14px, 1.6vw, 18px);
}

.song-artist .artist-link {
  text-decoration: underline;
  text-decoration-color: var(--line-strong);
  text-underline-offset: 5px;
  transition: color var(--motion-fast), text-decoration-color var(--motion-fast);
}

.song-artist .artist-link:hover {
  color: var(--magenta);
  text-decoration-color: var(--magenta);
}

.song-stat-grid {
  display: grid;
  grid-template-columns: repeat(5, minmax(0, 1fr));
  gap: 14px;
  margin-top: 30px;
  padding-top: 20px;
  border-top: 1px solid var(--line);
}

.song-stat-grid > div {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.song-stat-grid span {
  color: var(--chrome-600);
  font-family: var(--font-mono);
  font-size: 7px;
  letter-spacing: 0.1em;
}

.song-stat-grid strong {
  color: var(--chrome-100);
  font-family: var(--font-mono);
  font-size: clamp(19px, 2.2vw, 28px);
  font-weight: 500;
  letter-spacing: -0.05em;
  line-height: 1.1;
  white-space: nowrap;
}

.song-stat-grid strong.is-amber {
  color: var(--amber);
  font-size: clamp(17px, 1.8vw, 24px);
}

.song-actions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 22px;
  margin-top: 28px;
}

.song-visual {
  position: relative;
  min-height: 460px;
  overflow: hidden;
}

.song-visual :deep(.helix-scene) {
  position: absolute;
  inset: 0;
}

.visual-stat {
  position: absolute;
  z-index: 3;
  right: 18px;
  top: 18px;
  display: flex;
  flex-direction: column;
  gap: 2px;
  padding: 10px 12px;
  border: 1px solid var(--line);
  border-radius: 8px;
  background: var(--overlay);
  backdrop-filter: blur(10px);
  pointer-events: none;
}

.visual-stat span {
  color: var(--chrome-600);
  font-family: var(--font-mono);
  font-size: 7px;
  letter-spacing: 0.1em;
}

.visual-stat strong {
  color: var(--chrome-100);
  font-family: var(--font-mono);
  font-size: 25px;
  font-weight: 500;
  letter-spacing: -0.06em;
  line-height: 1;
}

.visual-stat small {
  color: var(--chrome-600);
  font-size: 8px;
}

.visual-empty {
  position: absolute;
  inset: 0;
  display: grid;
  place-items: center;
  text-align: center;
  padding: 40px;
}

.visual-empty .orbit {
  position: absolute;
  top: 50%;
  left: 50%;
  border: 1px solid rgba(53, 230, 255, 0.18);
  border-radius: 50%;
  transform: translate(-50%, -50%);
}

.orbit-one {
  width: 62%;
  height: 36%;
  transform: translate(-50%, -50%) rotate(-24deg) !important;
}

.orbit-two {
  width: 78%;
  height: 48%;
  border-color: rgba(255, 45, 111, 0.15);
  transform: translate(-50%, -50%) rotate(26deg) !important;
}

.empty-core {
  position: absolute;
  top: 50%;
  left: 50%;
  width: 10px;
  height: 10px;
  border-radius: 50%;
  background: var(--magenta);
  transform: translate(-50%, -50%);
  box-shadow: 0 0 30px rgba(255, 45, 111, 0.8);
}

.visual-empty > div {
  position: relative;
  z-index: 2;
  max-width: 280px;
}

.visual-empty h3 {
  margin-top: 14px;
  font-family: var(--font-display);
  font-size: 30px;
  font-weight: 700;
  letter-spacing: -0.04em;
}

.visual-empty p {
  margin-top: 10px;
  color: var(--chrome-500);
  font-size: 11px;
  line-height: 1.7;
}

.section-mini-head {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 24px;
  margin-bottom: 24px;
}

.section-mini-head.compact {
  align-items: center;
  margin-bottom: 12px;
}

.section-mini-head h2 {
  margin-top: 10px;
  font-family: var(--font-display);
  font-size: clamp(30px, 3.8vw, 48px);
  font-weight: 700;
  letter-spacing: -0.045em;
}

.section-mini-head .dim {
  color: var(--chrome-600);
  font-size: 9px;
  letter-spacing: 0.08em;
}

.trajectory-panel {
  padding: clamp(20px, 3vw, 32px);
}

.song-lower-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.25fr) minmax(280px, 0.75fr);
  gap: clamp(26px, 4vw, 48px);
  align-items: start;
}

.streaming-main {
  display: grid;
  gap: clamp(20px, 3vw, 30px);
  min-width: 0;
}

.week-table {
  max-height: 540px;
  overflow-y: auto;
  overflow-x: hidden;
  overscroll-behavior: contain;
  scrollbar-gutter: stable;
}

.week-table::-webkit-scrollbar {
  width: 8px;
}

.week-table::-webkit-scrollbar-thumb {
  border: 2px solid transparent;
  border-radius: 999px;
  background: var(--thumb);
  background-clip: padding-box;
}

.week-table::-webkit-scrollbar-track {
  background: transparent;
}

.week-head,
.week-row {
  display: grid;
  grid-template-columns: minmax(120px, 1fr) 70px 62px 100px;
  align-items: center;
  gap: 14px;
  padding: 0 16px;
}

.week-head {
  position: sticky;
  top: 0;
  z-index: 3;
  min-height: 34px;
  background: var(--panel-solid);
  color: var(--chrome-600);
  font-family: var(--font-mono);
  font-size: 8px;
  letter-spacing: 0.1em;
}

.week-row {
  min-height: 48px;
  border-top: 1px solid var(--line-soft);
}

.week-row.peak {
  background: rgba(255, 45, 111, 0.035);
}

.week-date {
  color: var(--chrome-500);
  font-family: var(--font-mono);
  font-size: 10px;
}

.week-rank {
  color: var(--chrome-200);
  font-family: var(--font-mono);
  font-size: 14px;
}

.week-rank.first {
  color: var(--magenta-soft);
}

.week-points {
  color: var(--chrome-200);
  font-family: var(--font-mono);
  font-size: 11px;
  text-align: right;
}

.week-points.muted {
  color: var(--chrome-600);
}

.song-side {
  display: grid;
  gap: 12px;
}

.side-card {
  padding: 20px;
  border: 1px solid var(--line);
  border-radius: 14px;
  background: var(--panel-2);
}

.side-card dl {
  margin: 16px 0 0;
}

.side-card dl > div {
  display: flex;
  justify-content: space-between;
  gap: 14px;
  padding: 8px 0;
  border-top: 1px solid var(--line-soft);
  font-size: 10px;
}

.side-card dt {
  color: var(--chrome-600);
}

.side-card dd {
  margin: 0;
  color: var(--chrome-300, var(--chrome-200));
  font-family: var(--font-mono);
  font-size: 10px;
  text-align: right;
}

.side-card dd.amber {
  color: var(--amber);
}

.side-note p {
  margin-top: 14px;
  color: var(--chrome-500);
  font-size: 10px;
  line-height: 1.8;
}

.milestone-detail {
  border-top: 1px solid var(--line-soft);
  border-bottom: 1px solid var(--line-soft);
  background: var(--panel-2);
}

.milestone-detail-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.25fr) minmax(280px, 0.75fr);
  gap: clamp(26px, 4vw, 48px);
  align-items: start;
}

.event-list {
  display: flex;
  flex-direction: column;
  border-top: 1px solid var(--line-soft);
}

.event-row {
  display: grid;
  grid-template-columns: 54px 74px minmax(0, 1fr) auto;
  align-items: center;
  gap: 14px;
  min-height: 64px;
  padding: 10px 6px;
  border-bottom: 1px solid var(--line-soft);
  color: var(--chrome-200);
  transition:
    background var(--motion-fast),
    padding var(--motion-fast);
}

.event-row:hover {
  background: var(--hover);
  padding-left: 12px;
}

.event-threshold {
  color: var(--amber);
  font-family: var(--font-mono);
  font-size: 13px;
  letter-spacing: -0.02em;
}

.event-weeks {
  display: flex;
  align-items: baseline;
  gap: 3px;
}

.event-weeks strong {
  color: var(--chrome-100);
  font-family: var(--font-mono);
  font-size: 24px;
  font-weight: 500;
  letter-spacing: -0.06em;
  line-height: 1;
}

.event-weeks small {
  color: var(--chrome-600);
  font-family: var(--font-mono);
  font-size: 7px;
  letter-spacing: 0.08em;
}

.event-copy {
  display: flex;
  flex-direction: column;
  gap: 3px;
  min-width: 0;
}

.event-copy strong {
  color: var(--chrome-200);
  font-family: var(--font-mono);
  font-size: 11px;
  font-weight: 500;
}

.event-copy small {
  overflow: hidden;
  color: var(--chrome-600);
  font-size: 9px;
  line-height: 1.5;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.milestone-no-weeks {
  margin-top: 14px;
  color: var(--chrome-600);
  font-size: 10px;
  line-height: 1.7;
}

.milestone-caveat {
  margin-top: 14px;
  color: var(--chrome-600);
  font-size: 9px;
  line-height: 1.7;
}

.milestone-context {
  margin-top: 14px;
  padding: 16px 18px;
}

.milestone-context p {
  margin-top: 8px;
  color: var(--chrome-500);
  font-size: 10px;
  line-height: 1.8;
}

.milestone-summary {
  padding: 22px;
}

.highest-number {
  margin-top: 18px;
  color: var(--amber);
  font-family: var(--font-mono);
  font-size: clamp(64px, 8vw, 104px);
  font-weight: 500;
  letter-spacing: -0.1em;
  line-height: 0.8;
}

.milestone-summary > p {
  margin-top: 18px;
  color: var(--chrome-500);
  font-size: 10px;
  line-height: 1.8;
}

.milestone-basis-list {
  margin-top: 20px;
  border-top: 1px solid var(--line-soft);
}

.milestone-basis-list > div {
  display: grid;
  grid-template-columns: 44px 58px minmax(0, 1fr);
  gap: 8px;
  align-items: baseline;
  padding: 10px 0;
  border-bottom: 1px solid var(--line-soft);
}

.milestone-basis-list span {
  color: var(--amber);
  font-family: var(--font-mono);
  font-size: 10px;
}

.milestone-basis-list strong {
  color: var(--chrome-200);
  font-family: var(--font-mono);
  font-size: 11px;
  font-weight: 500;
}

.milestone-basis-list small {
  color: var(--chrome-600);
  font-size: 8px;
  line-height: 1.4;
}

.milestone-source {
  display: inline-flex;
  margin-top: 16px;
  font-size: 9px;
}

.hollow-ladder {
  display: grid;
  grid-template-columns: 0.8fr 1.2fr;
  gap: 30px;
  align-items: center;
  padding: clamp(24px, 4vw, 44px);
}

.hollow-copy h3 {
  margin-top: 16px;
  font-family: var(--font-display);
  font-size: clamp(24px, 3vw, 36px);
  font-weight: 700;
  letter-spacing: -0.04em;
}

.hollow-copy p {
  margin-top: 14px;
  color: var(--chrome-500);
  font-size: 11px;
  line-height: 1.8;
}

.hollow-steps {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  align-items: center;
}

.hollow-step {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;
  min-width: 32px;
}

.hollow-step i {
  display: block;
  width: 22px;
  height: 22px;
  border: 1px solid var(--line-strong);
  border-radius: 4px;
  background: transparent;
}

.hollow-step.filled i {
  border-color: rgba(255, 179, 71, 0.6);
  background: rgba(255, 179, 71, 0.16);
  box-shadow: 0 0 12px rgba(255, 179, 71, 0.15);
}

.hollow-step.current i {
  border-color: var(--amber);
  box-shadow: 0 0 20px rgba(255, 179, 71, 0.34);
}

.hollow-step small {
  color: var(--chrome-600);
  font-family: var(--font-mono);
  font-size: 7px;
}

.hollow-step.current small {
  color: var(--amber);
}

.no-milestone {
  padding: 26px;
}

.no-milestone p {
  margin-top: 10px;
  color: var(--chrome-500);
  font-size: 11px;
}

.related-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 12px;
}

.related-card {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px;
  transition:
    border-color var(--motion-fast),
    background var(--motion-fast);
}

.related-card:hover {
  border-color: var(--line-strong);
  background: var(--hover);
}

.related-copy {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
  flex: 1;
}

.related-copy strong {
  overflow: hidden;
  font-size: 11px;
  font-weight: 500;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.related-copy small {
  overflow: hidden;
  color: var(--chrome-500);
  font-size: 9px;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.related-rank {
  color: var(--chrome-400);
  font-family: var(--font-mono);
  font-size: 10px;
}

.not-found-page {
  display: grid;
  place-items: center;
  min-height: 100vh;
}

.not-found {
  max-width: 640px;
  padding: clamp(30px, 6vw, 64px);
}

.not-found h1 {
  margin-top: 20px;
}

.not-found p {
  margin-top: 20px;
  color: var(--chrome-500);
  font-size: 12px;
  line-height: 1.8;
}

.not-found code {
  color: var(--cyan);
  font-family: var(--font-mono);
}

.not-found .hero-actions {
  display: flex;
  gap: 12px;
  margin-top: 28px;
}

.song-compare-section {
  padding-top: 6px;
}

.song-compare-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 18px;
  align-items: start;
}

.compare-card {
  min-width: 0;
  padding: clamp(18px, 2.4vw, 28px);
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
  font-size: clamp(20px, 2.2vw, 26px);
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

.compare-link {
  transition: color var(--motion-fast);
}

.compare-link:hover {
  color: var(--magenta);
}

.compare-foot {
  margin-top: 14px;
  padding-top: 12px;
  border-top: 1px solid var(--line-soft);
  color: var(--chrome-600);
  font-size: 9px;
  line-height: 1.7;
}

.compare-empty {
  padding: 18px 0 6px;
  color: var(--chrome-600);
  font-size: 11px;
  line-height: 1.7;
}

.standing-list {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.standing-row {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.standing-head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 12px;
}

.standing-label {
  color: var(--chrome-300);
  font-size: 12px;
}

.standing-label small {
  margin-left: 8px;
  color: var(--chrome-600);
  font-family: var(--font-mono);
  font-size: 8px;
  letter-spacing: 0.08em;
}

.standing-value {
  color: var(--chrome-100);
  font-family: var(--font-mono);
  font-size: 13px;
  font-weight: 500;
  font-variant-numeric: tabular-nums;
}

.standing-bar-row {
  display: flex;
  align-items: center;
  gap: 10px;
}

.standing-bar {
  flex: 1;
  height: 6px;
  border-radius: 999px;
  background: var(--track);
  overflow: hidden;
}

.standing-bar i {
  display: block;
  height: 100%;
  border-radius: 999px;
  background: linear-gradient(90deg, var(--cyan), var(--magenta));
}

.standing-rank {
  min-width: 78px;
  color: var(--chrome-300);
  font-family: var(--font-mono);
  font-size: 10px;
  text-align: right;
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
}

.standing-rank small {
  color: var(--chrome-600);
  font-size: 8px;
}

.dual-table {
  display: flex;
  flex-direction: column;
}

.dual-row {
  display: grid;
  grid-template-columns: minmax(0, 1.4fr) minmax(0, 0.9fr) minmax(0, 0.9fr);
  gap: 10px;
  align-items: center;
  padding: 8px 0;
  border-bottom: 1px solid var(--line-soft);
}

.dual-row:last-child {
  border-bottom: 0;
}

.dual-head {
  padding-top: 0;
  color: var(--chrome-600);
  font-family: var(--font-mono);
  font-size: 8px;
  letter-spacing: 0.08em;
}

.dual-label {
  color: var(--chrome-300);
  font-size: 12px;
}

.dual-label small {
  display: block;
  margin-top: 1px;
  color: var(--chrome-600);
  font-family: var(--font-mono);
  font-size: 7px;
  letter-spacing: 0.08em;
}

.dual-num {
  font-family: var(--font-mono);
  font-size: 11px;
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
}

.dual-num.is-hot {
  color: var(--magenta);
}

.dual-num.is-cold {
  color: var(--cyan);
}

.align-right {
  text-align: right;
}

.artist-rank-list,
.debut-list {
  display: flex;
  flex-direction: column;
}

.artist-rank-row {
  display: grid;
  grid-template-columns: 26px minmax(0, 1fr) auto;
  gap: 10px;
  align-items: center;
  padding: 10px 8px;
  border-radius: 8px;
  transition: background var(--motion-fast);
}

.artist-rank-row + .artist-rank-row,
.debut-row + .debut-row {
  border-top: 1px solid var(--line-soft);
}

.artist-rank-row:hover,
.debut-row:hover {
  background: var(--hover);
}

.artist-rank-no {
  color: var(--chrome-600);
  font-family: var(--font-mono);
  font-size: 9px;
}

.artist-rank-copy,
.debut-copy {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
}

.artist-rank-copy strong,
.debut-copy strong {
  overflow: hidden;
  color: var(--chrome-200);
  font-family: var(--font-display);
  font-size: 13px;
  font-weight: 600;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.artist-rank-copy small,
.debut-copy small {
  overflow: hidden;
  color: var(--chrome-600);
  font-family: var(--font-mono);
  font-size: 8px;
  letter-spacing: 0.03em;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.artist-rank-value {
  color: var(--chrome-100);
  font-family: var(--font-mono);
  font-size: 13px;
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
}

.artist-rank-value small {
  margin-left: 2px;
  color: var(--chrome-600);
  font-size: 8px;
}

.debut-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 10px 8px;
  border-radius: 8px;
  transition: background var(--motion-fast);
}

.debut-meta {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 2px;
  font-family: var(--font-mono);
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
}

.debut-meta b {
  color: var(--cyan);
  font-size: 12px;
  font-weight: 500;
}

.debut-meta small {
  color: var(--chrome-600);
  font-size: 8px;
}

.artist-rank-row.is-current,
.debut-row.is-current {
  background: linear-gradient(90deg, rgba(230, 36, 95, 0.13), transparent 78%);
  box-shadow: inset 2px 0 0 var(--magenta);
}

.artist-rank-row.is-current .artist-rank-copy strong,
.debut-row.is-current .debut-copy strong {
  color: var(--chrome-100);
}

.artist-rank-row.is-current .artist-rank-no {
  color: var(--magenta);
}

@media (max-width: 1060px) {
  .song-compare-grid {
    grid-template-columns: 1fr;
  }

  .song-hero-grid {
    grid-template-columns: 1fr;
  }

  .song-visual {
    min-height: 400px;
  }

  .song-lower-grid,
  .milestone-detail-grid {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 760px) {
  .compare-card-head {
    align-items: flex-start;
    flex-direction: column;
    gap: 8px;
  }

  .compare-note {
    text-align: left;
  }
}

@media (max-width: 760px) {
  .song-page {
    padding-top: 96px;
  }

  .song-identity {
    grid-template-columns: 1fr;
  }

  .cover-wrap {
    width: min(52vw, 200px);
  }

  .song-copy h1 {
    font-size: clamp(38px, 11vw, 64px);
  }

  .song-stat-grid {
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 16px;
  }

  .song-stat-grid > div:nth-child(4),
  .song-stat-grid > div:nth-child(5) {
    grid-column: span 1;
  }

  .section-mini-head {
    align-items: flex-start;
    flex-direction: column;
    gap: 12px;
  }

  .hollow-ladder {
    grid-template-columns: 1fr;
  }

  .related-grid {
    grid-template-columns: 1fr;
  }

  .week-head,
  .week-row {
    grid-template-columns: minmax(105px, 1fr) 54px 56px;
    gap: 8px;
    padding-inline: 12px;
  }

  .week-head span:last-child,
  .week-row .week-points {
    display: none;
  }

  .event-row {
    grid-template-columns: 42px 58px minmax(0, 1fr);
    gap: 10px;
  }

  .event-row .badge {
    display: none;
  }
}

@media (max-width: 520px) {
  .song-stat-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .song-visual {
    min-height: 340px;
  }

  .visual-stat {
    display: none;
  }

  .not-found .hero-actions {
    flex-direction: column;
    align-items: stretch;
  }
}

.fact-week-link {
  margin-left: 8px;
  color: var(--cyan);
  font-family: var(--font-mono);
  font-size: 8px;
  letter-spacing: 0.06em;
  white-space: nowrap;
  transition: color var(--motion-fast);
}

.fact-week-link:hover {
  color: var(--chrome-100);
}
</style>
