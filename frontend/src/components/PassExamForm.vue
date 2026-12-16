<script setup>
import { ref } from 'vue'
import * as examsApi from '../api/exams'
import { GAME } from '../game/config'

const props = defineProps({
  examId: { type: Number, required: true },
})

const emit = defineEmits(['passed'])

const grades = Array.from({ length: GAME.VOTO.max - GAME.VOTO.min + 1 }, (_, i) => GAME.VOTO.min + i)

const grade = ref(null)
const honors = ref(false)
const busy = ref(false)
const error = ref('')

async function submit() {
  error.value = ''
  busy.value = true
  try {
    const updated = await examsApi.update(props.examId, {
      passed: true,
      grade: grade.value,
      honors: grade.value === GAME.VOTO.max && honors.value,
    })
    emit('passed', updated)
  } catch (e) {
    error.value = e.message
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <form class="card space-y-4" @submit.prevent="submit">
    <h2 class="font-titolo text-3xl text-oro">Hai passato l'esame?</h2>
    <div class="flex flex-wrap items-center gap-6">
      <div class="w-32">
        <label class="label" for="voto">Voto</label>
        <select id="voto" v-model="grade" class="input">
          <option :value="null" disabled>—</option>
          <option v-for="v in grades" :key="v" :value="v">{{ v }}</option>
        </select>
      </div>
      <label v-if="grade === GAME.VOTO.max" class="mt-7 flex items-center gap-3">
        <input
          v-model="honors"
          type="checkbox"
          class="size-6 shrink-0 cursor-pointer appearance-none border-4 border-carta bg-notte checked:bg-menta focus-visible:outline-4 focus-visible:outline-menta"
        />
        Lode
      </label>
    </div>
    <button class="btn w-full" :disabled="busy || grade === null">Sconfiggi il mostro</button>
    <p v-if="error" class="error">{{ error }}</p>
  </form>
</template>