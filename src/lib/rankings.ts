import { chartedSongCount, songList, songMap } from './data'
import { formatNumber } from './format'
import type { RankBoardRow, RankBoardTab, Song } from './types'

/**
 * Cross-sectional rankings over the Hot 100 archive window.
 * Every value is derived from songs.json (trace / window facts) — no imputation.
 */
export const chartedSongs: Song[] = songList.filter((song) => song.has_history && song.peak !== null)

const no1Count = new Map<string, number>()
for (const song of chartedSongs) {
  let count = 0
  for (const step of song.trace) {
    if (step[1] === 1) count += 1
  }
  no1Count.set(song.id, count)
}

export function songNo1Weeks(song: Song): number {
  return no1Count.get(song.id) ?? 0
}

function byWeeksThenPeak(a: Song, b: Song) {
  return (b.weeks_in_window ?? 0) - (a.weeks_in_window ?? 0) || (a.peak ?? 999) - (b.peak ?? 999)
}

function songRow(song: Song, value: number, display: string, note: string): RankBoardRow {
  return {
    id: song.id,
    title: song.title,
    subtitle: song.artist,
    value,
    display,
    note,
    href: `/songs/${song.id}`,
  }
}

interface BoardOptions {
  direction?: 'desc' | 'asc'
  positiveOnly?: boolean
  limit?: number
  display: (value: number, song: Song) => string
  note: (value: number, song: Song) => string
}

function buildSongBoard(songs: Song[], metric: (song: Song) => number, options: BoardOptions): RankBoardRow[] {
  const { direction = 'desc', positiveOnly = false, limit = 60, display, note } = options
  return songs
    .map((song) => ({ song, value: metric(song) }))
    .filter((entry) => Number.isFinite(entry.value) && (!positiveOnly || entry.value > 0))
    .sort((a, b) => {
      const diff = direction === 'desc' ? b.value - a.value : a.value - b.value
      if (diff !== 0) return diff
      return byWeeksThenPeak(a.song, b.song)
    })
    .slice(0, limit)
    .map((entry) => songRow(entry.song, entry.value, display(entry.value, entry.song), note(entry.value, entry.song)))
}

const championCount = chartedSongs.filter((song) => (no1Count.get(song.id) ?? 0) > 0).length

export const hot100RankBoards: RankBoardTab[] = [
  {
    key: 'champions',
    label: '冠军周数',
    en: 'NO.1 WEEKS',
    description: `窗口内累计登顶 #1 的周数 · 共 ${championCount} 首冠军曲`,
    rows: buildSongBoard(chartedSongs, (song) => no1Count.get(song.id) ?? 0, {
      positiveOnly: true,
      display: (value) => `${value} 周`,
      note: (_, song) => `在榜 ${song.weeks_in_window} 周 · 最长连续 ${song.longest_run} 周`,
    }),
  },
  {
    key: 'weeks',
    label: '在榜周数',
    en: 'WEEKS ON CHART',
    description: `窗口内累计在榜周数 · 共 ${chartedSongCount} 首有轨迹曲目`,
    rows: buildSongBoard(chartedSongs, (song) => song.weeks_in_window ?? 0, {
      positiveOnly: true,
      display: (value) => `${value} 周`,
      note: (_, song) => `最长连续 ${song.longest_run} 周 · TOP 10 ${song.top10_weeks} 周`,
    }),
  },
  {
    key: 'streak',
    label: '最长连续',
    en: 'LONGEST RUN',
    description: '单曲连续在榜的最长周数',
    rows: buildSongBoard(chartedSongs, (song) => song.longest_run ?? 0, {
      positiveOnly: true,
      display: (value) => `${value} 周`,
      note: (_, song) => `在榜 ${song.weeks_in_window} 周 · 回榜 ${song.reentries} 次`,
    }),
  },
  {
    key: 'top10',
    label: 'TOP 10 周数',
    en: 'TOP 10 WEEKS',
    description: '进入周榜前十的累计周数',
    rows: buildSongBoard(chartedSongs, (song) => song.top10_weeks ?? 0, {
      positiveOnly: true,
      display: (value) => `${value} 周`,
      note: (_, song) => `峰值 #${song.peak} · TOP 3 ${song.top3_weeks} 周`,
    }),
  },
  {
    key: 'points',
    label: '单周最高点数',
    en: 'PEAK POINTS',
    description: '窗口内单周官方公开点数的最高值',
    rows: buildSongBoard(chartedSongs, (song) => song.points_max ?? Number.NaN, {
      display: (value) => formatNumber(value),
      note: (_, song) => `峰值 #${song.peak} · 点数覆盖 ${song.points_available_weeks} 周`,
    }),
  },
  {
    key: 'reentries',
    label: '回榜次数',
    en: 'RE-ENTRIES',
    description: '离榜后重新回到 Hot 100 的次数',
    rows: buildSongBoard(chartedSongs, (song) => song.reentries ?? 0, {
      positiveOnly: true,
      display: (value) => `${value} 次`,
      note: (_, song) => `在榜 ${song.weeks_in_window} 周 · 最长连续 ${song.longest_run} 周`,
    }),
  },
]

/* ---------- per-song standing among all charted songs ---------- */

function rankMapBy(entries: Array<{ id: string; value: number }>): Map<string, number> {
  const sorted = [...entries].sort((a, b) => b.value - a.value)
  const map = new Map<string, number>()
  let previous: number | null = null
  let rank = 0
  sorted.forEach((entry, index) => {
    if (previous === null || entry.value !== previous) {
      rank = index + 1
      previous = entry.value
    }
    map.set(entry.id, rank)
  })
  return map
}

const weeksRank = rankMapBy(chartedSongs.map((song) => ({ id: song.id, value: song.weeks_in_window ?? 0 })))
const streakRank = rankMapBy(chartedSongs.map((song) => ({ id: song.id, value: song.longest_run ?? 0 })))
const top10Rank = rankMapBy(chartedSongs.map((song) => ({ id: song.id, value: song.top10_weeks ?? 0 })))
const no1Rank = rankMapBy(chartedSongs.map((song) => ({ id: song.id, value: no1Count.get(song.id) ?? 0 })))
const peakRank = rankMapBy(chartedSongs.map((song) => ({ id: song.id, value: -(song.peak ?? 999) })))
const pointsSongs = chartedSongs.filter((song) => song.points_max !== null)
const pointsRank = rankMapBy(pointsSongs.map((song) => ({ id: song.id, value: song.points_max as number })))

export interface StandingMetric {
  key: string
  label: string
  en: string
  display: string
  rank: number
  total: number
  /** bar length 0–100, longer = closer to the top of the ranking. */
  bar: number
}

export function songStanding(song: Song): StandingMetric[] {
  const items: StandingMetric[] = []
  const add = (key: string, label: string, en: string, display: string, map: Map<string, number>, total: number) => {
    const rank = map.get(song.id)
    if (!rank || !total) return
    items.push({
      key,
      label,
      en,
      display,
      rank,
      total,
      bar: Math.max(4, Math.round(100 - ((rank - 1) / total) * 100)),
    })
  }
  add('weeks', '在榜周数', 'WEEKS', `${song.weeks_in_window} 周`, weeksRank, chartedSongs.length)
  add('peak', '最高名次', 'PEAK', `#${song.peak}`, peakRank, chartedSongs.length)
  add('streak', '最长连续', 'STREAK', `${song.longest_run} 周`, streakRank, chartedSongs.length)
  add('top10', 'TOP 10 周数', 'TOP 10', `${song.top10_weeks} 周`, top10Rank, chartedSongs.length)
  const no1 = no1Count.get(song.id) ?? 0
  if (no1 > 0) add('champions', '冠军周数', 'NO.1', `${no1} 周`, no1Rank, chartedSongs.length)
  if (song.points_max !== null) {
    add('points', '单周最高点数', 'PEAK POINTS', formatNumber(song.points_max), pointsRank, pointsSongs.length)
  }
  return items
}

/* ---------- same-week debut peers ---------- */

const byFirstDate = new Map<string, Song[]>()
for (const song of chartedSongs) {
  if (!song.first_date) continue
  const bucket = byFirstDate.get(song.first_date)
  if (bucket) bucket.push(song)
  else byFirstDate.set(song.first_date, [song])
}

export function sameDebutPeers(song: Song, limit = 5): Song[] {
  if (!song.first_date) return []
  const peers = (byFirstDate.get(song.first_date) ?? []).filter((item) => item.id !== song.id)
  peers.sort(byWeeksThenPeak)
  return peers.slice(0, limit)
}

export function sameDebutCount(song: Song): number {
  if (!song.first_date) return 0
  return byFirstDate.get(song.first_date)?.length ?? 0
}

/* ---------- all-time records for the home page ---------- */

export interface RecordTile {
  key: string
  label: string
  en: string
  song: Song
  value: string
  note: string
}

function recordOf(tabKey: string, label: string, en: string): RecordTile | null {
  const tab = hot100RankBoards.find((item) => item.key === tabKey)
  const row = tab?.rows[0]
  const song = row ? songMap[row.id] : undefined
  if (!row || !song) return null
  return { key: tabKey, label, en, song, value: row.display, note: row.note ?? '' }
}

export const hot100Records: RecordTile[] = [
  recordOf('champions', '最多冠军周数', 'MOST NO.1 WEEKS'),
  recordOf('weeks', '最多在榜周数', 'MOST WEEKS ON CHART'),
  recordOf('streak', '最长连续在榜', 'LONGEST RUN'),
  recordOf('points', '单周最高点数', 'PEAK POINTS'),
].filter((item): item is RecordTile => item !== null)