import { defineStore } from 'pinia'
import type { User } from '@/repositories/authRepository'
import { authService } from '@/services/authService'

export const useSessionStore = defineStore('session', {
  state: () => ({ user: null as User | null, loaded: false }),
  actions: {
    async load() {
      if (this.loaded) return
      this.user = await authService.currentUser().catch(() => null)
      this.loaded = true
    },
    async login(email: string, password: string) {
      this.user = await authService.login(email, password)
      this.loaded = true
    },
    async signup(name: string, email: string, password: string) {
      this.user = await authService.signup(name, email, password)
      this.loaded = true
    },
    async logout() {
      await authService.logout().catch(() => undefined)
      this.user = null
    },
  },
})
