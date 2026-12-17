<script setup lang="ts">
import { computed, ref, useId } from 'vue'
import { formatDate, formatNumber } from '@/lib/format'

interface TraceBar {
  x: number
  width: number
  y: number
  height: number
  value: number | null
  center: number
  from: number
  to: number
  fullLabel: string
  tickLabel: string
  showValue: boolean
}

const props = withDefaults(
  defineProps<{
    dates: string[]
    points: Array<number | null>
    label?: string
  }>(),
  {
    label: 'POINTS TRACE / 单曲自身点数',
  },
)

const uid = `pt-${useId().replace(/[^a-zA-Z0-9_-]/g, '')}`
const width = 900
const height = 156
const pad = { top: 26, right: 24, bottom: 34, left: 42 }
const innerWidth = width - pad.left - pad.right
const innerHeight = height - pad.top - pad.bottom
const bucketLimit = 140
const active = ref<number | null>(null)

const maxPoints = computed(() =>
  Math.max(...props.points.filter((value): value is number => value !== null && value !== undefined), 1),
)
const longSpan = computed(() => props.dates.length > 40)

function axisDate(index: number) {
  const date = props.dates[index] ?? ''
  return longSpan.value ? date.slice(0, 7).replace('-', '.') : formatDate(date, 'short')
}

const bars = computed<TraceBar[]>(() => {
  const total = props.dates.length
  if (!total) return []
  if (total <= bucketLimit) {
    const slot = innerWidth / total
    const tight = total > 24
    const offset = tight ? 0.16 : 0.22
    const ratio = tight ? 0.68 : 0.56
    return props.points.map((value, index) => {
      const barHeight = value === null || value === undefined ? 0 : Math.max(2, (value / maxPoints.value) * innerHeight)
      return {
        x: pad.left + index * slot + slot * offset,
        width: slot * ratio,
        y: height - pad.bottom - barHeight,
        height: barHeight,
        value: value ?? null,
        center: pad.left + (index + 0.5) * slot,
        from: index,
        to: index,
        fullLabel: formatDate(props.dates[index]),
        tickLabel: axisDate(index),
        showValue: value !== null && value !== undefined && total <= 24,
      }
    })
  }
  // long spans are aggregated into pixel buckets, keeping the peak of each bucket.
  const bucketCount = 120
  const slot = innerWidth / bucketCount
  const result: TraceBar[] = []
  for (let bucket = 0; bucket < bucketCount; bucket += 1) {
    const from = Math.floor((bucket * total) / bucketCount)
    const to = Math.max(from + 1, Math.floor(((bucket + 1) * total) / bucketCount)) - 1
    let peak: number | null = null
    for (let index = from; index <= to; index += 1) {
      const value = props.points[index]
      if (value !== null && value !== undefined && (peak === null || value > peak)) peak = value
    }
    const barHeight = peak === null ? 0 : Math.max(2, (peak / maxPoints.value) * innerHeight)
    const center = pad.left + (bucket + 0.5) * slot
    result.push({
      x: center - slot * 0.34,
      width: slot * 0.68,
      y: height - pad.bottom - barHeight,
      height: barHeight,
      value: peak,
      center,
      from,
      to,
      fullLabel:
        from === to
          ? formatDate(props.dates[from])
          : `${formatDate(props.dates[from])} – ${formatDate(props.dates[to])}`,
      tickLabel: axisDate(from),
      showValue: false,
    })
  }
  return result
})

const xTicks = computed(() => {
  const total = bars.value.length
  if (!total) return []
  if (total <= 8) return bars.value.map((bar, index) => ({ index, label: bar.tickLabel, center: bar.center }))
  const maxTicks = total > 100 ? 8 : 6
  const step = (total - 1) / (maxTicks - 1)
  const seen = new Set<number>()
  const ticks: Array<{ index: number; label: string; center: number }> = []
  for (let i = 0; i < maxTicks; i += 1) {
    const index = Math.round(i * step)
    if (seen.has(index)) continue
    seen.add(index)
    const bar = bars.value[index]
    ticks.push({ index, label: bar.tickLabel, center: bar.center })
  }
  return ticks
})

function onMove(event: MouseEvent) {
  const target = event.currentTarget as SVGRectElement
  const rect = target.getBoundingClientRect()
  if (!rect.width || !bars.value.length) return
  const ratio = (event.clientX - rect.left) / rect.width
  const index = Math.floor(ratio * bars.value.length)
  active.value = Math.max(0, Math.min(bars.value.length - 1, index))
}

const activeBar = computed(() => (active.value === null ? null : (bars.value[active.value] ?? null)))

const tooltip = computed(() => {
  const bar = activeBar.value
  if (!bar) return null
  const boxWidth = 156
  const boxHeight = 40
  const x = bar.center + 12 + boxWidth > width - 4 ? bar.center - boxWidth - 12 : bar.center + 12
  const y = Math.max(6, Math.min(bar.y - boxHeight - 6, height - pad.bottom - boxHeight - 2))
  return { bar, x, y, boxWidth, boxHeight }
})
</script>

<template>
  <div class="points-trace">
    <div class="trace-head">
      <span>{{ label }}</span>
      <span>官方公开点数 · MAX {{ formatNumber(maxPoints) }}</span>
    </div>
    <svg :viewBox="`0 0 ${width} ${height}`" role="img" aria-label="单曲自身点数轨迹">
      <defs>
        <linearGradient :id="`${uid}-fill`" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="#ff2d6f" />
          <stop offset="100%" stop-color="#ff2d6f" stop-opacity=".15" />
        </linearGradient>
      </defs>

      <g class="grid">
        <g v-for="line in [1, 0.5]" :key="line">
          <line
            :x1="pad.left"
            :x2="width - pad.right"
            :y1="pad.top + (1 - line) * innerHeight"
            :y2="pad.top + (1 - line) * innerHeight"
            stroke="var(--line-soft)"
            stroke-dasharray="2 7"
          />
          <text :x="pad.left - 10" :y="pad.top + (1 - line) * innerHeight + 3" text-anchor="end" class="axis-label">
            {{ formatNumber(Math.round(maxPoints * line)) }}
          </text>
        </g>
      </g>

      <line
        :x1="pad.left"
        :x2="width - pad.right"
        :y1="height - pad.bottom"
        :y2="height - pad.bottom"
        stroke="var(--line-strong)"
      />

      <g v-for="(bar, index) in bars" :key="index">
        <template v-if="bar.value !== null">
          <rect
            :x="bar.x"
            :y="bar.y"
            :width="bar.width"
            :height="bar.height"
            :rx="bars.length > 24 ? 1 : 2"
            :fill="`url(#${uid}-fill)`"
            :class="{ active: active === index }"
          />
          <text
            v-if="bar.showValue"
            :x="bar.center"
            :y="bar.y - 7"
            text-anchor="middle"
            class="value-label"
          >
            {{ formatNumber(bar.value) }}
          </text>
        </template>
        <g v-else-if="bars.length <= 24">
          <line
            :x1="bar.center - 4"
            :x2="bar.center + 4"
            :y1="height - pad.bottom - 1"
            :y2="height - pad.bottom - 1"
            stroke="var(--chrome-600)"
          />
          <text :x="bar.center" :y="height - pad.bottom - 10" text-anchor="middle" class="missing-label">—</text>
        </g>
      </g>

      <g class="x-labels">
        <text
          v-for="tick in xTicks"
          :key="`${tick.index}-${tick.label}`"
          :x="tick.center"
          :y="height - 12"
          :text-anchor="tick.index === 0 ? 'start' : tick.index === bars.length - 1 ? 'end' : 'middle'"
          class="axis-label"
        >
          {{ tick.label }}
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
          :x1="tooltip.bar.center"
          :x2="tooltip.bar.center"
          :y1="pad.top"
          :y2="height - pad.bottom"
          stroke="rgba(255,45,111,.35)"
          stroke-dasharray="3 5"
        />
        <g :transform="`translate(${tooltip.x}, ${tooltip.y})`">
          <rect :width="tooltip.boxWidth" :height="tooltip.boxHeight" rx="6" fill="var(--overlay)" stroke="var(--line)" />
          <text x="10" y="15" class="tooltip-date">{{ tooltip.bar.fullLabel }}</text>
          <text x="10" y="31" class="tooltip-value">
            {{ tooltip.bar.value === null ? '无点数记录' : `${formatNumber(tooltip.bar.value)} pts` }}
          </text>
        </g>
      </g>
    </svg>
  </div>
</template>

<style scoped>
.points-trace {
  width: 100%;
}

.trace-head {
  display: flex;
  justify-content: space-between;
  gap: 20px;
  margin-bottom: 6px;
  color: var(--chrome-600);
  font-family: var(--font-mono);
  font-size: 8px;
  letter-spacing: 0.1em;
}

.trace-head span:first-child {
  color: var(--chrome-400);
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
  font-size: 8px;
  letter-spacing: 0.04em;
}

.value-label {
  fill: var(--magenta-soft);
  font-family: var(--font-mono);
  font-size: 8px;
}

.missing-label {
  fill: var(--chrome-600);
  font-family: var(--font-mono);
  font-size: 11px;
}

rect.active {
  filter: brightness(1.25);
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