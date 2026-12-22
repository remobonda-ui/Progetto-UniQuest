<script setup>
import { computed, onUnmounted, watch } from 'vue'
import { celebration, dismissCelebration } from '../game/celebrate'

const COLORS = ['bg-oro', 'bg-menta', 'bg-corallo', 'bg-carta']

const pieces = computed(() => {
  if (!celebration.value) return []
  return Array.from({ length: 28 }, (_, i) => ({
    key: `${celebration.value.id}-${i}`,
    color: COLORS[i % COLORS.length],
    size: i % 3 === 0 ? 'size-4' : 'size-3',
    style: {
      left: `${42 + Math.random() * 16}%`,
      top: '32%',
      '--dx': `${Math.round((Math.random() - 0.5) * 90)}vw`,
      '--dy': `${Math.round(14 + Math.random() * 24)}vh`,
      '--rot': `${Math.round((Math.random() > 0.5 ? 1 : -1) * (220 + Math.random() * 380))}deg`,
      '--delay': `${(Math.random() * 0.2).toFixed(2)}s`,
      '--dur': `${(1.1 + Math.random() * 0.7).toFixed(2)}s`,
    },
  }))
})

function onKeydown(event) {
  if (event.key === 'Escape' && celebration.value?.showPopup) dismissCelebration()
}

watch(
  () => celebration.value?.showPopup,
  (open) => {
    if (open) window.addEventListener('keydown', onKeydown)
    else window.removeEventListener('keydown', onKeydown)
  },
)

onUnmounted(() => {
  window.removeEventListener('keydown', onKeydown)
})
</script>

<template>
  <div v-if="celebration" class="pointer-events-none fixed inset-0 z-50 overflow-hidden">
    <span
      v-for="piece in pieces"
      :key="piece.key"
      class="anim-confetti fixed"
      :class="[piece.color, piece.size]"
      :style="piece.style"
      aria-hidden="true"
    />

    <div
      v-if="celebration.showPopup"
      class="pointer-events-auto fixed inset-0 flex items-center justify-center bg-notte/70 p-4"
      @click.self="dismissCelebration"
    >
      <div
        role="dialog"
        aria-modal="true"
        class="card anim-pop anim-shine w-full max-w-md space-y-4 border-oro text-center"
      >
        <svg viewBox="0 0 9 9" class="mx-auto size-12 text-oro" fill="currentColor" shape-rendering="crispEdges" aria-hidden="true">
          <path d="M4 0h1v2H4zM3 2h3v1H3zM0 3h9v1H0zM1 4h7v1H1zM2 5h5v1H2zM2 6h2v1H2zM5 6h2v1H5zM1 7h2v1H1zM6 7h2v1H6z" />
        </svg>
        <h2 v-if="celebration.title" class="font-titolo text-4xl text-oro">{{ celebration.title }}</h2>
        <p v-if="celebration.subtitle">{{ celebration.subtitle }}</p>

        <ul v-if="celebration.badges.length > 0" class="space-y-2">
          <li
            v-for="badge in celebration.badges"
            :key="badge.code"
            class="border-4 border-oro bg-notte p-3"
          >
            <p class="font-titolo text-3xl text-oro">{{ badge.name }}</p>
            <p v-if="badge.description" class="text-carta">{{ badge.description }}</p>
          </li>
        </ul>

        <button type="button" class="btn w-full" @click="dismissCelebration">Ottimo!</button>
      </div>
    </div>
  </div>
</template>
