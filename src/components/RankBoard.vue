<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { RouterLink } from 'vue-router'
import type { RankBoardTab } from '@/lib/types'

const props = withDefaults(
  defineProps<{
    tabs: RankBoardTab[]
    limit?: number
    expandStep?: number
  }>(),
  {
    limit: 10,
    expandStep: 50,
  },
)

const activeKey = ref(props.tabs[0]?.key ?? '')
const expanded = ref(false)

watch(
  () => props.tabs,
  (tabs) => {
    if (!tabs.some((tab) => tab.key === activeKey.value)) activeKey.value = tabs[0]?.key ?? ''
    expanded.value = false
  },
)

const activeTab = computed(() => props.tabs.find((tab) => tab.key === activeKey.value) ?? props.tabs[0])

const visibleRows = computed(() => {
  const rows = activeTab.value?.rows ?? []
  return expanded.value ? rows.slice(0, Math.max(props.limit, props.expandStep)) : rows.slice(0, props.limit)
})

const maxValue = computed(() => Math.max(...visibleRows.value.map((row) => row.value), 1))

function barWidth(value: number) {
  return Math.max(3, Math.round((value / maxValue.value) * 100))
}

function selectTab(key: string) {
  activeKey.value = key
  expanded.value = false
}
</script>

<template>
  <div class="rank-board">
    <div class="rb-tabs" role="tablist" aria-label="排行维度">
      <button
        v-for="tab in tabs"
        :key="tab.key"
        type="button"
        role="tab"
        class="rb-tab"
        :class="{ active: tab.key === activeKey }"
        :aria-selected="tab.key === activeKey"
        @click="selectTab(tab.key)"
      >
        <span>{{ tab.label }}</span>
        <small>{{ tab.en }}</small>
      </button>
    </div>

    <div class="rb-meta">
      <span>{{ activeTab?.description }}</span>
      <span>TOP {{ visibleRows.length }} / {{ activeTab?.rows.length ?? 0 }}</span>
    </div>

    <div class="rb-list" role="list">
      <template v-for="(row, index) in visibleRows" :key="row.id">
        <RouterLink v-if="row.href" :to="row.href" class="rb-row" :class="{ 'is-top': index < 3 }" role="listitem">
          <span class="rb-rank">{{ String(index + 1).padStart(2, '0') }}</span>
          <span class="rb-main">
            <strong>{{ row.title }}</strong>
            <small v-if="row.subtitle">{{ row.subtitle }}</small>
            <i class="rb-bar" :style="{ width: `${barWidth(row.value)}%` }"></i>
          </span>
          <span class="rb-side">
            <strong>{{ row.display }}</strong>
            <small v-if="row.note">{{ row.note }}</small>
          </span>
        </RouterLink>
        <div v-else class="rb-row" :class="{ 'is-top': index < 3 }" role="listitem">
          <span class="rb-rank">{{ String(index + 1).padStart(2, '0') }}</span>
          <span class="rb-main">
            <strong>{{ row.title }}</strong>
            <small v-if="row.subtitle">{{ row.subtitle }}</small>
            <i class="rb-bar" :style="{ width: `${barWidth(row.value)}%` }"></i>
          </span>
          <span class="rb-side">
            <strong>{{ row.display }}</strong>
            <small v-if="row.note">{{ row.note }}</small>
          </span>
        </div>
      </template>
    </div>

    <div v-if="(activeTab?.rows.length ?? 0) > limit" class="rb-foot">
      <button type="button" class="rb-more" @click="expanded = !expanded">
        {{ expanded ? '收起' : `展开 TOP ${Math.min(activeTab?.rows.length ?? 0, expandStep)}` }}
      </button>
      <span v-if="expanded && (activeTab?.rows.length ?? 0) > expandStep">
        仅展示前 {{ expandStep }} 位 / 共 {{ activeTab?.rows.length }} 条
      </span>
    </div>
  </div>
</template>

<style scoped>
.rank-board {
  min-width: 0;
}

.rb-tabs {
  display: flex;
  flex-wrap: wrap;
  gap: 3px;
  padding: 3px;
  border: 1px solid var(--line);
  border-radius: 14px;
  background: var(--panel-2);
}

.rb-tab {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 1px;
  flex: 1 1 auto;
  padding: 7px 12px;
  border-radius: 10px;
  color: var(--chrome-500);
  text-align: left;
  transition:
    background var(--motion-fast),
    color var(--motion-fast);
}

.rb-tab span {
  font-size: 11px;
  white-space: nowrap;
}

.rb-tab small {
  color: var(--chrome-600);
  font-family: var(--font-mono);
  font-size: 7px;
  letter-spacing: 0.08em;
  white-space: nowrap;
}

.rb-tab:hover {
  color: var(--chrome-100);
}

.rb-tab.active {
  background: var(--chip);
  color: var(--chrome-100);
}

.rb-tab.active small {
  color: var(--chrome-400);
}

.rb-meta {
  display: flex;
  justify-content: space-between;
  gap: 16px;
  padding: 12px 4px 8px;
  color: var(--chrome-600);
  font-family: var(--font-mono);
  font-size: 8px;
  letter-spacing: 0.06em;
}

.rb-meta span:first-child {
  color: var(--chrome-500);
  letter-spacing: 0.02em;
}

.rb-list {
  border-top: 1px solid var(--line-soft);
}

.rb-row {
  position: relative;
  display: grid;
  grid-template-columns: 36px minmax(0, 1fr) auto;
  align-items: center;
  gap: 12px;
  padding: 9px 8px 10px;
  border-bottom: 1px solid var(--line-soft);
  overflow: hidden;
  transition: background var(--motion-fast);
}

.rb-row:hover {
  background: var(--hover);
}

.rb-rank {
  color: var(--chrome-500);
  font-family: var(--font-mono);
  font-size: 12px;
  letter-spacing: -0.02em;
}

.rb-row.is-top .rb-rank {
  color: var(--magenta-soft);
}

.rb-main {
  display: flex;
  flex-direction: column;
  gap: 1px;
  min-width: 0;
}

.rb-main strong {
  overflow: hidden;
  font-size: 12.5px;
  font-weight: 500;
  line-height: 1.4;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.rb-main small {
  overflow: hidden;
  color: var(--chrome-500);
  font-size: 9.5px;
  line-height: 1.4;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.rb-bar {
  position: absolute;
  left: 0;
  bottom: 0;
  height: 2px;
  background: linear-gradient(90deg, var(--cyan), transparent);
  opacity: 0.5;
  pointer-events: none;
}

.rb-row.is-top .rb-bar {
  background: linear-gradient(90deg, var(--magenta), transparent);
  opacity: 0.65;
}

.rb-side {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 1px;
  min-width: 0;
  text-align: right;
}

.rb-side strong {
  color: var(--chrome-100);
  font-family: var(--font-mono);
  font-size: 12px;
  font-weight: 500;
  white-space: nowrap;
}

.rb-side small {
  max-width: 320px;
  overflow: hidden;
  color: var(--chrome-600);
  font-size: 8.5px;
  line-height: 1.5;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.rb-foot {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 12px;
  padding-top: 14px;
  color: var(--chrome-600);
  font-family: var(--font-mono);
  font-size: 8px;
}

.rb-more {
  padding: 6px 14px;
  border: 1px solid var(--line);
  border-radius: 999px;
  color: var(--chrome-300, var(--chrome-200));
  font-family: var(--font-mono);
  font-size: 9px;
  letter-spacing: 0.04em;
  transition:
    background var(--motion-fast),
    color var(--motion-fast);
}

.rb-more:hover {
  background: var(--chip);
  color: var(--chrome-100);
}

@media (max-width: 720px) {
  .rb-tabs {
    flex-wrap: nowrap;
    overflow-x: auto;
    scrollbar-width: none;
  }

  .rb-tabs::-webkit-scrollbar {
    display: none;
  }

  .rb-tab {
    flex: 0 0 auto;
  }

  .rb-row {
    grid-template-columns: 28px minmax(0, 1fr) auto;
    gap: 8px;
  }

  .rb-side small {
    display: none;
  }

  .rb-meta {
    flex-direction: column;
    gap: 4px;
  }
}
</style>