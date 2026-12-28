<script setup>
import { computed } from 'vue'
import { hpPercent } from '../game/rules'
import MonsterSprite from './MonsterSprite.vue'

const props = defineProps({
  exam: { type: Object, required: true },
  effect: { type: String, default: '' },
  floatingText: { type: String, default: '' },
  fighting: { type: Boolean, default: false },
  compact: { type: Boolean, default: false },
})

const monster = computed(() => props.exam.monster_state)

const note = computed(() => {
  const { status, current_hp, max_hp } = monster.value
  if (props.fighting) return 'Sessione in corso.'
  if (status === 'indebolito') return "È allo stremo: ora tocca all'esame!"
  if (current_hp === max_hp) return 'Nessun colpo subito, per ora.'
  return `Gli hai tolto ${max_hp - current_hp} HP.`
})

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
    class="card relative flex flex-col gap-3 p-4 transition-transform duration-150 hover:-translate-y-0.5"
    :class="{
      'border-oro': exam.passed,
      'border-corallo': monster.status === 'indebolito',
      'anim-hit': effect === 'hit',
      'anim-victory': effect === 'victory',
      'max-md:gap-2': compact,
    }"
  >
    <p
      v-if="floatingText"
      class="anim-float-up pointer-events-none absolute top-8 left-1/2 z-20 font-titolo text-4xl whitespace-nowrap text-oro drop-shadow-[0_2px_0_#1f1226]"
    >
      {{ floatingText }}
    </p>

    <div v-if="$slots.menu" class="absolute top-7 right-7 z-10 border-4 border-carta bg-finestra">
      <slot name="menu" />
    </div>

    <div
      class="@container-size relative flex h-[var(--arena,16rem)] items-end justify-center overflow-hidden border-4 border-prugna bg-[#2a1530]"
    >
      <svg
        viewBox="0 0 80 40"
        preserveAspectRatio="xMidYMax slice"
        class="absolute inset-0 size-full"
        shape-rendering="crispEdges"
        aria-hidden="true"
      >
        <path fill="#fbe8c8" opacity="0.5" d="M8 6h1v1H8zM21 11h1v1h-1zM33 4h1v1h-1zM47 9h1v1h-1zM58 5h1v1h-1zM70 13h1v1h-1z" />
        <path
          fill="#3b1c3a"
          d="M0 40V26h4v-2h4v-2h6v2h4v2h5v2h5v-3h4v-3h4v-2h8v2h4v3h4v2h6v-2h4v-3h5v-2h6v2h4v2h3v16z"
        />
      </svg>

      <template v-if="exam.passed">
        <div class="relative flex flex-col items-center">
          <MonsterSprite
            class="max-h-[calc(100cqh-1.75rem)] object-contain object-bottom"
            :sprite="sprite"
            :palette="exam.palette"
            :alt="`Mostro di ${exam.name}, sconfitto`"
          />
          <div class="h-5 w-40 border-t-4 border-corallo bg-prugna" aria-hidden="true" />
        </div>
      </template>
      <template v-else>
        <div class="absolute inset-x-0 bottom-0 h-9 border-t-4 border-[#56852f] bg-[#3d6b4a]" aria-hidden="true" />
        <div class="relative mb-4 flex flex-col items-center">
          <MonsterSprite
            class="anim-bob max-h-[calc(100cqh-1.75rem)] object-contain object-bottom"
            :sprite="sprite"
            :palette="exam.palette"
            :alt="`Mostro di ${exam.name}`"
          />
          <div class="-mt-1 h-2 w-4/5 rounded-[50%] bg-finestra/60" aria-hidden="true" />
        </div>
        <span v-if="fighting" class="absolute top-2 left-2 bg-menta px-2 text-xl text-finestra">IN BATTAGLIA</span>
      </template>
    </div>

    <h2 class="font-titolo text-3xl break-words text-oro" :class="{ 'max-md:line-clamp-1': compact }">{{ exam.name }}</h2>

    <p class="flex flex-wrap items-center gap-3" :class="{ 'max-md:hidden': compact }">
      {{ exam.cfu }} CFU
      <span
        class="border-2 px-2 text-xl"
        :class="{
          'border-menta text-menta': monster.status === 'vivo',
          'border-errore text-errore': monster.status === 'indebolito',
          'border-oro text-oro': monster.status === 'sconfitto',
        }"
      >
        {{ monster.status }}
      </span>
    </p>

    <p v-if="exam.passed" class="bg-prugna py-1 text-center font-titolo text-4xl">
      <span class="sr-only">Voto:</span>
      {{ exam.grade }}{{ exam.honors ? ' e lode' : '' }}
    </p>
    <template v-else>
      <div class="flex items-center gap-3">
        <svg viewBox="0 0 7 6" class="h-[18px] w-[21px] shrink-0" shape-rendering="crispEdges" aria-hidden="true">
          <path fill="#e8655f" d="M1 0h2v1H1zM4 0h2v1H4zM0 1h7v2H0zM1 3h5v1H1zM2 4h3v1H2zM3 5h1v1H3z" />
        </svg>
        <div class="h-6 min-w-0 flex-1 border-4 border-carta bg-notte">
          <div
            class="h-full transition-[width] duration-700 ease-out"
            :class="
              monster.status === 'vivo'
                ? 'bg-[repeating-linear-gradient(90deg,#3fd0b6_0_10px,#2a9e8a_10px_12px)]'
                : 'bg-corallo'
            "
            :style="{ width: `${hpPercent(monster)}%` }"
          />
        </div>
        <span class="whitespace-nowrap">{{ monster.current_hp }} / {{ monster.max_hp }} HP</span>
      </div>
      <p :class="{ 'max-md:hidden': compact }">{{ note }}</p>
    </template>

    <slot />
  </li>
</template>
