<script setup>
import { ref, computed, watch, onMounted } from 'vue'
import { RouterLink } from 'vue-router'
import { useAuthStore } from '../stores/auth'
import { useSessionStore } from '../stores/session'
import * as examsApi from '../api/exams'
import * as storedExamsApi from '../api/storedExams'
import * as profileApi from '../api/profile'
import { GAME } from '../game/config'
import { toISODate, visibleStreak } from '../game/rules'
import ExamCard from '../components/ExamCard.vue'
import ExamMenu from '../components/ExamMenu.vue'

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

const streak = computed(() => {
  if (!profile.value) return null
  return visibleStreak({
    current_streak: profile.value.current_streak,
    last_study_date: profile.value.last_study_at ? toISODate(new Date(profile.value.last_study_at)) : null,
  })
})

const activeExam = computed(() => exams.value.find((exam) => exam.id === sessionStore.active?.exam_id))

function cardButtonLabel(exam) {
  if (exam.id === activeExam.value?.id) return sessionStore.paused ? 'Riprendi' : 'Apri timer'
  return activeExam.value ? 'Vedi' : 'Studia'
}

const toFace = computed(() => exams.value.filter((exam) => !exam.passed))
const defeated = computed(() => exams.value.filter((exam) => exam.passed))

const suggestions = computed(() => {
  const taken = new Set(exams.value.map((exam) => exam.name.toLowerCase()))
  return catalog.value.filter((stored) => !taken.has(stored.name.toLowerCase()))
})

watch(name, (value) => {
  const match = catalog.value.find((stored) => stored.name.toLowerCase() === value.trim().toLowerCase())
  if (match) cfu.value = match.cfu
})

function loadProfile() {
  profileApi.get().then(
    (loaded) => (profile.value = loaded),
    () => {},
  )
}

watch(
  () => sessionStore.active,
  (current, previous) => {
    if (!previous || current || !auth.isLoggedIn) return
    loadProfile()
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
  loadProfile()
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
    <div class="flex flex-wrap items-baseline justify-between gap-x-6 gap-y-2">
      <h1 class="min-w-0 font-titolo text-4xl break-words text-oro">Ciao, {{ auth.user?.username }}!</h1>
      <RouterLink v-if="streak !== null" to="/profilo" class="hover:text-menta hover:underline">
        <span class="font-titolo text-4xl text-oro">{{ streak }}</span>
        {{ streak === 1 ? 'giorno' : 'giorni' }} di streak
      </RouterLink>
    </div>

    <form class="card flex flex-wrap items-end gap-4" @submit.prevent="submit">
      <div class="min-w-48 flex-1">
        <label class="label" for="name">Nuovo esame</label>
        <input id="name" v-model="name" class="input" list="catalogo" required maxlength="100" autocomplete="off" />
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
        <h2 class="font-titolo text-3xl text-oro">Mostri da affrontare</h2>
        <p v-if="toFace.length === 0">Hai sconfitto tutti i mostri: aggiungi un nuovo esame.</p>
        <TransitionGroup v-else tag="ul" name="card-list" class="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3">
          <ExamCard v-for="exam in toFace" :key="exam.id" :exam="exam">
            <template #menu>
              <ExamMenu :exam="exam" @updated="onUpdated" @deleted="onDeleted" />
            </template>
            <RouterLink :to="`/studio/${exam.id}`" class="btn mt-2">
              {{ cardButtonLabel(exam) }}
            </RouterLink>
          </ExamCard>
        </TransitionGroup>
      </section>

      <section v-if="defeated.length > 0" class="space-y-4">
        <h2 class="font-titolo text-3xl text-oro">Mostri sconfitti</h2>
        <TransitionGroup tag="ul" name="card-list" class="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3">
          <ExamCard v-for="exam in defeated" :key="exam.id" :exam="exam">
            <template #menu>
              <ExamMenu :exam="exam" @updated="onUpdated" @deleted="onDeleted" />
            </template>
          </ExamCard>
        </TransitionGroup>
      </section>
    </template>
  </div>
</template>
