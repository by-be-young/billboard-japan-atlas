<script setup lang="ts">
withDefaults(
  defineProps<{
    index?: string
    eyebrow?: string
    title?: string
    description?: string
    link?: string
    linkLabel?: string
    tone?: 'hot' | 'cold' | 'plain'
  }>(),
  {
    index: '',
    eyebrow: '',
    title: '',
    description: '',
    link: '',
    linkLabel: 'View all',
    tone: 'plain',
  },
)
</script>

<template>
  <div class="section-heading">
    <div class="heading-main">
      <span v-if="index" class="heading-index">{{ index }}</span>
      <div class="heading-copy">
        <span v-if="eyebrow" class="eyebrow" :class="{ 'is-hot': tone === 'hot' }">
          {{ eyebrow }}
        </span>
        <h2 class="section-title">
          <slot name="title">{{ title }}</slot>
        </h2>
        <p v-if="description" class="section-lede">{{ description }}</p>
      </div>
    </div>
    <RouterLink v-if="link" :to="link" class="link-arrow">
      {{ linkLabel }}
      <svg viewBox="0 0 24 24" fill="none" aria-hidden="true">
        <path d="M5 12h13M13 6l6 6-6 6" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" />
      </svg>
    </RouterLink>
  </div>
</template>

<style scoped>
.section-heading {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 32px;
  margin-bottom: clamp(32px, 4vw, 56px);
}

.heading-main {
  display: flex;
  align-items: flex-start;
  gap: clamp(18px, 3vw, 42px);
  min-width: 0;
}

.heading-index {
  margin-top: 4px;
  color: var(--chrome-600);
  font-family: var(--font-mono);
  font-size: 10px;
  font-weight: 500;
  letter-spacing: 0.12em;
  writing-mode: vertical-rl;
}

.heading-copy {
  min-width: 0;
}

.heading-copy .eyebrow {
  margin-bottom: 16px;
}

.heading-copy .section-title {
  max-width: 980px;
}

.heading-copy .section-lede {
  margin-top: 20px;
}

@media (max-width: 760px) {
  .section-heading {
    align-items: flex-start;
    flex-direction: column;
    gap: 20px;
  }

  .heading-index {
    display: none;
  }
}
</style>