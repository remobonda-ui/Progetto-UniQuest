<script setup>
import { useAuthStore } from '../stores/auth'
const auth = useAuthStore()
</script>

<template>
  <div class="card">
    <h1 class="text-2xl font-bold">Ciao, {{ auth.user.username }}!</h1>
    <p class="mt-2 text-slate-600">Qui arriveranno i tuoi mostri (fase 3).</p>
  </div>
</template>