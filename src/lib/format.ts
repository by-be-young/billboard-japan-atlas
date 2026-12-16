const jaNumber = new Intl.NumberFormat('ja-JP')

export function formatNumber(value: number | null | undefined): string {
  if (value === null || value === undefined) return '—'
  return jaNumber.format(value)
}

export function formatDate(value: string | null | undefined, style: 'long' | 'short' = 'long') {
  if (!value) return '—'
  const match = /^(\d{4})-(\d{2})-(\d{2})/.exec(value)
  if (!match) return value
  const [, year, month, day] = match
  if (style === 'short') return `${month}.${day}`
  return `${year}.${month}.${day}`
}

export function formatDateJa(value: string | null | undefined) {
  if (!value) return '—'
  const match = /^(\d{4})-(\d{2})-(\d{2})/.exec(value)
  if (!match) return value
  const [, year, month, day] = match
  return `${year}年${Number(month)}月${Number(day)}日`
}

export function deltaText(delta: number | null, isNew: boolean): string {
  if (isNew) return 'NEW'
  if (delta === null || delta === 0) return '—'
  return delta > 0 ? `+${delta}` : `${delta}`
}

export function deltaTone(delta: number | null, isNew: boolean) {
  if (isNew) return 'new'
  if (delta === null || delta === 0) return 'flat'
  return delta > 0 ? 'up' : 'down'
}

export function padRank(value: number | null | undefined): string {
  if (value === null || value === undefined) return '—'
  return String(value).padStart(2, '0')
}

export function thresholdLabel(value: number | null | undefined): string {
  if (!value) return '未公开'
  return `${value}億`
}

export function hashHue(value: string): number {
  let hash = 0
  for (let i = 0; i < value.length; i += 1) {
    hash = (hash * 31 + value.charCodeAt(i)) % 360
  }
  return hash
}

export function clamp(value: number, min: number, max: number): number {
  return Math.min(max, Math.max(min, value))
}

/** ISO-8601 week number (Monday-based, week 1 contains the first Thursday). */
export function isoWeekNumber(value: string): number {
  const match = /^(\d{4})-(\d{2})-(\d{2})/.exec(value)
  if (!match) return 0
  const date = new Date(Date.UTC(Number(match[1]), Number(match[2]) - 1, Number(match[3])))
  const day = date.getUTCDay() || 7
  date.setUTCDate(date.getUTCDate() + 4 - day)
  const yearStart = Date.UTC(date.getUTCFullYear(), 0, 1)
  return Math.ceil(((date.getTime() - yearStart) / 86400000 + 1) / 7)
}

export function unique<T>(values: T[]): T[] {
  return Array.from(new Set(values))
}