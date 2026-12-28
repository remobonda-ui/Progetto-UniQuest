<script setup>
import { ref, computed, watch, onMounted, onUnmounted } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import * as examsApi from '../api/exams'
import { useSessionStore } from '../stores/session'
import { GAME } from '../game/config'
import { durationOptions, formatMinutes } from '../game/rules'
import { celebrate } from '../game/celebrate'
import ExamCard from '../components/ExamCard.vue'
import PassExamForm from '../components/PassExamForm.vue'
import ExamMenu from '../components/ExamMenu.vue'

const route = useRoute()
const router = useRouter()
const sessionStore = useSessionStore()
const examId = computed(() => Number(route.params.id))

const exam = ref(null)
const result = ref(null)
const studyMinutes = ref(GAME.STUDIO.predefinito)
const breakMinutes = ref(GAME.PAUSA.predefinito)
const loading = ref(true)
const busy = ref(false)
const error = ref('')
const endDialog = ref(null)
const newBadges = ref(0)
const cardEffect = ref('')
const floatingText = ref('')
let effectTimer = null

function triggerEffect(effect, text = '') {
  clearTimeout(effectTimer)
  cardEffect.value = ''
  floatingText.value = ''
  requestAnimationFrame(() => {
    cardEffect.value = effect
    floatingText.value = text
    effectTimer = setTimeout(() => {
      cardEffect.value = ''
      floatingText.value = ''
    }, 1500)
  })
}

const isActiveHere = computed(() => sessionStore.active?.exam_id === examId.value)
const otherSession = computed(() =>
  sessionStore.active && sessionStore.active.exam_id !== examId.value ? sessionStore.active : null,
)
const isBusy = computed(() => busy.value || sessionStore.busy)
const shownError = computed(() => error.value || (isActiveHere.value ? sessionStore.error : ''))

async function load() {
  if (!Number.isFinite(examId.value) || examId.value <= 0) return
  loading.value = true
  error.value = ''
  result.value = null
  newBadges.value = 0
  endDialog.value?.close()
  if (sessionStore.lastResult?.session.exam_id === examId.value) {
    sessionStore.lastResult = null
  }
  try {
    const [loadedExam, active] = await Promise.all([examsApi.get(examId.value), sessionStore.fetch()])
    exam.value = loadedExam
    if (active?.exam_id === examId.value) {
      sessionStore.setExamName(loadedExam.name)
    }
  } catch (e) {
    error.value = e.message
  } finally {
    loading.value = false
  }
}

watch(examId, () => {
  load()
})

watch(
  () => sessionStore.lastResult,
  (outcome) => {
    if (!outcome || outcome.session.exam_id !== examId.value) return
    endDialog.value?.close()
    const hpBefore = exam.value ? exam.value.monster_state.current_hp : outcome.exam.monster_state.current_hp
    const lost = hpBefore - outcome.exam.monster_state.current_hp
    result.value = { ...outcome, lost }
    exam.value = outcome.exam
    sessionStore.lastResult = null
    if (outcome.session.status === 'completata') {
      triggerEffect('hit', lost > 0 ? `-${lost} HP` : '')
      celebrate({
        title: outcome.newly_unlocked_badges.length > 0 ? 'Nuovo badge!' : '',
        badges: outcome.newly_unlocked_badges,
        kind: outcome.newly_unlocked_badges.length > 0 ? 'badge' : 'colpo',
        showPopup: outcome.newly_unlocked_badges.length > 0,
      })
    }
  },
)

watch(
  () => sessionStore.active,
  async (current, previous) => {
    if (previous?.exam_id !== examId.value || current || result.value || sessionStore.lastResult) return
    const reason = sessionStore.error
    await load()
    if (reason && !error.value) error.value = reason
  },
)

onMounted(load)

onUnmounted(() => {
  clearTimeout(effectTimer)
})

async function start() {
  error.value = ''
  try {
    await sessionStore.start(examId.value, studyMinutes.value, breakMinutes.value, exam.value?.name ?? '')
  } catch (e) {
    error.value = e.message
  }
}

function requestEnd() {
  if (sessionStore.phase === 'fine') {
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
  endDialog.value?.close()
  error.value = ''
  const outcome = await sessionStore.end()
  if (!outcome && sessionStore.error) {
    error.value = sessionStore.error
  }
}

function onPassed(updated) {
  exam.value = updated
  newBadges.value = updated.newly_unlocked_badges.length
  result.value = null
  triggerEffect('victory', 'SCONFITTO!')
  celebrate({
    title: 'Mostro sconfitto!',
    subtitle: `${updated.name} superato con ${updated.grade}${updated.honors ? ' e lode' : ''}!`,
    badges: updated.newly_unlocked_badges,
    kind: 'victory',
  })
}

function onUpdated(updated) {
  exam.value = updated
  if (isActiveHere.value) sessionStore.setExamName(updated.name)
}

function onDeleted(id) {
  sessionStore.clearForExam(id)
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
</script>

<template>
  <div class="space-y-6 max-md:-mt-4 max-md:space-y-4">
    <RouterLink to="/" class="inline-block hover:text-menta hover:underline">← Torna ai mostri</RouterLink>

    <p v-if="loading">Caricamento…</p>

    <div
      v-else-if="exam"
      class="grid grid-cols-1 items-start gap-6 max-md:gap-4 md:grid-cols-2"
      :class="{
        '[--arena:clamp(8rem,100dvh-26rem,12rem)] md:[--arena:clamp(11rem,100dvh-14rem,16rem)]': isActiveHere || result,
        'md:items-stretch': isActiveHere,
      }"
    >
      <ul class="grid grid-cols-1">
        <ExamCard
          class="hover:translate-y-0!"
          :exam="exam"
          :effect="cardEffect"
          :floating-text="floatingText"
          :compact="isActiveHere || result !== null"
        >
          <template v-if="!isActiveHere" #menu>
            <ExamMenu :exam="exam" @updated="onUpdated" @deleted="onDeleted" />
          </template>
        </ExamCard>
      </ul>

      <div
        class="space-y-6"
        :class="{ 'max-md:sticky max-md:bottom-2 max-md:z-10': isActiveHere }"
      >
        <div v-if="result" class="card anim-pop space-y-3 text-center">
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

        <div v-else-if="exam.passed" class="card anim-pop space-y-3 text-center">
          <h2 class="font-titolo text-4xl text-oro">Mostro sconfitto!</h2>
          <p v-if="newBadges > 0">
            Hai sbloccato un nuovo badge!
            <RouterLink to="/profilo" class="text-menta underline">Guardalo nel profilo</RouterLink>
          </p>
          <button class="cursor-pointer text-menta underline" :disabled="isBusy" @click="undo">Ho sbagliato, annulla</button>
        </div>

        <p v-else-if="otherSession" class="card">
          Hai già una sessione in corso su un altro esame.
          <RouterLink :to="`/studio/${otherSession.exam_id}`" class="text-menta underline">
            {{ sessionStore.paused ? 'Riprendila' : 'Apri timer' }}
          </RouterLink>
        </p>

        <form v-else-if="!isActiveHere" class="card space-y-4" @submit.prevent="start">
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
          <button class="btn w-full" :disabled="isBusy">Inizia a studiare</button>
        </form>

        <div v-else class="card space-y-4 p-4 text-center max-md:space-y-3 max-md:text-xl/6 md:h-full">
          <div class="flex items-center justify-between gap-4 md:h-(--arena) md:flex-col md:justify-end md:gap-2">
            <p class="font-titolo text-3xl text-oro md:text-4xl">
              {{ sessionStore.phaseLabel }}
            </p>
            <p
              class="font-titolo text-7xl/none tabular-nums md:-mb-1.5 md:text-9xl/none"
              :class="{ 'opacity-60': sessionStore.paused }"
              role="timer"
            >
              {{ sessionStore.clock }}
            </p>
          </div>
          <div class="flex justify-center gap-4 md:flex-wrap">
            <button
              v-if="sessionStore.planned"
              class="btn flex items-center justify-center"
              :disabled="isBusy"
              :aria-label="sessionStore.paused ? 'Riprendi' : 'Metti in pausa'"
              :title="sessionStore.paused ? 'Riprendi' : 'Metti in pausa'"
              @click="sessionStore.togglePause"
            >
              <svg viewBox="0 0 7 7" class="size-7" fill="currentColor" shape-rendering="crispEdges" aria-hidden="true">
                <path v-if="sessionStore.paused" d="M2 0h1v7H2zM3 1h1v5H3zM4 2h1v3H4zM5 3h1v1H5z" />
                <path v-else d="M1 0h2v7H1zM4 0h2v7H4z" />
              </svg>
            </button>
            <button class="btn max-md:flex-1 max-md:px-2 max-md:text-2xl" :disabled="isBusy" @click="requestEnd">Termina sessione</button>
          </div>
          <p v-if="sessionStore.paused">Il tempo in cui il timer è fermo non conta come studio.</p>
          <p v-if="sessionStore.tooShort" :class="{ 'max-md:hidden': sessionStore.paused }">Prima di {{ GAME.STUDIO.min }} minuti la sessione non conta.</p>
          <p v-if="!sessionStore.planned">Hai avviato questa sessione da un altro browser: terminala quando hai finito.</p>
        </div>

        <PassExamForm v-if="!exam.passed && !isActiveHere" :exam-id="examId" @passed="onPassed" />
      </div>

      <dialog
        ref="endDialog"
        class="card m-auto w-[calc(100%-2rem)] max-w-md space-y-4 text-carta backdrop:bg-notte/80"
      >
        <h2 class="font-titolo text-3xl text-oro">Terminare la sessione?</h2>
        <p v-if="sessionStore.tooShort">
          Non hai ancora raggiunto {{ GAME.STUDIO.min }} minuti di studio: la sessione verrà interrotta e non conterà.
        </p>
        <p v-else-if="sessionStore.phase === 'studio'">
          Il tempo di studio non è ancora finito. Vuoi davvero terminare la sessione ora?
        </p>
        <p v-else-if="sessionStore.phase === 'pausa'">
          Il tempo di pausa non è ancora finito. Vuoi davvero terminare la sessione ora?
        </p>
        <p v-else>
          Vuoi davvero terminare la sessione ora?
        </p>
        <div class="flex flex-wrap items-center gap-6">
          <button type="button" class="btn" :disabled="isBusy" @click="confirmEnd">Sì, termina</button>
          <button type="button" class="cursor-pointer underline" :disabled="isBusy" @click="endDialog.close()">Annulla</button>
        </div>
      </dialog>
    </div>

    <p v-if="shownError" class="error">{{ shownError }}</p>
  </div>
</template>
