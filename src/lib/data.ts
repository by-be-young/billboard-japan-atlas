import chartJson from '@/data/chart.json'
import milestonesJson from '@/data/milestones.json'
import songsJson from '@/data/songs.json'
import type {
  ChartData,
  FeaturedMilestone,
  MilestoneEvent,
  MilestoneStatus,
  MilestonesData,
  RawSong,
  Song,
  SongsData,
} from './types'

export const chart = chartJson as unknown as ChartData
export const milestones = milestonesJson as unknown as MilestonesData
export const songsData = songsJson as unknown as SongsData

/** All Hot 100 chart dates in the window, oldest → newest (index = week index). */
export const windowDates: string[] = songsData.dates
export const windowMeta = songsData.window

export const eventsBySong = new Map<string, MilestoneEvent[]>()
for (const event of milestones.events) {
  const bucket = eventsBySong.get(event.song_id)
  if (bucket) bucket.push(event)
  else eventsBySong.set(event.song_id, [event])
}

function expandSong(raw: RawSong): Song {
  const dates = raw.has_history ? windowDates : []
  const count = dates.length
  const ranks: Array<number | null> = new Array(count).fill(null)
  const points: Array<number | null> = new Array(count).fill(null)
  for (const step of raw.trace) {
    ranks[step[0]] = step[1]
    if (step.length > 2) points[step[0]] = step[2]
  }
  return {
    id: raw.id,
    title: raw.title,
    artist: raw.artist,
    has_history: raw.has_history,
    trace: raw.trace,
    dates,
    ranks,
    points,
    first_date: raw.first_date ?? null,
    last_date: raw.last_date ?? null,
    latest_rank: raw.latest_rank ?? null,
    peak: raw.peak ?? null,
    peak_date: raw.peak_date ?? null,
    weeks_in_window: raw.weeks_in_window ?? 0,
    weeks_on_chart: raw.weeks_on_chart ?? null,
    top10_weeks: raw.top10_weeks ?? 0,
    top3_weeks: raw.top3_weeks ?? 0,
    longest_run: raw.longest_run ?? 0,
    reentries: raw.reentries ?? 0,
    points_max: raw.points_max ?? null,
    points_available_weeks: raw.points_available_weeks ?? 0,
    is_new: raw.is_new ?? false,
    status_highest: raw.status_highest ?? null,
    status_label: raw.status_highest ? `${raw.status_highest}億` : null,
    events: eventsBySong.get(raw.id) ?? [],
    source: raw.source,
  }
}

export const songMap: Record<string, Song> = {}
for (const [id, raw] of Object.entries(songsData.songs)) {
  songMap[id] = expandSong(raw)
}

export const songList: Song[] = Object.values(songMap)
export const chartedSongCount = songList.filter((song) => song.has_history).length

export const statusById = new Map<string, MilestoneStatus>(
  milestones.status.map((item) => [item.id, item]),
)

export function getSong(id: string): Song | undefined {
  return songMap[id]
}

export function getStatus(id: string): MilestoneStatus | undefined {
  return statusById.get(id)
}

export function getEventsFor(id: string): MilestoneEvent[] {
  return eventsBySong.get(id) ?? []
}

export function getFeaturedFor(id: string): FeaturedMilestone[] {
  return milestones.featured.filter((event) => event.song_id === id)
}

export const regimeMeta = {
  S1: {
    label: 'S1 · 2017—2021.06',
    scope: 'Top 100',
    note: '流媒体榜统计前 100 名。',
  },
  S2: {
    label: 'S2 · 2021.06—2025.06',
    scope: 'Top 300',
    note: '统计对象扩大到前 300 名。',
  },
  S3: {
    label: 'S3 · 2025.07—',
    scope: 'Top 300 + 榜外回溯',
    note: '榜外歌曲也纳入累计，和其他 regime 不可直接比较。',
  },
} as const

export const basisLabel: Record<string, string> = {
  official_stated: '官方明示周数',
  official_chart: '突破周官方在榜数',
  computed_chart: '按在榜周推算',
  computed_span: '按日历跨度计算',
  computed_release: '按发行日起算',
}

export const basisShort: Record<string, string> = {
  official_stated: '官方明示',
  official_chart: '官方在榜数',
  computed_chart: '在榜周推算',
  computed_span: '日历跨度',
  computed_release: '发行起算',
}