<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import * as profileApi from '../api/profile'
import * as examsApi from '../api/exams'
import { useAuthStore } from '../stores/auth'
import { GAME } from '../game/config'
import { durationOptions, toISODate, visibleStreak } from '../game/rules'

const router = useRouter()
const auth = useAuthStore()

const profile = ref(null)
const badges = ref([])
const minutesPerHp = ref(GAME.MINUTES_PER_HP)
const loading = ref(true)
const error = ref('')
const saving = ref(false)
const saved = ref(false)
const saveError = ref('')
const averages = ref(null)
const averagesError = ref(false)
const deleteDialog = ref(null)
const deleting = ref(false)
const deleteError = ref('')

const streak = computed(() =>
  visibleStreak({
    current_streak: profile.value.current_streak,
    last_study_date: profile.value.last_study_at ? toISODate(new Date(profile.value.last_study_at)) : null,
  }),
)

const minutesPerHpOptions = computed(() => {
  const options = durationOptions(GAME.MINUTI_PER_HP)
  const current = profile.value?.minutes_per_hp
  if (current && !options.includes(current)) {
    options.push(current)
    options.sort((a, b) => a - b)
  }
  return options
})

const formatDate = (iso) =>
  new Date(iso).toLocaleDateString('it-IT', { timeZone: 'Europe/Rome', day: 'numeric', month: 'long', year: 'numeric' })

const formatAverage = (value) =>
  value === null ? '—' : value.toLocaleString('it-IT', { minimumFractionDigits: 2, maximumFractionDigits: 2 })

onMounted(async () => {
  examsApi.averages().then(
    (loaded) => (averages.value = loaded),
    () => (averagesError.value = true),
  )
  try {
    const [loadedProfile, loadedBadges] = await Promise.all([profileApi.get(), profileApi.badges()])
    profile.value = loadedProfile
    badges.value = loadedBadges
    minutesPerHp.value = loadedProfile.minutes_per_hp
  } catch (e) {
    error.value = e.message
  } finally {
    loading.value = false
  }
})

async function save() {
  saveError.value = ''
  saved.value = false
  saving.value = true
  try {
    profile.value = await profileApi.updateSettings(minutesPerHp.value)
    saved.value = true
  } catch (e) {
    saveError.value = e.message
  } finally {
    saving.value = false
  }
}

function openDeleteDialog() {
  deleteError.value = ''
  deleteDialog.value.showModal()
}

async function deleteAccount() {
  deleteError.value = ''
  deleting.value = true
  try {
    await auth.deleteAccount()
    for (let i = localStorage.length - 1; i >= 0; i--) {
      const key = localStorage.key(i)
      if (key?.startsWith('uniquest-sessione-')) localStorage.removeItem(key)
    }
    deleteDialog.value.close()
    router.push('/login')
  } catch (e) {
    deleteError.value = e.message
  } finally {
    deleting.value = false
  }
}
</script>

<template>
  <div class="space-y-8">
    <p v-if="loading">Caricamento…</p>
    <p v-else-if="error" class="error">{{ error }}</p>

    <template v-else>
      <h1 class="font-titolo text-4xl break-words text-oro">Profilo di {{ profile.username }}</h1>

      <ul class="grid grid-cols-1 gap-6 sm:grid-cols-3">
        <li class="card text-center">
          <p class="font-titolo text-6xl text-oro">{{ streak }}</p>
          <p>{{ streak === 1 ? 'giorno' : 'giorni' }} di streak</p>
        </li>
        <li class="card text-center">
          <p class="font-titolo text-6xl text-oro">{{ profile.best_streak }}</p>
          <p>{{ profile.best_streak === 1 ? 'giorno' : 'giorni' }} di record</p>
        </li>
        <li class="card text-center">
          <p class="font-titolo text-6xl text-oro">{{ profile.passed_exams }} / {{ profile.total_exams }}</p>
          <p>esami superati</p>
        </li>
      </ul>

      <p v-if="profile.last_study_at">Ultimo studio: {{ formatDate(profile.last_study_at) }}</p>
      <p v-else>Non hai ancora completato una sessione di studio.</p>

      <section class="space-y-4">
        <h2 class="font-titolo text-3xl text-oro">Libretto</h2>
        <p v-if="averagesError" class="error">Non riesco a caricare le medie.</p>
        <template v-else-if="averages">
          <ul class="grid grid-cols-2 gap-6 lg:grid-cols-4">
            <li class="card text-center">
              <p class="font-titolo text-5xl text-oro">{{ formatAverage(averages.weighted_average) }}</p>
              <p>media ponderata</p>
            </li>
            <li class="card text-center">
              <p class="font-titolo text-5xl text-oro">{{ formatAverage(averages.arithmetic_average) }}</p>
              <p>media aritmetica</p>
            </li>
            <li class="card text-center">
              <p class="font-titolo text-5xl text-oro">{{ averages.earned_cfu }}</p>
              <p>CFU ottenuti</p>
            </li>
            <li class="card text-center">
              <p class="font-titolo text-5xl text-oro">{{ averages.honors_count }}</p>
              <p>{{ averages.honors_count === 1 ? 'lode' : 'lodi' }}</p>
            </li>
          </ul>
          <p v-if="averages.passed_exams_count === 0">Supera il primo esame per vedere le tue medie.</p>
        </template>
      </section>

      <section class="space-y-4">
        <h2 class="font-titolo text-3xl text-oro">Badge</h2>
        <ul class="grid grid-cols-1 gap-6 sm:grid-cols-2">
          <li
            v-for="badge in badges"
            :key="badge.code"
            class="card space-y-1 transition-transform duration-150"
            :class="badge.unlocked ? 'anim-shine border-oro hover:-translate-y-0.5' : 'opacity-60'"
          >
            <p class="font-titolo text-3xl" :class="badge.unlocked ? 'text-oro' : ''">{{ badge.name }}</p>
            <p>{{ badge.description }}</p>
            <p v-if="badge.unlocked" class="text-menta">Sbloccato il {{ formatDate(badge.earned_at) }}</p>
            <p v-else>Ancora da sbloccare</p>
          </li>
        </ul>
      </section>

      <section class="card space-y-6">
        <form class="space-y-4" @submit.prevent="save">
          <h2 class="font-titolo text-3xl text-oro">Impostazioni</h2>
          <div class="w-40">
            <label class="label" for="minuti">Minuti per 1 HP</label>
            <select id="minuti" v-model="minutesPerHp" class="input">
              <option v-for="m in minutesPerHpOptions" :key="m" :value="m">{{ m }} min</option>
            </select>
          </div>
          <p>
            Ogni {{ minutesPerHp }} minuti di studio tolgono 1 HP a un mostro.
            Vale anche per i minuti che hai già studiato.
          </p>
          <button class="btn" :disabled="saving || minutesPerHp === profile.minutes_per_hp">Salva</button>
          <p v-if="saved && minutesPerHp === profile.minutes_per_hp" class="text-menta">Salvato!</p>
          <p v-if="saveError" class="error">{{ saveError }}</p>
        </form>

        <div class="space-y-3 border-t-4 border-prugna pt-4">
          <p>Vuoi lasciare UniQuest? Tutti i tuoi dati verranno eliminati definitivamente.</p>
          <button type="button" class="btn" @click="openDeleteDialog">Elimina account</button>
        </div>
      </section>

      <dialog
        ref="deleteDialog"
        class="card m-auto w-[calc(100%-2rem)] max-w-md space-y-4 text-carta backdrop:bg-notte/80"
      >
        <h2 class="font-titolo text-3xl text-oro">Eliminare il tuo account?</h2>
        <p>Perderai per sempre tutti gli esami, le sessioni di studio e i badge.</p>
        <p v-if="deleteError" class="error">{{ deleteError }}</p>
        <div class="flex flex-wrap items-center gap-6">
          <button type="button" class="btn" :disabled="deleting" @click="deleteAccount">Sì, elimina</button>
          <button type="button" class="cursor-pointer underline" :disabled="deleting" @click="deleteDialog.close()">Annulla</button>
        </div>
      </dialog>
    </template>
  </div>
</template>