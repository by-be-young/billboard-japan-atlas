<script setup lang="ts">
import { computed, onMounted, watchEffect } from 'vue'
import { useRoute } from 'vue-router'
import SongCover from '@/components/SongCover.vue'
import RankHelixScene from '@/components/RankHelixScene.vue'
import RankChart from '@/components/RankChart.vue'
import PointsTrace from '@/components/PointsTrace.vue'
import DeltaBadge from '@/components/DeltaBadge.vue'
import { basisLabel, chart, milestones, regimeMeta, songList, songMap, statusById } from '@/lib/data'
import { formatDate, formatNumber } from '@/lib/format'
import type { MilestoneEvent } from '@/lib/types'

const route = useRoute()
const id = computed(() => String(route.params.id ?? ''))
const song = computed(() => songMap[id.value])
const status = computed(() => statusById.get(id.value))
const title = computed(() => song.value?.title ?? status.value?.title ?? '未知曲目')
const artist = computed(() => song.value?.artist ?? status.value?.artist ?? '—')
const events = computed<MilestoneEvent[]>(() =>
  [...(song.value?.events ?? [])].sort(
    (a, b) => b.date.localeCompare(a.date) || b.threshold - a.threshold,
  ),
)
const weeksEvents = computed(() => events.value.filter((event) => event.weeks !== null))
const hasHistory = computed(() => Boolean(song.value?.has_history))
const highest = computed(() => song.value?.status_highest ?? status.value?.highest ?? null)
const highestLabel = computed(() => (highest.value ? `${highest.value}億` : null))
const onLatestChart = computed(() => Boolean(song.value?.last_date === chart.date))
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
  if (!song.value) return []
  return songList
    .filter((item) => item.id !== song.value?.id)
    .sort((a, b) => {
      const artistA = a.artist === artist.value ? 0 : 1
      const artistB = b.artist === artist.value ? 0 : 1
      if (artistA !== artistB) return artistA - artistB
      return (a.latest_rank ?? 999) - (b.latest_rank ?? 999)
    })
    .slice(0, 3)
})

const exists = computed(() => Boolean(song.value || status.value || events.value.length))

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
          <span>SONG FILE</span>
          <span>/</span>
          <span class="mono">{{ id }}</span>
        </div>

        <div class="song-hero-grid">
          <div class="song-identity">
            <div class="cover-wrap">
              <SongCover :title="title" :artist="artist" size="lg" :rank="song?.latest_rank" />
              <span class="cover-note">ABSTRACT SLEEVE / NO COVER REPRODUCTION</span>
            </div>

            <div class="song-copy">
              <div class="song-badges">
                <span v-if="onLatestChart && song?.latest_rank" class="badge badge-hot">RANK #{{ song.latest_rank }}</span>
                <span v-if="highestLabel" class="badge badge-amber">{{ highestLabel }} MILESTONE</span>
                <span v-if="events.length" class="badge badge-mint">{{ events.length }} DATED EVENTS</span>
                <span v-if="!hasHistory" class="badge">NO HOT 100 TRACE</span>
                <span class="badge badge-cold">ALT / ID {{ id.replace('s_', '').slice(0, 6) }}</span>
              </div>
              <h1>{{ title }}</h1>
              <p class="song-artist">{{ artist }}</p>

              <div class="song-stat-grid">
                <div>
                  <span>LATEST</span>
                  <strong>{{ onLatestChart && song?.latest_rank ? `#${song.latest_rank}` : '—' }}</strong>
                </div>
                <div>
                  <span>PEAK</span>
                  <strong>{{ song?.peak ? `#${song.peak}` : '—' }}</strong>
                </div>
                <div>
                  <span>WEEKS</span>
                  <strong>{{ hasHistory ? song?.weeks_in_window : '—' }}</strong>
                </div>
                <div>
                  <span>TOP 10 WKS</span>
                  <strong>{{ hasHistory ? song?.top10_weeks : '—' }}</strong>
                </div>
                <div>
                  <span>STREAMING</span>
                  <strong class="is-amber">{{ highestLabel ?? '未公開' }}</strong>
                </div>
              </div>

              <div class="song-actions">
                <RouterLink to="/charts" class="btn btn-ghost">返回周榜</RouterLink>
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
            <template v-else>
              <div class="visual-empty">
                <span class="orbit orbit-one"></span>
                <span class="orbit orbit-two"></span>
                <span class="empty-core"></span>
                <div>
                  <span class="eyebrow">NO HOT 100 TRACE IN WINDOW</span>
                  <h3>这段窗口里没有轨迹</h3>
                  <p>
                    该曲在 {{ chart.coverage.window_from }} → {{ chart.coverage.window_to }} 的
                    {{ chart.coverage.weeks_in_window }} 周内没有进入 Hot 100；官方里程碑事实仍然保留。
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
            <h2>只和自己的过去比较。</h2>
          </div>
          <span class="badge badge-cold">{{ chart.coverage.weeks_in_window }} WEEKS · NO IMPUTATION</span>
        </div>

        <div class="trajectory-panel panel">
          <div class="trajectory-top">
            <div>
              <span>名次轨迹</span>
              <small>{{ chart.coverage.window_from }} → {{ chart.coverage.window_to }}；Y 轴 1—100，反向排列；缺口表示未进入前 100，不补线。</small>
            </div>
            <div class="trajectory-legend">
              <span><i class="line"></i> RANK</span>
              <span><i class="dot"></i> CHART WEEK</span>
            </div>
          </div>
          <RankChart :dates="song?.dates ?? []" :ranks="song?.ranks ?? []" />
          <div class="trajectory-divider"></div>
          <PointsTrace :dates="song?.dates ?? []" :points="song?.points ?? []" />
          <div class="trajectory-foot">
            <span>POINTS COVERAGE {{ song?.points_available_weeks ?? 0 }} / {{ weekRows.length }} CHART WEEKS</span>
            <span>点数缺失不插值 · 只展示官方公开值</span>
          </div>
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
            <span class="mono dim">{{ weekRows.length }} WEEKS</span>
          </div>
          <div class="week-table panel-flat">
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
              <div><dt>最高里程碑</dt><dd class="amber">{{ highestLabel ?? '未公开' }}</dd></div>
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
                <div><dt>最高周点数（公开区）</dt><dd>{{ formatNumber(song?.points_max) }}</dd></div>
                <div><dt>点数覆盖</dt><dd>{{ song?.points_available_weeks ?? 0 }} 周</dd></div>
              </template>
              <template v-else>
                <div><dt>Hot 100 轨迹</dt><dd>窗口内未上榜</dd></div>
                <div><dt>已核实突破事件</dt><dd>{{ events.length }} 条</dd></div>
              </template>
            </dl>
          </div>
          <div class="side-card side-note">
            <span class="eyebrow">READING NOTE</span>
            <p>
              本页的点数只属于这首歌。没有「生涯总点数」、没有「平均点数」、没有和其他歌的分数排名。
              51–100 名的点数缺失保留为 —。
            </p>
          </div>
        </aside>
      </div>
    </section>

    <section class="section milestone-detail">
      <div class="container">
        <div class="section-mini-head">
          <div>
            <span class="eyebrow is-hot">STREAMING MILESTONES</span>
            <h2>流媒体阶梯</h2>
          </div>
          <span class="badge badge-amber">{{ highestLabel ?? 'NO 1億+ STATUS' }}</span>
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
                  <small>{{ event.weeks === null ? 'NO WEEKS' : '週' }}</small>
                </span>
                <span class="event-copy">
                  <strong>{{ formatDate(event.date) }}</strong>
                  <small>
                    {{ event.basis ? basisLabel[event.basis] : '周数未解析' }} ·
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
                「チャートイン」→ 该曲最近一次官方在榜周的 chart-in（chart-in 只在在榜周递增，缺周不计）。
                显示 — 表示窗口内没有可核实的在榜锚点，不估算、不补造。
              </p>
            </div>
            <p class="milestone-caveat">
              同一首歌的多次突破可能落在不同 regime / basis；跨 regime 的周数只作记录，不做排名。
              来源：Billboard JAPAN 周报《ストリーミングまとめ》与单曲里程碑文章。
            </p>
          </div>
          <aside class="milestone-summary panel">
            <span class="eyebrow">HIGHEST STATUS</span>
            <div class="highest-number">{{ highestLabel ?? '—' }}</div>
            <p>官方专题页记录的最高档位；它只证明「到过」，不自动生成突破日期。</p>
            <div class="milestone-basis-list">
              <div v-for="event in weeksEvents" :key="`${event.date}-${event.threshold}`">
                <span>{{ event.label }}</span>
                <strong>{{ event.weeks }} 週</strong>
                <small>{{ event.basis ? basisLabel[event.basis] : '' }} · {{ regimeMeta[event.regime].scope }}</small>
              </div>
            </div>
            <p v-if="!weeksEvents.length" class="milestone-no-weeks">
              这些事件在窗口内都没有可核实的在榜锚点，因此没有周数。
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
            <span class="eyebrow">STATUS ONLY / NO DATE</span>
            <h3>已突破 {{ highestLabel }}，但日期未公布。</h3>
            <p>
              这首歌出现在官方 {{ formatNumber(milestones.summary.songs) }} 首索引中，但在周报与单曲稿里都没有可核实的突破周记录。我们只画空心阶梯，
              不根据发行日或推测补一个日期。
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
          <span class="eyebrow">NO 1億+ STATUS</span>
          <p>该曲尚未进入官方 1 億+ 专题索引，或本次种子数据未覆盖其里程碑。</p>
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
            <span class="related-rank">{{ item.latest_rank ? `#${item.latest_rank}` : item.status_label ?? '—' }}</span>
          </RouterLink>
        </div>
      </div>
    </section>
  </div>

  <div v-else class="page not-found-page">
    <div class="container">
      <div class="not-found panel">
        <span class="eyebrow is-hot">404 / SONG NOT FOUND</span>
        <h1 class="display-md">这条轨道<br />不存在。</h1>
        <p>没有找到 ID 为 <code>{{ id }}</code> 的单曲。它可能不在本次种子窗口，也可能链接有误。</p>
        <div class="hero-actions">
          <RouterLink to="/charts" class="btn btn-primary">回到周榜</RouterLink>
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
  background: rgba(5, 6, 10, 0.58);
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

.trajectory-top {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 20px;
  margin-bottom: 10px;
}

.trajectory-top > div:first-child {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.trajectory-top span {
  color: var(--chrome-300, var(--chrome-200));
  font-size: 12px;
}

.trajectory-top small {
  color: var(--chrome-600);
  font-size: 9px;
}

.trajectory-legend {
  display: flex;
  gap: 14px;
  color: var(--chrome-600);
  font-family: var(--font-mono);
  font-size: 8px;
}

.trajectory-legend span {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  color: var(--chrome-600);
  font-size: 8px;
}

.trajectory-legend i.line {
  width: 16px;
  height: 1px;
  background: var(--cyan);
}

.trajectory-legend i.dot {
  width: 5px;
  height: 5px;
  border-radius: 50%;
  background: var(--magenta);
}

.trajectory-divider {
  height: 1px;
  margin: 18px 0 10px;
  background: var(--line-soft);
}

.trajectory-foot {
  display: flex;
  justify-content: space-between;
  gap: 16px;
  margin-top: 10px;
  padding-top: 10px;
  border-top: 1px solid var(--line-soft);
  color: var(--chrome-600);
  font-family: var(--font-mono);
  font-size: 8px;
  letter-spacing: 0.04em;
}

.song-lower-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.25fr) minmax(280px, 0.75fr);
  gap: clamp(26px, 4vw, 48px);
  align-items: start;
}

.week-table {
  overflow: hidden;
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
  min-height: 34px;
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
  background: rgba(11, 13, 20, 0.55);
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
  background: rgba(7, 9, 16, 0.34);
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
  background: rgba(232, 236, 244, 0.028);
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
  background: rgba(232, 236, 244, 0.035);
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

@media (max-width: 1060px) {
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

  .trajectory-top {
    flex-direction: column;
  }

  .trajectory-foot {
    flex-direction: column;
    gap: 5px;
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
