<script setup>
import { ref, computed } from 'vue'
import { RouterLink, useRouter } from 'vue-router'
import { useAuthStore } from '../stores/auth'

const auth = useAuthStore()
const router = useRouter()

const username = ref('')
const email = ref('')
const password = ref('')
const privacy = ref(false)
const error = ref('')
const fieldErrors = ref({})
const loading = ref(false)

// RF-1.3 e RF-1.4 (stessa regola del backend: speciale = né lettera né cifra)
const passwordOk = computed(() => ({
  lunghezza: password.value.length >= 8,
  speciale: /[^\p{L}\p{N}]/u.test(password.value),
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
    // 409 (RF-1.2): "Indirizzo e-mail già registrato" / "Username già in uso"
    // 422: errori per campo, mostrati sotto ogni input
    error.value = e.message
    fieldErrors.value = e.fieldErrors
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="card mx-auto max-w-sm">
    <h1 class="mb-6 text-2xl font-bold">Crea un account</h1>
    <form class="space-y-4" @submit.prevent="submit">
      <div>
        <label class="label" for="username">Nome</label>
        <input id="username" v-model="username" class="input" required maxlength="50" autocomplete="nickname" />
        <p v-if="fieldErrors.username" class="mt-1 text-sm text-red-700">{{ fieldErrors.username }}</p>
      </div>
      <div>
        <label class="label" for="email">Email</label>
        <input id="email" v-model="email" type="email" class="input" required autocomplete="email" />
        <p v-if="fieldErrors.email" class="mt-1 text-sm text-red-700">{{ fieldErrors.email }}</p>
      </div>
      <div>
        <label class="label" for="password">Password</label>
        <input id="password" v-model="password" type="password" class="input" required autocomplete="new-password" />
        <ul class="mt-2 space-y-1 text-sm">
          <li :class="passwordOk.lunghezza ? 'text-green-700' : 'text-slate-600'">
            {{ passwordOk.lunghezza ? '✓' : '•' }} Almeno 8 caratteri
          </li>
          <li :class="passwordOk.speciale ? 'text-green-700' : 'text-slate-600'">
            {{ passwordOk.speciale ? '✓' : '•' }} Almeno un carattere speciale
          </li>
        </ul>
        <p v-if="fieldErrors.password" class="mt-1 text-sm text-red-700">{{ fieldErrors.password }}</p>
      </div>
      <!-- RF-1.5 -->
      <label class="flex items-start gap-2 text-sm text-slate-700">
        <input v-model="privacy" type="checkbox" class="mt-1" />
        <span>Ho letto e accetto
          <RouterLink to="/privacy" class="text-indigo-700 underline">l'informativa sulla privacy</RouterLink>
        </span>
      </label>
      <p v-if="error" class="error">{{ error }}</p>
      <button class="btn w-full" :disabled="!canSubmit || loading">
        {{ loading ? 'Registrazione…' : 'Registrati' }}
      </button>
    </form>
    <p class="mt-4 text-center text-sm text-slate-600">
      Hai già un account?
      <RouterLink to="/login" class="font-medium text-indigo-700 hover:underline">Accedi</RouterLink>
    </p>
  </div>
</template>