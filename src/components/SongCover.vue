<script setup lang="ts">
import { computed } from 'vue'
import { hashHue } from '@/lib/format'

const props = withDefaults(
  defineProps<{
    title: string
    artist: string
    size?: 'sm' | 'md' | 'lg'
    rank?: number | null
  }>(),
  { size: 'md', rank: null },
)

const hue = computed(() => hashHue(`${props.title}${props.artist}`))
const initial = computed(() => Array.from(props.title.trim())[0] ?? '?')
const style = computed(() => ({
  '--h': String(hue.value),
  '--h2': String((hue.value + 58) % 360),
}))
</script>

<template>
  <div class="song-cover" :class="`is-${size}`" :style="style" aria-hidden="true">
    <span class="cover-orbit"></span>
    <span class="cover-orbit is-second"></span>
    <span class="cover-glow"></span>
    <span class="cover-initial">{{ initial }}</span>
    <span class="cover-spine">J-CHART ATLAS / 2026</span>
    <span v-if="rank" class="cover-rank">{{ String(rank).padStart(2, '0') }}</span>
    <span class="cover-grain"></span>
  </div>
</template>

<style scoped>
.song-cover {
  position: relative;
  flex: 0 0 auto;
  width: 58px;
  height: 58px;
  overflow: hidden;
  border: 1px solid rgba(232, 236, 244, 0.16);
  border-radius: 8px;
  background:
    linear-gradient(145deg, rgba(255, 255, 255, 0.14), transparent 36%),
    radial-gradient(circle at 68% 28%, hsl(var(--h2) 92% 62% / 0.85), transparent 42%),
    linear-gradient(145deg, hsl(var(--h) 54% 18%), hsl(var(--h2) 62% 8%) 78%);
  box-shadow: inset 0 0 24px rgba(0, 0, 0, 0.34);
  isolation: isolate;
  container-type: size;
}

.song-cover::before {
  content: "";
  position: absolute;
  inset: 0;
  background:
    repeating-linear-gradient(
      90deg,
      transparent 0 6px,
      rgba(255, 255, 255, 0.035) 6px 7px
    );
  mix-blend-mode: overlay;
  opacity: 0.5;
}

.song-cover::after {
  content: "";
  position: absolute;
  inset: 1px;
  border: 1px solid rgba(255, 255, 255, 0.1);
  border-radius: 6px;
  pointer-events: none;
}

.is-sm {
  width: 42px;
  height: 42px;
  border-radius: 6px;
}

.is-lg {
  width: clamp(160px, 20vw, 250px);
  height: clamp(160px, 20vw, 250px);
  border-radius: 16px;
}

.cover-orbit {
  position: absolute;
  top: 50%;
  left: 50%;
  width: 78%;
  height: 78%;
  border: 1px solid rgba(255, 255, 255, 0.28);
  border-radius: 50%;
  transform: translate(-50%, -50%) rotate(-24deg) scaleY(0.38);
  opacity: 0.8;
}

.cover-orbit.is-second {
  width: 116%;
  height: 116%;
  border-color: rgba(255, 255, 255, 0.12);
  transform: translate(-50%, -50%) rotate(38deg) scaleY(0.68);
}

.cover-glow {
  position: absolute;
  top: -20%;
  right: -24%;
  width: 76%;
  height: 76%;
  border-radius: 50%;
  background: hsl(var(--h2) 100% 68% / 0.48);
  filter: blur(18px);
}

.cover-initial {
  position: absolute;
  left: 8%;
  bottom: -8%;
  color: rgba(255, 255, 255, 0.84);
  font-family: var(--font-display);
  font-size: 54cqw;
  font-weight: 900;
  line-height: 1;
  letter-spacing: -0.12em;
  text-shadow: 0 8px 28px rgba(0, 0, 0, 0.35);
  mix-blend-mode: screen;
}

.is-lg .cover-initial {
  font-size: 58cqw;
  bottom: -4%;
}

.is-sm .cover-initial {
  font-size: 60cqw;
}

.cover-spine {
  position: absolute;
  top: 7px;
  right: 5px;
  color: rgba(255, 255, 255, 0.66);
  font-family: var(--font-mono);
  font-size: 4px;
  letter-spacing: 0.12em;
  line-height: 1;
  writing-mode: vertical-rl;
  transform: rotate(180deg);
}

.is-sm .cover-spine,
.is-sm .cover-rank {
  display: none;
}

.cover-rank {
  position: absolute;
  top: 6px;
  left: 7px;
  color: rgba(255, 255, 255, 0.72);
  font-family: var(--font-mono);
  font-size: 7px;
  font-weight: 600;
  letter-spacing: 0.08em;
}

.cover-grain {
  position: absolute;
  inset: 0;
  opacity: 0.16;
  background-image: url("data:image/svg+xml,%3Csvg viewBox='0 0 100 100' xmlns='http://www.w3.org/2000/svg'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='.9' numOctaves='3'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)'/%3E%3C/svg%3E");
  mix-blend-mode: soft-light;
}
</style>