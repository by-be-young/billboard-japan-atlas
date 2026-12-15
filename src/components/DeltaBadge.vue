<script setup lang="ts">
import { computed } from 'vue'
import { deltaText, deltaTone } from '@/lib/format'

const props = defineProps<{
  delta: number | null
  isNew: boolean
  compact?: boolean
}>()

const tone = computed(() => deltaTone(props.delta, props.isNew))
const label = computed(() => deltaText(props.delta, props.isNew))
</script>

<template>
  <span class="delta" :class="[`is-${tone}`, { compact }]">
    <svg v-if="tone === 'up'" viewBox="0 0 10 10" aria-hidden="true">
      <path d="M5 1.5 9 8H1L5 1.5Z" fill="currentColor" />
    </svg>
    <svg v-else-if="tone === 'down'" viewBox="0 0 10 10" aria-hidden="true">
      <path d="M5 8.5 1 2h8L5 8.5Z" fill="currentColor" />
    </svg>
    <span>{{ label }}</span>
  </span>
</template>

<style scoped>
.delta {
  display: inline-flex;
  align-items: center;
  justify-content: flex-end;
  gap: 4px;
  min-width: 52px;
  font-family: var(--font-mono);
  font-size: 10px;
  font-weight: 600;
  letter-spacing: 0.03em;
  line-height: 1;
  white-space: nowrap;
}

.delta svg {
  width: 7px;
  height: 7px;
}

.delta.is-up {
  color: var(--magenta-soft);
}

.delta.is-down {
  color: var(--cyan-soft);
}

.delta.is-new {
  color: var(--mint);
}

.delta.is-flat {
  color: var(--chrome-600);
}

.delta.compact {
  min-width: 42px;
  font-size: 9px;
}
</style>