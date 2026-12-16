<script setup lang="ts">
import { computed } from 'vue'
import { formatDate, formatNumber } from '@/lib/format'

const props = defineProps<{
  dates: string[]
  points: Array<number | null>
}>()

const width = 900
const height = 156
const pad = { top: 26, right: 24, bottom: 34, left: 42 }
const innerWidth = width - pad.left - pad.right
const innerHeight = height - pad.top - pad.bottom
const maxPoints = computed(() => Math.max(...props.points.filter((value): value is number => value !== null), 1))
const dense = computed(() => props.dates.length > 24)
const labelStep = computed(() => Math.max(1, Math.ceil(props.dates.length / 8)))

function showDate(index: number) {
  if (!dense.value) return true
  if (index === 0 || index === props.dates.length - 1) return true
  return index % labelStep.value === 0
}

const bars = computed(() =>
  props.points.map((value, index) => {
    const slot = innerWidth / props.dates.length
    const x = pad.left + index * slot + slot * (dense.value ? 0.16 : 0.23)
    const barWidth = slot * (dense.value ? 0.68 : 0.54)
    const barHeight = value === null ? 0 : Math.max(2, (value / maxPoints.value) * innerHeight)
    return {
      value,
      x,
      width: barWidth,
      y: height - pad.bottom - barHeight,
      height: barHeight,
      date: props.dates[index],
    }
  }),
)
</script>

<template>
  <div class="points-trace">
    <div class="trace-head">
      <span>POINTS TRACE / 单曲自身点数</span>
      <span>官方公开点数</span>
    </div>
    <svg :viewBox="`0 0 ${width} ${height}`" role="img" aria-label="单曲自身点数轨迹">
      <defs>
        <linearGradient id="points-fill" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="#ff2d6f" />
          <stop offset="100%" stop-color="#ff2d6f" stop-opacity=".15" />
        </linearGradient>
      </defs>
      <line
        :x1="pad.left"
        :x2="width - pad.right"
        :y1="height - pad.bottom"
        :y2="height - pad.bottom"
        stroke="var(--line-strong)"
      />
      <g v-for="(bar, index) in bars" :key="index">
        <rect
          v-if="bar.value !== null"
          :x="bar.x"
          :y="bar.y"
          :width="bar.width"
          :height="bar.height"
          :rx="dense ? 1 : 2"
          fill="url(#points-fill)"
        >
          <title>{{ formatDate(bar.date) }} · {{ formatNumber(bar.value) }} pts</title>
        </rect>
        <g v-else-if="!dense">
          <line
            :x1="bar.x + bar.width / 2 - 4"
            :x2="bar.x + bar.width / 2 + 4"
            :y1="height - pad.bottom - 1"
            :y2="height - pad.bottom - 1"
            stroke="var(--chrome-600)"
          />
          <text
            :x="bar.x + bar.width / 2"
            :y="height - pad.bottom - 10"
            text-anchor="middle"
            class="missing-label"
          >
            —
          </text>
        </g>
        <text
          v-if="bar.value !== null && !dense"
          :x="bar.x + bar.width / 2"
          :y="bar.y - 7"
          text-anchor="middle"
          class="value-label"
        >
          {{ formatNumber(bar.value) }}
        </text>
        <text
          v-if="showDate(index)"
          :x="bar.x + bar.width / 2"
          :y="height - 12"
          text-anchor="middle"
          class="date-label"
        >
          {{ formatDate(bar.date, 'short') }}
        </text>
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

.value-label,
.date-label,
.missing-label {
  font-family: var(--font-mono);
  font-size: 9px;
}

.value-label {
  fill: var(--magenta-soft);
  font-size: 8px;
}

.date-label {
  fill: var(--chrome-600);
  font-size: 8px;
}

.missing-label {
  fill: var(--chrome-600);
  font-size: 11px;
}
</style>