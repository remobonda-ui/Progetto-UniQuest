import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import * as authApi from '../api/auth'
import * as profileApi from '../api/profile'

export const useAuthStore = defineStore('auth', () => {
  const user = ref(null)
  const checked = ref(false)
  const isLoggedIn = computed(() => user.value !== null)

  async function fetchMe() {
    try {
      user.value = await authApi.me()
    } catch {
      user.value = null
    }
    checked.value = true
  }

  async function login(email, password) {
    user.value = await authApi.login(email, password)
  }

  async function register(username, email, password) {
    user.value = await authApi.register(username, email, password)
  }

  async function logout() {
    await authApi.logout()
    user.value = null
  }

  async function deleteAccount() {
    await profileApi.remove()
    user.value = null
  }

  return { user, checked, isLoggedIn, fetchMe, login, register, logout, deleteAccount }
})
