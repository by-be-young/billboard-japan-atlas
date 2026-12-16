import streamingJson from '@/data/streaming.json'
import type {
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