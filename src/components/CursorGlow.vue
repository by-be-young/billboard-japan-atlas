<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref } from 'vue'

const glow = ref<HTMLElement | null>(null)
let raf = 0
let targetX = 0
let targetY = 0
let currentX = 0
let currentY = 0
let enabled = false

function render() {
  raf = 0
  currentX += (targetX - currentX) * 0.12
  currentY += (targetY - currentY) * 0.12
  if (glow.value) {
    glow.value.style.transform = `translate3d(${currentX - 240}px, ${currentY - 240}px, 0)`
  }
  if (Math.abs(targetX - currentX) > 0.5 || Math.abs(targetY - currentY) > 0.5) {
    raf = requestAnimationFrame(render)
  }
}

function onMove(event: PointerEvent) {
  targetX = event.clientX
  targetY = event.clientY
  if (!raf) raf = requestAnimationFrame(render)
}

onMounted(() => {
  const fine = window.matchMedia('(pointer: fine)').matches
  const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches
  if (!fine || reduced) return
  enabled = true
  targetX = currentX = window.innerWidth * 0.62
  targetY = currentY = window.innerHeight * 0.3
  window.addEventListener('pointermove', onMove, { passive: true })
  raf = requestAnimationFrame(render)
})

onBeforeUnmount(() => {
  if (!enabled) return
  window.removeEventListener('pointermove', onMove)
  if (raf) cancelAnimationFrame(raf)
})
</script>

<template>
  <div ref="glow" class="cursor-glow" aria-hidden="true"></div>
</template>

<style scoped>
.cursor-glow {
  position: fixed;
  z-index: 1;
  top: 0;
  left: 0;
  width: 480px;
  height: 480px;
  border-radius: 50%;
  pointer-events: none;
  opacity: 0.34;
  background: radial-gradient(
    circle,
    rgba(53, 230, 255, 0.12) 0%,
    rgba(139, 92, 246, 0.075) 35%,
    transparent 68%
  );
  filter: blur(18px);
  mix-blend-mode: screen;
  will-change: transform;
}

@media (max-width: 900px) {
  .cursor-glow {
    display: none;
  }
}
</style>