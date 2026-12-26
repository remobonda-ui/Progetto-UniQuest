<script setup>
import { ref } from 'vue'
import { RouterLink, useRouter } from 'vue-router'
import { useAuthStore } from '../stores/auth'
import SunsetBackground from '../components/SunsetBackground.vue'

const auth = useAuthStore()
const router = useRouter()

const email = ref('')
const password = ref('')
const error = ref('')
const loading = ref(false)

async function submit() {
  error.value = ''
  loading.value = true
  try {
    await auth.login(email.value, password.value)
    router.push('/')
  } catch (e) {
    error.value = e.status === 0 || e.status >= 500
      ? 'Server non raggiungibile, riprova più tardi.'
      : 'Email o password non corretti.'
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <SunsetBackground />
  <img src="/titolo.svg" alt="UniQuest" class="mx-auto mb-6 w-69 sm:w-92" />
  <div class="card mx-auto max-w-md">
    <h1 class="mb-6 font-titolo text-4xl text-oro">Accedi</h1>
    <p v-if="auth.expired" class="mb-4">Non sei più collegato: accedi di nuovo.</p>
    <form class="space-y-4" @submit.prevent="submit">
      <div>
        <label class="label" for="email">Email</label>
        <input id="email" v-model="email" type="email" class="input" required autocomplete="email" />
      </div>
      <div>
        <label class="label" for="password">Password</label>
        <input id="password" v-model="password" type="password" class="input" required autocomplete="current-password" />
      </div>
      <p v-if="error" class="error">{{ error }}</p>
      <button class="btn w-full" :disabled="loading">{{ loading ? 'Accesso…' : 'Accedi' }}</button>
    </form>
    <p class="mt-4 text-center">
      Non hai un account?
      <RouterLink to="/registrati" class="text-menta hover:underline">Registrati</RouterLink>
    </p>
  </div>
</template>
