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
  <div class="flex min-h-screen flex-col bg-notte font-testo text-2xl/7 text-carta">
    <header v-if="auth.isLoggedIn" class="border-b-4 border-carta bg-finestra">
      <nav class="mx-auto flex max-w-5xl items-center gap-4 px-4 py-3">
        <RouterLink to="/" class="font-titolo text-4xl text-oro">UniQuest</RouterLink>
        <RouterLink to="/profilo" class="ml-auto min-w-0 truncate hover:text-menta hover:underline">{{ auth.user.username }}</RouterLink>
        <button class="cursor-pointer hover:text-menta hover:underline" @click="esci">Esci</button>
      </nav>
    </header>

    <main class="mx-auto w-full max-w-5xl flex-1 px-4 py-8">
      <RouterView />
    </main>

    <footer class="py-4 text-center">
      <RouterLink to="/privacy" class="hover:text-menta hover:underline">Informativa privacy</RouterLink>
    </footer>
  </div>
</template>