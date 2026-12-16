<script setup lang="ts">
import { computed, useId } from 'vue'

const props = withDefaults(
  defineProps<{
    values: Array<number | null>
    width?: number
    height?: number
    color?: string
    showLast?: boolean
  }>(),
  {
    width: 120,
    height: 36,
    color: 'var(--cyan)',
    showLast: true,
  },
)

const uid = useId().replace(/[^a-zA-Z0-9_-]/g, '')
const gradientId = `spark-${uid}`
const pad = 3
const maxRank = 100

const points = computed(() =>
  props.values.map((value, index) => {
    if (value === null || value === undefined) return null
    const x =
      props.values.length <= 1
        ? props.width / 2
        : pad + (index / (props.values.length - 1)) * (props.width - pad * 2)
    const y = pad + ((value - 1) / (maxRank - 1)) * (props.height - pad * 2)
    return { x, y, value }
  }),
)

const segments = computed(() => {
  const result: string[] = []
  let current: string[] = []
  for (const point of points.value) {
    if (!point) {
      if (current.length) result.push(current.join(' '))
      current = []
      continue
    }
    current.push(`${point.x.toFixed(2)},${point.y.toFixed(2)}`)
  }
  if (current.length) result.push(current.join(' '))
  return result
})

const lastPoint = computed(() => [...points.value].reverse().find(Boolean) ?? null)
</script>

<template>
  <svg
    class="sparkline"
    :viewBox="`0 0 ${width} ${height}`"
    :style="{ width: `${width}px`, height: `${height}px` }"
    role="img"
    :aria-label="`近 ${values.length} 周名次轨迹`"
  >
    <defs>
      <linearGradient :id="gradientId" x1="0" y1="0" x2="1" y2="0">
        <stop offset="0%" :stop-color="color" stop-opacity="0.18" />
        <stop offset="100%" :stop-color="color" stop-opacity="1" />
      </linearGradient>
    </defs>
    <line
      :x1="pad"
      :x2="width - pad"
      :y1="height - pad"
      :y2="height - pad"
      stroke="rgba(232,236,244,.1)"
      stroke-width="1"
    />
    <path
      v-for="(segment, index) in segments"
      :key="index"
      :d="`M ${segment.replaceAll(' ', ' L ')}`"
      fill="none"
      :stroke="`url(#${gradientId})`"
      stroke-width="1.5"
      stroke-linecap="round"
      stroke-linejoin="round"
      vector-effect="non-scaling-stroke"
    />
    <circle
      v-if="showLast && lastPoint"
      :cx="lastPoint.x"
      :cy="lastPoint.y"
      r="2.4"
      :fill="color"
      class="spark-dot"
    />
  </svg>
</template>

<style scoped>
.sparkline {
  display: block;
  overflow: visible;
}

.spark-dot {
  filter: drop-shadow(0 0 5px currentColor);
}
</style>