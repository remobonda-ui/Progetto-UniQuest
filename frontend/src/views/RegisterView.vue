<script setup>
import { ref, computed } from 'vue'
import { RouterLink, useRouter } from 'vue-router'
import { useAuthStore } from '../stores/auth'
import SunsetBackground from '../components/SunsetBackground.vue'

const auth = useAuthStore()
const router = useRouter()

const username = ref('')
const email = ref('')
const password = ref('')
const privacy = ref(false)
const error = ref('')
const fieldErrors = ref({})
const loading = ref(false)

const passwordOk = computed(() => ({
  lunghezza: password.value.length >= 8,
  speciale: /[^\p{L}\p{N}\s]/u.test(password.value),
}))
const canSubmit = computed(() =>
  username.value.trim() && passwordOk.value.lunghezza && passwordOk.value.speciale && privacy.value,
)

async function submit() {
  if (!canSubmit.value) return
  error.value = ''
  fieldErrors.value = {}
  loading.value = true
  try {
    await auth.register(username.value.trim(), email.value, password.value)
    router.push('/')
  } catch (e) {
    error.value = e.message
    fieldErrors.value = e.fieldErrors
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <SunsetBackground />
  <img src="/titolo.svg" alt="UniQuest" class="mx-auto mb-6 w-69 sm:w-92" />
  <div class="card mx-auto max-w-md">
    <h1 class="mb-6 font-titolo text-4xl text-oro">Crea un account</h1>
    <form class="space-y-4" @submit.prevent="submit">
      <div>
        <label class="label" for="username">Nome</label>
        <input id="username" v-model="username" class="input" required maxlength="50" autocomplete="nickname" />
        <p v-if="fieldErrors.username" class="mt-1 text-errore">{{ fieldErrors.username }}</p>
      </div>
      <div>
        <label class="label" for="email">Email</label>
        <input id="email" v-model="email" type="email" class="input" required autocomplete="email" />
        <p v-if="fieldErrors.email" class="mt-1 text-errore">{{ fieldErrors.email }}</p>
      </div>
      <div>
        <label class="label" for="password">Password</label>
        <input id="password" v-model="password" type="password" class="input" required autocomplete="new-password" />
        <ul class="mt-2 space-y-1">
          <li :class="passwordOk.lunghezza ? 'text-menta' : 'text-carta'">
            {{ passwordOk.lunghezza ? '✓' : '•' }} Almeno 8 caratteri
          </li>
          <li :class="passwordOk.speciale ? 'text-menta' : 'text-carta'">
            {{ passwordOk.speciale ? '✓' : '•' }} Almeno un carattere speciale
          </li>
        </ul>
        <p v-if="fieldErrors.password" class="mt-1 text-errore">{{ fieldErrors.password }}</p>
      </div>
      <label class="flex items-start gap-3">
        <input v-model="privacy" type="checkbox" class="mt-0.5 size-6 shrink-0 cursor-pointer appearance-none border-4 border-carta bg-notte checked:bg-menta focus-visible:outline-4 focus-visible:outline-menta" />
        <span>Ho letto e accetto
          <RouterLink to="/privacy" target="_blank" class="text-menta underline">l'informativa sulla privacy</RouterLink>
        </span>
      </label>
      <p v-if="error" class="error">{{ error }}</p>
      <button class="btn w-full" :disabled="!canSubmit || loading">
        {{ loading ? 'Registrazione…' : 'Registrati' }}
      </button>
    </form>
    <p class="mt-4 text-center">
      Hai già un account?
      <RouterLink to="/login" class="text-menta hover:underline">Accedi</RouterLink>
    </p>
  </div>
</template>
