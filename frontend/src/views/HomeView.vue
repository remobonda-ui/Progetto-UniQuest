<script setup>
import { onMounted, ref } from 'vue'

const status = ref('...')

onMounted(async () => {
  const res = await fetch('/api/health')
  status.value = (await res.json()).status
})
</script>

<template>
  <h1>UniQuest</h1>
  <p>Backend: {{ status }}</p>
</template>
