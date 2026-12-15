<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref } from 'vue'
import SiteHeader from '@/components/SiteHeader.vue'
import SiteFooter from '@/components/SiteFooter.vue'
import SearchPalette from '@/components/SearchPalette.vue'
import CursorGlow from '@/components/CursorGlow.vue'

const searchOpen = ref(false)
const progress = ref(0)

function onKeydown(event: KeyboardEvent) {
  if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === 'k') {
    event.preventDefault()
    searchOpen.value = true
  }
}

function onScroll() {
  const max = document.documentElement.scrollHeight - window.innerHeight
  progress.value = max > 0 ? Math.min(1, window.scrollY / max) : 0
}

onMounted(() => {
  window.addEventListener('keydown', onKeydown)
  window.addEventListener('scroll', onScroll, { passive: true })
  onScroll()
})

onBeforeUnmount(() => {
  window.removeEventListener('keydown', onKeydown)
  window.removeEventListener('scroll', onScroll)
})
</script>

<template>
  <div class="app-shell">
    <div class="ambient" aria-hidden="true"></div>
    <div class="grid-field" aria-hidden="true"></div>
    <div class="scroll-progress" :style="{ transform: `scaleX(${progress})` }" aria-hidden="true"></div>

    <CursorGlow />
    <SiteHeader @open-search="searchOpen = true" />

    <main class="app-main">
      <RouterView v-slot="{ Component }">
        <Transition name="page" mode="out-in">
          <component :is="Component" :key="$route.fullPath" />
        </Transition>
      </RouterView>
    </main>

    <SiteFooter />
    <SearchPalette v-model:open="searchOpen" />
  </div>
</template>

<style scoped>
.app-main {
  position: relative;
  z-index: 2;
  min-height: 80vh;
}

.scroll-progress {
  position: fixed;
  z-index: 80;
  top: 0;
  left: 0;
  width: 100%;
  height: 2px;
  background: linear-gradient(90deg, var(--cyan), var(--violet), var(--magenta));
  transform-origin: 0 0;
  will-change: transform;
  box-shadow: 0 0 14px rgba(53, 230, 255, 0.45);
}
</style>