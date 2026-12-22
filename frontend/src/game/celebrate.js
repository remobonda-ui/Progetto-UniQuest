import { ref } from 'vue'
import * as profileApi from '../api/profile'
import { playAlarm } from './alarm'

export const celebration = ref(null)

let confettiTimer = null
let badgeCatalog = null
let nextId = 1

async function loadBadgeInfo(codes) {
  if (!codes.length) return []
  try {
    badgeCatalog ??= await profileApi.badges()
    const byCode = new Map(badgeCatalog.map((badge) => [badge.code, badge]))
    return codes.map((code) => byCode.get(code) ?? { code, name: code, description: '' })
  } catch {
    return codes.map((code) => ({ code, name: code, description: '' }))
  }
}

export async function celebrate({ title = '', subtitle = '', badges = [], kind = 'colpo', showPopup = true } = {}) {
  const id = nextId++
  const resolvedBadges = await loadBadgeInfo(badges)
  if (resolvedBadges.length > 0) playAlarm('badge')
  else if (kind === 'victory') playAlarm('vittoria')
  else if (kind === 'colpo') playAlarm('colpo')

  celebration.value = {
    id,
    title,
    subtitle,
    badges: resolvedBadges,
    showPopup: showPopup && (Boolean(title) || resolvedBadges.length > 0),
  }

  clearTimeout(confettiTimer)
  if (!celebration.value.showPopup) {
    confettiTimer = setTimeout(() => {
      if (celebration.value?.id === id) celebration.value = null
    }, 2200)
  }
}

export function dismissCelebration() {
  clearTimeout(confettiTimer)
  celebration.value = null
}
