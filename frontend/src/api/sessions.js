import { api } from './client'
export const list = () => api('/sessions')

export const active = () => api('/sessions/active')
export const start = (examId) => api('/sessions/start', { method: 'POST', body: { exam_id: examId } })
export const end = (studyMinutes, breakMinutes) =>
  api('/sessions/end', { method: 'POST', body: { study_minutes: studyMinutes, break_minutes: breakMinutes } })