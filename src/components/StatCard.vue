<script setup lang="ts">
withDefaults(
  defineProps<{
    label: string
    value: string | number
    suffix?: string
    note?: string
    accent?: 'magenta' | 'cyan' | 'amber' | 'violet'
    meter?: number
  }>(),
  {
    suffix: '',
    note: '',
    accent: 'cyan',
    meter: 0,
  },
)
</script>

<template>
  <article class="stat-card" :class="`accent-${accent}`">
    <span class="stat-label">{{ label }}</span>
    <div class="stat-value">
      <strong>{{ value }}</strong>
      <span v-if="suffix">{{ suffix }}</span>
    </div>
    <div v-if="meter" class="stat-meter" aria-hidden="true">
      <i :style="{ width: `${Math.min(100, Math.max(2, meter))}%` }"></i>
    </div>
    <p v-if="note" class="stat-note">{{ note }}</p>
  </article>
</template>

<style scoped>
.stat-card {
  position: relative;
  min-height: 170px;
  padding: 22px 22px 20px;
  border: 1px solid var(--line);
  border-radius: 16px;
  background: linear-gradient(145deg, rgba(20, 24, 36, 0.55), rgba(7, 9, 16, 0.6));
  overflow: hidden;
}

.stat-card::before {
  content: "";
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  height: 1px;
  background: linear-gradient(90deg, transparent, var(--accent), transparent);
  opacity: 0.7;
}

.stat-card::after {
  content: "";
  position: absolute;
  right: -28px;
  bottom: -34px;
  width: 110px;
  height: 110px;
  border-radius: 50%;
  border: 1px solid var(--accent);
  opacity: 0.09;
}

.accent-magenta {
  --accent: var(--magenta);
}

.accent-cyan {
  --accent: var(--cyan);
}

.accent-amber {
  --accent: var(--amber);
}

.accent-violet {
  --accent: var(--violet);
}

.stat-label {
  display: block;
  color: var(--chrome-500);
  font-family: var(--font-mono);
  font-size: 9px;
  font-weight: 500;
  letter-spacing: 0.15em;
  line-height: 1.4;
  text-transform: uppercase;
}

.stat-value {
  display: flex;
  align-items: baseline;
  gap: 7px;
  margin-top: 22px;
}

.stat-value strong {
  color: var(--chrome-100);
  font-family: var(--font-mono);
  font-size: clamp(38px, 4.4vw, 62px);
  font-weight: 500;
  letter-spacing: -0.06em;
  line-height: 0.85;
}

.stat-value span {
  color: var(--accent);
  font-family: var(--font-mono);
  font-size: 12px;
  letter-spacing: 0.06em;
}

.stat-meter {
  height: 2px;
  margin-top: 22px;
  background: rgba(232, 236, 244, 0.08);
  overflow: hidden;
}

.stat-meter i {
  display: block;
  height: 100%;
  background: var(--accent);
  box-shadow: 0 0 12px var(--accent);
}

.stat-note {
  margin-top: 12px;
  color: var(--chrome-500);
  font-size: 10px;
  line-height: 1.6;
}
</style>