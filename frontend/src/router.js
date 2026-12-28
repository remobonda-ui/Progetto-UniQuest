import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from './stores/auth'
import HomeView from './views/HomeView.vue'
import LoginView from './views/LoginView.vue'
import RegisterView from './views/RegisterView.vue'
import PrivacyView from './views/PrivacyView.vue'
import StudyView from './views/StudyView.vue'
import ProfileView from './views/ProfileView.vue'
import StatsView from './views/StatsView.vue'

const routes = [
  { path: '/', component: HomeView, meta: { auth: true } },
  { path: '/login', component: LoginView, meta: { guest: true } },
  { path: '/registrati', component: RegisterView, meta: { guest: true } },
  { path: '/privacy', component: PrivacyView },
  { path: '/studio/:id([1-9]\\d*)', component: StudyView, meta: { auth: true } },
  { path: '/profilo', component: ProfileView, meta: { auth: true } },
  { path: '/statistiche', component: StatsView, meta: { auth: true } },
  { path: '/:pathMatch(.*)*', redirect: '/' },
]

const router = createRouter({ history: createWebHistory(), routes })

router.beforeEach(async (to) => {
  const auth = useAuthStore()
  if (!auth.checked) await auth.fetchMe()
  if (to.meta.auth && !auth.isLoggedIn) return '/login'
  if (to.meta.guest && auth.isLoggedIn) return '/'
})

export default router
