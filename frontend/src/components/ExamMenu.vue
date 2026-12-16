<script setup>
import { ref, computed, onUnmounted } from 'vue'
import * as examsApi from '../api/exams'
import { GAME } from '../game/config'

const props = defineProps({
  exam: { type: Object, required: true },
})

const emit = defineEmits(['updated', 'deleted'])

const root = ref(null)
const toggle = ref(null)
const editDialog = ref(null)
const deleteDialog = ref(null)

const open = ref(false)
const name = ref('')
const cfu = ref(0)
const busy = ref(false)
const error = ref('')
const fieldErrors = ref({})

const changed = computed(() => name.value.trim() !== props.exam.name || cfu.value !== props.exam.cfu)

function closeOnOutsideClick(event) {
  if (!root.value.contains(event.target)) closeMenu()
}

function openMenu() {
  open.value = true
  document.addEventListener('pointerdown', closeOnOutsideClick)
}

function closeMenu() {
  open.value = false
  document.removeEventListener('pointerdown', closeOnOutsideClick)
}

function closeMenuAndFocus() {
  closeMenu()
  toggle.value.focus()
}

onUnmounted(closeMenu)

function showDialog(dialog) {
  closeMenu()
  error.value = ''
  fieldErrors.value = {}
  dialog.showModal()
}

function startEdit() {
  name.value = props.exam.name
  cfu.value = props.exam.cfu
  showDialog(editDialog.value)
}

async function save() {
  error.value = ''
  fieldErrors.value = {}
  busy.value = true
  try {
    const updated = await examsApi.update(props.exam.id, { name: name.value.trim(), cfu: cfu.value })
    editDialog.value.close()
    emit('updated', updated)
  } catch (e) {
    error.value = e.message
    fieldErrors.value = e.fieldErrors
  } finally {
    busy.value = false
  }
}

async function remove() {
  error.value = ''
  busy.value = true
  try {
    await examsApi.remove(props.exam.id)
    deleteDialog.value.close()
    emit('deleted', props.exam.id)
  } catch (e) {
    error.value = e.message
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <div ref="root" class="relative text-left" @keydown.esc="open && closeMenuAndFocus()">
    <button
      ref="toggle"
      type="button"
      class="cursor-pointer p-3 hover:text-menta focus-visible:outline-4 focus-visible:outline-menta"
      :aria-label="`Opzioni per ${exam.name}`"
      :aria-expanded="open"
      @click="open ? closeMenu() : openMenu()"
    >
      <svg viewBox="0 0 1 5" class="h-5 w-1" fill="currentColor" shape-rendering="crispEdges" aria-hidden="true">
        <path d="M0 0h1v1H0zM0 2h1v1H0zM0 4h1v1H0z" />
      </svg>
    </button>

    <ul v-if="open" class="absolute top-full right-0 z-10 min-w-40 border-4 border-carta bg-notte">
      <li>
        <button
          type="button"
          class="w-full cursor-pointer px-4 py-2 text-left hover:bg-prugna focus-visible:bg-prugna focus-visible:outline-none"
          @click="startEdit"
        >
          Modifica
        </button>
      </li>
      <li>
        <button
          type="button"
          class="w-full cursor-pointer px-4 py-2 text-left text-errore hover:bg-prugna focus-visible:bg-prugna focus-visible:outline-none"
          @click="showDialog(deleteDialog)"
        >
          Elimina
        </button>
      </li>
    </ul>

    <dialog
      ref="editDialog"
      class="card m-auto w-[calc(100%-2rem)] max-w-md text-carta backdrop:bg-notte/80"
      @close="toggle?.focus()"
    >
      <form class="space-y-4" @submit.prevent="save">
        <h2 class="font-titolo text-3xl text-oro">Modifica esame</h2>
        <div>
          <label class="label" :for="`nome-${exam.id}`">Nome</label>
          <input
            :id="`nome-${exam.id}`"
            v-model="name"
            class="input"
            required
            maxlength="100"
            autocomplete="off"
          />
        </div>
        <div class="w-28">
          <label class="label" :for="`cfu-${exam.id}`">CFU</label>
          <input
            :id="`cfu-${exam.id}`"
            v-model.number="cfu"
            type="number"
            class="input"
            required
            :min="GAME.CFU.min"
            :max="GAME.CFU.max"
          />
        </div>
        <p v-if="error" class="error">{{ fieldErrors.name ?? fieldErrors.cfu ?? error }}</p>
        <div class="flex flex-wrap items-center gap-6">
          <button class="btn" :disabled="busy || !changed">Salva</button>
          <button type="button" class="cursor-pointer underline" @click="editDialog.close()">Annulla</button>
        </div>
      </form>
    </dialog>

    <dialog
      ref="deleteDialog"
      class="card m-auto w-[calc(100%-2rem)] max-w-md space-y-4 text-carta backdrop:bg-notte/80"
      @close="toggle?.focus()"
    >
      <h2 class="font-titolo text-3xl text-oro">Eliminare {{ exam.name }}?</h2>
      <p>Perderai anche le sessioni di studio fatte su questo esame.</p>
      <p v-if="error" class="error">{{ error }}</p>
      <div class="flex flex-wrap items-center gap-6">
        <button type="button" class="btn" :disabled="busy" @click="remove">Sì, elimina</button>
        <button type="button" class="cursor-pointer underline" @click="deleteDialog.close()">Annulla</button>
      </div>
    </dialog>
  </div>
</template>