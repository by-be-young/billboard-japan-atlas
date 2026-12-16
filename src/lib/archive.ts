import archiveJson from '@/data/hot100_archive.json'
import { chart, songMap } from './data'
import type { Hot100ArchiveData } from './types'

export interface WeekEntry {
  rank: number
  id: string
  title: string
  artist: string
  points: number | null
  previous_rank: number | null
  delta: number | null
  is_new: boolean
  weeks_on_chart: number | null
  /** Dense full-window rank trace of this song (shared reference with Song.ranks). */
  sparkline: Array<number | null>
  peak: number | null
  weeks_in_window: number
}

export interface WeekSummary {
  new: number | null
  exits: number | null
  top10_retention: number | null
  turnover: number | null
}

export interface WeekChart {
  index: number
  date: string
  entries: WeekEntry[]
  summary: WeekSummary
  points_published: number
  new_count: number
}

const pulseByDate = new Map(chart.weekly.map((pulse) => [pulse.date, pulse]))
/** Separate JSON (schema 1) so the 259-week archive stays out of the main chunk. */
const archive = archiveJson as unknown as Hot100ArchiveData

/**
 * Every Hot 100 week in the window, reconstructed from the official per-week
 * archive emitted by scripts/fetch_seed_data.py. Ranks, points, previous rank,
 * NEW flag and cumulative weeks-on-chart are official page values — nothing is
 * imputed, and unpublished points stay null.
 */
export const weekCharts: WeekChart[] = archive.weeks.map((rows, weekIdx) => {
  const date = archive.dates[weekIdx] ?? ''
  const entries: WeekEntry[] = rows.map(
    ([songIndex, rank, points, previousRank, isNew, weeksOnChart]) => {
      const id = archive.song_ids[songIndex] ?? ''
      const song = songMap[id]
      return {
        rank,
        id,
        title: song?.title ?? '—',
        artist: song?.artist ?? '—',
        points: points ?? null,
        previous_rank: previousRank ?? null,
        delta: previousRank !== null ? previousRank - rank : null,
        is_new: isNew === 1,
        weeks_on_chart: weeksOnChart ?? null,
        sparkline: song?.ranks ?? [],
        peak: song?.peak ?? null,
        weeks_in_window: song?.weeks_in_window ?? 0,
      }
    },
  )
  const pulse = pulseByDate.get(date)
  const newCount = entries.filter((entry) => entry.is_new).length
  const summary: WeekSummary = pulse
    ? {
        new: pulse.new,
        exits: pulse.exits,
        top10_retention: pulse.top10_retention,
        turnover: pulse.turnover,
      }
    : { new: newCount, exits: null, top10_retention: null, turnover: null }
  return {
    index: weekIdx,
    date,
    entries,
    summary,
    points_published: entries.filter((entry) => entry.points !== null).length,
    new_count: summary.new ?? newCount,
  }
})

export const latestWeekIndex = weekCharts.length - 1

export const maxNewEntries = weekCharts.reduce(
  (max, week) => Math.max(max, week.new_count),
  0,
)

export interface MonthSegment {
  label: string
  span: number
  visible: boolean
}

/** Month spans for the week-rail axis; every third month gets a label. */
export const monthSegments: MonthSegment[] = (() => {
  const segments: MonthSegment[] = []
  for (const date of archive.dates) {
    const label = date.slice(0, 7).replace('-', '.')
    const last = segments[segments.length - 1]
    if (last && last.label === label) last.span += 1
    else segments.push({ label, span: 1, visible: segments.length % 3 === 0 })
  }
  return segments
})()