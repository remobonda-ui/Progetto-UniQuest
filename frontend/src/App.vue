<script setup>
import { RouterView, RouterLink, useRouter } from 'vue-router'
import { useAuthStore } from './stores/auth'

const auth = useAuthStore()
const router = useRouter()

async function esci() {
  await auth.logout()
  router.push('/login')
}
</script>

<template>
  <div class="flex min-h-screen flex-col bg-slate-50 text-slate-900">
    <header v-if="auth.isLoggedIn" class="border-b border-slate-200 bg-white">
      <nav class="mx-auto flex max-w-5xl items-center gap-4 px-4 py-3">
        <RouterLink to="/" class="text-lg font-bold text-indigo-700">UniQuest</RouterLink>
        <span class="ml-auto text-sm text-slate-600">{{ auth.user.username }}</span>
        <button class="text-sm text-slate-700 hover:underline" @click="esci">Esci</button>
      </nav>
    </header>

    <main class="mx-auto w-full max-w-5xl flex-1 px-4 py-8">
      <RouterView />
    </main>

    <!-- RNF-7.3: informativa raggiungibile da ogni pagina -->
    <footer class="py-4 text-center text-sm text-slate-600">
      <RouterLink to="/privacy" class="hover:underline">Informativa privacy</RouterLink>
    </footer>
  </div>
</template>