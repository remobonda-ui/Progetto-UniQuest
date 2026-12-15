<script setup>
import { ref, onMounted } from 'vue'
import { RouterLink } from 'vue-router'
import { useAuthStore } from '../stores/auth'
import * as examsApi from '../api/exams'
import { GAME } from '../game/config'
import ExamCard from '../components/ExamCard.vue'

const auth = useAuthStore()

const exams = ref([])
const loading = ref(true)
const loadError = ref('')

const name = ref('')
const cfu = ref(6)
const error = ref('')
const fieldErrors = ref({})
const saving = ref(false)

onMounted(async () => {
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
</script>

<template>
  <div class="space-y-8">
    <h1 class="font-titolo text-4xl text-oro">Ciao, {{ auth.user?.username }}!</h1>

    <form class="card flex flex-wrap items-end gap-4" @submit.prevent="submit">
      <div class="min-w-48 flex-1">
        <label class="label" for="name">Nuovo esame</label>
        <input id="name" v-model="name" class="input" required maxlength="100" autocomplete="off" />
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
            <ExamCard v-for="exam in exams" :key="exam.id" :exam="exam">
        <RouterLink v-if="!exam.passed" :to="`/studio/${exam.id}`" class="btn mt-2">Studia</RouterLink>
      </ExamCard>
    </ul>
  </div>
</template>