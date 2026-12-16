import { api } from './client'

export const list = () => api('/stored-exams')