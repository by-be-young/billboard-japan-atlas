<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import RankSparkline from '@/components/RankSparkline.vue'
import RankBoard from '@/components/RankBoard.vue'
import { artistList, artistStats, type ArtistProfile } from '@/lib/artists'
import type { RankBoardRow, RankBoardTab } from '@/lib/types'

type SortKey =
  | 'charted'
  | 'champions'
  | 'top10'
  | 'longest'
  | 'peak'
  | 'milestone'
  | 'events'
  | 'songs'
  | 'name'

const query = ref('')
const sort = ref<SortKey>('charted')

const sortOptions: Array<{ key: SortKey; label: string; en: string }> = [
  { key: 'charted', label: '在榜曲目', en: 'HOT 100' },
  { key: 'champions', label: '冠军曲', en: 'CHAMPIONS' },
  { key: 'top10', label: 'TOP 10', en: 'TOP 10' },
  { key: 'longest', label: '最长在榜', en: 'LONGEST' },
  { key: 'peak', label: '最高峰值', en: 'PEAK' },
  { key: 'milestone', label: '流媒里程碑', en: 'STREAMING' },
  { key: 'events', label: '突破事件', en: 'EVENTS' },
  { key: 'songs', label: '收录曲目', en: 'CATALOGUE' },
  { key: 'name', label: '名称', en: 'NAME' },
]

function byName(a: ArtistProfile, b: ArtistProfile) {
  return a.name.localeCompare(b.name, 'ja')
}

const spotlight = artistList[0]!

const normalizedQuery = computed(() => query.value.normalize('NFKC').toLowerCase().trim())

const filtered = computed<ArtistProfile[]>(() => {
  const q = normalizedQuery.value
  const list = q
    ? artistList.filter((artist) => artist.name.normalize('NFKC').toLowerCase().includes(q))
    : artistList
  const sorted = [...list]
  switch (sort.value) {
    case 'champions':
      sorted.sort(
        (a, b) =>
          b.champions.length - a.champions.length ||
          (a.peak ?? 999) - (b.peak ?? 999) ||
          b.chartedCount - a.chartedCount ||
          byName(a, b),
      )
      break
    case 'top10':
      sorted.sort(
        (a, b) =>
          b.top10Songs - a.top10Songs ||
          b.top3Songs - a.top3Songs ||
          (a.peak ?? 999) - (b.peak ?? 999) ||
          byName(a, b),
      )
      break
    case 'longest':
      sorted.sort(
        (a, b) => b.longestRun - a.longestRun || b.chartedCount - a.chartedCount || byName(a, b),
      )
      break
    case 'events':
      sorted.sort(
        (a, b) =>
          b.milestoneEvents.length - a.milestoneEvents.length ||
          (b.highestStatus ?? 0) - (a.highestStatus ?? 0) ||
          byName(a, b),
      )
      break
    case 'peak':
      sorted.sort(
        (a, b) =>
          (a.peak ?? 999) - (b.peak ?? 999) ||
          b.champions.length - a.champions.length ||
          b.chartedCount - a.chartedCount ||
          a.name.localeCompare(b.name, 'ja'),
      )
      break
    case 'milestone':
      sorted.sort(
        (a, b) =>
          (b.highestStatus ?? 0) - (a.highestStatus ?? 0) ||
          b.milestoneEvents.length - a.milestoneEvents.length ||
          b.chartedCount - a.chartedCount ||
          a.name.localeCompare(b.name, 'ja'),
      )
      break
    case 'songs':
      sorted.sort(
        (a, b) =>
          b.totalSongs - a.totalSongs ||
          b.chartedCount - a.chartedCount ||
          a.name.localeCompare(b.name, 'ja'),
      )
      break
    case 'name':
      sorted.sort((a, b) => a.name.localeCompare(b.name, 'ja'))
      break
    default:
      sorted.sort(
        (a, b) =>
          b.chartedCount - a.chartedCount ||
          (a.peak ?? 999) - (b.peak ?? 999) ||
          b.totalSongs - a.totalSongs ||
          a.name.localeCompare(b.name, 'ja'),
      )
  }
  return sorted
})

// ---- cross-metric artist leaderboards ------------------------------------

const artistRankBoards = computed<RankBoardTab[]>(() => {
  const chartedArtists = artistList.filter((artist) => artist.chartedCount > 0)

  interface BoardMetricOptions {
    display: (value: number, artist: ArtistProfile) => string
    note: (value: number, artist: ArtistProfile) => string
    requirePositive?: boolean
  }

  const build = (metric: (artist: ArtistProfile) => number, options: BoardMetricOptions): RankBoardRow[] =>
    chartedArtists
      .map((artist) => ({ artist, value: metric(artist) }))
      .filter((entry) => Number.isFinite(entry.value) && (!options.requirePositive || entry.value > 0))
      .sort(
        (a, b) =>
          b.value - a.value ||
          b.artist.chartedCount - a.artist.chartedCount ||
          (a.artist.peak ?? 999) - (b.artist.peak ?? 999) ||
          byName(a.artist, b.artist),
      )
      .slice(0, 60)
      .map((entry) => ({
        id: entry.artist.id,
        title: entry.artist.name,
        subtitle: `${entry.artist.chartedCount} 首在榜 · 收录 ${entry.artist.totalSongs} 首`,
        value: entry.value,
        display: options.display(entry.value, entry.artist),
        note: options.note(entry.value, entry.artist),
        href: `/artists/${entry.artist.id}`,
      }))

  const scope = `共 ${artistStats.artists} 位艺人 · ${artistStats.charted} 位有 Hot 100 在榜曲目`

  return [
    {
      key: 'charted',
      label: '在榜曲目',
      en: 'HOT 100 SONGS',
      description: `按 Hot 100 有在榜记录的曲目数排序 · ${scope}`,
      rows: build((artist) => artist.chartedCount, {
        requirePositive: true,
        display: (value) => `${value} 首`,
        note: (_, artist) => `峰值 #${artist.peak ?? '—'} · TOP 10 ${artist.top10Songs} 首`,
      }),
    },
    {
      key: 'champions',
      label: '冠军曲',
      en: 'NO.1 SONGS',
      description: '拥有 Hot 100 冠军曲的艺人 · 按冠军曲数排序',
      rows: build((artist) => artist.champions.length, {
        requirePositive: true,
        display: (value) => `${value} 首`,
        note: (_, artist) => `最长单曲连续在榜 ${artist.longestRun} 周`,
      }),
    },
    {
      key: 'top10',
      label: 'TOP 10 曲目',
      en: 'TOP 10 SONGS',
      description: '进入过 Hot 100 前十的曲目数',
      rows: build((artist) => artist.top10Songs, {
        requirePositive: true,
        display: (value) => `${value} 首`,
        note: (_, artist) => `TOP 3 ${artist.top3Songs} 首 · 峰值 #${artist.peak ?? '—'}`,
      }),
    },
    {
      key: 'longest',
      label: '最长在榜',
      en: 'LONGEST RUN',
      description: '旗下单曲在窗口内最长连续在榜周数',
      rows: build((artist) => artist.longestRun, {
        requirePositive: true,
        display: (value) => `${value} 周`,
        note: (_, artist) => `${artist.chartedCount} 首在榜 · 峰值 #${artist.peak ?? '—'}`,
      }),
    },
    {
      key: 'streaming',
      label: '流媒最高',
      en: 'STREAMING TIER',
      description: '按官方流媒体里程碑最高档位排序',
      rows: build((artist) => artist.highestStatus ?? 0, {
        requirePositive: true,
        display: (value) => `${value}億`,
        note: (_, artist) => `里程碑事件 ${artist.milestoneEvents.length} 条`,
      }),
    },
    {
      key: 'events',
      label: '里程碑事件',
      en: 'MILESTONE EVENTS',
      description: '有日期的流媒体突破事件条数',
      rows: build((artist) => artist.milestoneEvents.length, {
        requirePositive: true,
        display: (value) => `${value} 条`,
        note: (_, artist) => `最高 ${artist.highestStatus ? `${artist.highestStatus}億` : '—'} · ${artist.chartedCount} 首在榜`,
      }),
    },
  ]
})

onMounted(() => {
  document.title = '艺人图谱 · J-Chart Atlas'
})
</script>

<template>
  <div class="page artists-page">
    <section class="artists-hero">
      <div class="container">
        <div class="artists-hero-grid">
          <div class="artists-hero-copy">
            <span class="eyebrow is-hot">ARTIST INDEX / 艺人索引</span>
            <h1 class="display-lg">艺人<span class="hot-text">图谱</span></h1>
            <p class="section-lede">
              按官方署名聚合 Billboard JAPAN Hot 100 与流媒体里程碑：每位艺人收录其全部曲目、名次轨迹与突破事件。
            </p>
            <div class="artists-hero-stats">
              <div>
                <span>收录艺人</span>
                <strong>{{ artistStats.artists }}</strong>
              </div>
              <div>
                <span>Hot 100 在榜艺人</span>
                <strong>{{ artistStats.charted }}</strong>
              </div>
              <div>
                <span>冠军艺人</span>
                <strong>{{ artistStats.champions }}</strong>
              </div>
              <div>
                <span>流媒体里程碑艺人</span>
                <strong>{{ artistStats.milestone }}</strong>
              </div>
            </div>
          </div>

          <aside class="spotlight panel">
            <div class="spotlight-top">
              <span class="eyebrow">SPOTLIGHT / 领衔艺人</span>
              <span class="badge badge-hot">NO.{{ spotlight.rank }}</span>
            </div>
            <RouterLink :to="`/artists/${spotlight.id}`" class="spotlight-name">
              {{ spotlight.name }}
            </RouterLink>
            <div class="spotlight-stats">
              <div>
                <span>PEAK</span>
                <strong>#{{ spotlight.peak ?? '—' }}</strong>
              </div>
              <div>
                <span>在榜曲目</span>
                <strong>{{ spotlight.chartedCount }}</strong>
              </div>
              <div>
                <span>冠军曲</span>
                <strong>{{ spotlight.champions.length }}</strong>
              </div>
              <div>
                <span>最高流媒</span>
                <strong>{{ spotlight.highestStatus ? `${spotlight.highestStatus}億` : '—' }}</strong>
              </div>
            </div>
            <ul class="spotlight-songs">
              <li v-for="song in spotlight.songs.slice(0, 4)" :key="song.id">
                <RouterLink :to="`/songs/${song.id}`" class="spotlight-song">
                  <span class="spotlight-song-title">{{ song.title }}</span>
                  <RankSparkline
                    v-if="song.has_history"
                    :values="song.ranks"
                    :width="88"
                    :height="24"
                    color="var(--magenta)"
                  />
                  <span class="spotlight-song-peak">{{ song.peak ? `#${song.peak}` : song.status_label ?? '—' }}</span>
                </RouterLink>
              </li>
            </ul>
            <RouterLink :to="`/artists/${spotlight.id}`" class="spotlight-link">
              打开艺人主页
              <svg viewBox="0 0 24 24" fill="none" aria-hidden="true">
                <path d="M5 12h13M13 6l6 6-6 6" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" />
              </svg>
            </RouterLink>
          </aside>
        </div>
      </div>
    </section>

    <section class="section-tight artist-records">
      <div class="container">
        <div class="records-head">
          <div>
            <span class="eyebrow is-hot">ARTIST LEADERBOARDS / CROSS-METRIC</span>
            <h2>分类<span class="hot-text">榜首</span></h2>
          </div>
          <p class="records-lede">
            用六把尺子横量同一位艺人：在榜曲目、冠军曲、TOP 10 曲目、最长在榜、流媒最高档位与里程碑事件；下方索引可按同样维度排序。
          </p>
        </div>
        <div class="records-panel panel">
          <RankBoard :tabs="artistRankBoards" />
        </div>
      </div>
    </section>

    <section class="section-tight artists-directory">
      <div class="container">
        <div class="artists-toolbar">
          <label class="artist-search">
            <svg viewBox="0 0 24 24" fill="none" aria-hidden="true">
              <circle cx="11" cy="11" r="6.5" stroke="currentColor" stroke-width="1.6" />
              <path d="m16 16 4 4" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" />
            </svg>
            <input
              v-model="query"
              type="search"
              placeholder="搜索艺人名称…"
              autocomplete="off"
              spellcheck="false"
            />
            <span class="artist-search-count">{{ filtered.length }} / {{ artistList.length }}</span>
          </label>

          <div class="artist-sorts" role="group" aria-label="排序方式">
            <span class="artist-sorts-label">SORT</span>
            <button
              v-for="option in sortOptions"
              :key="option.key"
              type="button"
              class="artist-chip"
              :class="{ active: sort === option.key }"
              @click="sort = option.key"
            >
              {{ option.label }}
              <small>{{ option.en }}</small>
            </button>
          </div>
        </div>

        <div v-if="filtered.length" class="artist-grid is-scroll">
          <RouterLink
            v-for="(artist, index) in filtered"
            :key="artist.id"
            :to="`/artists/${artist.id}`"
            class="artist-card"
          >
            <span class="artist-card-rank">{{ String(index + 1).padStart(2, '0') }}</span>
            <span class="artist-avatar" aria-hidden="true">{{ artist.name.slice(0, 1) }}</span>
            <span class="artist-card-body">
              <strong>{{ artist.name }}</strong>
              <small>
                {{ artist.chartedCount }} 首在榜 · 收录 {{ artist.totalSongs }} 首
              </small>
              <span class="artist-card-tags">
                <em v-if="artist.peak" class="is-cold">PEAK #{{ artist.peak }}</em>
                <em v-if="artist.champions.length" class="is-hot">{{ artist.champions.length }} 首冠军</em>
                <em v-if="artist.highestStatus" class="is-amber">{{ artist.highestStatus }}億</em>
                <em v-if="artist.milestoneEvents.length">{{ artist.milestoneEvents.length }} 条里程碑</em>
              </span>
            </span>
            <span class="artist-card-metrics">
              <span>
                <small>TOP 10</small>
                <b>{{ artist.top10Songs }}</b>
              </span>
              <span>
                <small>TOP 3</small>
                <b>{{ artist.top3Songs }}</b>
              </span>
            </span>
            <svg class="artist-card-arrow" viewBox="0 0 24 24" fill="none" aria-hidden="true">
              <path d="M5 12h13M13 6l6 6-6 6" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" />
            </svg>
          </RouterLink>
        </div>

        <div v-else class="artist-empty panel">
          <span class="eyebrow is-hot">ARTIST SEARCH</span>
          <h3>艺人索引</h3>
          <p>换一个更短的艺人名称继续检索，或清空搜索查看全部 {{ artistList.length }} 位艺人。</p>
          <button type="button" class="btn btn-ghost" @click="query = ''">清空搜索</button>
        </div>
      </div>
    </section>
  </div>
</template>

<style scoped>
.artists-page {
  padding-bottom: 56px;
}

.artists-hero {
  position: relative;
  padding-top: clamp(12px, 2vw, 28px);
  padding-bottom: clamp(28px, 4vw, 52px);
}

.artists-hero::before {
  content: "";
  position: absolute;
  inset: -140px 0 auto 0;
  height: 520px;
  pointer-events: none;
  background:
    radial-gradient(50% 60% at 18% 30%, rgba(230, 36, 95, 0.1), transparent 70%),
    radial-gradient(44% 56% at 82% 20%, rgba(10, 167, 199, 0.09), transparent 70%);
  filter: blur(10px);
}

.artists-hero .container {
  position: relative;
  z-index: 1;
}

.artists-hero-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.15fr) minmax(320px, 0.85fr);
  gap: clamp(28px, 4vw, 56px);
  align-items: end;
}

.artists-hero-copy h1 {
  margin: 18px 0 22px;
}

.artists-hero-stats {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 14px;
  margin-top: 34px;
  padding-top: 22px;
  border-top: 1px solid var(--line-soft);
}

.artists-hero-stats div {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.artists-hero-stats span {
  color: var(--chrome-500);
  font-family: var(--font-mono);
  font-size: 9px;
  letter-spacing: 0.12em;
  text-transform: uppercase;
}

.artists-hero-stats strong {
  font-family: var(--font-mono);
  font-size: clamp(22px, 2.4vw, 34px);
  font-weight: 600;
  letter-spacing: -0.04em;
  line-height: 1.1;
  font-variant-numeric: tabular-nums;
}

.spotlight {
  display: flex;
  flex-direction: column;
  gap: 14px;
  padding: 26px;
  border-radius: 22px;
}

.spotlight-top {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 10px;
}

.spotlight-name {
  font-family: var(--font-display);
  font-size: clamp(30px, 3.2vw, 46px);
  font-weight: 800;
  letter-spacing: -0.045em;
  line-height: 1.05;
  transition: color var(--motion-fast);
}

.spotlight-name:hover {
  color: var(--magenta);
}

.spotlight-stats {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 10px;
  padding: 12px 0;
  border-block: 1px solid var(--line-soft);
}

.spotlight-stats span {
  display: block;
  color: var(--chrome-600);
  font-family: var(--font-mono);
  font-size: 8px;
  letter-spacing: 0.12em;
}

.spotlight-stats strong {
  font-family: var(--font-mono);
  font-size: 17px;
  font-weight: 600;
  font-variant-numeric: tabular-nums;
}

.spotlight-songs {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.spotlight-song {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto auto;
  align-items: center;
  gap: 12px;
  padding: 6px 8px;
  margin-inline: -8px;
  border-radius: 10px;
  transition: background var(--motion-fast);
}

.spotlight-song:hover {
  background: var(--hover);
}

.spotlight-song-title {
  overflow: hidden;
  white-space: nowrap;
  text-overflow: ellipsis;
  font-size: 13px;
  font-weight: 500;
}

.spotlight-song-peak {
  min-width: 44px;
  text-align: right;
  color: var(--chrome-400);
  font-family: var(--font-mono);
  font-size: 11px;
  font-variant-numeric: tabular-nums;
}

.spotlight-link {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  margin-top: 2px;
  color: var(--magenta);
  font-family: var(--font-mono);
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 0.08em;
}

.spotlight-link svg {
  width: 15px;
  height: 15px;
  transition: transform var(--motion-fast);
}

.spotlight-link:hover svg {
  transform: translateX(3px);
}

.artists-directory {
  padding-top: clamp(12px, 2vw, 24px);
}

.artists-toolbar {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 16px 24px;
  margin-bottom: 22px;
}

.artist-search {
  display: flex;
  align-items: center;
  gap: 10px;
  flex: 1 1 300px;
  max-width: 440px;
  min-height: 48px;
  padding: 0 16px;
  border: 1px solid var(--line);
  border-radius: 999px;
  background: var(--panel-solid);
  transition: border-color var(--motion-fast), box-shadow var(--motion-fast);
}

.artist-search:focus-within {
  border-color: rgba(230, 36, 95, 0.5);
  box-shadow: 0 0 0 4px rgba(230, 36, 95, 0.08);
}

.artist-search > svg {
  width: 18px;
  height: 18px;
  flex: 0 0 auto;
  color: var(--chrome-500);
}

.artist-search input {
  flex: 1;
  min-width: 0;
  border: 0;
  outline: 0;
  background: transparent;
  font-size: 14px;
}

.artist-search input::-webkit-search-cancel-button {
  display: none;
}

.artist-search-count {
  flex: 0 0 auto;
  color: var(--chrome-500);
  font-family: var(--font-mono);
  font-size: 10px;
  font-variant-numeric: tabular-nums;
}

.artist-sorts {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
}

.artist-sorts-label {
  margin-right: 2px;
  color: var(--chrome-600);
  font-family: var(--font-mono);
  font-size: 9px;
  letter-spacing: 0.16em;
}

.artist-chip {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  min-height: 36px;
  padding: 0 13px;
  border: 1px solid var(--line);
  border-radius: 999px;
  background: var(--panel-2);
  color: var(--chrome-300);
  font-size: 12px;
  font-weight: 500;
  transition:
    border-color var(--motion-fast),
    background var(--motion-fast),
    color var(--motion-fast);
}

.artist-chip small {
  color: var(--chrome-600);
  font-family: var(--font-mono);
  font-size: 8px;
  letter-spacing: 0.1em;
}

.artist-chip:hover {
  border-color: var(--line-strong);
  background: var(--hover);
}

.artist-chip.active {
  border-color: transparent;
  background: linear-gradient(100deg, var(--magenta), #ff6a98 58%, #ffb08a);
  color: #fff;
  box-shadow: 0 8px 22px rgba(230, 36, 95, 0.22);
}

.artist-chip.active small {
  color: rgba(255, 255, 255, 0.78);
}

.artist-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(330px, 1fr));
  gap: 12px;
}

.artist-grid.is-scroll {
  max-height: min(760px, 72vh);
  overflow-y: auto;
  overscroll-behavior: contain;
  scrollbar-gutter: stable;
  padding-right: 6px;
  padding-bottom: 4px;
}

.artist-grid.is-scroll::-webkit-scrollbar {
  width: 6px;
}

.artist-grid.is-scroll::-webkit-scrollbar-thumb {
  border: 0;
}

.artist-card {
  display: grid;
  grid-template-columns: 28px 46px minmax(0, 1fr) auto 16px;
  align-items: center;
  gap: 12px;
  padding: 15px 16px;
  border: 1px solid var(--line-soft);
  border-radius: 16px;
  background: var(--panel-solid);
  transition:
    transform var(--motion-fast),
    border-color var(--motion-fast),
    box-shadow var(--motion-fast);
}

.artist-card:hover {
  transform: translateY(-2px);
  border-color: rgba(230, 36, 95, 0.36);
  box-shadow: 0 16px 36px rgba(60, 50, 90, 0.12);
}

.artist-card-rank {
  color: var(--chrome-600);
  font-family: var(--font-mono);
  font-size: 11px;
  font-variant-numeric: tabular-nums;
}

.artist-avatar {
  display: grid;
  place-items: center;
  width: 46px;
  height: 46px;
  border: 1px solid var(--line);
  border-radius: 50%;
  background:
    radial-gradient(circle at 30% 25%, rgba(255, 255, 255, 0.7), transparent 55%),
    linear-gradient(135deg, rgba(230, 36, 95, 0.16), rgba(10, 167, 199, 0.16));
  color: var(--chrome-100);
  font-family: var(--font-display);
  font-size: 19px;
  font-weight: 800;
  line-height: 1;
}

.artist-card-body {
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 3px;
}

.artist-card-body strong {
  overflow: hidden;
  white-space: nowrap;
  text-overflow: ellipsis;
  font-family: var(--font-display);
  font-size: 16px;
  font-weight: 700;
  letter-spacing: -0.02em;
  line-height: 1.35;
}

.artist-card-body small {
  color: var(--chrome-500);
  font-family: var(--font-mono);
  font-size: 9px;
  letter-spacing: 0.04em;
}

.artist-card-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
  margin-top: 4px;
}

.artist-card-tags em {
  padding: 2px 7px;
  border: 1px solid var(--line);
  border-radius: 999px;
  color: var(--chrome-400);
  font-family: var(--font-mono);
  font-size: 8px;
  font-style: normal;
  font-weight: 500;
  letter-spacing: 0.06em;
  line-height: 1.4;
}

.artist-card-tags em.is-hot {
  border-color: rgba(230, 36, 95, 0.26);
  background: rgba(230, 36, 95, 0.07);
  color: var(--magenta-soft);
}

.artist-card-tags em.is-cold {
  border-color: rgba(10, 167, 199, 0.26);
  background: rgba(10, 167, 199, 0.07);
  color: var(--cyan-soft);
}

.artist-card-tags em.is-amber {
  border-color: rgba(217, 138, 31, 0.28);
  background: rgba(217, 138, 31, 0.08);
  color: var(--amber);
}

.artist-card-metrics {
  display: flex;
  gap: 14px;
  text-align: right;
}

.artist-card-metrics span {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.artist-card-metrics small {
  color: var(--chrome-600);
  font-family: var(--font-mono);
  font-size: 8px;
  letter-spacing: 0.1em;
}

.artist-card-metrics b {
  font-family: var(--font-mono);
  font-size: 15px;
  font-weight: 600;
  line-height: 1.1;
  font-variant-numeric: tabular-nums;
}

.artist-card-arrow {
  width: 16px;
  height: 16px;
  color: var(--chrome-600);
  transition: transform var(--motion-fast), color var(--motion-fast);
}

.artist-card:hover .artist-card-arrow {
  color: var(--magenta);
  transform: translateX(3px);
}

.artist-empty {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 12px;
  padding: 36px;
}

.artist-empty h3 {
  font-size: 26px;
}

.artist-empty p {
  color: var(--chrome-400);
  font-size: 14px;
}

.artist-records {
  padding-top: 8px;
}

.records-head {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 28px;
  margin-bottom: 20px;
}

.records-head h2 {
  margin-top: 10px;
  font-family: var(--font-display);
  font-size: clamp(28px, 3.4vw, 42px);
  font-weight: 700;
  letter-spacing: -0.045em;
}

.records-lede {
  max-width: 540px;
  color: var(--chrome-500);
  font-size: 11px;
  line-height: 1.8;
}

.records-panel {
  padding: clamp(18px, 2.4vw, 28px);
}

@media (max-width: 1080px) {
  .artists-hero-grid {
    grid-template-columns: 1fr;
    align-items: start;
  }
}

@media (max-width: 760px) {
  .records-head {
    align-items: flex-start;
    flex-direction: column;
    gap: 10px;
  }
}

@media (max-width: 720px) {
  .artists-hero-stats {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .artist-grid {
    grid-template-columns: 1fr;
  }

  .artist-grid.is-scroll {
    max-height: 68vh;
  }

  .artist-card {
    grid-template-columns: 24px 42px minmax(0, 1fr) 16px;
  }

  .artist-card-metrics {
    display: none;
  }

  .artist-avatar {
    width: 42px;
    height: 42px;
    font-size: 17px;
  }

  .artist-search {
    max-width: none;
    flex-basis: 100%;
  }
}
</style>