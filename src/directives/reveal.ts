import type { Directive } from 'vue'

const observer =
  typeof window !== 'undefined' && 'IntersectionObserver' in window
    ? new IntersectionObserver(
        (entries) => {
          for (const entry of entries) {
            if (entry.isIntersecting) {
              entry.target.classList.add('is-visible')
              observer?.unobserve(entry.target)
            }
          }
        },
        { threshold: 0.12, rootMargin: '0px 0px -8% 0px' },
      )
    : null

const reveal: Directive<HTMLElement> = {
  mounted(element) {
    element.classList.add('reveal')
    if (!observer) {
      element.classList.add('is-visible')
      return
    }
    observer.observe(element)
  },
  unmounted(element) {
    observer?.unobserve(element)
  },
}

export default reveal