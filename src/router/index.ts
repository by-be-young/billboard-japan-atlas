import { createRouter, createWebHashHistory } from 'vue-router'

const router = createRouter({
  history: createWebHashHistory(import.meta.env.BASE_URL),
  routes: [
    {
      path: '/',
      name: 'home',
      component: () => import('@/pages/HomePage.vue'),
    },
    {
      path: '/charts',
      name: 'charts',
      component: () => import('@/pages/ChartsPage.vue'),
    },
    {
      path: '/streaming',
      name: 'streaming',
      component: () => import('@/pages/StreamingPage.vue'),
    },
    {
      path: '/milestones',
      name: 'milestones',
      component: () => import('@/pages/MilestonesPage.vue'),
    },
    {
      path: '/songs/:id',
      name: 'song',
      component: () => import('@/pages/SongPage.vue'),
    },
    {
      path: '/artists',
      name: 'artists',
      component: () => import('@/pages/ArtistsPage.vue'),
    },
    {
      path: '/artists/:id',
      name: 'artist',
      component: () => import('@/pages/ArtistPage.vue'),
    },
    {
      path: '/methodology',
      name: 'methodology',
      component: () => import('@/pages/MethodologyPage.vue'),
    },
    {
      path: '/:pathMatch(.*)*',
      name: 'not-found',
      component: () => import('@/pages/NotFoundPage.vue'),
    },
  ],
  scrollBehavior(to, _from, savedPosition) {
    if (savedPosition) return savedPosition
    if (to.hash) return { el: to.hash, behavior: 'smooth', top: 96 }
    return { top: 0 }
  },
})

export default router