<script setup>
import { ref, computed, watch, onMounted, onUnmounted } from 'vue'
import { RouterLink, useRoute } from 'vue-router'
import * as examsApi from '../api/exams'
import * as sessionsApi from '../api/sessions'
import { GAME } from '../game/config'
import { durationOptions, formatMinutes } from '../game/rules'
import ExamCard from '../components/ExamCard.vue'
import PassExamForm from '../components/PassExamForm.vue'

const route = useRoute()
const examId = Number(route.params.id)

const exam = ref(null)
const session = ref(null)
const otherSession = ref(null)
const result = ref(null)
const studyMinutes = ref(GAME.STUDIO.predefinito)
const breakMinutes = ref(GAME.PAUSA.predefinito)
const now = ref(Date.now())
const loading = ref(true)
const busy = ref(false)
const error = ref('')
const newBadges = ref(0)
const planned = ref(true)
let timer

const storageKey = (id) => `uniquest-sessione-${id}`

const elapsed = computed(() =>
  session.value ? Math.max(0, (now.value - Date.parse(session.value.started_at)) / 1000) : 0,
)

const phase = computed(() => {
  if (elapsed.value < studyMinutes.value * 60) return 'studio'
  if (elapsed.value < (studyMinutes.value + breakMinutes.value) * 60) return 'pausa'
  return 'fine'
})

const clock = computed(() => {
  const limit = phase.value === 'studio' ? studyMinutes.value : studyMinutes.value + breakMinutes.value
  const seconds = planned.value ? Math.max(0, Math.ceil(limit * 60 - elapsed.value)) : Math.floor(elapsed.value)
  const mm = String(Math.floor(seconds / 60)).padStart(2, '0')
  const ss = String(seconds % 60).padStart(2, '0')
  return `${mm}:${ss}`
})

const tooShort = computed(() => phase.value === 'studio' && elapsed.value < GAME.STUDIO.min * 60)

async function findActiveSession() {
  try {
    return await sessionsApi.active()
  } catch (e) {
    if (e.status === 404) return null
    throw e
  }
}

function resume(active) {
  const saved = JSON.parse(localStorage.getItem(storageKey(active.id)) ?? 'null')
  studyMinutes.value = saved?.study ?? GAME.STUDIO.max
  breakMinutes.value = saved?.pause ?? GAME.PAUSA.max
  planned.value = saved !== null
  session.value = active
}

onMounted(async () => {
  try {
    const [loadedExam, active] = await Promise.all([examsApi.get(examId), findActiveSession()])
    exam.value = loadedExam
    if (active?.exam_id === examId) resume(active)
    else if (active) otherSession.value = active
  } catch (e) {
    error.value = e.message
  } finally {
    loading.value = false
  }
  timer = setInterval(() => (now.value = Date.now()), 1000)
})

onUnmounted(() => clearInterval(timer))

async function start() {
  error.value = ''
  busy.value = true
  try {
    const started = await sessionsApi.start(examId)
    localStorage.setItem(
      storageKey(started.id),
      JSON.stringify({ study: studyMinutes.value, pause: breakMinutes.value }),
    )
    now.value = Date.now()
    planned.value = true
    session.value = started
  } catch (e) {
    error.value = e.message
  } finally {
    busy.value = false
  }
}

async function end() {
  if (busy.value) return
  error.value = ''
  busy.value = true
  const minutes = Math.floor(elapsed.value / 60)
  const studied = Math.min(minutes, studyMinutes.value)
  const rested = Math.min(minutes - studied, breakMinutes.value)
  const hpBefore = exam.value.monster_state.current_hp
  try {
    const outcome = await sessionsApi.end(studied, rested)
    localStorage.removeItem(storageKey(session.value.id))
    result.value = { ...outcome, lost: hpBefore - outcome.exam.monster_state.current_hp }
    exam.value = outcome.exam
    session.value = null
  } catch (e) {
    error.value = e.message
  } finally {
    busy.value = false
  }
}

function onPassed(updated) {
  exam.value = updated
  newBadges.value = updated.newly_unlocked_badges.length
  result.value = null
}

async function undo() {
  error.value = ''
  busy.value = true
  try {
    exam.value = await examsApi.update(examId, { passed: false })
    newBadges.value = 0
  } catch (e) {
    error.value = e.message
  } finally {
    busy.value = false
  }
}

watch(phase, (value) => {
  if (value === 'fine' && session.value) end()
})
</script>

<template>
  <div class="mx-auto max-w-xl space-y-6">
    <RouterLink to="/" class="hover:text-menta hover:underline">← Torna ai mostri</RouterLink>

    <p v-if="loading">Caricamento…</p>

    <template v-else-if="exam">
      <ul class="grid grid-cols-1">
        <ExamCard :exam="exam" />
      </ul>

      <div v-if="result" class="card space-y-3 text-center">
        <template v-if="result.session.status === 'completata'">
          <h2 class="font-titolo text-4xl text-oro">Colpo a segno!</h2>
          <p>Hai studiato {{ formatMinutes(result.session.study_minutes) }}.</p>
          <p v-if="result.exam.monster_state.status === 'indebolito'">Il mostro è allo stremo: ora tocca all'esame!</p>
          <p v-else-if="result.lost > 0">Il mostro ha perso {{ result.lost }} HP.</p>
          <p v-else>Non basta ancora per togliergli un HP: continua così!</p>
          <p>Streak: {{ result.current_streak }} {{ result.current_streak === 1 ? 'giorno' : 'giorni' }}</p>
        </template>
        <template v-else>
          <h2 class="font-titolo text-4xl text-oro">Sessione interrotta</h2>
          <p>Servono almeno {{ GAME.STUDIO.min }} minuti di studio per colpire il mostro.</p>
        </template>
        <p v-if="result.newly_unlocked_badges.length > 0">
          Hai sbloccato un nuovo badge!
          <RouterLink to="/profilo" class="text-menta underline">Guardalo nel profilo</RouterLink>
        </p>
        <RouterLink to="/" class="btn inline-block">Torna ai mostri</RouterLink>
      </div>

      <div v-else-if="exam.passed" class="card space-y-3 text-center">
        <h2 class="font-titolo text-4xl text-oro">Mostro sconfitto!</h2>
        <p v-if="newBadges > 0">
          Hai sbloccato un nuovo badge!
          <RouterLink to="/profilo" class="text-menta underline">Guardalo nel profilo</RouterLink>
        </p>
        <button class="cursor-pointer text-menta underline" :disabled="busy" @click="undo">Ho sbagliato, annulla</button>
      </div>

      <p v-else-if="otherSession" class="card">
        Hai già una sessione in corso su un altro esame.
        <a :href="`/studio/${otherSession.exam_id}`" class="text-menta underline">Riprendila</a>
      </p>

      <form v-else-if="!session" class="card space-y-4" @submit.prevent="start">
        <div class="flex gap-4">
          <div class="flex-1">
            <label class="label" for="studio">Studio</label>
            <select id="studio" v-model="studyMinutes" class="input">
              <option v-for="m in durationOptions(GAME.STUDIO)" :key="m" :value="m">{{ m }} min</option>
            </select>
          </div>
          <div class="flex-1">
            <label class="label" for="pausa">Pausa</label>
            <select id="pausa" v-model="breakMinutes" class="input">
              <option v-for="m in durationOptions(GAME.PAUSA)" :key="m" :value="m">{{ m }} min</option>
            </select>
          </div>
        </div>
        <button class="btn w-full" :disabled="busy">Inizia a studiare</button>
      </form>

      <div v-else class="card space-y-4 text-center">
        <p class="font-titolo text-4xl text-oro">{{ !planned ? 'In corso da' : phase === 'pausa' ? 'Pausa' : 'Studio' }}</p>
        <p class="font-titolo text-8xl tabular-nums" role="timer">{{ clock }}</p>
        <button class="btn" :disabled="busy" @click="end">Termina sessione</button>
        <p v-if="tooShort">Prima di {{ GAME.STUDIO.min }} minuti la sessione non conta.</p>
        <p v-if="!planned">Hai avviato questa sessione da un altro browser: terminala quando hai finito.</p>
      </div>

      <PassExamForm v-if="!exam.passed && !session" :exam-id="examId" @passed="onPassed" />
    </template>

    <p v-if="error" class="error">{{ error }}</p>
  </div>
</template>