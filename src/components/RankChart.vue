<script setup lang="ts">
import { computed, ref } from 'vue'
import { formatDate } from '@/lib/format'

const props = defineProps<{
  dates: string[]
  ranks: Array<number | null>
}>()

const width = 900
const height = 320
const pad = { top: 28, right: 24, bottom: 38, left: 42 }
const innerWidth = width - pad.left - pad.right
const innerHeight = height - pad.top - pad.bottom
const active = ref<number | null>(null)

const points = computed(() =>
  props.ranks.map((rank, index) => {
    if (rank === null) return null
    const x =
      props.dates.length <= 1
        ? pad.left + innerWidth / 2
        : pad.left + (index / (props.dates.length - 1)) * innerWidth
    const y = pad.top + ((rank - 1) / 99) * innerHeight
    return { x, y, rank, index }
  }),
)

const segments = computed(() => {
  const result: Array<Array<{ x: number; y: number; rank: number; index: number }>> = []
  let current: Array<{ x: number; y: number; rank: number; index: number }> = []
  for (const point of points.value) {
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

function linePath(segment: Array<{ x: number; y: number }>) {
  return segment.map((point, index) => `${index === 0 ? 'M' : 'L'} ${point.x.toFixed(1)} ${point.y.toFixed(1)}`).join(' ')
}

function areaPath(segment: Array<{ x: number; y: number }>) {
  if (!segment.length) return ''
  const baseline = height - pad.bottom
  return `${linePath(segment)} L ${segment[segment.length - 1].x.toFixed(1)} ${baseline} L ${segment[0].x.toFixed(1)} ${baseline} Z`
}

const gridRanks = [1, 10, 25, 50, 75, 100]
const activePoint = computed(() => (active.value === null ? null : points.value[active.value]))
/** 259-week windows are dense: keep the line clean and only mark the peak weeks and latest week. */
const dense = computed(() => props.dates.length > 60)
const peakRank = computed(() => {
  const valid = props.ranks.filter((rank): rank is number => rank !== null)
  return valid.length ? Math.min(...valid) : 0
})
const lastPointIndex = computed(() => {
  for (let index = props.ranks.length - 1; index >= 0; index -= 1) {
    if (props.ranks[index] !== null && props.ranks[index] !== undefined) return index
  }
  return -1
})

const xTicks = computed(() => {
  const total = props.dates.length
  if (total <= 12) return props.dates.map((date, index) => ({ date, index }))
  const maxTicks = 7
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

function onMove(event: MouseEvent) {
  const target = event.currentTarget as SVGRectElement
  const rect = target.getBoundingClientRect()
  const ratio = (event.clientX - rect.left) / rect.width
  const index = Math.round(ratio * (props.dates.length - 1))
  active.value = Math.max(0, Math.min(props.dates.length - 1, index))
}
</script>

<template>
  <div class="rank-chart">
    <svg :viewBox="`0 0 ${width} ${height}`" role="img" aria-label="单曲在榜名次轨迹">
      <defs>
        <linearGradient id="rank-line" x1="0" y1="0" x2="1" y2="0">
          <stop offset="0%" stop-color="#35e6ff" stop-opacity=".45" />
          <stop offset="55%" stop-color="#35e6ff" />
          <stop offset="100%" stop-color="#ff2d6f" />
        </linearGradient>
        <linearGradient id="rank-area" x1="0" y1="0" x2="0" y2="1">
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

      <g v-for="(segment, index) in segments" :key="`area-${index}`">
        <path :d="areaPath(segment)" fill="url(#rank-area)" />
        <path
          :d="linePath(segment)"
          fill="none"
          stroke="url(#rank-line)"
          :stroke-width="dense ? 1.9 : 2.2"
          stroke-linecap="round"
          stroke-linejoin="round"
        />
      </g>

      <g v-for="(point, index) in points" :key="`point-${index}`">
        <template v-if="point && (!dense || point.rank === peakRank || point.index === lastPointIndex)">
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
        </template>
      </g>

      <g class="x-labels">
        <text
          v-for="tick in xTicks"
          :key="tick.date"
          :x="pad.left + (dates.length <= 1 ? innerWidth / 2 : (tick.index / (dates.length - 1)) * innerWidth)"
          :y="height - 12"
          :text-anchor="tick.index === 0 ? 'start' : tick.index === dates.length - 1 ? 'end' : 'middle'"
          class="axis-label"
        >
          {{ formatDate(tick.date, 'short') }}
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

      <g v-if="activePoint" class="tooltip">
        <line
          :x1="activePoint.x"
          :x2="activePoint.x"
          :y1="pad.top"
          :y2="height - pad.bottom"
          stroke="rgba(53,230,255,.3)"
          stroke-dasharray="3 5"
        />
        <circle :cx="activePoint.x" :cy="activePoint.y" r="4.5" fill="#35e6ff" />
        <g :transform="`translate(${Math.min(activePoint.x + 12, width - 150)}, ${Math.max(activePoint.y - 42, 8)})`">
          <rect width="132" height="38" rx="6" fill="var(--overlay)" stroke="var(--line)" />
          <text x="10" y="15" class="tooltip-date">{{ formatDate(dates[activePoint.index]) }}</text>
          <text x="10" y="30" class="tooltip-value">RANK #{{ activePoint.rank }}</text>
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
</style>