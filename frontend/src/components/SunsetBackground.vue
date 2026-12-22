<script setup>
import MonsterSprite from './MonsterSprite.vue'

const sides = [
  {
    position: 'right-1/2 mr-64',
    monsters: [
      { sprite: 'pisello magico', scale: 2, delay: '-0.5s' },
      { sprite: 'cthulhu', scale: 3, delay: '0s' },
    ],
  },
  {
    position: 'left-1/2 ml-64',
    monsters: [
      { sprite: 'scheletro pirata', scale: 3, delay: '-1.1s' },
      { sprite: 'slime occhi', scale: 2, delay: '-1.6s' },
    ],
  },
]
const all = sides.flatMap((side) => side.monsters)
</script>

<template>
  <div class="fixed inset-0 -z-10 overflow-hidden" aria-hidden="true">
    <svg
      viewBox="0 0 160 84"
      preserveAspectRatio="xMidYMax slice"
      class="absolute inset-0 size-full"
      shape-rendering="crispEdges"
    >
      <path fill="#5e2b56" d="M0 0h160v13H0z" />
      <path fill="#a83f63" d="M0 13h160v12H0z" />
      <path fill="#e8655f" d="M0 25h160v13H0z" />
      <path fill="#ff9e6b" d="M0 38h160v12H0z" />
      <path fill="#ffd08a" d="M0 50h160v12H0z" />
      <g fill="none" stroke-dasharray="1">
        <path stroke="#a83f63" d="M1 11.5h159" />
        <path stroke="#e8655f" d="M0 24.5h160" />
        <path stroke="#ff9e6b" d="M1 36.5h159" />
        <path stroke="#ffd08a" d="M0 49.5h160" />
      </g>
      <path
        fill="#ffd08a"
        d="M25 10h1v1h-1zM27 10h1v1h-1zM29 5h1v1h-1zM33 11h1v1h-1zM23 15h1v1h-1zM49 3h1v1h-1zM50 2h1v1h-1zM56 11h1v1h-1zM49 17h1v1h-1zM69 7h1v1h-1zM77 3h1v1h-1zM84 3h1v1h-1zM93 8h1v1h-1zM85 17h1v1h-1zM100 5h1v1h-1zM102 2h1v1h-1zM109 5h1v1h-1zM109 10h1v1h-1zM114 4h1v1h-1zM13 6h1v1h-1zM4 11h1v1h-1zM150 8h1v1h-1z"
      />
      <path fill="#fff0c0" d="M78 38h11v1h3v1h2v2h1v1h2v19H66V48h1v-2h2v-2h2v-2h2v-2h3v-1h2z" />
      <path
        fill="#a83f63"
        d="M0 62V51h3v-1h3v2h3v2h6v3h3v-1h3v1h6v-1h6v1h12v-1h3v-1h3v1h6v1h3v-1h3v-2h3v-3h6v-1h3v-2h9v-3h6v1h3v-1h3v1h3v-1h3v1h3v1h3v1h3v-1h36v-7h3v-1h3v1h6v-1h1V62z"
      />
      <path
        fill="#5e2b56"
        d="M0 62v-4h4v-1h12v1h16v1h8v-1h4v2h16v-1h8v1h4v-1h4v1h4v-2h4v1h4v1h4v-1h4v-1h16V44h34v18z"
      />
      <path
        fill="#5e2b56"
        d="M128 18h1v2h1v2h1v2h1v1h1v2h1v2h1v1h1v1h-3v13h-10V31h-2v-1h1v-1h1v-2h1v-2h1v-1h1v-2h1v-2h1zM115 29h1v3h1v3h1v2h1v1h-1v6h-6v-6h-1v-1h1v-2h1v-2h1v-2h1zM143 29h1v3h1v3h1v2h1v1h-1v6h-6v-6h-1v-1h1v-2h1v-2h1v-2h1z"
      />
      <path fill="#ffd08a" d="M127 36h2v3h-2zM119 49h2v3h-2zM127 49h2v3h-2zM135 49h2v3h-2z" />
      <path fill="#3d6b4a" d="M0 62h160v22H0z" />
      <path fill="#7a9c3a" d="M0 62h160v2H0z" />
      <path
        fill="#56852f"
        d="M9 66h3v1H9zM50 67h3v1h-3zM80 67h3v1h-3zM121 69h4v1h-4zM135 69h3v1h-3zM108 71h3v1h-3zM41 72h4v1h-4zM88 72h3v1h-3zM153 73h3v1h-3zM21 74h4v1h-4zM72 74h4v1h-4zM98 74h3v1h-3zM48 77h4v1h-4zM32 78h3v1h-3zM10 79h4v1h-4zM125 79h4v1h-4zM147 79h3v1h-3zM39 82h3v1h-3z"
      />
      <path
        fill="#2f5540"
        d="M22 66h4v1h-4zM40 66h3v1h-3zM85 66h4v1h-4zM62 69h3v1h-3zM17 70h4v1h-4zM126 71h3v1h-3zM113 72h4v1h-4zM62 75h4v1h-4zM91 75h4v1h-4zM31 76h3v1h-3zM111 79h3v1h-3zM139 81h4v1h-4zM69 82h3v1h-3z"
      />
    </svg>

    <div
      v-for="side in sides"
      :key="side.position"
      class="absolute bottom-10 hidden items-end gap-4 lg:flex"
      :class="side.position"
    >
      <div
        v-for="monster in side.monsters"
        :key="monster.sprite"
        class="flex-col items-center"
        :class="monster.scale === 3 ? 'flex' : 'hidden min-[1120px]:flex'"
      >
        <MonsterSprite
          class="anim-bob"
          :style="{ animationDelay: monster.delay }"
          :sprite="monster.sprite"
          :scale="monster.scale"
        />
        <div class="-mt-1 h-2.5 w-3/4 rounded-[50%] bg-finestra/50" />
      </div>
    </div>

    <div class="absolute inset-x-0 bottom-16 flex items-end justify-center gap-4 lg:hidden">
      <div v-for="monster in all" :key="monster.sprite" class="flex flex-col items-center">
        <MonsterSprite
          class="anim-bob"
          :style="{ animationDelay: monster.delay }"
          :sprite="monster.sprite"
          :scale="1"
        />
        <div class="-mt-0.5 h-1.5 w-3/4 rounded-[50%] bg-finestra/50" />
      </div>
    </div>
  </div>
</template>
