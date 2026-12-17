<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import RankChart from '@/components/RankChart.vue'
import PointsTrace from '@/components/PointsTrace.vue'
import { formatDate } from '@/lib/format'

type Preset = 'charted' | 'y52' | 'y104' | 'full' | 'custom'

const props = withDefaults(
  defineProps<{
    dates: string[]
    ranks: Array<number | null>
    points?: Array<number | null> | null
    showPoints?: boolean
    kicker?: string
    hint?: string
    footLeft?: string
    footRight?: string
  }>(),
  {
    points: null,
    showPoints: true,
    kicker: '名次轨迹',
    hint: 'Y 轴 1—100 反向排列；默认裁剪到在榜区间，可在下方全窗口缩略条上拖动选区。',
    footLeft: '',
    footRight: '',
  },
)

const preset = ref<Preset>('charted')
const custom = ref<[number, number] | null>(null)

const total = computed(() => props.dates.length)

const liveIndexes = computed(() => {
  const result: number[] = []
  props.ranks.forEach((rank, index) => {
    if (rank !== null && rank !== undefined) result.push(index)
  })
  return result
})

const hasData = computed(() => liveIndexes.value.length > 0)
const firstIdx = computed(() => liveIndexes.value[0] ?? -1)
const lastIdx = computed(() => liveIndexes.value[liveIndexes.value.length - 1] ?? -1)

watch(
  () => [props.dates, props.ranks],
  () => {
    preset.value = 'charted'
    custom.value = null
  },
)

const presets = computed<Array<{ key: Preset; label: string }>>(() => {
  const options: Array<{ key: Preset; label: string }> = [{ key: 'charted', label: '在榜区间' }]
  if (!hasData.value) return options
  const span = lastIdx.value - firstIdx.value + 1
  if (span > 52) options.push({ key: 'y52', label: '近 52 周' })
  if (span > 104) options.push({ key: 'y104', label: '近 104 周' })
  if (span < total.value - 4) options.push({ key: 'full', label: `完整 ${total.value} 周` })
  return options
})

const range = computed<[number, number]>(() => {
  const count = total.value
  if (count <= 1) return [0, Math.max(0, count - 1)]
  if (!hasData.value) return [0, count - 1]
  if (preset.value === 'custom' && custom.value) {
    const [a, b] = custom.value
    return [Math.max(0, Math.min(a, b)), Math.min(count - 1, Math.max(a, b))]
  }
  const first = firstIdx.value
  const last = lastIdx.value
  if (preset.value === 'y52') return [Math.max(first, last - 51), last]
  if (preset.value === 'y104') return [Math.max(first, last - 103), last]
  if (preset.value === 'full') return [0, count - 1]
  // charted range keeps one week of breathing room on both sides where available.
  return [Math.max(0, first - 1), Math.min(count - 1, last + 1)]
})

const viewDates = computed(() => props.dates.slice(range.value[0], range.value[1] + 1))
const viewRanks = computed(() => props.ranks.slice(range.value[0], range.value[1] + 1))
const viewPoints = computed(() =>
  props.points ? props.points.slice(range.value[0], range.value[1] + 1) : null,
)

const hasPoints = computed(() =>
  Boolean(props.points && props.points.some((value) => value !== null && value !== undefined)),
)
const shouldShowPoints = computed(() => props.showPoints && hasPoints.value)

const stats = computed(() => {
  const [start, end] = range.value
  let onChart = 0
  let gaps = 0
  let maxGap = 0
  let running = 0
  for (let index = start; index <= end; index += 1) {
    const rank = props.ranks[index]
    if (rank !== null && rank !== undefined) {
      onChart += 1
      if (running > 0) {
        gaps += 1
        maxGap = Math.max(maxGap, running)
        running = 0
      }
    } else if (hasData.value) {
      running += 1
    }
  }
  const length = end - start + 1
  return { length, onChart, offChart: length - onChart, gaps, maxGap }
})

const rangeStartDate = computed(() => props.dates[range.value[0]] ?? '')
const rangeEndDate = computed(() => props.dates[range.value[1]] ?? '')

/* ---------- overview brush (full window minimap) ---------- */

const ovW = 900
const ovH = 46
const opad = { top: 7, bottom: 7, left: 42, right: 24 }
const ovInnerW = ovW - opad.left - opad.right
const ovInnerH = ovH - opad.top - opad.bottom
const ovSvg = ref<SVGSVGElement | null>(null)

function ovX(index: number) {
  const count = total.value
  return opad.left + (count <= 1 ? ovInnerW / 2 : (index / (count - 1)) * ovInnerW)
}

function ovY(rank: number) {
  return opad.top + ((Math.min(100, Math.max(1, rank)) - 1) / 99) * ovInnerH
}

const overviewLines = computed(() => {
  const count = total.value
  if (!count) return []
  const maxSlots = 170
  const lines: string[] = []
  if (liveIndexes.value.length <= maxSlots) {
    let current = ''
    let previous = -2
    for (const index of liveIndexes.value) {
      const rank = props.ranks[index] as number
      const command = `${ovX(index).toFixed(1)} ${ovY(rank).toFixed(1)}`
      if (index !== previous + 1) {
        if (current) lines.push(current)
        current = `M ${command}`
      } else {
        current += ` L ${command}`
      }
      previous = index
    }
    if (current) lines.push(current)
    return lines
  }
  // dense windows: one best-rank sample per slot, keeping peak shape.
  const slots = 170
  let current = ''
  let previousSlot = -2
  for (let slot = 0; slot < slots; slot += 1) {
    const from = Math.floor((slot * count) / slots)
    const to = Math.max(from + 1, Math.floor(((slot + 1) * count) / slots))
    let best: number | null = null
    let bestIndex = -1
    for (let index = from; index < to; index += 1) {
      const rank = props.ranks[index]
      if (rank !== null && rank !== undefined && (best === null || rank < best)) {
        best = rank
        bestIndex = index
      }
    }
    if (best === null) continue
    const command = `${ovX(bestIndex).toFixed(1)} ${ovY(best).toFixed(1)}`
    if (slot !== previousSlot + 1 || !current) {
      if (current) lines.push(current)
      current = `M ${command}`
    } else {
      current += ` L ${command}`
    }
    previousSlot = slot
  }
  if (current) lines.push(current)
  return lines
})

const selection = computed(() => {
  const [start, end] = range.value
  const x1 = ovX(start)
  const x2 = ovX(end)
  const width = Math.min(ovInnerW, Math.max(7, x2 - x1))
  const x = Math.max(opad.left, Math.min(x1, opad.left + ovInnerW - width))
  return { x, width, y: opad.top - 2, height: ovInnerH + 4 }
})

interface DragState {
  mode: 'move' | 'create'
  startIdx: number
  origin: [number, number]
  moved: boolean
}

let drag: DragState | null = null

function clampIndex(value: number) {
  return Math.max(0, Math.min(total.value - 1, value))
}

function indexFromPointer(event: PointerEvent) {
  const svg = ovSvg.value
  if (!svg) return 0
  const rect = svg.getBoundingClientRect()
  if (!rect.width) return 0
  const ratio = Math.max(0, Math.min(1, (event.clientX - rect.left) / rect.width))
  const x = ratio * ovW
  const t = (x - opad.left) / ovInnerW
  return clampIndex(Math.round(t * (total.value - 1)))
}

function setCustom(startInput: number, endInput: number) {
  const count = total.value
  if (count < 2) return
  const minSpan = Math.min(count, 8)
  let start = Math.max(0, Math.min(startInput, count - minSpan))
  let end = Math.max(start + minSpan - 1, Math.min(endInput, count - 1))
  if (end > count - 1) {
    end = count - 1
    start = Math.max(0, end - minSpan + 1)
  }
  custom.value = [start, end]
  preset.value = 'custom'
}

function onPointerDown(event: PointerEvent) {
  if (!hasData.value || total.value < 2) return
  const index = indexFromPointer(event)
  const [start, end] = range.value
  const inside = index >= start && index <= end
  drag = { mode: inside ? 'move' : 'create', startIdx: index, origin: [start, end], moved: false }
  try {
    ovSvg.value?.setPointerCapture(event.pointerId)
  } catch {
    /* pointer capture is best-effort */
  }
  event.preventDefault()
}

function onPointerMove(event: PointerEvent) {
  if (!drag) return
  const index = indexFromPointer(event)
  if (drag.mode === 'move') {
    if (index === drag.startIdx) return
    drag.moved = true
    const [start, end] = drag.origin
    const length = end - start
    const nextStart = Math.max(0, Math.min(start + (index - drag.startIdx), total.value - 1 - length))
    setCustom(nextStart, nextStart + length)
    return
  }
  if (index === drag.startIdx) return
  drag.moved = true
  const minSpan = Math.min(total.value, 8)
  let start = Math.min(drag.startIdx, index)
  let end = Math.max(drag.startIdx, index)
  if (end - start + 1 < minSpan) {
    if (index > drag.startIdx) end = Math.min(total.value - 1, start + minSpan - 1)
    else start = Math.max(0, end - minSpan + 1)
  }
  setCustom(start, end)
}

function onPointerUp(event: PointerEvent) {
  const state = drag
  drag = null
  try {
    ovSvg.value?.releasePointerCapture(event.pointerId)
  } catch {
    /* pointer capture is best-effort */
  }
  if (!state) return
  if (state.mode === 'create' && !state.moved) {
    // plain click outside the selection: recentre the current window on that week.
    const [start, end] = state.origin
    const length = end - start
    const nextStart = Math.max(0, Math.min(state.startIdx - Math.floor(length / 2), total.value - 1 - length))
    setCustom(nextStart, nextStart + length)
  }
}
</script>

<template>
  <div class="trajectory-view">
    <div class="trajectory-top">
      <div class="tv-title">
        <span>{{ kicker }}</span>
        <small>{{ hint }}</small>
      </div>
      <div class="trajectory-legend">
        <span><i class="line"></i> RANK</span>
        <span><i class="dot"></i> CHART WEEK</span>
        <span v-if="stats.gaps"><i class="dash"></i> 离榜空窗</span>
      </div>
    </div>

    <div class="tv-controls">
      <div class="tv-presets" role="group" aria-label="轨迹显示范围">
        <button
          v-for="option in presets"
          :key="option.key"
          type="button"
          class="tv-chip"
          :class="{ active: preset === option.key }"
          :aria-pressed="preset === option.key"
          @click="preset = option.key"
        >
          {{ option.label }}
        </button>
      </div>
      <div class="tv-readout">
        <span class="tv-range">{{ formatDate(rangeStartDate) }} → {{ formatDate(rangeEndDate) }}</span>
        <span>{{ stats.length }} 周</span>
        <span>在榜 {{ stats.onChart }} 周</span>
        <span v-if="stats.gaps" class="tv-gap-note">空窗 {{ stats.gaps }} 段 · 最长 {{ stats.maxGap }} 周</span>
      </div>
    </div>

    <RankChart :dates="viewDates" :ranks="viewRanks" :points="shouldShowPoints ? viewPoints : null" />

    <div class="tv-brush">
      <div class="tv-brush-caption">
        <span>OVERVIEW / 全窗口缩略</span>
        <span>拖动选区裁切 · 拖选区内部平移 · 点击外部跳转</span>
      </div>
      <svg
        ref="ovSvg"
        class="tv-brush-svg"
        :class="{ 'is-empty': !hasData }"
        :viewBox="`0 0 ${ovW} ${ovH}`"
        role="img"
        aria-label="全窗口缩略导航，拖动选区可裁切显示范围"
        @pointerdown="onPointerDown"
        @pointermove="onPointerMove"
        @pointerup="onPointerUp"
        @pointercancel="onPointerUp"
      >
        <rect
          :x="opad.left"
          :y="opad.top"
          :width="ovInnerW"
          :height="ovInnerH"
          fill="transparent"
        />
        <path
          v-for="(line, index) in overviewLines"
          :key="`ov-${index}`"
          :d="line"
          fill="none"
          class="ov-line"
          stroke-width="1.4"
          stroke-linejoin="round"
          stroke-linecap="round"
        />
        <template v-if="hasData">
          <rect
            :x="selection.x"
            :y="selection.y"
            :width="selection.width"
            :height="selection.height"
            class="ov-selection"
            rx="2"
          />
          <line
            :x1="selection.x"
            :x2="selection.x"
            :y1="selection.y"
            :y2="selection.y + selection.height"
            class="ov-handle"
          />
          <line
            :x1="selection.x + selection.width"
            :x2="selection.x + selection.width"
            :y1="selection.y"
            :y2="selection.y + selection.height"
            class="ov-handle"
          />
        </template>
        <text v-else :x="ovW / 2" :y="ovH / 2 + 4" text-anchor="middle" class="ov-empty">全窗口无在榜周</text>
      </svg>
    </div>

    <template v-if="shouldShowPoints && viewPoints">
      <div class="trajectory-divider"></div>
      <PointsTrace :dates="viewDates" :points="viewPoints" />
    </template>

    <div v-if="footLeft || footRight" class="trajectory-foot">
      <span>{{ footLeft }}</span>
      <span>{{ footRight }}</span>
    </div>
  </div>
</template>

<style scoped>
.trajectory-view {
  min-width: 0;
}

.trajectory-top {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 20px;
  margin-bottom: 12px;
}

.tv-title {
  display: flex;
  flex-direction: column;
  gap: 4px;
  min-width: 0;
}

.tv-title span {
  color: var(--chrome-300, var(--chrome-200));
  font-size: 12px;
}

.tv-title small {
  color: var(--chrome-600);
  font-size: 9px;
  line-height: 1.6;
}

.trajectory-legend {
  display: flex;
  flex-wrap: wrap;
  justify-content: flex-end;
  gap: 14px;
  color: var(--chrome-600);
  font-family: var(--font-mono);
  font-size: 8px;
}

.trajectory-legend span {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  color: var(--chrome-600);
  font-size: 8px;
  white-space: nowrap;
}

.trajectory-legend i.line {
  width: 16px;
  height: 1px;
  background: var(--cyan);
}

.trajectory-legend i.dot {
  width: 5px;
  height: 5px;
  border-radius: 50%;
  background: var(--magenta);
}

.trajectory-legend i.dash {
  width: 16px;
  height: 0;
  border-top: 1px dashed var(--chrome-500);
}

.tv-controls {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 10px 18px;
  margin-bottom: 8px;
}

.tv-presets {
  display: inline-flex;
  flex-wrap: wrap;
  gap: 3px;
  padding: 3px;
  border: 1px solid var(--line);
  border-radius: 999px;
  background: var(--panel-2);
}

.tv-chip {
  min-height: 28px;
  padding: 0 11px;
  border-radius: 999px;
  color: var(--chrome-500);
  font-family: var(--font-mono);
  font-size: 9px;
  letter-spacing: 0.03em;
  white-space: nowrap;
  transition:
    background var(--motion-fast),
    color var(--motion-fast);
}

.tv-chip:hover {
  color: var(--chrome-100);
}

.tv-chip.active {
  background: var(--chip);
  color: var(--chrome-100);
}

.tv-readout {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 4px 12px;
  color: var(--chrome-600);
  font-family: var(--font-mono);
  font-size: 8px;
  letter-spacing: 0.04em;
}

.tv-readout .tv-range {
  color: var(--chrome-300, var(--chrome-200));
}

.tv-readout .tv-gap-note {
  color: var(--amber);
}

.tv-brush {
  margin-top: 6px;
  padding-top: 8px;
  border-top: 1px solid var(--line-soft);
}

.tv-brush-caption {
  display: flex;
  justify-content: space-between;
  gap: 14px;
  margin-bottom: 2px;
  color: var(--chrome-600);
  font-family: var(--font-mono);
  font-size: 8px;
  letter-spacing: 0.08em;
}

.tv-brush-caption span:first-child {
  color: var(--chrome-400);
}

.tv-brush-svg {
  width: 100%;
  height: auto;
  display: block;
  cursor: crosshair;
  touch-action: none;
  user-select: none;
}

.tv-brush-svg.is-empty {
  cursor: default;
}

.ov-line {
  stroke: var(--chrome-500);
  opacity: 0.62;
}

.ov-selection {
  fill: rgba(53, 230, 255, 0.12);
  stroke: var(--cyan);
  stroke-width: 1.2;
  pointer-events: none;
}

.ov-handle {
  stroke: var(--cyan);
  stroke-width: 2.4;
  stroke-linecap: round;
  pointer-events: none;
}

.ov-empty {
  fill: var(--chrome-600);
  font-family: var(--font-mono);
  font-size: 9px;
}

.trajectory-divider {
  height: 1px;
  margin: 18px 0 10px;
  background: var(--line-soft);
}

.trajectory-foot {
  display: flex;
  justify-content: space-between;
  gap: 16px;
  margin-top: 10px;
  padding-top: 10px;
  border-top: 1px solid var(--line-soft);
  color: var(--chrome-600);
  font-family: var(--font-mono);
  font-size: 8px;
  letter-spacing: 0.04em;
}

@media (max-width: 760px) {
  .trajectory-top {
    flex-direction: column;
    gap: 8px;
  }

  .trajectory-legend {
    justify-content: flex-start;
  }

  .tv-controls {
    align-items: flex-start;
    flex-direction: column;
  }

  .trajectory-foot {
    flex-direction: column;
    gap: 4px;
  }
}
</style>