<script setup>
import { computed, watch } from 'vue'
import { RouterView, RouterLink, useRoute, useRouter } from 'vue-router'
import { useAuthStore } from './stores/auth'
import { useSessionStore } from './stores/session'
import { onUnauthorized } from './api/client'
import { celebrate, dismissCelebration } from './game/celebrate'
import CelebrationOverlay from './components/CelebrationOverlay.vue'

const auth = useAuthStore()
const sessionStore = useSessionStore()
const route = useRoute()
const router = useRouter()

const showSessionBar = computed(() =>
  auth.isLoggedIn && sessionStore.active && route.path !== `/studio/${sessionStore.active.exam_id}`,
)

watch(
  () => auth.isLoggedIn,
  (loggedIn) => {
    if (loggedIn) {
      sessionStore.fetch().catch(() => {})
    } else {
      sessionStore.clear()
      dismissCelebration()
    }
  },
  { immediate: true },
)

watch(
  () => sessionStore.lastResult,
  (outcome) => {
    if (!outcome || outcome.session.status !== 'completata') return
    if (route.path === `/studio/${outcome.session.exam_id}`) return
    const hasBadges = outcome.newly_unlocked_badges.length > 0
    celebrate({
      title: hasBadges ? 'Nuovo badge!' : 'Sessione completata!',
      subtitle: `Hai studiato ${outcome.session.study_minutes} minuti. Streak: ${outcome.current_streak} ${outcome.current_streak === 1 ? 'giorno' : 'giorni'}.`,
      badges: outcome.newly_unlocked_badges,
      kind: hasBadges ? 'badge' : 'colpo',
    })
    sessionStore.lastResult = null
  },
)

onUnauthorized(() => {
  if (!auth.isLoggedIn) return
  auth.expire()
  router.push('/login')
})

async function esci() {
  await auth.logout()
  router.push('/login')
}
</script>

<template>
  <div class="isolate flex min-h-screen flex-col bg-notte font-testo text-2xl/7 text-carta">
    <header v-if="auth.isLoggedIn" class="border-b-4 border-carta bg-finestra">
      <nav class="mx-auto flex max-w-5xl items-center gap-4 px-4 py-3">
        <RouterLink to="/" class="flex shrink-0 items-center gap-3 font-titolo text-4xl text-oro">
          <img src="/logo-spada.svg" alt="" class="size-8" />
          UniQuest
        </RouterLink>
        <RouterLink to="/statistiche" class="ml-auto flex items-center gap-2 hover:text-menta hover:underline">
          <svg viewBox="0 0 8 8" class="size-5" fill="currentColor" shape-rendering="crispEdges" aria-hidden="true">
            <path d="M0 5h2v3H0zM3 2h2v6H3zM6 0h2v8H6z" />
          </svg>
          <span class="sr-only sm:not-sr-only">Statistiche</span>
        </RouterLink>
        <RouterLink to="/profilo" class="min-w-0 truncate hover:text-menta hover:underline">{{ auth.user.username }}</RouterLink>
        <button class="cursor-pointer hover:text-menta hover:underline" @click="esci">Esci</button>
      </nav>
    </header>

    <RouterLink
      v-if="showSessionBar"
      :to="`/studio/${sessionStore.active.exam_id}`"
      class="block border-b-4 border-carta bg-prugna hover:bg-finestra"
    >
      <div class="mx-auto flex max-w-5xl flex-wrap items-center gap-x-4 gap-y-1 px-4 py-2">
        <span class="size-3 shrink-0 bg-menta motion-safe:animate-pulse" aria-hidden="true" />
        <span class="min-w-0 flex-1 basis-48 truncate">
          {{ sessionStore.phaseLabel }}
          <template v-if="sessionStore.examName">
            · <span class="text-oro">{{ sessionStore.examName }}</span>
          </template>
        </span>
        <span class="font-titolo text-3xl text-oro tabular-nums" role="timer">{{ sessionStore.clock }}</span>
        <span class="text-menta">Apri timer →</span>
        <p v-if="sessionStore.error" class="error w-full">{{ sessionStore.error }}</p>
      </div>
    </RouterLink>

    <main class="mx-auto w-full max-w-5xl flex-1 px-4 py-8">
      <RouterView />
    </main>

    <footer class="py-4 text-center">
      <RouterLink
        to="/privacy"
        class="bg-notte px-3 py-1 hover:text-menta hover:underline"
        :target="route.path === '/registrati' ? '_blank' : null"
      >
        Informativa privacy
      </RouterLink>
    </footer>

    <CelebrationOverlay />
  </div>
</template>
