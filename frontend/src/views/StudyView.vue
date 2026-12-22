<script setup>
import { ref, computed, watch, watchEffect, onMounted, onUnmounted } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import * as examsApi from '../api/exams'
import * as sessionsApi from '../api/sessions'
import { GAME } from '../game/config'
import { durationOptions, formatMinutes } from '../game/rules'
import { askNotifications, notify, playAlarm, unlockSound } from '../game/alarm'
import ExamCard from '../components/ExamCard.vue'
import PassExamForm from '../components/PassExamForm.vue'
import ExamMenu from '../components/ExamMenu.vue'

const route = useRoute()
const router = useRouter()
const examId = computed(() => Number(route.params.id))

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
const endDialog = ref(null)
const newBadges = ref(0)
const planned = ref(true)
const pausedMs = ref(0)
const pausedAt = ref(null)
let timer
let alarmsAfter = 0
const originalTitle = document.title

const storageKey = (id) => `uniquest-sessione-${id}`

const paused = computed(() => pausedAt.value !== null)

const elapsed = computed(() => {
  if (!session.value) return 0
  const stoppedFor = pausedMs.value + (paused.value ? now.value - pausedAt.value : 0)
  return Math.max(0, (now.value - Date.parse(session.value.started_at) - stoppedFor) / 1000)
})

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

const studyEnd = computed(() => studyMinutes.value * 60)
const breakEnd = computed(() => (studyMinutes.value + breakMinutes.value) * 60)
const minutesLeft = (end) => Math.max(1, Math.ceil((end - elapsed.value) / 60))

const tabTitle = computed(() => {
  if (!planned.value) return `Studi da ${Math.floor(elapsed.value / 60)} min`
  if (paused.value) return 'Timer fermo'
  if (phase.value === 'studio') return `${minutesLeft(studyEnd.value)} min di studio`
  if (phase.value === 'pausa') return `${minutesLeft(breakEnd.value)} min di pausa`
  return 'Sessione finita'
})

watchEffect(() => {
  document.title = session.value ? `${tabTitle.value} · ${originalTitle}` : originalTitle
})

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
  studyMinutes.value = active.planned_study_minutes
  breakMinutes.value = active.planned_break_minutes
  pausedMs.value = saved?.pausedMs ?? 0
  pausedAt.value = saved?.pausedAt ?? null
  planned.value = saved !== null
  session.value = active
  alarmsAfter = elapsed.value
}

function saveTimer() {
  localStorage.setItem(
    storageKey(session.value.id),
    JSON.stringify({
      pausedMs: pausedMs.value,
      pausedAt: pausedAt.value,
    }),
  )
}

function togglePause() {
  now.value = Date.now()
  if (paused.value) {
    pausedMs.value += now.value - pausedAt.value
    pausedAt.value = null
  } else {
    pausedAt.value = now.value
  }
  saveTimer()
}

async function load() {
  loading.value = true
  error.value = ''
  session.value = null
  otherSession.value = null
  result.value = null
  newBadges.value = 0
  endDialog.value?.close()
  try {
    const [loadedExam, active] = await Promise.all([examsApi.get(examId.value), findActiveSession()])
    exam.value = loadedExam
    if (active?.exam_id === examId.value) resume(active)
    else if (active) otherSession.value = active
  } catch (e) {
    error.value = e.message
  } finally {
    loading.value = false
  }
}

function syncOtherTab(event) {
  if (!session.value || event.key !== storageKey(session.value.id)) return
  if (!event.newValue) {
    load()
    return
  }
  const saved = JSON.parse(event.newValue)
  pausedMs.value = saved.pausedMs ?? 0
  pausedAt.value = saved.pausedAt ?? null
}

watch(examId, () => {
  load()
})

onMounted(async () => {
  await load()
  timer = setInterval(() => (now.value = Date.now()), 1000)
  window.addEventListener('storage', syncOtherTab)
})

onUnmounted(() => {
  clearInterval(timer)
  window.removeEventListener('storage', syncOtherTab)
  document.title = originalTitle
})

async function start() {
  unlockSound()
  askNotifications()
  error.value = ''
  busy.value = true
  try {
    const started = await sessionsApi.start(examId.value, studyMinutes.value, breakMinutes.value)
    now.value = Date.now()
    pausedMs.value = 0
    pausedAt.value = null
    planned.value = true
    session.value = started
    alarmsAfter = 0
    saveTimer()
  } catch (e) {
    error.value = e.message
  } finally {
    busy.value = false
  }
}

function requestEnd() {
  if (phase.value === 'fine') {
    end()
    return
  }
  endDialog.value.showModal()
}

function confirmEnd() {
  endDialog.value.close()
  end()
}

async function end() {
  if (busy.value) return
  endDialog.value?.close()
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

function onUpdated(updated) {
  exam.value = updated
}

function onDeleted() {
  router.push('/')
}

async function undo() {
  error.value = ''
  busy.value = true
  try {
    exam.value = await examsApi.update(examId.value, { passed: false })
    newBadges.value = 0
  } catch (e) {
    error.value = e.message
  } finally {
    busy.value = false
  }
}

watch(phase, (value) => {
  if (!session.value || value === 'studio') return
  const justEnded = planned.value && (value === 'pausa' ? studyEnd.value : breakEnd.value) > alarmsAfter
  if (value === 'pausa' && justEnded) {
    playAlarm('pausa')
    notify('Pausa!', `Hai studiato ${studyMinutes.value} minuti: riposati per ${breakMinutes.value}.`)
  }
  if (value === 'fine' && planned.value) {
    if (justEnded) {
      playAlarm('fine')
      notify('Sessione finita!', 'Torna su UniQuest a vedere quanti HP ha perso il mostro.')
    }
    end()
  }
})
</script>

<template>
  <div class="mx-auto max-w-xl space-y-6">
    <RouterLink to="/" class="hover:text-menta hover:underline">← Torna ai mostri</RouterLink>

    <p v-if="loading">Caricamento…</p>

    <template v-else-if="exam">
      <ul class="grid grid-cols-1">
        <ExamCard :exam="exam">
          <template v-if="!session" #menu>
            <ExamMenu :exam="exam" @updated="onUpdated" @deleted="onDeleted" />
          </template>
        </ExamCard>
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
        <RouterLink :to="`/studio/${otherSession.exam_id}`" class="text-menta underline">Riprendila</RouterLink>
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
        <p class="font-titolo text-4xl text-oro">
          {{ !planned ? 'In corso da' : paused ? 'Timer fermo' : phase === 'pausa' ? 'Pausa' : 'Studio' }}
        </p>
        <p class="font-titolo text-8xl tabular-nums" :class="{ 'opacity-60': paused }" role="timer">{{ clock }}</p>
        <div class="flex flex-wrap justify-center gap-4">
          <button
            v-if="planned"
            class="btn flex items-center justify-center"
            :disabled="busy"
            :aria-label="paused ? 'Riprendi' : 'Metti in pausa'"
            :title="paused ? 'Riprendi' : 'Metti in pausa'"
            @click="togglePause"
          >
            <svg viewBox="0 0 7 7" class="size-7" fill="currentColor" shape-rendering="crispEdges" aria-hidden="true">
              <path v-if="paused" d="M2 0h1v7H2zM3 1h1v5H3zM4 2h1v3H4zM5 3h1v1H5z" />
              <path v-else d="M1 0h2v7H1zM4 0h2v7H4z" />
            </svg>
          </button>
          <button class="btn" :disabled="busy" @click="requestEnd">Termina sessione</button>
        </div>
        <p v-if="paused">Il tempo in cui il timer è fermo non conta come studio.</p>
        <p v-if="tooShort">Prima di {{ GAME.STUDIO.min }} minuti la sessione non conta.</p>
        <p v-if="!planned">Hai avviato questa sessione da un altro browser: terminala quando hai finito.</p>
      </div>

      <dialog
        ref="endDialog"
        class="card m-auto w-[calc(100%-2rem)] max-w-md space-y-4 text-carta backdrop:bg-notte/80"
      >
        <h2 class="font-titolo text-3xl text-oro">Terminare la sessione?</h2>
        <p v-if="tooShort">
          Non hai ancora raggiunto {{ GAME.STUDIO.min }} minuti di studio: la sessione verrà interrotta e non conterà.
        </p>
        <p v-else-if="phase === 'studio'">
          Il tempo di studio non è ancora finito. Vuoi davvero terminare la sessione ora?
        </p>
        <p v-else-if="phase === 'pausa'">
          Il tempo di pausa non è ancora finito. Vuoi davvero terminare la sessione ora?
        </p>
        <p v-else>
          Vuoi davvero terminare la sessione ora?
        </p>
        <div class="flex flex-wrap items-center gap-6">
          <button type="button" class="btn" :disabled="busy" @click="confirmEnd">Sì, termina</button>
          <button type="button" class="cursor-pointer underline" :disabled="busy" @click="endDialog.close()">Annulla</button>
        </div>
      </dialog>

      <PassExamForm v-if="!exam.passed && !session" :exam-id="examId" @passed="onPassed" />
    </template>

    <p v-if="error" class="error">{{ error }}</p>
  </div>
</template>