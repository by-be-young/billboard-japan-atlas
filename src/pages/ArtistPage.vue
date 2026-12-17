<script setup lang="ts">
import { computed, onMounted, watchEffect } from 'vue'
import { useRoute } from 'vue-router'
import TrajectoryView from '@/components/TrajectoryView.vue'
import RankSparkline from '@/components/RankSparkline.vue'
import SongCover from '@/components/SongCover.vue'
import { artistList, artistMap } from '@/lib/artists'
import { basisShort, chart } from '@/lib/data'
import { formatDate } from '@/lib/format'

const PEER_RANGE = 2

const route = useRoute()
const id = computed(() => String(route.params.id ?? ''))
const artist = computed(() => artistMap.get(id.value))
const bestSong = computed(() => artist.value?.bestSong ?? null)
const events = computed(() => artist.value?.milestoneEvents ?? [])
const resolvedEvents = computed(() => events.value.filter((event) => event.weeks !== null))
const songRows = computed(() => artist.value?.songs ?? [])
const peerRows = computed(() => {
  const current = artist.value
  if (!current) return []
  const start = Math.max(0, current.rank - 1 - PEER_RANGE)
  return artistList.slice(start, start + PEER_RANGE * 2 + 1)
})

function eventTone(basis: string | null) {
  if (basis === 'official_stated') return 'badge-amber'
  if (basis === 'official_chart') return 'badge-cold'
  if (basis === 'computed_chart') return 'badge-mint'
  return ''
}

watchEffect(() => {
  document.title = artist.value
    ? `${artist.value.name} · 艺人档案 · J-Chart Atlas`
    : '艺人档案 · J-Chart Atlas'
})

onMounted(() => {
  if (!artist.value) document.title = '艺人档案 · J-Chart Atlas'
})
</script>

<template>
  <div v-if="artist" class="page artist-page">
    <section class="artist-hero">
      <div class="container">
        <div class="artist-breadcrumb">
          <RouterLink to="/">首页</RouterLink>
          <span>/</span>
          <RouterLink to="/artists">艺人索引</RouterLink>
          <span>/</span>
          <span>ARTIST FILE</span>
          <span>/</span>
          <span class="mono">{{ artist.id }}</span>
        </div>

        <div class="artist-hero-grid">
          <div class="artist-identity">
            <span class="eyebrow is-hot">ARTIST FILE / 艺人档案</span>
            <h1 class="artist-name">{{ artist.name }}</h1>

            <div class="artist-badges">
              <span class="badge badge-hot">HOT 100 · {{ artist.chartedCount }} 首在榜</span>
              <span v-if="artist.peak" class="badge badge-cold">PEAK #{{ artist.peak }}</span>
              <span v-if="artist.champions.length" class="badge badge-amber">{{ artist.champions.length }} 首冠军曲</span>
              <span v-if="artist.highestStatus" class="badge badge-mint">STREAMING {{ artist.highestStatus }}億</span>
              <span class="badge">INDEX NO.{{ String(artist.rank).padStart(2, '0') }}</span>
            </div>

            <p class="artist-lede">
              Hot 100 收录 {{ artist.chartedCount }} 首在榜曲目，最高峰值
              <strong>#{{ artist.peak ?? '—' }}</strong>
              <template v-if="artist.peakSong">（{{ artist.peakSong.title }}）</template>
              <template v-if="artist.champions.length">，其中 {{ artist.champions.length }} 首登顶冠军</template>；
              目录收录 {{ artist.totalSongs }} 首曲目<template v-if="artist.milestoneEvents.length">，流媒体里程碑
              {{ artist.milestoneEvents.length }} 条</template>。
            </p>

            <div class="artist-stat-grid">
              <div>
                <span>收录曲目</span>
                <strong>{{ artist.totalSongs }}</strong>
              </div>
              <div>
                <span>Hot 100 在榜</span>
                <strong>{{ artist.chartedCount }}</strong>
              </div>
              <div>
                <span>最高峰值</span>
                <strong>{{ artist.peak ? `#${artist.peak}` : '—' }}</strong>
              </div>
              <div>
                <span>冠军曲</span>
                <strong>{{ artist.champions.length }}</strong>
              </div>
              <div>
                <span>TOP 10 曲目</span>
                <strong>{{ artist.top10Songs }}</strong>
              </div>
              <div>
                <span>最长在榜</span>
                <strong>
                  {{ artist.longestRun || '—' }}
                  <small v-if="artist.longestRun">周</small>
                </strong>
              </div>
              <div>
                <span>最高流媒体</span>
                <strong class="is-amber">{{ artist.highestStatus ? `${artist.highestStatus}億` : '—' }}</strong>
              </div>
              <div>
                <span>里程碑事件</span>
                <strong>{{ artist.milestoneEvents.length }}</strong>
              </div>
            </div>

            <div class="artist-actions">
              <RouterLink to="/artists" class="btn btn-ghost">艺人索引</RouterLink>
              <RouterLink v-if="bestSong" :to="`/songs/${bestSong.id}`" class="btn btn-primary">
                代表作轨迹
                <svg viewBox="0 0 24 24" fill="none" aria-hidden="true">
                  <path d="M5 12h13M13 6l6 6-6 6" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" />
                </svg>
              </RouterLink>
              <RouterLink to="/charts" class="btn btn-ghost">Hot 100 周榜</RouterLink>
            </div>
          </div>

          <aside class="artist-visual panel">
            <div class="artist-orbit" aria-hidden="true">
              <span class="orbit-ring ring-one"></span>
              <span class="orbit-ring ring-two"></span>
              <span class="orbit-ring ring-three"></span>
              <span class="orbit-core">{{ artist.name.slice(0, 1) }}</span>
              <span class="orbit-spark spark-one"></span>
              <span class="orbit-spark spark-two"></span>
              <span class="orbit-spark spark-three"></span>
            </div>
            <div class="artist-visual-meta">
              <span class="eyebrow">ARTIST NO.{{ String(artist.rank).padStart(2, '0') }} / {{ artist.id.toUpperCase() }}</span>
              <h2>{{ artist.name }}</h2>
              <div class="artist-visual-tags">
                <span class="badge badge-hot">HOT 100</span>
                <span v-if="artist.highestStatus" class="badge badge-mint">STREAMING {{ artist.highestStatus }}億</span>
                <span v-if="artist.champions.length" class="badge badge-amber">{{ artist.champions.length }} × NO.1</span>
                <span v-if="artist.top10Songs" class="badge badge-cold">{{ artist.top10Songs }} 首 TOP 10</span>
              </div>
            </div>
          </aside>
        </div>
      </div>
    </section>

    <section v-if="bestSong && bestSong.has_history" class="section-tight">
      <div class="container">
        <div class="section-mini-head">
          <div>
            <span class="eyebrow is-hot">REPRESENTATIVE TRACK / {{ artist.name }}</span>
            <h2>代表作轨迹</h2>
          </div>
          <RouterLink :to="`/songs/${bestSong.id}`" class="link-arrow">
            打开单曲档案
            <svg viewBox="0 0 24 24" fill="none" aria-hidden="true">
              <path d="M5 12h13M13 6l6 6-6 6" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" />
            </svg>
          </RouterLink>
        </div>

        <div class="artist-feature panel">
          <div class="artist-feature-head">
            <SongCover :title="bestSong.title" :artist="bestSong.artist" size="md" :rank="bestSong.peak" />
            <div class="artist-feature-copy">
              <div class="artist-feature-badges">
                <span class="badge badge-hot">PEAK #{{ bestSong.peak }}</span>
                <span v-if="bestSong.weeks_on_chart" class="badge">累计在榜 {{ bestSong.weeks_on_chart }} 周</span>
                <span v-if="bestSong.top10_weeks" class="badge badge-cold">TOP 10 {{ bestSong.top10_weeks }} 周</span>
              </div>
              <h3>{{ bestSong.title }}</h3>
              <p>
                {{ formatDate(bestSong.first_date) }} 首次在榜 · 窗口内 {{ bestSong.weeks_in_window }} 周在榜 · 峰值周
                {{ formatDate(bestSong.peak_date) }}
              </p>
            </div>
            <RankSparkline
              class="artist-feature-spark"
              :values="bestSong.ranks"
              :width="220"
              :height="56"
              color="var(--magenta)"
            />
          </div>
          <TrajectoryView
            :dates="bestSong.dates"
            :ranks="bestSong.ranks"
            :points="bestSong.points"
            :show-points="(bestSong.points_available_weeks ?? 0) > 0"
            kicker="HOT 100 名次轨迹"
            hint="代表作自身轨迹；默认裁剪到在榜区间，可在下方全窗口缩略条上拖动选区。"
            :foot-left="`${bestSong.title} · HOT 100 ${chart.coverage.weeks_in_window} WEEKS`"
            foot-right="单曲自身轨迹"
          />
        </div>
      </div>
    </section>

    <section class="section-tight artist-peer-section">
      <div class="container">
        <div class="section-mini-head">
          <div>
            <span class="eyebrow is-hot">PEER COMPARE / 同列对照</span>
            <h2>同列对照</h2>
          </div>
          <span class="badge badge-cold">INDEX #{{ artist.rank }} / {{ artistList.length }} · 前后 {{ PEER_RANGE }} 位</span>
        </div>

        <div class="peer-table panel">
          <div class="peer-row peer-head">
            <span>#</span>
            <span>ARTIST</span>
            <span class="align-right">在榜</span>
            <span class="align-right">冠军</span>
            <span class="align-right">PEAK</span>
            <span class="align-right">TOP 10</span>
            <span class="align-right">最长连榜</span>
            <span class="align-right">流媒</span>
            <span class="align-right">里程碑</span>
          </div>
          <RouterLink
            v-for="peer in peerRows"
            :key="peer.id"
            :to="`/artists/${peer.id}`"
            class="peer-row"
            :class="{ 'is-current': peer.id === artist.id }"
            :aria-current="peer.id === artist.id ? 'page' : undefined"
          >
            <span class="peer-rank">{{ String(peer.rank).padStart(2, '0') }}</span>
            <span class="peer-name">
              <strong>{{ peer.name }}</strong>
              <em v-if="peer.id === artist.id">当前艺人</em>
            </span>
            <span class="align-right peer-num">{{ peer.chartedCount || '—' }}</span>
            <span class="align-right peer-num is-hot">{{ peer.champions.length || '—' }}</span>
            <span class="align-right peer-num is-cold">{{ peer.peak ? `#${peer.peak}` : '—' }}</span>
            <span class="align-right peer-num">{{ peer.top10Songs || '—' }}</span>
            <span class="align-right peer-num">{{ peer.longestRun ? `${peer.longestRun}周` : '—' }}</span>
            <span class="align-right peer-num is-amber">{{ peer.highestStatus ? `${peer.highestStatus}億` : '—' }}</span>
            <span class="align-right peer-num">{{ peer.milestoneEvents.length || '—' }}</span>
          </RouterLink>
        </div>
        <p class="peer-note">
          按艺人索引序号（在榜曲目数优先）取前后各 {{ PEER_RANGE }} 位；完整榜单见
          <RouterLink to="/artists">艺人图谱</RouterLink> 的分类榜首。
        </p>
      </div>
    </section>

    <section class="section-tight">
      <div class="container">
        <div class="section-mini-head">
          <div>
            <span class="eyebrow is-hot">DISCOGRAPHY / {{ artist.totalSongs }} TRACKS</span>
            <h2>收录曲目</h2>
          </div>
          <span class="badge badge-cold">{{ artist.chartedCount }} 首在榜 · {{ artist.totalSongs }} 首收录</span>
        </div>

        <div class="artist-song-table panel-flat">
          <div class="artist-song-head">
            <span>#</span>
            <span></span>
            <span>SONG</span>
            <span class="cell-trace">HOT 100 TRACE</span>
            <span class="align-right">PEAK</span>
            <span class="align-right cell-weeks">WEEKS</span>
            <span class="align-right cell-top10">TOP 10</span>
            <span class="align-right cell-stream">STREAMING</span>
          </div>
          <div class="artist-song-scroll">
            <RouterLink
              v-for="(song, index) in songRows"
              :key="song.id"
              :to="`/songs/${song.id}`"
              class="artist-song-row"
            >
              <span class="song-index">{{ String(index + 1).padStart(2, '0') }}</span>
              <SongCover :title="song.title" :artist="song.artist" size="sm" :rank="song.peak ?? undefined" />
              <span class="artist-song-copy">
                <strong>{{ song.title }}</strong>
                <small v-if="song.has_history">
                  {{ formatDate(song.first_date, 'short') }} → {{ formatDate(song.last_date, 'short') }} · 最长连续
                  {{ song.longest_run }} 周
                </small>
                <small v-else-if="song.events.length">{{ song.events.length }} 条里程碑事件</small>
                <small v-else>里程碑档案</small>
              </span>
              <span class="cell-trace artist-song-trace">
                <RankSparkline
                  v-if="song.has_history"
                  :values="song.ranks"
                  :width="120"
                  :height="30"
                  :color="song.peak === 1 ? 'var(--magenta)' : 'var(--cyan)'"
                />
                <span v-else class="artist-trace-empty">—</span>
              </span>
              <span class="align-right artist-num">{{ song.peak ? `#${song.peak}` : '—' }}</span>
              <span class="align-right artist-num cell-weeks">{{ song.has_history ? song.weeks_in_window : '—' }}</span>
              <span class="align-right artist-num cell-top10">{{ song.has_history ? song.top10_weeks : '—' }}</span>
              <span class="align-right artist-num is-amber cell-stream">{{ song.status_highest ? `${song.status_highest}億` : '—' }}</span>
            </RouterLink>
          </div>
        </div>
      </div>
    </section>

    <section v-if="events.length" class="section-tight artist-events-section">
      <div class="container">
        <div class="section-mini-head">
          <div>
            <span class="eyebrow">STREAMING MILESTONES / {{ artist.name }}</span>
            <h2>流媒体里程碑</h2>
          </div>
          <span class="badge badge-amber">{{ resolvedEvents.length }} 条带周数 · {{ events.length }} 条事件</span>
        </div>

        <div class="artist-event-list panel-flat is-scroll">
          <RouterLink
            v-for="event in events"
            :key="`${event.song_id}-${event.threshold}-${event.date}`"
            :to="`/songs/${event.song_id}`"
            class="artist-event-row"
          >
            <span class="event-threshold">{{ event.label }}</span>
            <span class="event-copy">
              <strong>{{ event.title }}</strong>
              <small>{{ formatDate(event.date) }} · {{ event.regime }} · {{ event.source_type === 'weekly_summary' ? '周报' : '单曲稿' }}</small>
            </span>
            <span class="event-weeks">
              <small>WEEKS</small>
              <strong>{{ event.weeks !== null ? `${event.weeks} 周` : '—' }}</strong>
            </span>
            <span class="event-basis badge" :class="eventTone(event.basis)">
              {{ basisShort[event.basis ?? ''] ?? '官方状态' }}
            </span>
            <svg class="event-arrow" viewBox="0 0 24 24" fill="none" aria-hidden="true">
              <path d="M5 12h13M13 6l6 6-6 6" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" />
            </svg>
          </RouterLink>
        </div>
      </div>
    </section>
  </div>

  <div v-else class="page artist-page">
    <div class="container">
      <div class="artist-missing panel">
        <span class="eyebrow is-hot">ARTIST FILE</span>
        <h1 class="display-md">艺人档案</h1>
        <p>前往艺人索引浏览全部收录艺人，按在榜曲目、最高峰值与流媒体里程碑排序。</p>
        <RouterLink to="/artists" class="btn btn-primary">
          艺人索引
          <svg viewBox="0 0 24 24" fill="none" aria-hidden="true">
            <path d="M5 12h13M13 6l6 6-6 6" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" />
          </svg>
        </RouterLink>
      </div>
    </div>
  </div>
</template>

<style scoped>
.artist-page {
  padding-bottom: 48px;
}

.artist-hero {
  position: relative;
  padding-bottom: clamp(20px, 3vw, 40px);
}

.artist-hero::before {
  content: "";
  position: absolute;
  inset: -140px 0 auto 0;
  height: 560px;
  pointer-events: none;
  background:
    radial-gradient(46% 60% at 16% 26%, rgba(230, 36, 95, 0.11), transparent 70%),
    radial-gradient(46% 60% at 84% 18%, rgba(10, 167, 199, 0.1), transparent 70%);
  filter: blur(12px);
}

.artist-hero .container {
  position: relative;
  z-index: 1;
}

.artist-breadcrumb {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
  margin-bottom: 26px;
  color: var(--chrome-500);
  font-family: var(--font-mono);
  font-size: 10px;
  letter-spacing: 0.12em;
  text-transform: uppercase;
}

.artist-breadcrumb a {
  transition: color var(--motion-fast);
}

.artist-breadcrumb a:hover {
  color: var(--magenta);
}

.artist-breadcrumb .mono {
  color: var(--chrome-600);
}

.artist-hero-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.25fr) minmax(300px, 0.75fr);
  gap: clamp(28px, 4vw, 56px);
  align-items: stretch;
}

.artist-name {
  margin: 16px 0 18px;
  font-family: var(--font-display);
  font-size: clamp(42px, 6vw, 92px);
  font-weight: 900;
  letter-spacing: -0.05em;
  line-height: 0.98;
  overflow-wrap: anywhere;
  background: var(--text-gradient);
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
}

.artist-badges {
  display: flex;
  flex-wrap: wrap;
  gap: 7px;
}

.artist-lede {
  max-width: 680px;
  margin-top: 18px;
  color: var(--chrome-400);
  font-size: clamp(14px, 1.25vw, 17px);
  line-height: 1.85;
}

.artist-lede strong {
  color: var(--chrome-100);
}

.artist-stat-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 1px;
  margin-top: 28px;
  border: 1px solid var(--line-soft);
  border-radius: 16px;
  background: var(--line-soft);
  overflow: hidden;
}

.artist-stat-grid > div {
  display: flex;
  flex-direction: column;
  gap: 4px;
  padding: 14px 16px;
  background: var(--panel-solid);
}

.artist-stat-grid span {
  color: var(--chrome-500);
  font-family: var(--font-mono);
  font-size: 8px;
  letter-spacing: 0.12em;
  text-transform: uppercase;
}

.artist-stat-grid strong {
  font-family: var(--font-mono);
  font-size: clamp(18px, 1.8vw, 26px);
  font-weight: 600;
  letter-spacing: -0.03em;
  line-height: 1.15;
  font-variant-numeric: tabular-nums;
}

.artist-stat-grid strong small {
  margin-left: 2px;
  color: var(--chrome-500);
  font-size: 10px;
  font-weight: 500;
}

.artist-stat-grid strong.is-amber {
  color: var(--amber);
}

.artist-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  margin-top: 26px;
}

.artist-visual {
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  gap: 18px;
  min-height: 380px;
  padding: 24px;
  border-radius: 22px;
  background:
    radial-gradient(70% 60% at 70% 20%, rgba(53, 230, 255, 0.08), transparent 70%),
    radial-gradient(60% 50% at 20% 80%, rgba(255, 45, 111, 0.08), transparent 70%),
    var(--panel-solid);
}

.artist-orbit {
  position: relative;
  display: grid;
  place-items: center;
  flex: 1;
  min-height: 220px;
}

.orbit-ring {
  position: absolute;
  border-radius: 50%;
  border: 1px solid var(--line-strong);
}

.ring-one {
  width: 132px;
  height: 132px;
  border-color: rgba(230, 36, 95, 0.4);
}

.ring-two {
  width: 202px;
  height: 202px;
  border-style: dashed;
  border-color: rgba(10, 167, 199, 0.34);
  animation: artist-spin 26s linear infinite;
}

.ring-three {
  width: 272px;
  height: 272px;
  border-color: var(--line-soft);
}

.orbit-core {
  position: relative;
  z-index: 1;
  display: grid;
  place-items: center;
  width: 92px;
  height: 92px;
  border: 1px solid var(--line);
  border-radius: 50%;
  background:
    radial-gradient(circle at 32% 26%, rgba(255, 255, 255, 0.75), transparent 55%),
    linear-gradient(135deg, rgba(230, 36, 95, 0.22), rgba(10, 167, 199, 0.22));
  box-shadow: 0 18px 46px rgba(230, 36, 95, 0.16);
  font-family: var(--font-display);
  font-size: 38px;
  font-weight: 900;
  line-height: 1;
}

.orbit-spark {
  position: absolute;
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: var(--magenta);
  box-shadow: 0 0 14px var(--magenta);
}

.spark-one {
  top: 22%;
  right: 24%;
}

.spark-two {
  bottom: 24%;
  left: 22%;
  background: var(--cyan);
  box-shadow: 0 0 14px var(--cyan);
}

.spark-three {
  top: 44%;
  left: 13%;
  width: 5px;
  height: 5px;
  background: var(--amber);
  box-shadow: 0 0 12px var(--amber);
}

@keyframes artist-spin {
  to {
    transform: rotate(360deg);
  }
}

.artist-visual-meta {
  position: relative;
  z-index: 1;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.artist-visual-meta h2 {
  font-family: var(--font-display);
  font-size: clamp(24px, 2.4vw, 34px);
  font-weight: 800;
  letter-spacing: -0.04em;
  line-height: 1.08;
  overflow-wrap: anywhere;
}

.artist-visual-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.section-mini-head {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 24px;
  margin-bottom: 24px;
}

.section-mini-head h2 {
  margin-top: 10px;
  font-family: var(--font-display);
  font-size: clamp(30px, 3.8vw, 48px);
  font-weight: 700;
  letter-spacing: -0.045em;
  line-height: 1.08;
}


.artist-feature {
  padding: 24px;
  border-radius: 22px;
}

.artist-feature-head {
  display: flex;
  align-items: center;
  gap: 18px;
}

.artist-feature-copy {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.artist-feature-badges {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.artist-feature-copy h3 {
  font-family: var(--font-display);
  font-size: clamp(22px, 2.4vw, 34px);
  font-weight: 800;
  letter-spacing: -0.035em;
  line-height: 1.15;
  overflow-wrap: anywhere;
}

.artist-feature-copy p {
  color: var(--chrome-400);
  font-size: 13px;
}

.artist-feature-spark {
  flex: 0 0 auto;
}

.artist-song-table {
  overflow: hidden;
}

.artist-song-head,
.artist-song-row {
  display: grid;
  grid-template-columns: 34px 44px minmax(0, 1fr) 140px 64px 64px 64px 84px;
  align-items: center;
  gap: 12px;
  padding: 0 18px;
}

.artist-song-head {
  min-height: 42px;
  border-bottom: 1px solid var(--line-soft);
  background: var(--panel-2);
  color: var(--chrome-500);
  font-family: var(--font-mono);
  font-size: 9px;
  letter-spacing: 0.12em;
}

.artist-song-scroll {
  max-height: 560px;
  overflow-y: auto;
  overscroll-behavior: contain;
  scrollbar-gutter: stable;
}

.artist-song-scroll::-webkit-scrollbar {
  width: 6px;
}

.artist-song-scroll::-webkit-scrollbar-thumb {
  border: 0;
}

.artist-song-row {
  min-height: 62px;
  padding-block: 9px;
  border-bottom: 1px solid var(--line-soft);
  transition: background var(--motion-fast);
}

.artist-song-row:last-child {
  border-bottom: 0;
}

.artist-song-row:hover {
  background: var(--hover);
}

.song-index {
  color: var(--chrome-600);
  font-family: var(--font-mono);
  font-size: 11px;
  font-variant-numeric: tabular-nums;
}

.artist-song-copy {
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.artist-song-copy strong {
  overflow: hidden;
  white-space: nowrap;
  text-overflow: ellipsis;
  font-family: var(--font-display);
  font-size: 15px;
  font-weight: 700;
  letter-spacing: -0.015em;
  line-height: 1.35;
}

.artist-song-copy small {
  overflow: hidden;
  white-space: nowrap;
  text-overflow: ellipsis;
  color: var(--chrome-500);
  font-family: var(--font-mono);
  font-size: 9px;
  letter-spacing: 0.02em;
}

.artist-song-trace {
  display: flex;
  align-items: center;
}

.artist-trace-empty {
  color: var(--chrome-600);
  font-family: var(--font-mono);
  font-size: 11px;
}

.align-right {
  text-align: right;
}

.artist-num {
  font-family: var(--font-mono);
  font-size: 13px;
  font-variant-numeric: tabular-nums;
}

.artist-num.is-amber {
  color: var(--amber);
}

.artist-event-list {
  overflow: hidden;
}

.artist-event-list.is-scroll {
  max-height: 520px;
  overflow-y: auto;
  overscroll-behavior: contain;
  scrollbar-gutter: stable;
}

.artist-event-list.is-scroll::-webkit-scrollbar {
  width: 6px;
}

.artist-event-list.is-scroll::-webkit-scrollbar-thumb {
  border: 0;
}

.artist-event-row {
  display: grid;
  grid-template-columns: 68px minmax(0, 1fr) 96px auto 16px;
  align-items: center;
  gap: 14px;
  padding: 13px 18px;
  border-bottom: 1px solid var(--line-soft);
  transition: background var(--motion-fast);
}

.artist-event-row:last-child {
  border-bottom: 0;
}

.artist-event-row:hover {
  background: var(--hover);
}

.event-threshold {
  display: inline-grid;
  place-items: center;
  min-height: 30px;
  padding: 0 10px;
  border: 1px solid rgba(217, 138, 31, 0.3);
  border-radius: 999px;
  background: rgba(217, 138, 31, 0.08);
  color: var(--amber);
  font-family: var(--font-mono);
  font-size: 12px;
  font-weight: 600;
  font-variant-numeric: tabular-nums;
}

.event-copy {
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.event-copy strong {
  overflow: hidden;
  white-space: nowrap;
  text-overflow: ellipsis;
  font-family: var(--font-display);
  font-size: 14px;
  font-weight: 700;
  line-height: 1.4;
}

.event-copy small {
  overflow: hidden;
  white-space: nowrap;
  text-overflow: ellipsis;
  color: var(--chrome-500);
  font-family: var(--font-mono);
  font-size: 9px;
  letter-spacing: 0.04em;
}

.event-weeks {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 2px;
}

.event-weeks small {
  color: var(--chrome-600);
  font-family: var(--font-mono);
  font-size: 8px;
  letter-spacing: 0.12em;
}

.event-weeks strong {
  font-family: var(--font-mono);
  font-size: 13px;
  font-weight: 600;
  font-variant-numeric: tabular-nums;
}

.event-arrow {
  width: 16px;
  height: 16px;
  color: var(--chrome-600);
  transition: transform var(--motion-fast), color var(--motion-fast);
}

.artist-event-row:hover .event-arrow {
  color: var(--magenta);
  transform: translateX(3px);
}

.artist-missing {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 14px;
  padding: 44px;
}

.artist-missing p {
  max-width: 520px;
  color: var(--chrome-400);
  font-size: 15px;
}

.artist-peer-section {
  padding-top: 6px;
}

.peer-table {
  padding: 8px 10px;
  overflow-x: auto;
}

.peer-row {
  display: grid;
  grid-template-columns: 34px minmax(140px, 1.5fr) 52px 46px 54px 54px 68px 54px 58px;
  gap: 8px;
  align-items: center;
  padding: 10px 12px;
  border-radius: 10px;
  transition: background var(--motion-fast), color var(--motion-fast);
}

.peer-row + .peer-row {
  border-top: 1px solid var(--line-soft);
}

.peer-row:not(.peer-head):hover {
  background: var(--hover);
}

.peer-head {
  border-bottom: 1px solid var(--line-soft);
  color: var(--chrome-600);
  font-family: var(--font-mono);
  font-size: 8px;
  letter-spacing: 0.1em;
  text-transform: uppercase;
}

.peer-rank {
  color: var(--chrome-500);
  font-family: var(--font-mono);
  font-size: 9px;
  font-variant-numeric: tabular-nums;
}

.peer-name {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  gap: 6px;
  min-width: 0;
}

.peer-name strong {
  overflow: hidden;
  color: var(--chrome-200);
  font-family: var(--font-display);
  font-size: 13px;
  font-weight: 600;
  letter-spacing: -0.01em;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.peer-name em {
  padding: 2px 6px;
  border: 1px solid rgba(230, 36, 95, 0.3);
  border-radius: 999px;
  background: rgba(230, 36, 95, 0.12);
  color: var(--magenta);
  font-family: var(--font-mono);
  font-size: 7px;
  font-style: normal;
  letter-spacing: 0.08em;
  white-space: nowrap;
}

.peer-num {
  color: var(--chrome-400);
  font-family: var(--font-mono);
  font-size: 10px;
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
}

.peer-num.is-hot {
  color: var(--magenta);
}

.peer-num.is-cold {
  color: var(--cyan);
}

.peer-num.is-amber {
  color: var(--amber);
}

.peer-row.is-current {
  background: linear-gradient(90deg, rgba(230, 36, 95, 0.13), transparent 70%);
  box-shadow: inset 2px 0 0 var(--magenta);
}

.peer-row.is-current .peer-name strong,
.peer-row.is-current .peer-rank {
  color: var(--chrome-100);
}

.peer-note {
  margin-top: 12px;
  color: var(--chrome-600);
  font-size: 9px;
  line-height: 1.7;
}

.peer-note a {
  color: var(--chrome-400);
  text-decoration: underline;
  text-underline-offset: 2px;
}

.peer-note a:hover {
  color: var(--magenta);
}

@media (max-width: 1080px) {
  .artist-hero-grid {
    grid-template-columns: 1fr;
  }

  .artist-visual {
    min-height: 300px;
  }

  .artist-orbit {
    min-height: 180px;
  }
}

@media (max-width: 900px) {
  .artist-song-head,
  .artist-song-row {
    grid-template-columns: 30px 42px minmax(0, 1fr) 58px 58px;
  }

  .cell-trace,
  .cell-top10,
  .cell-stream {
    display: none;
  }

  .artist-feature-head {
    flex-wrap: wrap;
  }

  .artist-feature-spark {
    display: none;
  }
}

@media (max-width: 720px) {
  .section-mini-head {
    align-items: flex-start;
    flex-direction: column;
    gap: 12px;
  }

  
  .artist-stat-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .artist-song-head,
  .artist-song-row {
    grid-template-columns: 26px 40px minmax(0, 1fr) 48px;
    gap: 10px;
    padding-inline: 12px;
  }

  .cell-weeks {
    display: none;
  }

  .artist-event-row {
    grid-template-columns: 58px minmax(0, 1fr) 78px 16px;
  }

  .event-basis {
    display: none;
  }

  .artist-feature {
    padding: 18px;
  }

  .artist-missing {
    padding: 28px;
  }
}
</style>