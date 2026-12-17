<script setup>
import { ref, computed, onMounted } from 'vue'
import { RouterLink } from 'vue-router'
import * as statsApi from '../api/stats'
import { GAME } from '../game/config'

const AXIS_STEPS = [15, 30, 60, 120, 180, 300, 600, 900, 1200, 1800, 3000]

const stats = ref(null)
const loading = ref(true)
const error = ref('')
const activeWeek = ref(null)

onMounted(async () => {
  try {
    stats.value = await statsApi.get()
  } catch {
    error.value = 'Non riesco a caricare le statistiche.'
  } finally {
    loading.value = false
  }
})

function formatMinutes(minutes) {
  const hours = Math.floor(minutes / 60)
  const rest = minutes % 60
  if (hours === 0) return `${rest} min`
  return rest === 0 ? `${hours} h` : `${hours} h ${rest} min`
}

const formatTick = (minutes) =>
  minutes === 0 ? '0' : minutes < 60 ? `${minutes} min` : `${(minutes / 60).toLocaleString('it-IT')} h`

function toDate(iso) {
  const [year, month, day] = iso.split('-').map(Number)
  return new Date(year, month - 1, day)
}

const formatWeek = (iso) => toDate(iso).toLocaleDateString('it-IT', { day: 'numeric', month: 'long' })
const weekDay = (iso) => toDate(iso).getDate()
const weekMonth = (iso) => toDate(iso).toLocaleDateString('it-IT', { month: 'short' })

function monthLabel(index) {
  const month = weekMonth(stats.value.per_week[index].week_start)
  return index > 0 && month === weekMonth(stats.value.per_week[index - 1].week_start) ? '' : month
}

const percent = (value, max) => `${(value / max) * 100}%`

const thisWeek = computed(() => stats.value.per_week.at(-1).minutes)
const favourite = computed(() => (stats.value.per_exam[0]?.minutes > 0 ? stats.value.per_exam[0] : null))
const studiedRecently = computed(() => stats.value.per_week.some((week) => week.minutes > 0))
const maxExamMinutes = computed(() => Math.max(1, ...stats.value.per_exam.map((exam) => exam.minutes)))

const axis = computed(() => {
  const max = Math.max(...stats.value.per_week.map((week) => week.minutes))
  const step = AXIS_STEPS.find((s) => s * 4 >= max) ?? AXIS_STEPS.at(-1)
  const top = Math.max(step, Math.ceil(max / step) * step)
  const ticks = []
  for (let value = 0; value <= top; value += step) ticks.push(value)
  return { top, ticks }
})

function tooltipPlace(index) {
  if (index === 0) return 'left-0'
  if (index >= stats.value.per_week.length - 2) return 'right-0'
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
            <p class="font-titolo text-5xl text-oro">{{ formatMinutes(thisWeek) }}</p>
            <p>questa settimana</p>
          </li>
          <li v-if="favourite" class="card text-center">
            <p class="font-titolo text-5xl break-words text-oro">{{ favourite.name }}</p>
            <p>il mostro che hai colpito di più</p>
          </li>
        </ul>

        <section class="card space-y-4">
          <h2 class="font-titolo text-3xl text-oro">Studio per settimana</h2>
          <p>Le ultime {{ stats.per_week.length }} settimane, da lunedì a domenica.</p>
          <p v-if="!studiedRecently">In queste settimane non hai completato sessioni di studio.</p>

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
                v-for="(week, index) in stats.per_week"
                :key="week.week_start"
                class="relative flex flex-1 items-end justify-center focus-visible:outline-2 focus-visible:outline-menta"
                role="img"
                tabindex="0"
                :aria-label="`Settimana dal ${formatWeek(week.week_start)}: ${formatMinutes(week.minutes)}`"
                @pointerenter="activeWeek = index"
                @pointerleave="activeWeek = null"
                @focus="activeWeek = index"
                @blur="activeWeek = null"
              >
                <div
                  class="w-3/4 max-w-6 bg-corallo"
                  :class="{ 'brightness-125': activeWeek === index }"
                  :style="{ height: percent(week.minutes, axis.top) }"
                />
                <div
                  v-if="activeWeek === index"
                  class="absolute z-10 border-2 border-carta bg-notte px-2 text-center whitespace-nowrap"
                  :class="tooltipPlace(index)"
                  :style="{ bottom: `calc(${percent(week.minutes, axis.top)} + 0.5rem)` }"
                >
                  <p class="font-titolo text-2xl">{{ formatMinutes(week.minutes) }}</p>
                  <p class="text-lg/5">dal {{ formatWeek(week.week_start) }}</p>
                </div>
              </div>
            </div>
          </div>

          <div class="flex pl-16 text-lg/5" aria-hidden="true">
            <div v-for="(week, index) in stats.per_week" :key="week.week_start" class="flex-1 text-center">
              <span class="block">{{ weekDay(week.week_start) }}</span>
              <span class="block h-5">{{ monthLabel(index) }}</span>
            </div>
          </div>

          <details>
            <summary class="cursor-pointer hover:text-menta">Vedi i numeri</summary>
            <table class="mt-2 w-full">
              <thead>
                <tr class="border-b-2 border-prugna">
                  <th class="text-left font-normal">Settimana dal</th>
                  <th class="text-right font-normal">Studio</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="week in stats.per_week" :key="week.week_start">
                  <td>{{ formatWeek(week.week_start) }}</td>
                  <td class="text-right tabular-nums">{{ formatMinutes(week.minutes) }}</td>
                </tr>
              </tbody>
            </table>
          </details>
        </section>

        <section class="card space-y-4">
          <h2 class="font-titolo text-3xl text-oro">Studio per esame</h2>
          <ul class="space-y-3">
            <li
              v-for="exam in stats.per_exam"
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
      </template>
    </template>
  </div>
</template>