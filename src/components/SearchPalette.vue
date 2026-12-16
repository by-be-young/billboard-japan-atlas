<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, ref, shallowRef, watch } from 'vue'
import { useRouter } from 'vue-router'
import SongCover from './SongCover.vue'
import { chart, milestones, songList } from '@/lib/data'
import { artistList } from '@/lib/artists'

const props = defineProps<{ open: boolean }>()
const emit = defineEmits<{ 'update:open': [value: boolean] }>()

const router = useRouter()
const inputRef = ref<HTMLInputElement | null>(null)
const query = ref('')
const active = ref(0)
let previousOverflow = ''

interface SearchEntry {
  id: string
  title: string
  artist: string
  rank: number | null
  peak?: number | null
  status: number | null
  hasHistory: boolean
}

/** Streaming Songs songs — loaded on demand so the archive stays out of the main chunk. */
const streamingEntries = shallowRef<SearchEntry[]>([])
let streamingLoaded = false

function loadStreamingEntries() {
  if (streamingLoaded) return
  streamingLoaded = true
  void import('@/lib/streaming')
    .then((mod) => {
      const { streaming } = mod
      streamingEntries.value = Object.entries(streaming.songs).map(([id, fact]) => ({
        id,
        title: fact.title,
        artist: fact.artist,
        rank: fact.last_date === streaming.date ? fact.latest_rank : null,
        peak: fact.peak,
        status: null,
        hasHistory: false,
      }))
    })
    .catch(() => {
      streamingLoaded = false
    })
}

const entries = computed<SearchEntry[]>(() => {
  const map = new Map<string, SearchEntry>()
  for (const song of songList) {
    map.set(song.id, {
      id: song.id,
      title: song.title,
      artist: song.artist,
      rank: song.latest_rank,
      status: song.status_highest,
      hasHistory: song.has_history,
    })
  }
  for (const item of milestones.status) {
    if (!map.has(item.id)) {
      map.set(item.id, {
        id: item.id,
        title: item.title,
        artist: item.artist,
        rank: null,
        status: item.highest,
        hasHistory: false,
      })
    }
  }
  for (const item of streamingEntries.value) {
    const existing = map.get(item.id)
    if (!existing) map.set(item.id, item)
    else if (existing.rank === null && item.rank !== null) {
      map.set(item.id, { ...existing, rank: item.rank, peak: item.peak })
    }
  }
  return Array.from(map.values())
})

function normalize(value: string) {
  return value.normalize('NFKC').toLowerCase().replace(/\s+/g, ' ').trim()
}

const defaultEntries = computed<SearchEntry[]>(() => {
  const chartEntries: SearchEntry[] = chart.entries.slice(0, 5).map((entry) => ({
    id: entry.id,
    title: entry.title,
    artist: entry.artist,
    rank: entry.rank,
    status: null,
    hasHistory: true,
  }))
  const featured: SearchEntry[] = milestones.featured.slice(0, 3).map((event) => ({
    id: event.song_id,
    title: event.title,
    artist: event.artist,
    rank: null,
    status: event.status_highest,
    hasHistory: false,
  }))
  return [...chartEntries, ...featured]
})

const results = computed(() => {
  const q = normalize(query.value)
  if (!q) return defaultEntries.value
  const tokens = q.split(' ')
  return entries.value
    .filter((entry) => {
      const haystack = normalize(`${entry.title} ${entry.artist}`)
      return tokens.every((token) => haystack.includes(token))
    })
    .slice(0, 10)
})

const artistMatches = computed(() => {
  const q = normalize(query.value)
  if (!q) return []
  const tokens = q.split(' ')
  return artistList
    .filter((artist) => tokens.every((token) => normalize(artist.name).includes(token)))
    .slice(0, 3)
})

watch(query, () => {
  active.value = 0
})

watch(
  () => props.open,
  async (open) => {
    if (open) {
      loadStreamingEntries()
      previousOverflow = document.body.style.overflow
      document.body.style.overflow = 'hidden'
      query.value = ''
      active.value = 0
      await nextTick()
      inputRef.value?.focus()
    } else {
      document.body.style.overflow = previousOverflow
    }
  },
)

function close() {
  emit('update:open', false)
}

function go(entry: SearchEntry) {
  close()
  router.push(`/songs/${entry.id}`)
}

function goArtist(artistId: string) {
  close()
  router.push(`/artists/${artistId}`)
}

function onKeydown(event: KeyboardEvent) {
  if (event.key === 'Escape') {
    close()
    return
  }
  if (!results.value.length) return
  if (event.key === 'ArrowDown') {
    event.preventDefault()
    active.value = (active.value + 1) % results.value.length
  }
  if (event.key === 'ArrowUp') {
    event.preventDefault()
    active.value = (active.value - 1 + results.value.length) % results.value.length
  }
  if (event.key === 'Enter') {
    event.preventDefault()
    go(results.value[active.value])
  }
}

onBeforeUnmount(() => {
  document.body.style.overflow = previousOverflow
})
</script>

<template>
  <Teleport to="body">
    <Transition name="palette">
      <div v-if="open" class="palette-root" @click.self="close">
        <div
          class="palette"
          role="dialog"
          aria-modal="true"
          aria-label="搜索单曲与里程碑"
          @keydown="onKeydown"
        >
          <div class="palette-top">
            <svg viewBox="0 0 24 24" fill="none" aria-hidden="true">
              <circle cx="11" cy="11" r="6.5" stroke="currentColor" stroke-width="1.5" />
              <path d="m16 16 4 4" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" />
            </svg>
            <input
              ref="inputRef"
              v-model="query"
              type="search"
              placeholder="搜索曲名、歌手，或 1,050 首里程碑曲…"
              autocomplete="off"
              spellcheck="false"
            />
            <kbd>ESC</kbd>
          </div>

          <div class="palette-caption">
            <span>{{ query ? 'SEARCH RESULTS' : 'QUICK ENTRY' }}</span>
            <span>{{ results.length }} ITEMS</span>
          </div>

          <div v-if="artistMatches.length" class="palette-artists">
            <span class="palette-artists-label">ARTIST / 艺人</span>
            <button
              v-for="artist in artistMatches"
              :key="artist.id"
              type="button"
              class="palette-item palette-artist"
              @click="goArtist(artist.id)"
            >
              <span class="artist-initial" aria-hidden="true">{{ artist.name.slice(0, 1) }}</span>
              <span class="item-copy">
                <strong>{{ artist.name }}</strong>
                <small>艺人主页 · {{ artist.chartedCount }} 首在榜 · 收录 {{ artist.totalSongs }} 首</small>
              </span>
              <span v-if="artist.peak" class="item-meta">
                <small>PEAK</small>
                <strong>#{{ artist.peak }}</strong>
              </span>
              <svg class="item-arrow" viewBox="0 0 24 24" fill="none" aria-hidden="true">
                <path d="M5 12h13M13 6l6 6-6 6" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" />
              </svg>
            </button>
          </div>

          <div class="palette-results" role="listbox">
            <button
              v-for="(entry, index) in results"
              :key="entry.id"
              type="button"
              class="palette-item"
              :class="{ active: active === index }"
              role="option"
              :aria-selected="active === index"
              @mouseenter="active = index"
              @click="go(entry)"
            >
              <span class="item-index">{{ String(index + 1).padStart(2, '0') }}</span>
              <SongCover :title="entry.title" :artist="entry.artist" size="sm" />
              <span class="item-copy">
                <strong>{{ entry.title }}</strong>
                <small>{{ entry.artist }}</small>
              </span>
              <span v-if="entry.rank" class="item-meta">
                <small>RANK</small>
                <strong>#{{ entry.rank }}</strong>
              </span>
              <span v-else-if="entry.peak" class="item-meta">
                <small>PEAK</small>
                <strong>#{{ entry.peak }}</strong>
              </span>
              <span v-else-if="entry.status" class="item-meta is-status">
                <small>STREAM</small>
                <strong>{{ entry.status }}億</strong>
              </span>
              <svg class="item-arrow" viewBox="0 0 24 24" fill="none" aria-hidden="true">
                <path d="M5 12h13M13 6l6 6-6 6" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" />
              </svg>
            </button>
          </div>

          <div v-if="!results.length" class="palette-empty">
            <span>EMPTY RESULT</span>
            <p>换更短的曲名或歌手名继续检索。</p>
          </div>

          <div class="palette-foot">
            <span><kbd>↑</kbd><kbd>↓</kbd> 移动</span>
            <span><kbd>↵</kbd> 打开</span>
            <span>数据：Billboard JAPAN / 非商业展示</span>
          </div>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<style scoped>
.palette-root {
  position: fixed;
  z-index: 100;
  inset: 0;
  display: flex;
  align-items: flex-start;
  justify-content: center;
  padding: min(16vh, 140px) 20px 40px;
  background: var(--overlay);
  backdrop-filter: blur(14px);
}

.palette {
  width: min(720px, 100%);
  max-height: min(72vh, 720px);
  display: flex;
  flex-direction: column;
  border: 1px solid var(--line);
  border-radius: 18px;
  background: var(--panel-solid);
  box-shadow:
    var(--shadow),
    0 0 0 1px rgba(53, 230, 255, 0.08),
    inset 0 1px 0 rgba(255, 255, 255, 0.045);
  overflow: hidden;
}

.palette-top {
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 18px 20px;
  border-bottom: 1px solid var(--line-soft);
}

.palette-top > svg {
  width: 20px;
  height: 20px;
  color: var(--cyan);
  flex: 0 0 auto;
}

.palette-top input {
  flex: 1;
  min-width: 0;
  border: 0;
  outline: 0;
  background: transparent;
  color: var(--chrome-100);
  font-family: var(--font-body);
  font-size: 16px;
}

.palette-top input::placeholder {
  color: var(--chrome-600);
}

.palette-top input::-webkit-search-cancel-button {
  display: none;
}

kbd {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 22px;
  height: 22px;
  padding: 0 5px;
  border: 1px solid var(--line);
  border-radius: 5px;
  color: var(--chrome-500);
  font-family: var(--font-mono);
  font-size: 9px;
  line-height: 1;
}

.palette-caption {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  padding: 12px 20px 8px;
  color: var(--chrome-600);
  font-family: var(--font-mono);
  font-size: 8px;
  letter-spacing: 0.14em;
}

.palette-results {
  overflow-y: auto;
  padding: 4px 8px 8px;
}

.palette-artists {
  display: flex;
  flex-direction: column;
  gap: 2px;
  padding: 2px 8px 8px;
  border-bottom: 1px solid var(--line-soft);
}

.palette-artists-label {
  padding: 6px 12px 4px;
  color: var(--chrome-600);
  font-family: var(--font-mono);
  font-size: 8px;
  letter-spacing: 0.14em;
}

.palette-artist {
  background: rgba(230, 36, 95, 0.045);
}

.palette-artist:hover {
  background: rgba(230, 36, 95, 0.1);
}

.palette-artist:hover .item-arrow {
  opacity: 1;
}

.artist-initial {
  display: grid;
  place-items: center;
  flex: 0 0 34px;
  width: 34px;
  height: 34px;
  border: 1px solid var(--line);
  border-radius: 50%;
  background: linear-gradient(135deg, rgba(230, 36, 95, 0.18), rgba(10, 167, 199, 0.18));
  font-family: var(--font-display);
  font-size: 15px;
  font-weight: 800;
  line-height: 1;
}

.palette-item {
  display: flex;
  align-items: center;
  gap: 12px;
  width: 100%;
  padding: 9px 12px;
  border-radius: 10px;
  text-align: left;
  color: var(--chrome-200);
  transition:
    background var(--motion-fast),
    color var(--motion-fast);
}

.palette-item.active {
  background: rgba(10, 167, 199, 0.1);
  color: var(--chrome-100);
}

.item-index {
  flex: 0 0 22px;
  color: var(--chrome-600);
  font-family: var(--font-mono);
  font-size: 8px;
  letter-spacing: 0.08em;
}

.item-copy {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
  flex: 1;
}

.item-copy strong {
  overflow: hidden;
  font-size: 13px;
  font-weight: 500;
  line-height: 1.4;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.item-copy small {
  overflow: hidden;
  color: var(--chrome-500);
  font-size: 10px;
  line-height: 1.3;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.item-meta {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 1px;
  flex: 0 0 auto;
}

.item-meta small {
  color: var(--chrome-600);
  font-family: var(--font-mono);
  font-size: 7px;
  letter-spacing: 0.12em;
}

.item-meta strong {
  color: var(--chrome-100);
  font-family: var(--font-mono);
  font-size: 12px;
  font-weight: 500;
}

.item-meta.is-status strong {
  color: var(--amber);
}

.item-arrow {
  width: 14px;
  height: 14px;
  flex: 0 0 auto;
  color: var(--chrome-600);
  opacity: 0;
  transform: translateX(-3px);
  transition:
    opacity var(--motion-fast),
    transform var(--motion-fast);
}

.palette-item.active .item-arrow {
  opacity: 1;
  transform: none;
  color: var(--cyan);
}

.palette-empty {
  padding: 34px 24px 44px;
  text-align: center;
}

.palette-empty span {
  color: var(--magenta-soft);
  font-family: var(--font-mono);
  font-size: 9px;
  letter-spacing: 0.2em;
}

.palette-empty p {
  margin-top: 10px;
  color: var(--chrome-500);
  font-size: 12px;
}

.palette-foot {
  display: flex;
  align-items: center;
  gap: 18px;
  padding: 11px 20px;
  border-top: 1px solid var(--line-soft);
  color: var(--chrome-600);
  font-family: var(--font-mono);
  font-size: 8px;
  letter-spacing: 0.06em;
}

.palette-foot span {
  display: inline-flex;
  align-items: center;
  gap: 5px;
}

.palette-foot span:last-child {
  margin-left: auto;
}

.palette-enter-active,
.palette-leave-active {
  transition: opacity 180ms ease;
}

.palette-enter-active .palette,
.palette-leave-active .palette {
  transition: transform 260ms cubic-bezier(0.16, 1, 0.3, 1);
}

.palette-enter-from,
.palette-leave-to {
  opacity: 0;
}

.palette-enter-from .palette,
.palette-leave-to .palette {
  transform: translateY(-12px) scale(0.985);
}

@media (max-width: 640px) {
  .palette-root {
    padding-top: 84px;
  }

  .palette {
    max-height: 78vh;
  }

  .palette-foot span:last-child {
    display: none;
  }

  .item-index {
    display: none;
  }
}
</style>