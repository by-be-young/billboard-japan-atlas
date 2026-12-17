export type WeekBasis =
  | 'official_stated'
  | 'official_chart'
  | 'computed_chart'
  | 'computed_span'
  | 'computed_release'

export type WeekFamily = 'chart_in' | 'calendar_span' | 'since_release'

export type RegimeId = 'S1' | 'S2' | 'S3'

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
  weeks_in_window: number
}

export interface WeeklyPulse {
  date: string
  new: number
  exits: number
  top10_retention: number
  turnover: number
}

/** [songIndex, rank, points|null, previous_rank|null, is_new(0/1), weeks_on_chart|null] */
export type ArchiveRow = [
  number,
  number,
  number | null,
  number | null,
  number,
  number | null,
]

/** Compact official per-week archive for every week in the window (oldest → newest). */
export interface ChartArchive {
  dates: string[]
  song_ids: string[]
  weeks: ArchiveRow[][]
}

/** Lazy-loaded Hot 100 archive file (src/data/hot100_archive.json, schema 1). */
export interface Hot100ArchiveData extends ChartArchive {
  schema: number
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
    weeks_in_window: number
    window_from: string
    window_to: string
    note: string
  }
  summary: {
    new: number
    exits: number
    top10_retention: number
    top10_exits: number
    turnover: number
  }
  weekly: WeeklyPulse[]
  entries: ChartEntry[]
}

export interface MilestoneEvent {
  song_id: string
  title: string
  artist: string
  threshold: number
  label: string
  weeks: number | null
  date: string
  basis: WeekBasis | null
  family: WeekFamily | null
  regime: RegimeId
  cohort: 'new_release' | 'catalog' | 'unknown'
  source_type: 'individual_article' | 'weekly_summary'
  source: string
  official_text?: string | null
  date_basis?: string
  release_date?: string | null
  anchor?: { date: string; weeks: number } | null
  unresolved_reason?: string | null
  confidence: 'high' | 'medium' | 'low'
  status_highest: number | null
}

/** Featured events always carry an official-stated week count. */
export type FeaturedMilestone = MilestoneEvent & {
  weeks: number
  basis: WeekBasis
  family: WeekFamily
  official_text: string
  confidence: 'high'
}

/** Any dated milestone event whose weeks-to-milestone resolved (official or chart-derived). */
export type ResolvedMilestone = MilestoneEvent & {
  weeks: number
  basis: WeekBasis
  family: WeekFamily
}

export interface MilestoneStatus {
  id: string
  title: string
  artist: string
  highest: number
  label: string
  featured: boolean
  in_window_chart: boolean
  event_count: number
}

export interface ThresholdSummary {
  threshold: number
  label: string
  events: number
  with_weeks: number
  official: number
  computed: number
  unresolved: number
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
    events: number
    events_with_weeks: number
    events_unresolved: number
    event_songs: number
    dated_status_songs: number
    basis: Array<{ basis: WeekBasis; label: string; count: number }>
    thresholds: ThresholdSummary[]
    articles: {
      weekly_surveys: number
      weekly_survey_weeks: number
      weekly_from: string | null
      weekly_to: string | null
      featured: number
      individual_articles: number
      individual_matched: number
      individual_headline_events: number
      individual_ladder_events: number
      individual_from: string | null
      individual_to: string | null
    }
    streaming_window: { from: string; to: string; weeks: number }
    unresolved_reasons: Record<string, number>
  }
  regimes: Array<{
    id: RegimeId
    from: string
    to: string | null
    scope: string
  }>
  featured: FeaturedMilestone[]
  events: MilestoneEvent[]
  status: MilestoneStatus[]
}

/**
 * Compact storage shape emitted by scripts/fetch_seed_data.py (schema 2).
 * `trace` rows are [weekIndex, rank, points?] — points omitted when unpublished.
 * Songs without Hot 100 history only carry the first five + status_highest + source.
 */
export interface RawSong {
  id: string
  title: string
  artist: string
  has_history: boolean
  trace: number[][]
  first_date?: string | null
  last_date?: string | null
  latest_rank?: number | null
  peak?: number | null
  peak_date?: string | null
  weeks_in_window?: number
  weeks_on_chart?: number | null
  top10_weeks?: number
  top3_weeks?: number
  longest_run?: number
  reentries?: number
  points_max?: number | null
  points_available_weeks?: number
  is_new?: boolean
  status_highest: number | null
  source: string
}

/** Expanded, dense view used by components (dates/ranks/points share indices). */
export interface Song {
  id: string
  title: string
  artist: string
  has_history: boolean
  trace: number[][]
  dates: string[]
  ranks: Array<number | null>
  points: Array<number | null>
  first_date: string | null
  last_date: string | null
  latest_rank: number | null
  peak: number | null
  peak_date: string | null
  weeks_in_window: number
  weeks_on_chart: number | null
  top10_weeks: number
  top3_weeks: number
  longest_run: number
  reentries: number
  points_max: number | null
  points_available_weeks: number
  is_new: boolean
  status_highest: number | null
  status_label: string | null
  events: MilestoneEvent[]
  source: string
}

export interface SongsData {
  schema: number
  generated_at: string
  window: { from: string; to: string; weeks: number }
  dates: string[]
  songs: Record<string, RawSong>
}

/** [songIndex, rank, previous_rank|null, is_new(0/1), weeks_on_chart|null] */
export type StreamingArchiveRow = [
  number,
  number,
  number | null,
  number,
  number | null,
]

export interface StreamingArchive {
  dates: string[]
  song_ids: string[]
  weeks: StreamingArchiveRow[][]
}

/** Latest-week Streaming Songs row emitted by scripts/fetch_seed_data.py. */
export interface StreamingEntry {
  rank: number
  id: string
  title: string
  artist: string
  previous_rank: number | null
  delta: number | null
  is_new: boolean
  weeks_on_chart: number | null
  peak: number
  weeks_in_window: number
  top10_weeks: number
}

export interface StreamingRawEntry {
  rank: number
  id: string
  title: string
  artist: string
  previous_rank: number | null
  is_new: boolean
  weeks_on_chart: number | null
}

/** Per-song window facts for the Streaming Songs archive. */
export interface StreamingSongFact {
  title: string
  artist: string
  peak: number
  peak_date: string
  first_date: string
  last_date: string
  latest_rank: number
  weeks_in_window: number
  top3_weeks: number
  top10_weeks: number
  longest_run: number
  reentries: number
  weeks_on_chart: number | null
}

export interface StreamingData {
  schema: number
  chart: string
  chart_label: string
  date: string
  source: string
  source_root: string
  fetched_at: string
  coverage: {
    entries: number
    weeks_in_window: number
    window_from: string
    window_to: string
    songs: number
  }
  summary: {
    new: number
    exits: number
    top10_retention: number
    top10_exits: number
    turnover: number
  }
  weekly: WeeklyPulse[]
  songs: Record<string, StreamingSongFact>
  archive: StreamingArchive
  entries: StreamingEntry[]
}

/** Cross-sectional ranking board row (songs / artists / milestone events). */
export interface RankBoardRow {
  id: string
  title: string
  subtitle?: string
  value: number
  display: string
  note?: string
  href?: string
}

export interface RankBoardTab {
  key: string
  label: string
  en: string
  description?: string
  rows: RankBoardRow[]
}

/** Weekly movers column (gainers / fallers / new entries / exits / longest run). */
export interface MoverItem {
  id: string
  title: string
  artist: string
  badge: string
  meta?: string
}

export type MoverTone = 'up' | 'down' | 'new' | 'out' | 'hold'

export interface MoverColumn {
  key: string
  label: string
  en: string
  tone?: MoverTone
  items: MoverItem[]
}