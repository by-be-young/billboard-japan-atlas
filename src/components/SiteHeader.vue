<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { chart } from '@/lib/data'
import { formatDate } from '@/lib/format'

const emit = defineEmits<{ openSearch: [] }>()
const route = useRoute()
const scrolled = ref(false)
const menuOpen = ref(false)
const theme = ref(document.documentElement.dataset.theme === 'dark' ? 'dark' : 'light')

function toggleTheme() {
  const next = theme.value === 'dark' ? 'light' : 'dark'
  theme.value = next
  document.documentElement.dataset.theme = next
  try {
    localStorage.setItem('bb-atlas-theme', next)
  } catch {
    /* ignore */
  }
  const meta = document.querySelector('meta[name="theme-color"]')
  if (meta) meta.setAttribute('content', next === 'dark' ? '#05060a' : '#f3f1f7')
}

const links = [
  { to: '/', label: '首页', en: 'Index' },
  { to: '/charts', label: '周榜', en: 'Hot 100' },
  { to: '/streaming', label: '流媒榜', en: 'Streaming' },
  { to: '/artists', label: '艺人', en: 'Artists' },
  { to: '/milestones', label: '里程碑', en: 'Milestones' },
  { to: '/methodology', label: '方法', en: 'Method' },
]

function onScroll() {
  scrolled.value = window.scrollY > 12
}

function isActive(path: string) {
  if (path === '/') return route.path === '/'
  return route.path.startsWith(path)
}

watch(
  () => route.fullPath,
  () => {
    menuOpen.value = false
  },
)

onMounted(() => {
  onScroll()
  window.addEventListener('scroll', onScroll, { passive: true })
})

onBeforeUnmount(() => {
  window.removeEventListener('scroll', onScroll)
})
</script>

<template>
  <header class="site-header" :class="{ 'is-scrolled': scrolled, 'menu-open': menuOpen }">
    <div class="header-inner container-wide">
      <RouterLink to="/" class="brand" aria-label="J-Chart Atlas 首页">
        <span class="brand-mark" aria-hidden="true">
          <span class="brand-ring"></span>
          <span class="brand-core"></span>
          <span class="brand-moon"></span>
        </span>
        <span class="brand-type">
          <strong>J-CHART</strong>
          <span>ATLAS / ビルボード</span>
        </span>
      </RouterLink>

      <nav class="desktop-nav" aria-label="主导航">
        <RouterLink
          v-for="link in links"
          :key="link.to"
          :to="link.to"
          class="nav-link"
          :class="{ active: isActive(link.to) }"
        >
          <span>{{ link.label }}</span>
          <small>{{ link.en }}</small>
        </RouterLink>
      </nav>

      <div class="header-actions">
        <span class="data-status">
          <i></i>
          <span>DATA {{ formatDate(chart.date) }}</span>
        </span>
        <button
          class="theme-toggle"
          type="button"
          :aria-label="theme === 'dark' ? '切换日间模式' : '切换夜间模式'"
          @click="toggleTheme"
        >
          <svg v-if="theme === 'dark'" viewBox="0 0 24 24" fill="none" aria-hidden="true">
            <circle cx="12" cy="12" r="4" stroke="currentColor" stroke-width="1.6" />
            <path
              d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"
              stroke="currentColor"
              stroke-width="1.6"
              stroke-linecap="round"
            />
          </svg>
          <svg v-else viewBox="0 0 24 24" fill="none" aria-hidden="true">
            <path
              d="M20.4 14.2A8.5 8.5 0 0 1 9.8 3.6a8.5 8.5 0 1 0 10.6 10.6Z"
              stroke="currentColor"
              stroke-width="1.6"
              stroke-linejoin="round"
            />
          </svg>
        </button>
        <button class="search-trigger" type="button" @click="emit('openSearch')">
          <svg viewBox="0 0 24 24" fill="none" aria-hidden="true">
            <circle cx="11" cy="11" r="6.5" stroke="currentColor" stroke-width="1.6" />
            <path d="m16 16 4 4" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" />
          </svg>
          <span>搜索</span>
          <kbd>⌘K</kbd>
        </button>
        <button
          class="menu-toggle"
          type="button"
          :aria-expanded="menuOpen"
          aria-label="打开导航菜单"
          @click="menuOpen = !menuOpen"
        >
          <span></span>
          <span></span>
        </button>
      </div>
    </div>

    <Transition name="menu">
      <div v-if="menuOpen" class="mobile-panel">
        <nav aria-label="移动端导航">
          <RouterLink
            v-for="(link, index) in links"
            :key="link.to"
            :to="link.to"
            class="mobile-link"
            :class="{ active: isActive(link.to) }"
          >
            <span class="mobile-index">0{{ index + 1 }}</span>
            <span class="mobile-label">{{ link.label }}</span>
            <small>{{ link.en }}</small>
          </RouterLink>
        </nav>
        <div class="mobile-meta">
          <span>静态快照 · {{ chart.coverage.weeks_in_window }} 周 · 100 名</span>
          <span>非商业粉丝项目</span>
        </div>
      </div>
    </Transition>
  </header>
</template>

<style scoped>
.site-header {
  position: fixed;
  z-index: 60;
  top: 0;
  left: 0;
  right: 0;
  transition:
    background var(--motion-base),
    border-color var(--motion-base),
    backdrop-filter var(--motion-base);
  border-bottom: 1px solid transparent;
}

.site-header.is-scrolled {
  border-bottom-color: var(--line-soft);
  background: var(--overlay);
  backdrop-filter: blur(22px) saturate(130%);
}

.header-inner {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 28px;
  height: 84px;
}

.brand {
  display: inline-flex;
  align-items: center;
  gap: 12px;
  flex: 0 0 auto;
}

.brand-mark {
  position: relative;
  display: block;
  width: 38px;
  height: 38px;
  border-radius: 50%;
  background: radial-gradient(circle at 34% 28%, rgba(255, 255, 255, 0.2), transparent 35%);
  border: 1px solid var(--line-strong);
  transform: rotate(-18deg);
}

.brand-ring {
  position: absolute;
  inset: 8px;
  border: 1px solid rgba(53, 230, 255, 0.65);
  border-radius: 50%;
  box-shadow: 0 0 16px rgba(53, 230, 255, 0.24);
}

.brand-core {
  position: absolute;
  top: 50%;
  left: 50%;
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: linear-gradient(135deg, var(--cyan), var(--violet));
  transform: translate(-50%, -50%);
  box-shadow: 0 0 14px rgba(139, 92, 246, 0.8);
}

.brand-moon {
  position: absolute;
  top: 6px;
  right: 5px;
  width: 5px;
  height: 5px;
  border-radius: 50%;
  background: var(--magenta);
  box-shadow: 0 0 10px rgba(255, 45, 111, 0.8);
}

.brand-type {
  display: flex;
  flex-direction: column;
  gap: 2px;
  line-height: 1;
}

.brand-type strong {
  font-family: var(--font-mono);
  font-size: 15px;
  font-weight: 700;
  letter-spacing: 0.14em;
}

.brand-type span {
  color: var(--chrome-500);
  font-family: var(--font-mono);
  font-size: 8px;
  font-weight: 500;
  letter-spacing: 0.2em;
}

.desktop-nav {
  display: flex;
  align-items: center;
  gap: 4px;
}

.nav-link {
  position: relative;
  display: flex;
  flex-direction: column;
  gap: 1px;
  padding: 10px 16px;
  border-radius: 10px;
  color: var(--chrome-400);
  transition:
    color var(--motion-fast),
    background var(--motion-fast);
}

.nav-link span {
  font-size: 12px;
  font-weight: 500;
  letter-spacing: 0.08em;
  line-height: 1.4;
}

.nav-link small {
  color: var(--chrome-600);
  font-family: var(--font-mono);
  font-size: 8px;
  letter-spacing: 0.14em;
  line-height: 1.2;
  text-transform: uppercase;
}

.nav-link:hover {
  color: var(--chrome-100);
  background: var(--hover);
}

.nav-link.active {
  color: var(--chrome-100);
}

.nav-link.active::after {
  content: "";
  position: absolute;
  left: 16px;
  right: 16px;
  bottom: 4px;
  height: 1px;
  background: linear-gradient(90deg, var(--magenta), transparent);
}

.header-actions {
  display: flex;
  align-items: center;
  gap: 12px;
  flex: 0 0 auto;
}

.data-status {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  color: var(--chrome-500);
  font-family: var(--font-mono);
  font-size: 9px;
  letter-spacing: 0.12em;
  white-space: nowrap;
}

.data-status i {
  display: block;
  width: 5px;
  height: 5px;
  border-radius: 50%;
  background: var(--mint);
  box-shadow: 0 0 8px rgba(61, 255, 181, 0.8);
  animation: pulse-dot 2.4s ease-in-out infinite;
}

.search-trigger {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  height: 38px;
  padding: 0 10px 0 12px;
  border: 1px solid var(--line);
  border-radius: 999px;
  color: var(--chrome-300, var(--chrome-200));
  background: var(--panel-2);
  transition:
    border-color var(--motion-fast),
    background var(--motion-fast);
}

.search-trigger:hover {
  border-color: var(--line-strong);
  background: var(--hover);
}

.search-trigger svg {
  width: 15px;
  height: 15px;
}

.search-trigger span {
  font-size: 11px;
  letter-spacing: 0.08em;
}

.search-trigger kbd {
  display: inline-flex;
  align-items: center;
  height: 20px;
  padding: 0 6px;
  border: 1px solid var(--line-soft);
  border-radius: 5px;
  color: var(--chrome-500);
  font-family: var(--font-mono);
  font-size: 9px;
  line-height: 1;
}

.theme-toggle {
  display: inline-grid;
  place-items: center;
  width: 38px;
  height: 38px;
  border: 1px solid var(--line);
  border-radius: 50%;
  color: var(--chrome-300, var(--chrome-200));
  background: var(--panel-2);
  transition:
    border-color var(--motion-fast),
    background var(--motion-fast),
    color var(--motion-fast);
}

.theme-toggle:hover {
  border-color: var(--line-strong);
  background: var(--hover);
  color: var(--chrome-100);
}

.theme-toggle svg {
  width: 16px;
  height: 16px;
}

.menu-toggle {
  display: none;
  width: 38px;
  height: 38px;
  border: 1px solid var(--line);
  border-radius: 50%;
  padding: 11px 10px;
}

.menu-toggle span {
  display: block;
  width: 100%;
  height: 1px;
  background: var(--chrome-100);
  transition: transform var(--motion-base);
}

.menu-toggle span + span {
  margin-top: 6px;
}

.menu-open .menu-toggle span:first-child {
  transform: translateY(3.5px) rotate(45deg);
}

.menu-open .menu-toggle span:last-child {
  transform: translateY(-3.5px) rotate(-45deg);
}

.mobile-panel {
  display: none;
}

@media (max-width: 1080px) {
  .data-status {
    display: none;
  }
}

@media (max-width: 900px) {
  .header-inner {
    height: 72px;
  }

  .desktop-nav {
    display: none;
  }

  .search-trigger span,
  .search-trigger kbd {
    display: none;
  }

  .search-trigger {
    width: 38px;
    padding: 0;
    justify-content: center;
  }

  .menu-toggle {
    display: block;
  }

  .mobile-panel {
    display: block;
    padding: 6px 20px 24px;
    border-top: 1px solid var(--line-soft);
    background: var(--overlay);
    backdrop-filter: blur(24px);
  }

  .mobile-link {
    display: grid;
    grid-template-columns: 34px 1fr auto;
    align-items: baseline;
    gap: 10px;
    padding: 17px 0;
    border-bottom: 1px solid var(--line-soft);
    color: var(--chrome-400);
  }

  .mobile-link.active {
    color: var(--chrome-100);
  }

  .mobile-index {
    color: var(--chrome-600);
    font-family: var(--font-mono);
    font-size: 9px;
    letter-spacing: 0.12em;
  }

  .mobile-label {
    font-family: var(--font-display);
    font-size: 24px;
    font-weight: 700;
    letter-spacing: -0.03em;
  }

  .mobile-link small {
    color: var(--chrome-600);
    font-family: var(--font-mono);
    font-size: 9px;
    letter-spacing: 0.12em;
    text-transform: uppercase;
  }

  .mobile-meta {
    display: flex;
    justify-content: space-between;
    gap: 16px;
    padding-top: 18px;
    color: var(--chrome-600);
    font-family: var(--font-mono);
    font-size: 9px;
    letter-spacing: 0.08em;
  }
}

.menu-enter-active,
.menu-leave-active {
  transition:
    opacity 220ms ease,
    transform 320ms cubic-bezier(0.16, 1, 0.3, 1);
}

.menu-enter-from,
.menu-leave-to {
  opacity: 0;
  transform: translateY(-8px);
}
</style>