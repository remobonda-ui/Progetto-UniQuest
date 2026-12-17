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
               <RouterLink to="/statistiche" class="ml-auto flex items-center gap-2 hover:text-menta hover:underline">
          <svg viewBox="0 0 8 8" class="size-5" fill="currentColor" shape-rendering="crispEdges" aria-hidden="true">
            <path d="M0 5h2v3H0zM3 2h2v6H3zM6 0h2v8H6z" />
          </svg>
          <span class="sr-only sm:not-sr-only">Statistiche</span>
        </RouterLink>
        <RouterLink to="/profilo" class="min-w-0 truncate hover:text-menta hover:underline">{{ auth.user.username }}</RouterLink>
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