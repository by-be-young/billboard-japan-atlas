<script setup lang="ts">
import { RouterLink } from 'vue-router'
import type { MoverColumn } from '@/lib/types'

defineProps<{
  columns: MoverColumn[]
}>()
</script>

<template>
  <div class="movers-grid">
    <div v-for="column in columns" :key="column.key" class="mover-col">
      <div class="mover-head">
        <span class="mover-label">{{ column.label }}</span>
        <small>{{ column.en }}</small>
      </div>
      <div v-if="column.items.length" class="mover-list">
        <RouterLink
          v-for="(item, index) in column.items"
          :key="item.id"
          :to="`/songs/${item.id}`"
          class="mover-row"
        >
          <span class="mover-index">{{ index + 1 }}</span>
          <span class="mover-copy">
            <strong>{{ item.title }}</strong>
            <small>{{ item.artist }}<template v-if="item.meta"> · {{ item.meta }}</template></small>
          </span>
          <span class="mover-badge" :class="`tone-${column.tone ?? 'hold'}`">{{ item.badge }}</span>
        </RouterLink>
      </div>
      <p v-else class="mover-empty">— 本周无记录</p>
    </div>
  </div>
</template>

<style scoped>
.movers-grid {
  display: grid;
  grid-template-columns: repeat(5, minmax(0, 1fr));
  gap: 12px;
}

.mover-col {
  min-width: 0;
  padding: 14px 14px 8px;
  border: 1px solid var(--line-soft);
  border-radius: 12px;
  background: var(--panel-2);
}

.mover-head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 8px;
  padding-bottom: 8px;
  border-bottom: 1px solid var(--line-soft);
}

.mover-label {
  font-size: 11px;
  font-weight: 500;
  white-space: nowrap;
}

.mover-head small {
  color: var(--chrome-600);
  font-family: var(--font-mono);
  font-size: 7px;
  letter-spacing: 0.08em;
  white-space: nowrap;
}

.mover-line {
  display: none;
}

.mover-row {
  display: grid;
  grid-template-columns: 14px minmax(0, 1fr) auto;
  align-items: center;
  gap: 8px;
  padding: 7px 0;
  border-bottom: 1px solid var(--line-soft);
  transition: color var(--motion-fast);
}

.mover-row:last-child {
  border-bottom: 0;
}

.mover-row:hover .mover-copy strong {
  color: var(--cyan);
}

.mover-index {
  color: var(--chrome-600);
  font-family: var(--font-mono);
  font-size: 8px;
}

.mover-copy {
  display: flex;
  flex-direction: column;
  gap: 1px;
  min-width: 0;
}

.mover-copy strong {
  overflow: hidden;
  font-size: 11.5px;
  font-weight: 500;
  line-height: 1.4;
  text-overflow: ellipsis;
  white-space: nowrap;
  transition: color var(--motion-fast);
}

.mover-copy small {
  overflow: hidden;
  color: var(--chrome-500);
  font-size: 9px;
  line-height: 1.4;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.mover-badge {
  font-family: var(--font-mono);
  font-size: 9px;
  font-weight: 600;
  letter-spacing: 0.02em;
  white-space: nowrap;
}

.mover-badge.tone-up {
  color: var(--magenta-soft);
}

.mover-badge.tone-down {
  color: var(--cyan-soft);
}

.mover-badge.tone-new {
  color: var(--mint);
}

.mover-badge.tone-out {
  color: var(--chrome-500);
}

.mover-badge.tone-hold {
  color: var(--amber);
}

.mover-empty {
  padding: 18px 0;
  color: var(--chrome-600);
  font-size: 10px;
}

@media (max-width: 1100px) {
  .movers-grid {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }
}

@media (max-width: 720px) {
  .movers-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 460px) {
  .movers-grid {
    grid-template-columns: 1fr;
  }
}
</style>