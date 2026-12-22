import { defineStore } from 'pinia'
import { ref, computed, watch, watchEffect } from 'vue'
import * as examsApi from '../api/exams'
import * as sessionsApi from '../api/sessions'
import { serverNow } from '../api/client'
import { GAME } from '../game/config'
import { askNotifications, notify, playAlarm, unlockSound } from '../game/alarm'

const STORAGE_PREFIX = 'uniquest-sessione-'
const storageKey = (id) => `${STORAGE_PREFIX}${id}`

export const useSessionStore = defineStore('session', () => {
  const active = ref(null)
  const examName = ref('')
  const studyMinutes = ref(GAME.STUDIO.predefinito)
  const breakMinutes = ref(GAME.PAUSA.predefinito)
  const planned = ref(true)
  const pausedMs = ref(0)
  const pausedAt = ref(null)
  const now = ref(serverNow())
  const busy = ref(false)
  const error = ref('')
  const lastResult = ref(null)
  const originalTitle = document.title

  let timer = null
  let alarmsAfter = 0
  let listening = false

  const paused = computed(() => pausedAt.value !== null)

  const elapsed = computed(() => {
    if (!active.value) return 0
    const stoppedFor = pausedMs.value + (paused.value ? now.value - pausedAt.value : 0)
    return Math.max(0, (now.value - Date.parse(active.value.started_at) - stoppedFor) / 1000)
  })

  const studyEnd = computed(() => studyMinutes.value * 60)
  const breakEnd = computed(() => (studyMinutes.value + breakMinutes.value) * 60)

  const phase = computed(() => {
    if (elapsed.value < studyEnd.value) return 'studio'
    if (elapsed.value < breakEnd.value) return 'pausa'
    return 'fine'
  })

  const clock = computed(() => {
    const limit = phase.value === 'studio' ? studyMinutes.value : studyMinutes.value + breakMinutes.value
    const seconds = planned.value ? Math.max(0, Math.ceil(limit * 60 - elapsed.value)) : Math.floor(elapsed.value)
    const mm = String(Math.floor(seconds / 60)).padStart(2, '0')
    const ss = String(seconds % 60).padStart(2, '0')
    return `${mm}:${ss}`
  })

  const tooShort = computed(() => phase.value === 'studio' && elapsed.value < GAME.STUDIO.min * 60)

  const phaseLabel = computed(() => {
    if (!planned.value) return 'In corso da'
    if (paused.value) return 'Timer fermo'
    if (phase.value === 'pausa') return 'Pausa'
    if (phase.value === 'fine') return 'Fine'
    return 'Studio'
  })

  const minutesLeft = (end) => Math.max(1, Math.ceil((end - elapsed.value) / 60))

  const tabTitle = computed(() => {
    if (!planned.value) return `Studi da ${Math.floor(elapsed.value / 60)} min`
    if (paused.value) return 'Timer fermo'
    if (phase.value === 'studio') return `${minutesLeft(studyEnd.value)} min di studio`
    if (phase.value === 'pausa') return `${minutesLeft(breakEnd.value)} min di pausa`
    return 'Sessione finita'
  })

  watchEffect(() => {
    document.title = active.value ? `${tabTitle.value} · ${originalTitle}` : originalTitle
  })

  function startTicker() {
    if (!timer) timer = setInterval(() => (now.value = serverNow()), 1000)
    if (!listening) {
      window.addEventListener('storage', syncOtherTab)
      listening = true
    }
  }

  function stopTicker() {
    if (timer) {
      clearInterval(timer)
      timer = null
    }
    if (listening) {
      window.removeEventListener('storage', syncOtherTab)
      listening = false
    }
  }

  function saveTimer() {
    if (!active.value) return
    localStorage.setItem(
      storageKey(active.value.id),
      JSON.stringify({
        pausedMs: pausedMs.value,
        pausedAt: pausedAt.value,
      }),
    )
  }

  function clear() {
    stopTicker()
    active.value = null
    examName.value = ''
    pausedMs.value = 0
    pausedAt.value = null
    error.value = ''
  }

  function clearForExam(examId) {
    if (active.value?.exam_id !== examId) return
    localStorage.removeItem(storageKey(active.value.id))
    clear()
  }

  function syncOtherTab(event) {
    if (!active.value || event.key !== storageKey(active.value.id)) return
    if (!event.newValue) {
      clear()
      return
    }
    const saved = JSON.parse(event.newValue)
    pausedMs.value = saved.pausedMs ?? 0
    pausedAt.value = saved.pausedAt ?? null
  }

  function resume(found, name = '') {
    now.value = serverNow()
    const saved = JSON.parse(localStorage.getItem(storageKey(found.id)) ?? 'null')
    studyMinutes.value = found.planned_study_minutes
    breakMinutes.value = found.planned_break_minutes
    pausedMs.value = saved?.pausedMs ?? 0
    pausedAt.value = saved?.pausedAt ?? null
    planned.value = saved !== null
    error.value = ''
    active.value = found
    alarmsAfter = elapsed.value
    startTicker()
    if (name) {
      examName.value = name
    } else if (!examName.value) {
      examsApi.get(found.exam_id).then(
        (exam) => {
          if (active.value?.exam_id === exam.id) examName.value = exam.name
        },
        () => {},
      )
    }
  }

  async function fetch() {
    try {
      const found = await sessionsApi.active()
      if (active.value?.id === found.id) {
        active.value = found
        startTicker()
      } else {
        examName.value = ''
        resume(found)
      }
      return found
    } catch (e) {
      if (e.status === 404) {
        clear()
        return null
      }
      throw e
    }
  }

  function setExamName(name) {
    examName.value = name
  }

  async function start(examId, plannedStudyMinutes, plannedBreakMinutes, name = '') {
    unlockSound()
    askNotifications()
    error.value = ''
    lastResult.value = null
    busy.value = true
    try {
      const started = await sessionsApi.start(examId, plannedStudyMinutes, plannedBreakMinutes)
      now.value = serverNow()
      studyMinutes.value = started.planned_study_minutes
      breakMinutes.value = started.planned_break_minutes
      pausedMs.value = 0
      pausedAt.value = null
      planned.value = true
      examName.value = name
      active.value = started
      alarmsAfter = 0
      saveTimer()
      startTicker()
      return started
    } catch (e) {
      error.value = e.message
      throw e
    } finally {
      busy.value = false
    }
  }

  function togglePause() {
    if (!active.value || !planned.value) return
    now.value = serverNow()
    if (paused.value) {
      pausedMs.value += now.value - pausedAt.value
      pausedAt.value = null
    } else {
      pausedAt.value = now.value
    }
    saveTimer()
  }

  async function end() {
    if (!active.value || busy.value) return null
    error.value = ''
    busy.value = true
    const endedId = active.value.id
    const minutes = Math.floor(elapsed.value / 60)
    const studied = Math.min(minutes, studyMinutes.value)
    const rested = Math.min(minutes - studied, breakMinutes.value)
    try {
      const outcome = await sessionsApi.end(studied, rested)
      localStorage.removeItem(storageKey(endedId))
      lastResult.value = outcome
      clear()
      return outcome
    } catch (e) {
      if (e.status === 404) {
        localStorage.removeItem(storageKey(endedId))
        if (active.value?.id === endedId) {
          clear()
          error.value = "Questa sessione è già stata chiusa da un'altra scheda o da un altro dispositivo."
        }
      } else {
        error.value = e.message
      }
      return null
    } finally {
      busy.value = false
    }
  }

  watch(phase, (value) => {
    if (!active.value || value === 'studio') return
    const justEnded = planned.value && (value === 'pausa' ? studyEnd.value : breakEnd.value) > alarmsAfter
    if (value === 'pausa' && justEnded) {
      playAlarm('pausa')
      notify('Pausa!', `Hai studiato ${studyMinutes.value} minuti: riposati per ${breakMinutes.value}.`)
    }
    if (value === 'fine' && planned.value) {
      if (justEnded) {
        playAlarm('fine')
        notify('Sessione finita!', 'Torna su UniQuest a vedere quanti HP ha perso il mostro.')
      }
      end()
    }
  })

  return {
    active,
    examName,
    studyMinutes,
    breakMinutes,
    planned,
    paused,
    elapsed,
    phase,
    phaseLabel,
    clock,
    tooShort,
    busy,
    error,
    lastResult,
    fetch,
    setExamName,
    start,
    togglePause,
    end,
    clear,
    clearForExam,
  }
})
