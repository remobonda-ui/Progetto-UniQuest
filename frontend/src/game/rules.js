export function hpPercent({ max_hp, current_hp }) {
  return max_hp > 0 ? Math.round((current_hp / max_hp) * 100) : 0
}

export function durationOptions({ min, max, passo }) {
  const options = []
  for (let m = min; m <= max; m += passo) options.push(m)
  return options
}

const ROME_DATE = new Intl.DateTimeFormat('en-US', {
  timeZone: 'Europe/Rome',
  year: 'numeric',
  month: '2-digit',
  day: '2-digit',
})

export function toISODate(date = new Date()) {
  const parts = ROME_DATE.formatToParts(date)
  const y = parts.find((part) => part.type === 'year').value
  const m = parts.find((part) => part.type === 'month').value
  const d = parts.find((part) => part.type === 'day').value
  return `${y}-${m}-${d}`
}

export function addDays(isoDate, days) {
  const [y, m, d] = isoDate.split('-').map(Number)
  const date = new Date(Date.UTC(y, m - 1, d + days))
  return `${date.getUTCFullYear()}-${String(date.getUTCMonth() + 1).padStart(2, '0')}-${String(date.getUTCDate()).padStart(2, '0')}`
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
