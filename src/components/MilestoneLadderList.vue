<script setup lang="ts">
import { computed } from 'vue'
import type { ResolvedMilestone } from '@/lib/types'
import { basisLabel, regimeMeta } from '@/lib/data'
import { formatDate } from '@/lib/format'

const props = withDefaults(
  defineProps<{
    events: ResolvedMilestone[]
    compact?: boolean
    scrollable?: boolean
  }>(),
  { compact: false, scrollable: false },
)

const maxWeeks = computed(() => Math.max(...props.events.map((event) => event.weeks), 1))

function tone(threshold: number) {
  if (threshold <= 1) return 'cyan'
  if (threshold === 2) return 'mint'
  if (threshold === 3) return 'violet'
  if (threshold <= 5) return 'magenta'
  return 'amber'
}
</script>

<template>
  <div class="ladder-list" :class="{ compact, 'is-scroll': scrollable && !compact }">
    <RouterLink
      v-for="(event, index) in events"
      :key="`${event.song_id}-${event.threshold}-${event.date}`"
      :to="`/songs/${event.song_id}`"
      class="ladder-row"
      :class="`tone-${tone(event.threshold)}`"
    >
      <span class="row-index">{{ String(index + 1).padStart(2, '0') }}</span>
      <span class="row-threshold">
        <i></i>
        {{ event.label }}
      </span>
      <span class="row-song">
        <strong>{{ event.title }}</strong>
        <small>{{ event.artist }}</small>
      </span>
      <span class="row-weeks">
        <strong>{{ event.weeks }}</strong>
        <small>週</small>
      </span>
      <span class="row-bar" aria-hidden="true">
        <i :style="{ width: `${Math.max(4, (event.weeks / maxWeeks) * 100)}%` }"></i>
      </span>
      <span class="row-meta">
        <span class="badge">{{ regimeMeta[event.regime].scope }}</span>
        <small>{{ basisLabel[event.basis] }}</small>
        <small class="row-date">{{ formatDate(event.date) }}</small>
      </span>
      <svg class="row-arrow" viewBox="0 0 24 24" fill="none" aria-hidden="true">
        <path d="M5 12h13M13 6l6 6-6 6" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" />
      </svg>
    </RouterLink>
  </div>
</template>

<style scoped>
.ladder-list {
  display: flex;
  flex-direction: column;
}

.ladder-list.is-scroll {
  max-height: 560px;
  overflow-y: auto;
  overscroll-behavior: contain;
  scrollbar-gutter: stable;
  padding-right: 6px;
}

.ladder-list.is-scroll::-webkit-scrollbar {
  width: 6px;
}

.ladder-list.is-scroll::-webkit-scrollbar-thumb {
  border-radius: 999px;
  background: var(--thumb);
}

.ladder-list.is-scroll::-webkit-scrollbar-track {
  background: transparent;
}

.ladder-row {
  display: grid;
  grid-template-columns: 26px 58px minmax(150px, 1fr) 64px 90px 154px 20px;
  align-items: center;
  gap: 12px;
  min-height: 68px;
  padding: 10px 4px;
  border-top: 1px solid var(--line-soft);
  color: var(--chrome-200);
  transition:
    background var(--motion-fast),
    padding var(--motion-fast);
}

.ladder-row:last-child {
  border-bottom: 1px solid var(--line-soft);
}

.ladder-row:hover {
  background: var(--hover);
  padding-left: 10px;
}

.row-index {
  color: var(--chrome-600);
  font-family: var(--font-mono);
  font-size: 8px;
  letter-spacing: 0.08em;
}

.row-threshold {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  color: var(--accent);
  font-family: var(--font-mono);
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 0.02em;
}

.row-threshold i {
  width: 6px;
  height: 6px;
  border: 1px solid currentColor;
  transform: rotate(45deg);
  box-shadow: 0 0 8px currentColor;
}

.tone-cyan {
  --accent: var(--cyan);
}

.tone-mint {
  --accent: var(--mint);
}

.tone-violet {
  --accent: #b69cff;
}

.tone-magenta {
  --accent: var(--magenta-soft);
}

.tone-amber {
  --accent: var(--amber);
}

.row-song {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
}

.row-song strong {
  overflow: hidden;
  font-size: 13px;
  font-weight: 500;
  line-height: 1.4;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.row-song small {
  overflow: hidden;
  color: var(--chrome-500);
  font-size: 10px;
  line-height: 1.3;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.row-weeks {
  display: flex;
  align-items: baseline;
  justify-content: flex-end;
  gap: 2px;
}

.row-weeks strong {
  color: var(--chrome-100);
  font-family: var(--font-mono);
  font-size: 24px;
  font-weight: 500;
  letter-spacing: -0.05em;
  line-height: 1;
}

.row-weeks small {
  color: var(--chrome-500);
  font-size: 9px;
}

.row-bar {
  height: 2px;
  background: var(--track);
  overflow: hidden;
}

.row-bar i {
  display: block;
  height: 100%;
  background: var(--accent);
  box-shadow: 0 0 9px var(--accent);
}

.row-meta {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 2px;
  min-width: 0;
}

.row-meta .badge {
  min-height: 18px;
  padding: 0 6px;
  font-size: 8px;
}

.row-meta small {
  overflow: hidden;
  max-width: 100%;
  color: var(--chrome-500);
  font-family: var(--font-mono);
  font-size: 8px;
  line-height: 1.4;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.row-meta .row-date {
  color: var(--chrome-600);
}

.row-arrow {
  width: 13px;
  height: 13px;
  color: var(--chrome-600);
  opacity: 0;
  transition:
    opacity var(--motion-fast),
    transform var(--motion-fast);
}

.ladder-row:hover .row-arrow {
  opacity: 1;
  transform: translateX(2px);
  color: var(--accent);
}

.compact .ladder-row {
  grid-template-columns: 24px 52px minmax(130px, 1fr) 52px 64px;
  min-height: 58px;
}

.compact .row-meta,
.compact .row-arrow {
  display: none;
}

.compact .row-weeks strong {
  font-size: 20px;
}

@media (max-width: 980px) {
  .ladder-row {
    grid-template-columns: 22px 52px minmax(120px, 1fr) 58px 20px;
  }

  .row-bar,
  .row-meta {
    display: none;
  }
}

@media (max-width: 620px) {
  .ladder-row {
    grid-template-columns: 20px 48px minmax(0, 1fr) 52px;
    gap: 8px;
  }

  .row-arrow {
    display: none;
  }

  .row-song strong {
    font-size: 12px;
  }
}
</style>

