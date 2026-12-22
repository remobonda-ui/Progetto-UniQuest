<script setup>
import { computed } from 'vue'
import { hpPercent } from '../game/rules'
import MonsterSprite from './MonsterSprite.vue'

const props = defineProps({
  exam: { type: Object, required: true },
  effect: { type: String, default: '' },
  floatingText: { type: String, default: '' },
})

const monster = computed(() => props.exam.monster_state)

const sprites = [
  'cthulhu',
  'cthulhu_bloodborne',
  'cthulhu_cyberpunk',
  'cthulhu_gameboy',
  'cthulhu_gargoyle',
  'cthulhu_oceano',
  'mostro palude',
  'mostro_palude_gameboy',
  'palude_blue',
  'palude_corallo',
  'palude_grimer',
  'palude_zora',
  'pisello magico',
  'pisello_caramella',
  'pisello_ghiaccio',
  'pisello_magico_gameboy',
  'pisello_mago_nero',
  'pisello_mario',
  'scheletro pirata',
  'scheletro sans',
  'scheletro_pirata_blu',
  'scheletro_pirata_gameboy',
  'scheletro_pirata_sepia',
  'scheletro_pirata_verde',
  'slime occhi',
  'slime_blu',
  'slime_metal',
  'slime_occhi_gameboy',
  'slime_occhi_oceano',
  'slime_oro',
  'triple t dk',
  'triple t',
  'triple_t_gameboy',
  'zombie',
  'zombie_cono',
  'zombie_gameboy',
  'zombie_halloween',
  'zombie_mezzanotte',
  'zombie_radioattivo',
]

function randomSprite(id) {
  let h = Math.imul(id ^ 0x9e3779b9, 0x85ebca6b)
  h = Math.imul(h ^ (h >>> 13), 0xc2b2ae35)
  return sprites[((h ^ (h >>> 16)) >>> 0) % sprites.length]
}

const sprite = computed(() => {
  const name = props.exam.sprite ?? randomSprite(props.exam.id)
  return monster.value.status === 'sconfitto' ? `sconfitti/${name}` : name
})
</script>

<template>
    <li
      class="card relative flex flex-col items-center gap-2 text-center transition-transform duration-150 hover:-translate-y-0.5"
      :class="{ 'anim-hit': effect === 'hit', 'anim-victory': effect === 'victory' }"
    >
    <p
      v-if="floatingText"
      class="anim-float-up pointer-events-none absolute top-4 left-1/2 z-20 font-titolo text-4xl whitespace-nowrap text-oro drop-shadow-[0_2px_0_#1f1226]"
    >
      {{ floatingText }}
    </p>
    <div v-if="$slots.menu" class="absolute top-1 right-1">
      <slot name="menu" />
    </div>
    <div class="flex flex-1 flex-col items-center justify-end">
      <MonsterSprite
        :sprite="sprite"
        :palette="exam.palette"
        :alt="`Mostro di ${exam.name}`"
        :class="{ 'anim-bob': monster.status !== 'sconfitto' }"
      />
      <div class="-mt-1 h-2 w-3/4 rounded-[50%] bg-black/40" />
    </div>
    <h2 class="max-w-full font-titolo text-3xl break-words text-oro">{{ exam.name }}</h2>
    <p>{{ exam.cfu }} CFU · {{ monster.status }}</p>
    <div class="h-6 w-full border-4 border-carta bg-notte">
      <div
        class="h-full transition-[width] duration-700 ease-out"
        :class="monster.status === 'vivo' ? 'bg-menta' : 'bg-corallo'"
        :style="{ width: `${hpPercent(monster)}%` }"
      />
    </div>
    <p>{{ monster.current_hp }} / {{ monster.max_hp }} HP</p>
    <p v-if="exam.passed" class="text-oro">Voto: {{ exam.grade }}{{ exam.honors ? ' e lode' : '' }}</p>
    <slot />
  </li>
</template>