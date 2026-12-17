import streamingJson from '@/data/streaming.json'
import type {
  RankBoardRow,
  RankBoardTab,
  StreamingData,
  StreamingEntry,
  StreamingSongFact,
} from './types'

/**
 * Streaming Songs archive access layer.
 *
 * streaming.json is intentionally NOT imported by lib/data.ts: this module is
 * only reached from the lazy StreamingPage / SongPage chunks (and the search
 * palette's on-demand import), so the ~260-week archive never enters the main
 * bundle. Everything here is pure lookups over the official archive plus
 * small memo caches; no value is imputed.
 */
export const streaming = streamingJson as unknown as StreamingData

export const streamingDates: string[] = streaming.archive.dates
export const latestStreamingIndex = streamingDates.length - 1
export const streamingWindow = streaming.coverage

const songIds = streaming.archive.song_ids
const pulseByDate = new Map(streaming.weekly.map((pulse) => [pulse.date, pulse]))

interface SparseTrace {
  weeks: number[]
  ranks: number[]
  previous: Array<number | null>
  isNew: boolean[]
  weeksOnChart: Array<number | null>
}

const traceBySong = new Map<string, SparseTrace>()
streaming.archive.weeks.forEach((rows, weekIdx) => {
  for (const row of rows) {
    const id = songIds[row[0]] ?? ''
    if (!id) continue
    let trace = traceBySong.get(id)
    if (!trace) {
      trace = { weeks: [], ranks: [], previous: [], isNew: [], weeksOnChart: [] }
      traceBySong.set(id, trace)
    }
    trace.weeks.push(weekIdx)
    trace.ranks.push(row[1])
    trace.previous.push(row[2] ?? null)
    trace.isNew.push(row[3] === 1)
    trace.weeksOnChart.push(row[4] ?? null)
  }
})

export function streamingFact(id: string): StreamingSongFact | undefined {
  return streaming.songs[id]
}

export function hasStreamingHistory(id: string): boolean {
  return id in streaming.songs
}

const sparklineCache = new Map<string, Array<number | null>>()

/** Dense rank trace across every Streaming Songs week in the archive. */
export function streamingSparkline(id: string): Array<number | null> {
  const cached = sparklineCache.get(id)
  if (cached) return cached
  const dense = new Array<number | null>(streamingDates.length).fill(null)
  const trace = traceBySong.get(id)
  if (trace) {
    for (let i = 0; i < trace.weeks.length; i += 1) {
      dense[trace.weeks[i]!] = trace.ranks[i]!
    }
  }
  sparklineCache.set(id, dense)
  return dense
}

export interface StreamingWeekRow {
  weekIndex: number
  date: string
  rank: number
  previous_rank: number | null
  delta: number | null
  is_new: boolean
  weeks_on_chart: number | null
}

/** Every Streaming Songs chart appearance of one song, oldest → newest. */
export function streamingRows(id: string): StreamingWeekRow[] {
  const trace = traceBySong.get(id)
  if (!trace) return []
  const rows: StreamingWeekRow[] = []
  for (let i = 0; i < trace.weeks.length; i += 1) {
    const weekIdx = trace.weeks[i]!
    const rank = trace.ranks[i]!
    const previous = trace.previous[i] ?? null
    rows.push({
      weekIndex: weekIdx,
      date: streamingDates[weekIdx] ?? '',
      rank,
      previous_rank: previous,
      delta: previous !== null ? previous - rank : null,
      is_new: trace.isNew[i] === true,
      weeks_on_chart: trace.weeksOnChart[i] ?? null,
    })
  }
  return rows
}

export interface StreamingTrace {
  dates: string[]
  ranks: Array<number | null>
  rows: StreamingWeekRow[]
}

export function streamingTrace(id: string): StreamingTrace {
  const ranks = streamingSparkline(id)
  return { dates: streamingDates, ranks, rows: streamingRows(id) }
}

export interface StreamingWeekEntry extends StreamingEntry {
  sparkline: Array<number | null>
}

export interface StreamingWeekSummary {
  new: number | null
  exits: number | null
  top10_retention: number | null
  turnover: number | null
}

export interface StreamingWeek {
  index: number
  date: string
  entries: StreamingWeekEntry[]
  summary: StreamingWeekSummary
  new_count: number
}

const weekCache = new Map<number, StreamingWeek>()

/** Assemble one archive week on demand; results are memoised per week index. */
export function streamingWeekAt(index: number): StreamingWeek {
  const clamped = Math.min(latestStreamingIndex, Math.max(0, index))
  const cached = weekCache.get(clamped)
  if (cached) return cached

  const date = streamingDates[clamped] ?? ''
  const rows = streaming.archive.weeks[clamped] ?? []
  const entries: StreamingWeekEntry[] = rows.map((row): StreamingWeekEntry => {
    const id = songIds[row[0]] ?? ''
    const fact = streaming.songs[id]
    const rank = row[1]
    const previousRank = row[2] ?? null
    return {
      rank,
      id,
      title: fact?.title ?? '—',
      artist: fact?.artist ?? '—',
      previous_rank: previousRank,
      delta: previousRank !== null ? previousRank - rank : null,
      is_new: row[3] === 1,
      weeks_on_chart: row[4] ?? null,
      peak: fact?.peak ?? rank,
      weeks_in_window: fact?.weeks_in_window ?? 0,
      top10_weeks: fact?.top10_weeks ?? 0,
      sparkline: streamingSparkline(id),
    }
  })

  const pulse = pulseByDate.get(date)
  const newCount = entries.filter((entry) => entry.is_new).length
  const summary: StreamingWeekSummary = pulse
    ? {
        new: pulse.new,
        exits: pulse.exits,
        top10_retention: pulse.top10_retention,
        turnover: pulse.turnover,
      }
    : { new: newCount, exits: null, top10_retention: null, turnover: null }

  const week: StreamingWeek = {
    index: clamped,
    date,
    entries,
    summary,
    new_count: summary.new ?? newCount,
  }
  weekCache.set(clamped, week)
  return week
}

export const maxStreamingNewEntries = streaming.weekly.reduce(
  (max, pulse) => Math.max(max, pulse.new),
  0,
)

/** Newest-week chart entries (official page values, enriched with window facts). */
export const latestStreamingEntries: StreamingEntry[] = streaming.entries

/* ---------- cross-sectional Streaming Songs leaderboards ---------- */

const streamingNo1Weeks = new Map<string, number>()
for (const [id, trace] of traceBySong) {
  let count = 0
  for (const rank of trace.ranks) {
    if (rank === 1) count += 1
  }
  if (count > 0) streamingNo1Weeks.set(id, count)
}

interface StreamingBoardOptions {
  positiveOnly?: boolean
  display: (value: number) => string
  note: (fact: StreamingSongFact, value: number) => string
}

function buildStreamingBoard(
  metric: (id: string, fact: StreamingSongFact) => number,
  options: StreamingBoardOptions,
): RankBoardRow[] {
  const { positiveOnly = false, display, note } = options
  return Object.entries(streaming.songs)
    .map(([id, fact]) => ({ id, fact, value: metric(id, fact) }))
    .filter((entry) => Number.isFinite(entry.value) && (!positiveOnly || entry.value > 0))
    .sort(
      (a, b) =>
        b.value - a.value ||
        b.fact.weeks_in_window - a.fact.weeks_in_window ||
        a.fact.peak - b.fact.peak,
    )
    .slice(0, 60)
    .map((entry) => ({
      id: entry.id,
      title: entry.fact.title,
      subtitle: entry.fact.artist,
      value: entry.value,
      display: display(entry.value),
      note: note(entry.fact, entry.value),
      href: `/songs/${entry.id}`,
    }))
}

const streamingSongCount = Object.keys(streaming.songs).length

export const streamingRankBoards: RankBoardTab[] = [
  {
    key: 'champions',
    label: '冠军周数',
    en: 'NO.1 WEEKS',
    description: `窗口内累计登顶 #1 的周数 · 共 ${streamingNo1Weeks.size} 首冠军曲`,
    rows: buildStreamingBoard((id) => streamingNo1Weeks.get(id) ?? 0, {
      positiveOnly: true,
      display: (value) => `${value} 周`,
      note: (fact) => `PEAK #1 · 在榜 ${fact.weeks_in_window} 周 · 最长连续 ${fact.longest_run} 周`,
    }),
  },
  {
    key: 'weeks',
    label: '在榜周数',
    en: 'WEEKS ON CHART',
    description: `窗口内累计在榜周数 · 共 ${streamingSongCount} 首有流媒轨迹曲目`,
    rows: buildStreamingBoard((_, fact) => fact.weeks_in_window, {
      positiveOnly: true,
      display: (value) => `${value} 周`,
      note: (fact) => `最长连续 ${fact.longest_run} 周 · TOP 10 ${fact.top10_weeks} 周`,
    }),
  },
  {
    key: 'streak',
    label: '最长连续',
    en: 'LONGEST RUN',
    description: '单曲连续在流媒体榜的最长周数',
    rows: buildStreamingBoard((_, fact) => fact.longest_run, {
      positiveOnly: true,
      display: (value) => `${value} 周`,
      note: (fact) => `在榜 ${fact.weeks_in_window} 周 · 回榜 ${fact.reentries} 次`,
    }),
  },
  {
    key: 'top10',
    label: 'TOP 10 周数',
    en: 'TOP 10 WEEKS',
    description: '进入流媒体榜前十的累计周数',
    rows: buildStreamingBoard((_, fact) => fact.top10_weeks, {
      positiveOnly: true,
      display: (value) => `${value} 周`,
      note: (fact) => `峰值 #${fact.peak} · TOP 3 ${fact.top3_weeks} 周`,
    }),
  },
  {
    key: 'top3',
    label: 'TOP 3 周数',
    en: 'TOP 3 WEEKS',
    description: '进入流媒体榜前三的累计周数',
    rows: buildStreamingBoard((_, fact) => fact.top3_weeks, {
      positiveOnly: true,
      display: (value) => `${value} 周`,
      note: (fact) => `峰值 #${fact.peak} · TOP 10 ${fact.top10_weeks} 周`,
    }),
  },
  {
    key: 'reentries',
    label: '回榜次数',
    en: 'RE-ENTRIES',
    description: '离榜后重新回到流媒体榜的次数',
    rows: buildStreamingBoard((_, fact) => fact.reentries, {
      positiveOnly: true,
      display: (value) => `${value} 次`,
      note: (fact) => `在榜 ${fact.weeks_in_window} 周 · 最长连续 ${fact.longest_run} 周`,
    }),
  },
]