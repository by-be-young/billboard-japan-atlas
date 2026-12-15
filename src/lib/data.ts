import chartJson from '@/data/chart.json'
import milestonesJson from '@/data/milestones.json'
import songsJson from '@/data/songs.json'
import type { ChartData, MilestoneStatus, MilestonesData, Song, SongsData } from './types'

export const chart = chartJson as ChartData
export const milestones = milestonesJson as MilestonesData
export const songsData = songsJson as SongsData

export const songMap = songsData.songs
export const songList = Object.values(songMap)

export const statusById = new Map<string, MilestoneStatus>(
  milestones.status.map((item) => [item.id, item]),
)

export function getSong(id: string): Song | undefined {
  return songMap[id]
}

export function getStatus(id: string): MilestoneStatus | undefined {
  return statusById.get(id)
}

export function getFeaturedFor(id: string) {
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
  computed_chart: '按在榜周计算',
  computed_span: '按日历跨度计算',
  computed_release: '按发行日起算',
}