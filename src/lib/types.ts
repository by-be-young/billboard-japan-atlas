export type WeekBasis =
  | 'official_stated'
  | 'official_chart'
  | 'computed_chart'
  | 'computed_span'
  | 'computed_release'

export type WeekFamily = 'chart_in' | 'calendar_span' | 'since_release'

export interface ChartEntry {
  rank: number
  previous_rank: number | null
  delta: number | null
  is_new: boolean
  weeks_on_chart: number | null
  title: string
  artist: string
  points: number | null
  jacket: string | null
  id: string
  sparkline: Array<number | null>
  peak: number | null
  points_available_weeks: number
}

export interface ChartData {
  schema: number
  chart: string
  chart_label: string
  date: string
  source: string
  source_root: string
  fetched_at: string
  coverage: {
    entries: number
    points_published: number
    points_ratio: number
    weeks_in_seed: number
    note: string
  }
  summary: {
    new: number
    exits: number
    top10_retention: number
    top10_exits: number
    turnover: number
  }
  entries: ChartEntry[]
}

export interface FeaturedMilestone {
  song_id: string
  title: string
  artist: string
  threshold: number
  label: string
  weeks: number
  date: string
  basis: WeekBasis
  family: WeekFamily
  regime: 'S1' | 'S2' | 'S3'
  cohort: 'new_release' | 'catalog' | 'unknown'
  source: string
  official_text: string
  confidence: 'high' | 'medium' | 'low'
  status_highest: number
}

export interface MilestoneStatus {
  id: string
  title: string
  artist: string
  highest: number
  label: string
  featured: boolean
  in_seed_chart: boolean
}

export interface MilestonesData {
  schema: number
  generated_at: string
  as_of: string
  source: string
  summary: {
    songs: number
    artists: number
    max_threshold: number
    distribution: Array<{ threshold: number; label: string; count: number }>
  }
  regimes: Array<{
    id: 'S1' | 'S2' | 'S3'
    from: string
    to: string | null
    scope: string
  }>
  featured: FeaturedMilestone[]
  status: MilestoneStatus[]
}

export interface Song {
  id: string
  title: string
  artist: string
  dates: string[]
  ranks: Array<number | null>
  points: Array<number | null>
  latest_rank: number | null
  peak: number | null
  first_date: string | null
  last_date: string | null
  weeks_on_chart: number | null
  points_max: number | null
  points_available_weeks: number
  has_history: boolean
  status_highest: number | null
  status_label: string | null
  milestones: FeaturedMilestone[]
  source: string
  badges: string[]
}

export interface SongsData {
  schema: number
  generated_at: string
  songs: Record<string, Song>
}