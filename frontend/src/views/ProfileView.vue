<script setup>
import { ref, computed, onMounted } from 'vue'
import * as profileApi from '../api/profile'
import { GAME } from '../game/config'
import { durationOptions, toISODate, visibleStreak } from '../game/rules'

const profile = ref(null)
const badges = ref([])
const minutesPerHp = ref(GAME.MINUTES_PER_HP)
const loading = ref(true)
const error = ref('')
const saving = ref(false)
const saved = ref(false)
const saveError = ref('')

const streak = computed(() =>
  visibleStreak({
    current_streak: profile.value.current_streak,
    last_study_date: profile.value.last_study_at ? toISODate(new Date(profile.value.last_study_at)) : null,
  }),
)

const formatDate = (iso) =>
  new Date(iso).toLocaleDateString('it-IT', { day: 'numeric', month: 'long', year: 'numeric' })

onMounted(async () => {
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
        <h2 class="font-titolo text-3xl text-oro">Badge</h2>
        <ul class="grid grid-cols-1 gap-6 sm:grid-cols-2">
          <li
            v-for="badge in badges"
            :key="badge.code"
            class="card space-y-1"
            :class="badge.unlocked ? 'border-oro' : 'opacity-60'"
          >
            <p class="font-titolo text-3xl" :class="badge.unlocked ? 'text-oro' : ''">{{ badge.name }}</p>
            <p>{{ badge.description }}</p>
            <p v-if="badge.unlocked" class="text-menta">Sbloccato il {{ formatDate(badge.earned_at) }}</p>
            <p v-else>Ancora da sbloccare</p>
          </li>
        </ul>
      </section>

      <form class="card space-y-4" @submit.prevent="save">
        <h2 class="font-titolo text-3xl text-oro">Impostazioni</h2>
        <div class="w-40">
          <label class="label" for="minuti">Minuti per 1 HP</label>
          <select id="minuti" v-model="minutesPerHp" class="input">
            <option v-for="m in durationOptions(GAME.MINUTI_PER_HP)" :key="m" :value="m">{{ m }} min</option>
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
    </template>
  </div>
</template>