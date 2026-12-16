import { api } from './client'

export const list = () => api('/exams')
export const get = (id) => api(`/exams/${id}`)
export const create = (name, cfu) => api('/exams', { method: 'POST', body: { name, cfu } })
export const update = (id, changes) => api(`/exams/${id}`, { method: 'PATCH', body: changes })
export const remove = (id) => api(`/exams/${id}`, { method: 'DELETE' })
export const averages = () => api('/exams/medie')