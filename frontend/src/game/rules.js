// Regole di gioco in un unico modulo, separato dall'interfaccia (RNF-6.1).
import { GAME } from './config.js'

// ---------- Validazioni ----------

export function isValidCfu(cfu) {
  return Number.isInteger(cfu) && cfu >= GAME.CFU.min && cfu <= GAME.CFU.max // RF-2.3
}

export function isValidVoto(voto, lode = false) {
  const ok = Number.isInteger(voto) && voto >= GAME.VOTO.min && voto <= GAME.VOTO.max
  return ok && (!lode || voto === GAME.VOTO.max) // RF-2.8: lode solo con 30
}

// ---------- Mostri ----------

export function maxHp(cfu, hpPerCfu = GAME.HP_PER_CFU) {
  if (!isValidCfu(cfu)) throw new Error('CFU deve essere compreso tra 1 e 30.')
  return cfu * hpPerCfu // RF-3.1
}

export function damage(completedMinutes, minutesPerHp = GAME.MINUTES_PER_HP) {
  if (completedMinutes < 0) throw new Error('I minuti completati non possono essere negativi.')
  return Math.floor(completedMinutes / minutesPerHp) // RF-3.3
}

// Stesso formato di MonsterStateSchema del backend: { max_hp, current_hp, status }.
// Il danno dipende solo dai minuti, quindi cambiando i CFU il danno subito resta lo stesso (RF-3.7).
export function monsterState(cfu, completedMinutes, isPassed, minutesPerHp = GAME.MINUTES_PER_HP) {
  const max_hp = maxHp(cfu)
  if (isPassed) return { max_hp, current_hp: 0, status: 'sconfitto' } // RF-3.6
  const current_hp = Math.max(1, max_hp - damage(completedMinutes, minutesPerHp)) // RF-3.5
  return { max_hp, current_hp, status: current_hp === 1 ? 'indebolito' : 'vivo' } // RF-3.4
}

// Percentuale per la barra della vita (RF-3.2)
export function hpPercent({ max_hp, current_hp }) {
  return max_hp > 0 ? Math.round((current_hp / max_hp) * 100) : 0
}

// Minuti di studio che mancano per togliere il prossimo HP
export function minutesToNextHp(completedMinutes, minutesPerHp = GAME.MINUTES_PER_HP) {
  return minutesPerHp - (completedMinutes % minutesPerHp)
}

// ---------- Pomodoro ----------

// Durate selezionabili: [15, 20, ..., 60] per lo studio, [5, 10, ..., 30] per la pausa
export function durationOptions({ min, max, passo }) {
  const options = []
  for (let m = min; m <= max; m += passo) options.push(m)
  return options
}

// ---------- Streak (RF-5.1, RF-5.2) ----------

// Data locale in formato 'AAAA-MM-GG' (toISOString userebbe l'ora UTC)
export function toISODate(date = new Date()) {
  const y = date.getFullYear()
  const m = String(date.getMonth() + 1).padStart(2, '0')
  const d = String(date.getDate()).padStart(2, '0')
  return `${y}-${m}-${d}`
}

function addDays(isoDate, days) {
  const [y, m, d] = isoDate.split('-').map(Number)
  return toISODate(new Date(y, m - 1, d + days))
}

// Da chiamare dopo ogni sessione completata
export function updateStreak({ current_streak, best_streak, last_study_date }, today = toISODate()) {
  if (last_study_date === today) return { current_streak, best_streak, last_study_date }
  const current = last_study_date === addDays(today, -1) ? current_streak + 1 : 1
  return { current_streak: current, best_streak: Math.max(best_streak, current), last_study_date: today }
}

// Streak da mostrare oggi: vale 0 se è passato un giorno intero senza sessioni
export function visibleStreak({ current_streak, last_study_date }, today = toISODate()) {
  if (last_study_date === today || last_study_date === addDays(today, -1)) return current_streak
  return 0
}

// ---------- Formattazione ----------

// RF-6.2: tempo di studio in ore e minuti
export function formatMinutes(total) {
  const h = Math.floor(total / 60)
  const m = total % 60
  if (h === 0) return `${m} min`
  return m === 0 ? `${h} h` : `${h} h ${m} min`
}