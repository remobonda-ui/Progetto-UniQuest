export function hpPercent({ max_hp, current_hp }) {
  return max_hp > 0 ? Math.round((current_hp / max_hp) * 100) : 0
}

export function durationOptions({ min, max, passo }) {
  const options = []
  for (let m = min; m <= max; m += passo) options.push(m)
  return options
}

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

export function visibleStreak({ current_streak, last_study_date }, today = toISODate()) {
  if (last_study_date === today || last_study_date === addDays(today, -1)) return current_streak
  return 0
}

export function formatMinutes(total) {
  const h = Math.floor(total / 60)
  const m = total % 60
  if (h === 0) return `${m} min`
  return m === 0 ? `${h} h` : `${h} h ${m} min`
}
