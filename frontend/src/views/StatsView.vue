<script setup>
import { ref, computed, onMounted } from 'vue'
import { RouterLink } from 'vue-router'
import * as statsApi from '../api/stats'
import * as sessionsApi from '../api/sessions'
import { GAME } from '../game/config'
import { addDays, formatMinutes, toISODate } from '../game/rules'

const DAYS = 7
const HISTORY_STEP = 10
const AXIS_STEPS = [15, 30, 60, 120, 180, 300, 600, 900, 1200]

const stats = ref(null)
const sessions = ref([])
const loading = ref(true)
const error = ref('')
const activeDay = ref(null)
const shownSessions = ref(HISTORY_STEP)

onMounted(async () => {
  try {
    const [loadedStats, loadedSessions] = await Promise.all([statsApi.get(), sessionsApi.list()])
    stats.value = loadedStats
    sessions.value = loadedSessions
  } catch {
    error.value = 'Non riesco a caricare le statistiche.'
  } finally {
    loading.value = false
  }
})

const formatTick = (minutes) =>
  minutes === 0 ? '0' : minutes < 60 ? `${minutes} min` : `${(minutes / 60).toLocaleString('it-IT')} h`

function toDate(iso) {
  const [year, month, day] = iso.split('-').map(Number)
  return new Date(year, month - 1, day)
}

const formatDay = (iso) => toDate(iso).toLocaleDateString('it-IT', { weekday: 'long', day: 'numeric', month: 'long' })
const weekDay = (iso) => toDate(iso).toLocaleDateString('it-IT', { weekday: 'short' })
const dayNumber = (iso) => toDate(iso).getDate()

function formatWhen(iso) {
  const date = new Date(iso)
  const day = date.toLocaleDateString('it-IT', { timeZone: 'Europe/Rome', weekday: 'short', day: 'numeric', month: 'short' })
  const time = date.toLocaleTimeString('it-IT', { timeZone: 'Europe/Rome', hour: '2-digit', minute: '2-digit' })
  return `${day}, ${time}`
}

const percent = (value, max) => `${(value / max) * 100}%`

const sessionTimestamp = (session) => session.ended_at ?? session.started_at

const completed = computed(() =>
  sessions.value
    .filter((session) => session.status === 'completata')
    .sort((a, b) => Date.parse(sessionTimestamp(b)) - Date.parse(sessionTimestamp(a))),
)
const examNames = computed(() => new Map(stats.value.per_exam.map((exam) => [exam.exam_id, exam.name])))

const days = computed(() => {
  const minutes = {}
  for (const session of completed.value) {
    const day = toISODate(new Date(sessionTimestamp(session)))
    minutes[day] = (minutes[day] ?? 0) + session.study_minutes
  }
  const today = toISODate()
  return Array.from({ length: DAYS }, (_, index) => {
    const date = addDays(today, -(DAYS - 1 - index))
    return { date, minutes: minutes[date] ?? 0 }
  })
})

const lastDays = computed(() => days.value.reduce((sum, day) => sum + day.minutes, 0))
const examsByTime = computed(() => [...stats.value.per_exam].sort((a, b) => b.minutes - a.minutes))
const favourite = computed(() => (examsByTime.value[0]?.minutes > 0 ? examsByTime.value[0] : null))
const maxExamMinutes = computed(() => Math.max(1, ...stats.value.per_exam.map((exam) => exam.minutes)))

const axis = computed(() => {
  const max = Math.max(...days.value.map((day) => day.minutes))
  const step = AXIS_STEPS.find((s) => s * 4 >= max) ?? AXIS_STEPS.at(-1)
  const top = Math.max(step, Math.ceil(max / step) * step)
  const ticks = []
  for (let value = 0; value <= top; value += step) ticks.push(value)
  return { top, ticks }
})

function tooltipPlace(index) {
  if (index === 0) return 'left-0'
  if (index >= DAYS - 2) return 'right-0'
  return 'left-1/2 -translate-x-1/2'
}
</script>

<template>
  <div class="space-y-8">
    <p v-if="loading">Caricamento…</p>
    <p v-else-if="error" class="error">{{ error }}</p>

    <template v-else>
      <h1 class="font-titolo text-4xl text-oro">Statistiche</h1>

      <div v-if="stats.total_minutes === 0" class="card space-y-4">
        <p>Qui vedrai quanto hai studiato e su quali esami.</p>
        <p>Completa una sessione di almeno {{ GAME.STUDIO.min }} minuti per iniziare.</p>
        <RouterLink to="/" class="btn inline-block">Vai ai mostri</RouterLink>
      </div>

      <template v-else>
        <ul class="grid grid-cols-1 gap-6 lg:grid-cols-3">
          <li class="card text-center">
            <p class="font-titolo text-5xl text-oro">{{ formatMinutes(stats.total_minutes) }}</p>
            <p>di studio in totale</p>
          </li>
          <li class="card text-center">
            <p class="font-titolo text-5xl text-oro">{{ formatMinutes(lastDays) }}</p>
            <p>negli ultimi {{ DAYS }} giorni</p>
          </li>
          <li v-if="favourite" class="card text-center">
            <p class="font-titolo text-5xl break-words text-oro">{{ favourite.name }}</p>
            <p>il mostro che hai colpito di più</p>
          </li>
        </ul>

        <section class="card space-y-4">
          <h2 class="font-titolo text-3xl text-oro">Studio per esame</h2>
          <ul class="space-y-3">
            <li
              v-for="exam in examsByTime"
              :key="exam.exam_id"
              class="grid grid-cols-[1fr_8rem] items-center gap-x-4 sm:grid-cols-[14rem_1fr_8rem]"
            >
              <span class="col-span-2 truncate sm:col-span-1" :title="exam.name">{{ exam.name }}</span>
              <div class="h-4">
                <div class="h-full bg-corallo" :style="{ width: percent(exam.minutes, maxExamMinutes) }" />
              </div>
              <span class="text-right">{{ formatMinutes(exam.minutes) }}</span>
            </li>
          </ul>
        </section>

        <section class="card space-y-4">
          <h2 class="font-titolo text-3xl text-oro">Ultimi {{ DAYS }} giorni</h2>
          <p v-if="lastDays === 0">In questi giorni non hai completato sessioni di studio.</p>

          <div class="relative mt-16 h-48 pl-16">
            <div
              v-for="tick in axis.ticks"
              :key="tick"
              class="absolute right-0 left-16 border-t border-prugna"
              :style="{ bottom: percent(tick, axis.top) }"
            >
              <span class="absolute right-full mr-2 -translate-y-1/2 text-lg/5 whitespace-nowrap">{{ formatTick(tick) }}</span>
            </div>

            <div class="absolute inset-y-0 right-0 left-16 flex">
              <div
                v-for="(day, index) in days"
                :key="day.date"
                class="relative flex flex-1 items-end justify-center focus-visible:outline-2 focus-visible:outline-menta"
                role="img"
                tabindex="0"
                :aria-label="`${formatDay(day.date)}: ${formatMinutes(day.minutes)}`"
                @pointerenter="activeDay = index"
                @pointerleave="activeDay = null"
                @focus="activeDay = index"
                @blur="activeDay = null"
              >
                <div
                  class="w-3/4 max-w-6 bg-corallo"
                  :class="{ 'brightness-125': activeDay === index }"
                  :style="{ height: percent(day.minutes, axis.top) }"
                />
                <div
                  v-if="activeDay === index"
                  class="absolute z-10 border-2 border-carta bg-notte px-2 text-center whitespace-nowrap"
                  :class="tooltipPlace(index)"
                  :style="{ bottom: `calc(${percent(day.minutes, axis.top)} + 0.5rem)` }"
                >
                  <p class="font-titolo text-2xl">{{ formatMinutes(day.minutes) }}</p>
                  <p class="text-lg/5">{{ formatDay(day.date) }}</p>
                </div>
              </div>
            </div>
          </div>

          <div class="flex pl-16 text-lg/5" aria-hidden="true">
            <div v-for="day in days" :key="day.date" class="flex-1 text-center">
              <span class="block">{{ weekDay(day.date) }}</span>
              <span class="block">{{ dayNumber(day.date) }}</span>
            </div>
          </div>

          <details>
            <summary class="cursor-pointer hover:text-menta">Vedi i numeri</summary>
            <table class="mt-2 w-full">
              <thead>
                <tr class="border-b-2 border-prugna">
                  <th class="text-left font-normal">Giorno</th>
                  <th class="text-right font-normal">Studio</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="day in days" :key="day.date">
                  <td>{{ formatDay(day.date) }}</td>
                  <td class="text-right tabular-nums">{{ formatMinutes(day.minutes) }}</td>
                </tr>
              </tbody>
            </table>
          </details>
        </section>

        <section class="card space-y-4">
          <h2 class="font-titolo text-3xl text-oro">Storico delle sessioni</h2>
          <ul class="divide-y-2 divide-prugna">
            <li
              v-for="session in completed.slice(0, shownSessions)"
              :key="session.id"
              class="grid grid-cols-[1fr_auto] gap-x-4 py-2 sm:grid-cols-[16rem_1fr_8rem]"
            >
              <span class="col-span-2 sm:col-span-1">{{ formatWhen(sessionTimestamp(session)) }}</span>
              <span class="truncate text-oro" :title="examNames.get(session.exam_id)">{{ examNames.get(session.exam_id) }}</span>
              <span class="text-right">{{ formatMinutes(session.study_minutes) }}</span>
            </li>
          </ul>
          <button
            v-if="completed.length > shownSessions"
            type="button"
            class="cursor-pointer text-menta underline focus-visible:outline-4 focus-visible:outline-menta"
            @click="shownSessions += HISTORY_STEP"
          >
            Mostra altre
          </button>
        </section>
      </template>
    </template>
  </div>
</template>
