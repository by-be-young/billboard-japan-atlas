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

/**
 * A 259-week series squeezed into ~96px is denser than one sample per pixel.
 * Bucket values into ~2px slots and keep each bucket's best (lowest) rank so
 * peaks survive while the line stays legible. Short series pass through as-is.
 */
const sampled = computed<Array<number | null>>(() => {
  const values = props.values
  const bucketCount = Math.max(24, Math.round(props.width / 2))
  if (values.length <= bucketCount) return values
  const result: Array<number | null> = []
  for (let bucket = 0; bucket < bucketCount; bucket += 1) {
    const start = Math.floor((bucket * values.length) / bucketCount)
    const end = Math.max(start + 1, Math.floor(((bucket + 1) * values.length) / bucketCount))
    let best: number | null = null
    for (let index = start; index < end; index += 1) {
      const value = values[index]
      if (value === null || value === undefined) continue
      if (best === null || value < best) best = value
    }
    result.push(best)
  }
  return result
})

const points = computed(() =>
  sampled.value.map((value, index) => {
    if (value === null || value === undefined) return null
    const x =
      sampled.value.length <= 1
        ? props.width / 2
        : pad + (index / (sampled.value.length - 1)) * (props.width - pad * 2)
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
      stroke="var(--line-strong)"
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