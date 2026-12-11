import { api } from './client'

export const register = (username, email, password) =>
  api('/auth/register', { method: 'POST', body: { username, email, password } })

export const login = (email, password) =>
  api('/auth/login', { method: 'POST', body: { email, password } })

export const logout = () => api('/auth/logout', { method: 'POST' })

export const me = () => api('/auth/me')