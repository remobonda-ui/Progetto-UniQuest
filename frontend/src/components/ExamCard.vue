<script setup>
import { computed } from 'vue'
import { hpPercent } from '../game/rules'
import MonsterSprite from './MonsterSprite.vue'

const props = defineProps({
  exam: { type: Object, required: true },
})

const monster = computed(() => props.exam.monster_state)

const sprites = [
  'zombie',
  'cthulhu',
  'folletto-cappellone',
  'mostro-paludi',
  'scheletro-pirata',
  'slime-occhi',
  'tung-sahur',
]
</script>

<template>
    <li class="card relative flex flex-col items-center gap-2 text-center">
    <div v-if="$slots.menu" class="absolute top-1 right-1">
      <slot name="menu" />
    </div>
    <MonsterSprite
      :sprite="exam.sprite ?? sprites[exam.id % sprites.length]"
      :palette="exam.palette"
      :alt="`Mostro di ${exam.name}`"
    />
    <h2 class="mt-auto max-w-full font-titolo text-3xl break-words text-oro">{{ exam.name }}</h2>
    <p>{{ exam.cfu }} CFU · {{ monster.status }}</p>
    <div class="h-6 w-full border-4 border-carta bg-notte">
      <div
        class="h-full"
        :class="monster.status === 'vivo' ? 'bg-menta' : 'bg-corallo'"
        :style="{ width: `${hpPercent(monster)}%` }"
      />
    </div>
    <p>{{ monster.current_hp }} / {{ monster.max_hp }} HP</p>
    <p v-if="exam.passed" class="text-oro">Voto: {{ exam.grade }}{{ exam.honors ? ' e lode' : '' }}</p>
    <slot />
  </li>
</template>