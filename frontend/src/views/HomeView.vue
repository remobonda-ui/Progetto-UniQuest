<script setup>
import { ref, computed, watch, onMounted } from 'vue'
import { RouterLink } from 'vue-router'
import { useAuthStore } from '../stores/auth'
import * as examsApi from '../api/exams'
import * as storedExamsApi from '../api/storedExams'
import * as sessionsApi from '../api/sessions'
import { GAME } from '../game/config'
import ExamCard from '../components/ExamCard.vue'
import ExamMenu from '../components/ExamMenu.vue'

const auth = useAuthStore()

const exams = ref([])
const loading = ref(true)
const loadError = ref('')

const name = ref('')
const cfu = ref(6)
const error = ref('')
const fieldErrors = ref({})
const saving = ref(false)
const catalog = ref([])
const activeSession = ref(null)

const activeExam = computed(() => exams.value.find((exam) => exam.id === activeSession.value?.exam_id))

const sortedExams = computed(() => [...exams.value].sort((a, b) => a.passed - b.passed))

const suggestions = computed(() => {
  const taken = new Set(exams.value.map((exam) => exam.name.toLowerCase()))
  return catalog.value.filter((stored) => !taken.has(stored.name.toLowerCase()))
})

watch(name, (value) => {
  const match = catalog.value.find((stored) => stored.name.toLowerCase() === value.trim().toLowerCase())
  if (match) cfu.value = match.cfu
})

onMounted(async () => {
  storedExamsApi.list().then(
    (list) => (catalog.value = list),
    () => {},
  )
  sessionsApi.active().then(
    (found) => (activeSession.value = found),
    () => {},
  )
  try {
    exams.value = await examsApi.list()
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
}

function onDeleted(id) {
  exams.value = exams.value.filter((exam) => exam.id !== id)
}
</script>

<template>
  <div class="space-y-8">
    <h1 class="font-titolo text-4xl text-oro">Ciao, {{ auth.user?.username }}!</h1>

    <RouterLink
      v-if="activeExam"
      :to="`/studio/${activeExam.id}`"
      class="card flex flex-wrap items-center gap-x-4 gap-y-2 hover:border-menta"
    >
      <span class="size-4 bg-menta motion-safe:animate-pulse" aria-hidden="true" />
      <span class="min-w-0 flex-1 basis-56 break-words">
        Stai combattendo contro <span class="text-oro">{{ activeExam.name }}</span>
      </span>
      <span class="text-menta">Torna al timer →</span>
    </RouterLink>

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
    <ul v-else class="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3">
      <ExamCard v-for="exam in sortedExams" :key="exam.id" :exam="exam">
        <template #menu>
          <ExamMenu :exam="exam" @updated="onUpdated" @deleted="onDeleted" />
        </template>
        <RouterLink v-if="!exam.passed" :to="`/studio/${exam.id}`" class="btn mt-2">
          {{ exam.id === activeExam?.id ? 'Riprendi' : 'Studia' }}
        </RouterLink>
      </ExamCard>
    </ul>
  </div>
</template>