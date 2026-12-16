import { songList } from './data'
import type { MilestoneEvent, Song } from './types'

export interface ArtistProfile {
  /** Stable URL id derived from the official credit string. */
  id: string
  name: string
  /** 1-based position in the default directory ranking (charted songs desc). */
  rank: number
  /** All songs credited to this artist in songs.json, charted first. */
  songs: Song[]
  /** Subset with at least one Hot 100 week in the window. */
  charted: Song[]
  totalSongs: number
  chartedCount: number
  /** Best (lowest) Hot 100 peak across the artist's songs. */
  peak: number | null
  peakSong: Song | null
  /** Highest-ranked charted song, used as the representative track. */
  bestSong: Song | null
  champions: Song[]
  top3Songs: number
  top10Songs: number
  /** Longest single-song Hot 100 run inside the window. */
  longestRun: number
  highestStatus: number | null
  milestoneSongs: number
  milestoneEvents: MilestoneEvent[]
  resolvedEvents: number
}

/** FNV-1a 32-bit; verified collision-free across all 960 artists in songs.json. */
export function artistId(name: string): string {
  let hash = 0x811c9dc5
  for (let index = 0; index < name.length; index += 1) {
    hash ^= name.charCodeAt(index)
    hash = Math.imul(hash, 0x01000193) >>> 0
  }
  return `a_${hash.toString(16).padStart(8, '0')}`
}

function compareSongs(a: Song, b: Song): number {
  const groupA = a.has_history ? 0 : 1
  const groupB = b.has_history ? 0 : 1
  if (groupA !== groupB) return groupA - groupB
  if (a.has_history && b.has_history) {
    const peakA = a.peak ?? 999
    const peakB = b.peak ?? 999
    if (peakA !== peakB) return peakA - peakB
    if (b.weeks_in_window !== a.weeks_in_window) return b.weeks_in_window - a.weeks_in_window
    if (b.top10_weeks !== a.top10_weeks) return b.top10_weeks - a.top10_weeks
  } else {
    const statusA = a.status_highest ?? 0
    const statusB = b.status_highest ?? 0
    if (statusA !== statusB) return statusB - statusA
  }
  return a.title.localeCompare(b.title, 'ja')
}

function buildProfile(name: string, songs: Song[]): ArtistProfile {
  const sorted = [...songs].sort(compareSongs)
  const charted = sorted.filter((song) => song.has_history)
  const peakSong = charted[0] ?? null
  const peak = peakSong?.peak ?? null
  const champions = charted.filter((song) => song.peak === 1)
  const top3Songs = charted.filter((song) => song.top3_weeks > 0).length
  const top10Songs = charted.filter((song) => song.top10_weeks > 0).length
  const longestRun = charted.reduce((max, song) => Math.max(max, song.longest_run), 0)
  const statuses = sorted
    .map((song) => song.status_highest)
    .filter((value): value is number => typeof value === 'number')
  const highestStatus = statuses.length ? Math.max(...statuses) : null
  const milestoneEvents = sorted
    .flatMap((song) => song.events)
    .sort((a, b) => b.date.localeCompare(a.date) || b.threshold - a.threshold)
  const milestoneSongs = sorted.filter(
    (song) => song.status_highest !== null || song.events.length > 0,
  ).length
  const bestSong = peakSong ?? sorted[0] ?? null
  return {
    id: artistId(name),
    name,
    rank: 0,
    songs: sorted,
    charted,
    totalSongs: sorted.length,
    chartedCount: charted.length,
    peak,
    peakSong,
    bestSong,
    champions,
    top3Songs,
    top10Songs,
    longestRun,
    highestStatus,
    milestoneSongs,
    milestoneEvents,
    resolvedEvents: milestoneEvents.filter((event) => event.weeks !== null).length,
  }
}

const buckets = new Map<string, Song[]>()
for (const song of songList) {
  const bucket = buckets.get(song.artist)
  if (bucket) bucket.push(song)
  else buckets.set(song.artist, [song])
}

/** Ranked directory: most charted songs first, then best peak, then catalogue size. */
export const artistList: ArtistProfile[] = Array.from(buckets.entries())
  .map(([name, songs]) => buildProfile(name, songs))
  .sort((a, b) => {
    if (b.chartedCount !== a.chartedCount) return b.chartedCount - a.chartedCount
    const peakA = a.peak ?? 999
    const peakB = b.peak ?? 999
    if (peakA !== peakB) return peakA - peakB
    if (b.totalSongs !== a.totalSongs) return b.totalSongs - a.totalSongs
    return a.name.localeCompare(b.name, 'ja')
  })

export const artistMap = new Map<string, ArtistProfile>(
  artistList.map((artist, index) => [artist.id, Object.assign(artist, { rank: index + 1 })]),
)

export const artistByName = new Map<string, ArtistProfile>(
  artistList.map((artist) => [artist.name, artist]),
)

export const artistStats = {
  artists: artistList.length,
  charted: artistList.filter((artist) => artist.chartedCount > 0).length,
  champions: artistList.filter((artist) => artist.champions.length > 0).length,
  milestone: artistList.filter((artist) => artist.milestoneEvents.length > 0).length,
}