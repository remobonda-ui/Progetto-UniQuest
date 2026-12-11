import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import * as authApi from '../api/auth'

export const useAuthStore = defineStore('auth', () => {
  const user = ref(null)      // UserOut { id, username, email }
  const checked = ref(false)  // true dopo il primo controllo di /me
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

  // Il backend imposta già il cookie alla registrazione
  async function register(username, email, password) {
    user.value = await authApi.register(username, email, password)
  }

  async function logout() {
    await authApi.logout()
    user.value = null
  }

  return { user, checked, isLoggedIn, fetchMe, login, register, logout }
})
