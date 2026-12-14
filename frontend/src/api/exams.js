import { api } from './client'

export const list = () => api('/exams')
export const create = (name, cfu) => api('/exams', { method: 'POST', body: { name, cfu } })