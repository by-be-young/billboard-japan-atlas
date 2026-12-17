<script setup lang="ts">
import { computed, ref, useId } from 'vue'
import { formatDate, formatNumber } from '@/lib/format'

interface ChartPoint {
  x: number
  y: number
  rank: number
  index: number
  points: number | null
}

const props = withDefaults(
  defineProps<{
    dates: string[]
    ranks: Array<number | null>
    points?: Array<number | null> | null
    label?: string
  }>(),
  {
    points: null,
    label: '单曲在榜名次轨迹',
  },
)

const uid = `rc-${useId().replace(/[^a-zA-Z0-9_-]/g, '')}`
const width = 900
const height = 320
const pad = { top: 32, right: 24, bottom: 38, left: 42 }
const innerWidth = width - pad.left - pad.right
const innerHeight = height - pad.top - pad.bottom
const active = ref<number | null>(null)

function xAt(index: number) {
  const total = props.dates.length
  if (total <= 1) return pad.left + innerWidth / 2
  return pad.left + (index / (total - 1)) * innerWidth
}

function yAt(rank: number) {
  return pad.top + ((Math.min(100, Math.max(1, rank)) - 1) / 99) * innerHeight
}

const plotPoints = computed<Array<ChartPoint | null>>(() =>
  props.ranks.map((rank, index) => {
    if (rank === null || rank === undefined) return null
    const value = props.points ? (props.points[index] ?? null) : null
    return { x: xAt(index), y: yAt(rank), rank, index, points: value }
  }),
)

const livePoints = computed(() => plotPoints.value.filter((point): point is ChartPoint => point !== null))
const liveCount = computed(() => livePoints.value.length)

/** contiguous runs of charted weeks; missing weeks split the line into segments. */
const segments = computed<ChartPoint[][]>(() => {
  const result: ChartPoint[][] = []
  let current: ChartPoint[] = []
  for (const point of plotPoints.value) {
    if (!point) {
      if (current.length) result.push(current)
      current = []
    } else {
      current.push(point)
    }
  }
  if (current.length) result.push(current)
  return result
})

/** dashed bridges across off-chart gaps between two charted runs. */
const bridges = computed(() =>
  segments.value.slice(1).map((segment, position) => {
    const previous = segments.value[position]
    const from = previous[previous.length - 1]
    const to = segment[0]
    return {
      x1: from.x,
      y1: from.y,
      x2: to.x,
      y2: to.y,
      midX: (from.x + to.x) / 2,
      gapWidth: to.x - from.x,
      weeks: to.index - from.index - 1,
    }
  }),
)

const gapBands = computed(() => bridges.value.filter((bridge) => bridge.gapWidth >= 34 && bridge.weeks >= 2))
const gapLabels = computed(() => gapBands.value.filter((bridge) => bridge.gapWidth >= 68))

const peakRank = computed(() => (liveCount.value ? Math.min(...livePoints.value.map((point) => point.rank)) : 0))
const peakPoint = computed(() => {
  let latest: ChartPoint | null = null
  for (const point of livePoints.value) {
    if (point.rank === peakRank.value) latest = point
  }
  return latest
})
const lastPointIndex = computed(() => {
  for (let index = props.ranks.length - 1; index >= 0; index -= 1) {
    if (props.ranks[index] !== null && props.ranks[index] !== undefined) return index
  }
  return -1
})

/** long / dense views only keep peak weeks, #1 weeks and the latest week as dots. */
const dense = computed(() => liveCount.value > 70)
const markedPoints = computed(() => {
  if (!dense.value) return livePoints.value
  return livePoints.value.filter(
    (point) => point.rank === peakRank.value || point.rank === 1 || point.index === lastPointIndex.value,
  )
})

const gridRanks = [1, 10, 25, 50, 75, 100]
const longSpan = computed(() => props.dates.length > 40)

function tickLabel(date: string) {
  return longSpan.value ? date.slice(0, 7).replace('-', '.') : formatDate(date, 'short')
}

const xTicks = computed(() => {
  const total = props.dates.length
  if (total <= 10) return props.dates.map((date, index) => ({ date, index }))
  const maxTicks = total > 120 ? 8 : 7
  const step = (total - 1) / (maxTicks - 1)
  const seen = new Set<number>()
  const ticks: Array<{ date: string; index: number }> = []
  for (let i = 0; i < maxTicks; i += 1) {
    const index = Math.round(i * step)
    if (seen.has(index)) continue
    seen.add(index)
    ticks.push({ date: props.dates[index], index })
  }
  return ticks
})

function linePath(segment: Array<{ x: number; y: number }>) {
  return segment.map((point, index) => `${index === 0 ? 'M' : 'L'} ${point.x.toFixed(1)} ${point.y.toFixed(1)}`).join(' ')
}

function areaPath(segment: Array<{ x: number; y: number }>) {
  if (!segment.length) return ''
  const baseline = height - pad.bottom
  return `${linePath(segment)} L ${segment[segment.length - 1].x.toFixed(1)} ${baseline} L ${segment[0].x.toFixed(1)} ${baseline} Z`
}

/** snap hover to the nearest actually charted week instead of an empty calendar slot. */
function onMove(event: MouseEvent) {
  const target = event.currentTarget as SVGRectElement
  const rect = target.getBoundingClientRect()
  if (!rect.width || !liveCount.value) return
  const ratio = (event.clientX - rect.left) / rect.width
  const cursorX = pad.left + ratio * innerWidth
  let best: ChartPoint | null = null
  let bestDistance = Number.POSITIVE_INFINITY
  for (const point of livePoints.value) {
    const distance = Math.abs(point.x - cursorX)
    if (distance < bestDistance) {
      bestDistance = distance
      best = point
    }
  }
  active.value = best ? best.index : null
}

const activeInfo = computed(() => {
  if (active.value === null) return null
  const position = livePoints.value.findIndex((point) => point.index === active.value)
  if (position < 0) return null
  const point = livePoints.value[position]
  const previous = position > 0 ? livePoints.value[position - 1] : null
  const delta = previous ? previous.rank - point.rank : null
  return { point, delta, ordinal: position + 1 }
})

const tooltip = computed(() => {
  const info = activeInfo.value
  if (!info) return null
  const boxWidth = 160
  const boxHeight = info.point.points !== null ? 54 : 42
  const x = info.point.x + 14 + boxWidth > width - 4 ? info.point.x - boxWidth - 14 : info.point.x + 14
  const y = Math.max(6, Math.min(info.point.y - boxHeight - 6, height - pad.bottom - boxHeight - 4))
  let deltaText = ''
  let deltaClass = ''
  if (info.delta !== null) {
    if (info.delta > 0) {
      deltaText = `▲ ${info.delta}`
      deltaClass = 'is-up'
    } else if (info.delta < 0) {
      deltaText = `▼ ${-info.delta}`
      deltaClass = 'is-down'
    } else {
      deltaText = '—'
      deltaClass = 'is-flat'
    }
  }
  return { ...info, x, y, boxWidth, boxHeight, deltaText, deltaClass }
})

const peakLabel = computed(() => {
  const point = peakPoint.value
  if (!point) return null
  const nearRight = point.x > width - 132
  return {
    x: nearRight ? point.x - 10 : point.x + 10,
    y: Math.max(14, point.y - 11),
    anchor: nearRight ? 'end' : 'start',
    text: `PEAK #${peakRank.value}`,
  }
})
</script>

<template>
  <div class="rank-chart">
    <svg :viewBox="`0 0 ${width} ${height}`" role="img" :aria-label="label">
      <defs>
        <linearGradient :id="`${uid}-line`" x1="0" y1="0" x2="1" y2="0">
          <stop offset="0%" stop-color="#35e6ff" stop-opacity=".45" />
          <stop offset="55%" stop-color="#35e6ff" />
          <stop offset="100%" stop-color="#ff2d6f" />
        </linearGradient>
        <linearGradient :id="`${uid}-area`" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="#35e6ff" stop-opacity=".17" />
          <stop offset="100%" stop-color="#35e6ff" stop-opacity="0" />
        </linearGradient>
      </defs>

      <g class="grid">
        <g v-for="rank in gridRanks" :key="rank">
          <line
            :x1="pad.left"
            :x2="width - pad.right"
            :y1="pad.top + ((rank - 1) / 99) * innerHeight"
            :y2="pad.top + ((rank - 1) / 99) * innerHeight"
            stroke="var(--line-strong)"
            stroke-dasharray="2 7"
          />
          <text
            :x="pad.left - 12"
            :y="pad.top + ((rank - 1) / 99) * innerHeight + 3"
            text-anchor="end"
            class="axis-label"
          >
            {{ rank }}
          </text>
        </g>
      </g>

      <g v-if="gapBands.length" class="gap-bands">
        <rect
          v-for="(band, index) in gapBands"
          :key="`band-${index}`"
          :x="band.x1"
          :y="pad.top"
          :width="band.gapWidth"
          :height="innerHeight"
          class="gap-band"
        />
      </g>

      <g v-for="(bridge, index) in bridges" :key="`bridge-${index}`">
        <line :x1="bridge.x1" :y1="bridge.y1" :x2="bridge.x2" :y2="bridge.y2" class="gap-bridge" stroke-dasharray="2 6" />
      </g>

      <g v-for="(segment, index) in segments" :key="`area-${index}`">
        <path :d="areaPath(segment)" :fill="`url(#${uid}-area)`" />
        <path
          :d="linePath(segment)"
          fill="none"
          :stroke="`url(#${uid}-line)`"
          :stroke-width="dense ? 1.9 : 2.2"
          stroke-linecap="round"
          stroke-linejoin="round"
        />
      </g>

      <g v-if="gapLabels.length" class="gap-labels">
        <text
          v-for="(band, index) in gapLabels"
          :key="`gap-label-${index}`"
          :x="band.midX"
          :y="height - pad.bottom - 6"
          text-anchor="middle"
          class="gap-label"
        >
          离榜 {{ band.weeks }} 周
        </text>
      </g>

      <g v-for="point in markedPoints" :key="`point-${point.index}`">
        <circle
          v-if="point.rank <= 3"
          :cx="point.x"
          :cy="point.y"
          :r="dense ? 8 : 7"
          fill="none"
          stroke="#ff2d6f"
          stroke-opacity=".35"
        />
        <circle :cx="point.x" :cy="point.y" :r="dense ? 3 : 3.2" fill="var(--chrome-100)" />
        <circle :cx="point.x" :cy="point.y" :r="dense ? 7 : 6" fill="#35e6ff" fill-opacity=".12" />
      </g>

      <text
        v-if="peakLabel"
        :x="peakLabel.x"
        :y="peakLabel.y"
        :text-anchor="peakLabel.anchor"
        class="peak-label"
      >
        {{ peakLabel.text }}
      </text>

      <g class="x-labels">
        <text
          v-for="tick in xTicks"
          :key="`${tick.index}-${tick.date}`"
          :x="pad.left + (dates.length <= 1 ? innerWidth / 2 : (tick.index / (dates.length - 1)) * innerWidth)"
          :y="height - 12"
          :text-anchor="tick.index === 0 ? 'start' : tick.index === dates.length - 1 ? 'end' : 'middle'"
          class="axis-label"
        >
          {{ tickLabel(tick.date) }}
        </text>
      </g>

      <rect
        :x="pad.left"
        :y="pad.top"
        :width="innerWidth"
        :height="innerHeight"
        fill="transparent"
        @mousemove="onMove"
        @mouseleave="active = null"
      />

      <g v-if="tooltip" class="tooltip">
        <line
          :x1="tooltip.point.x"
          :x2="tooltip.point.x"
          :y1="pad.top"
          :y2="height - pad.bottom"
          stroke="rgba(53,230,255,.3)"
          stroke-dasharray="3 5"
        />
        <circle :cx="tooltip.point.x" :cy="tooltip.point.y" r="4.5" fill="#35e6ff" />
        <g :transform="`translate(${tooltip.x}, ${tooltip.y})`">
          <rect :width="tooltip.boxWidth" :height="tooltip.boxHeight" rx="6" fill="var(--overlay)" stroke="var(--line)" />
          <text x="10" y="15" class="tooltip-date">{{ formatDate(dates[tooltip.point.index]) }}</text>
          <text x="10" y="30" class="tooltip-value">RANK #{{ tooltip.point.rank }}</text>
          <text
            v-if="tooltip.deltaText"
            :x="tooltip.boxWidth - 10"
            y="30"
            text-anchor="end"
            class="tooltip-delta"
            :class="tooltip.deltaClass"
          >
            {{ tooltip.deltaText }}
          </text>
          <text v-if="tooltip.point.points !== null" x="10" y="45" class="tooltip-points">
            {{ formatNumber(tooltip.point.points) }} pts
          </text>
        </g>
      </g>
    </svg>
  </div>
</template>

<style scoped>
.rank-chart {
  width: 100%;
  overflow: hidden;
}

svg {
  width: 100%;
  height: auto;
  display: block;
  overflow: visible;
}

.axis-label {
  fill: var(--chrome-600);
  font-family: var(--font-mono);
  font-size: 9px;
  letter-spacing: 0.04em;
}

.gap-band {
  fill: var(--grid-line);
}

.gap-bridge {
  stroke: var(--chrome-600);
  stroke-width: 1.3;
  opacity: 0.55;
}

.gap-label {
  fill: var(--chrome-600);
  font-family: var(--font-mono);
  font-size: 8px;
  letter-spacing: 0.06em;
  paint-order: stroke;
  stroke: var(--panel-solid);
  stroke-width: 3px;
  stroke-linejoin: round;
}

.peak-label {
  fill: var(--magenta-soft);
  font-family: var(--font-mono);
  font-size: 9px;
  font-weight: 600;
  letter-spacing: 0.06em;
  paint-order: stroke;
  stroke: var(--panel-solid);
  stroke-width: 3px;
  stroke-linejoin: round;
}

.tooltip-date {
  fill: var(--chrome-500);
  font-family: var(--font-mono);
  font-size: 8px;
  letter-spacing: 0.04em;
}

.tooltip-value {
  fill: var(--chrome-100);
  font-family: var(--font-mono);
  font-size: 10px;
  font-weight: 600;
}

.tooltip-delta {
  font-family: var(--font-mono);
  font-size: 9px;
  font-weight: 600;
}

.tooltip-delta.is-up {
  fill: var(--magenta-soft);
}

.tooltip-delta.is-down {
  fill: var(--cyan-soft);
}

.tooltip-delta.is-flat {
  fill: var(--chrome-600);
}

.tooltip-points {
  fill: var(--chrome-400);
  font-family: var(--font-mono);
  font-size: 9px;
}
</style>