<script setup>
import { useAuthStore } from '../stores/auth'
const auth = useAuthStore()
</script>

<template>
  <div class="card">
    <h1 class="font-titolo text-4xl text-oro">Ciao, {{ auth.user.username }}!</h1>
    <p class="mt-2">Qui arriveranno i tuoi mostri (fase 3).</p>
  </div>
</template>