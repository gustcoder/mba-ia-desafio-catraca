<script setup lang="ts">
import { ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { errorMessage } from '@/services/authService'
import { useSessionStore } from '@/stores/session'

const session = useSessionStore()
const router = useRouter()
const route = useRoute()
const email = ref('')
const password = ref('')
const error = ref('')
const busy = ref(false)

async function submit() {
  error.value = ''
  busy.value = true
  try {
    await session.login(email.value, password.value)
    const next = typeof route.query.next === 'string' ? route.query.next : null
    const home = session.user?.role === 'organizer' ? '/organizador' : '/'
    await router.push(next ?? home)
  } catch (e) {
    error.value = errorMessage(e)
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <section class="auth">
    <h1>Bora entrar?! :)</h1>
    <form class="form" @submit.prevent="submit">
      <input v-model="email" type="email" placeholder="E-mail" autocomplete="username" required />
      <input v-model="password" type="password" placeholder="Senha" autocomplete="current-password" required />
      <p v-if="error" class="alert" role="alert">{{ error }}</p>
      <button type="submit" :disabled="busy">Entrar</button>
    </form>
    <p class="muted">Ainda não tem conta? <RouterLink to="/cadastro">Crie a sua</RouterLink>.</p>
  </section>
</template>
