import { api } from './client'

export const get = () => api('/profile')
export const badges = () => api('/profile/badges')
export const updateSettings = (minutesPerHp) =>
  api('/profile/settings', { method: 'PATCH', body: { minutes_per_hp: minutesPerHp } })
export const remove = () => api('/profile', { method: 'DELETE' })