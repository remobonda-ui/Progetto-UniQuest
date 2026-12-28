<script setup>
import { ref, computed, watch, onMounted } from 'vue'
import { RouterLink } from 'vue-router'
import { useAuthStore } from '../stores/auth'
import { useSessionStore } from '../stores/session'
import * as examsApi from '../api/exams'
import * as storedExamsApi from '../api/storedExams'
import * as profileApi from '../api/profile'
import * as sessionsApi from '../api/sessions'
import { GAME } from '../game/config'
import { addDays, toISODate, visibleStreak } from '../game/rules'
import ExamCard from '../components/ExamCard.vue'
import ExamMenu from '../components/ExamMenu.vue'

const STREAK_BADGES = [
  { code: 'streak_corta', name: 'Secchioncino', days: 7 },
  { code: 'streak_lunga', name: 'Secchione', days: 30 },
]

const auth = useAuthStore()
const sessionStore = useSessionStore()

const exams = ref([])
const loading = ref(true)
const loadError = ref('')

const name = ref('')
const cfu = ref(6)
const error = ref('')
const fieldErrors = ref({})
const saving = ref(false)
const catalog = ref([])
const profile = ref(null)
const sessions = ref(null)

const lastStudyDate = computed(() =>
  profile.value?.last_study_at ? toISODate(new Date(profile.value.last_study_at)) : null,
)

const streak = computed(() => {
  if (!profile.value) return null
  return visibleStreak({
    current_streak: profile.value.current_streak,
    last_study_date: lastStudyDate.value,
  })
})

const week = computed(() => {
  if (!sessions.value) return null
  const studied = new Set(
    sessions.value
      .filter((session) => session.status === 'completata')
      .map((session) => toISODate(new Date(session.ended_at ?? session.started_at))),
  )
  const today = toISODate()
  return Array.from({ length: 7 }, (_, index) => {
    const iso = addDays(today, index - 6)
    const date = new Date(`${iso}T12:00:00`)
    return {
      iso,
      done: studied.has(iso),
      today: iso === today,
      letter: date.toLocaleDateString('it-IT', { weekday: 'narrow' }),
      name: date.toLocaleDateString('it-IT', { weekday: 'long', day: 'numeric', month: 'long' }),
    }
  })
})

const weekLabel = computed(() => {
  const days = week.value.filter((day) => day.done).length
  return `Negli ultimi 7 giorni hai studiato ${days} ${days === 1 ? 'giorno' : 'giorni'}`
})

const nextBadge = computed(() =>
  STREAK_BADGES.find((badge) => !profile.value?.unlocked_badges.includes(badge.code) && badge.days > streak.value),
)

const streakHint = computed(() => {
  if (streak.value === 0) return 'Studia oggi per iniziare una streak.'
  if (lastStudyDate.value !== toISODate()) return 'Studia oggi per non perderla.'
  if (!nextBadge.value) return 'Hai sbloccato tutti i badge della streak!'
  const left = nextBadge.value.days - streak.value
  return `Ancora ${left} ${left === 1 ? 'giorno' : 'giorni'} per il badge ${nextBadge.value.name}.`
})

const activeExam = computed(() => exams.value.find((exam) => exam.id === sessionStore.active?.exam_id))

const isWeakened = (exam) => exam.monster_state.status === 'indebolito'

function cardButtonLabel(exam) {
  if (exam.id === activeExam.value?.id) return sessionStore.paused ? 'Riprendi' : 'Apri timer'
  if (isWeakened(exam)) return 'Registra il voto'
  return activeExam.value ? 'Vedi' : 'Studia'
}

const toFace = computed(() => exams.value.filter((exam) => !exam.passed))
const defeated = computed(() => exams.value.filter((exam) => exam.passed))

const summary = computed(() => {
  const alive = toFace.value.length
  const won = defeated.value.length
  const monsters = `${alive} ${alive === 1 ? 'mostro' : 'mostri'} da affrontare`
  return won > 0 ? `Hai ${monsters} e ${won} nella sala dei trofei.` : `Hai ${monsters}.`
})

const freeSpotHint = computed(() => {
  const weakened = toFace.value.find(isWeakened)
  return weakened ? `Registra il voto di ${weakened.name} per riempirlo.` : 'Supera un esame per riempirlo.'
})

const suggestions = computed(() => {
  const taken = new Set(exams.value.map((exam) => exam.name.toLowerCase()))
  return catalog.value.filter((stored) => !taken.has(stored.name.toLowerCase()))
})

watch(name, (value) => {
  const match = catalog.value.find((stored) => stored.name.toLowerCase() === value.trim().toLowerCase())
  if (match) cfu.value = match.cfu
})

function loadProgress() {
  profileApi.get().then(
    (loaded) => (profile.value = loaded),
    () => {},
  )
  sessionsApi.list().then(
    (list) => (sessions.value = list),
    () => {},
  )
}

watch(
  () => sessionStore.active,
  (current, previous) => {
    if (!previous || current || !auth.isLoggedIn) return
    loadProgress()
    examsApi.list().then(
      (list) => (exams.value = list),
      () => {},
    )
  },
)

onMounted(async () => {
  storedExamsApi.list().then(
    (list) => (catalog.value = list),
    () => {},
  )
  loadProgress()
  try {
    exams.value = await examsApi.list()
    if (activeExam.value) sessionStore.setExamName(activeExam.value.name)
  } catch (e) {
    loadError.value = e.message
  } finally {
    loading.value = false
  }
})

async function submit() {
  error.value = ''
  fieldErrors.value = {}
  saving.value = true
  try {
    exams.value.push(await examsApi.create(name.value.trim(), cfu.value))
    name.value = ''
  } catch (e) {
    error.value = e.message
    fieldErrors.value = e.fieldErrors
  } finally {
    saving.value = false
  }
}

function onUpdated(updated) {
  exams.value = exams.value.map((exam) => (exam.id === updated.id ? updated : exam))
  if (sessionStore.active?.exam_id === updated.id) sessionStore.setExamName(updated.name)
}

function onDeleted(id) {
  sessionStore.clearForExam(id)
  exams.value = exams.value.filter((exam) => exam.id !== id)
}
</script>

<template>
  <div class="space-y-8">
    <div class="grid items-center gap-6 md:grid-cols-[1fr_24rem]">
      <div class="min-w-0">
        <h1 class="font-titolo text-5xl break-words text-oro [text-shadow:4px_4px_0_#1f1226] sm:text-6xl">
          Ciao, {{ auth.user?.username }}!
        </h1>
        <p v-if="exams.length > 0" class="mt-2">{{ summary }}</p>
      </div>

      <RouterLink
        v-if="streak !== null"
        to="/profilo"
        class="card grid grid-cols-[auto_1fr] items-center gap-x-5 gap-y-1 p-4 hover:border-menta"
      >
        <svg viewBox="0 0 8 10" class="row-span-3 h-[70px] w-14" shape-rendering="crispEdges" aria-hidden="true">
          <path
            :fill="streak > 0 ? '#e8655f' : '#5e2b56'"
            d="M3 0h1v1H3zM3 1h2v1H3zM2 2h3v1H2zM2 3h4v1H2zM1 4h5v1H1zM1 5h6v1H1zM0 6h7v1H0zM0 7h8v2H0zM1 9h6v1H1z"
          />
          <path v-if="streak > 0" fill="#ffc857" d="M3 5h1v1H3zM2 6h3v1H2zM2 7h4v2H2zM3 9h2v1H3z" />
        </svg>
        <p>
          <span class="font-titolo text-5xl text-oro">{{ streak }}</span>
          {{ streak === 1 ? 'giorno' : 'giorni' }} di streak
        </p>
        <div v-if="week" role="img" :aria-label="weekLabel" class="flex gap-1.5">
          <div
            v-for="day in week"
            :key="day.iso"
            class="flex flex-col items-center gap-0.5 text-lg/none"
            :title="`${day.name}: ${day.done ? 'hai studiato' : 'niente studio'}`"
          >
            <span
              class="size-6 border-4 border-carta"
              :class="[day.done ? 'bg-corallo' : 'bg-notte', { 'border-dashed': day.today && !day.done }]"
            />
            <span :class="{ 'text-oro': day.today }">{{ day.letter }}</span>
          </div>
        </div>
        <p class="text-xl/6">{{ streakHint }}</p>
      </RouterLink>
    </div>

    <form class="card flex flex-wrap items-end gap-4" @submit.prevent="submit">
      <div class="min-w-48 flex-1">
        <label class="label" for="name">Nuovo esame</label>
        <input
          id="name"
          v-model="name"
          class="input placeholder:text-carta/60"
          list="catalogo"
          placeholder="Es. Sistemi Operativi"
          required
          maxlength="100"
          autocomplete="off"
        />
        <datalist id="catalogo">
          <option v-for="stored in suggestions" :key="stored.id" :value="stored.name">{{ stored.cfu }} CFU</option>
        </datalist>
      </div>
      <div class="w-28">
        <label class="label" for="cfu">CFU</label>
        <input
          id="cfu"
          v-model.number="cfu"
          type="number"
          class="input"
          required
          :min="GAME.CFU.min"
          :max="GAME.CFU.max"
        />
      </div>
      <button class="btn" :disabled="saving">{{ saving ? 'Evocazione…' : 'Evoca mostro' }}</button>
      <p v-if="error" class="error w-full">{{ fieldErrors.name ?? fieldErrors.cfu ?? error }}</p>
    </form>

    <p v-if="loading">Caricamento…</p>
    <p v-else-if="loadError" class="error">{{ loadError }}</p>
    <p v-else-if="exams.length === 0">Nessun mostro: aggiungi il tuo primo esame.</p>
    <template v-else>
      <section class="space-y-4">
        <h2 class="font-titolo text-4xl text-oro">Mostri da affrontare</h2>
        <p v-if="toFace.length === 0">Hai sconfitto tutti i mostri: aggiungi un nuovo esame.</p>
        <TransitionGroup v-else tag="ul" name="card-list" class="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3">
          <ExamCard v-for="exam in toFace" :key="exam.id" :exam="exam" :fighting="exam.id === activeExam?.id">
            <template #menu>
              <ExamMenu :exam="exam" @updated="onUpdated" @deleted="onDeleted" />
            </template>
            <RouterLink
              :to="`/studio/${exam.id}`"
              class="btn mt-auto text-center"
              :class="{ 'bg-menta hover:bg-carta': isWeakened(exam) }"
            >
              {{ cardButtonLabel(exam) }}
            </RouterLink>
          </ExamCard>
        </TransitionGroup>
      </section>

      <section class="space-y-4">
        <h2 class="flex items-center gap-4 font-titolo text-4xl text-oro">
          <svg viewBox="0 0 9 9" class="size-9" fill="currentColor" shape-rendering="crispEdges" aria-hidden="true">
            <path
              d="M1 0h7v1H1zM0 1h9v1H0zM0 2h1v1H0zM8 2h1v1H8zM1 2h7v2H1zM2 4h5v1H2zM3 5h3v1H3zM4 6h1v1H4zM3 7h3v1H3zM2 8h5v1H2z"
            />
          </svg>
          Sala dei trofei
        </h2>
        <TransitionGroup tag="ul" name="card-list" class="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3">
          <ExamCard v-for="exam in defeated" :key="exam.id" :exam="exam">
            <template #menu>
              <ExamMenu :exam="exam" @updated="onUpdated" @deleted="onDeleted" />
            </template>
            <RouterLink :to="`/studio/${exam.id}`" class="mt-auto text-center text-menta underline">
              Voto sbagliato?
            </RouterLink>
          </ExamCard>
          <li
            v-if="toFace.length > 0"
            key="posto-libero"
            class="flex min-h-64 flex-col items-center justify-center gap-2 border-4 border-dashed border-carta p-6 text-center"
          >
            <p class="font-titolo text-3xl text-oro">Posto libero</p>
            <p class="max-w-full break-words">{{ freeSpotHint }}</p>
          </li>
        </TransitionGroup>
      </section>
    </template>
  </div>
</template>
