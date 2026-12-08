<script setup lang="ts">
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { errorMessage } from '@/services/authService'
import { useSessionStore } from '@/stores/session'

const session = useSessionStore()
const router = useRouter()
const name = ref('')
const email = ref('')
const password = ref('')
const error = ref('')
const busy = ref(false)

async function submit() {
  error.value = ''
  busy.value = true
  try {
    await session.signup(name.value, email.value, password.value)
    await router.push('/')
  } catch (e) {
    error.value = errorMessage(e)
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <section class="auth">
    <h1>Criar conta</h1>
    <form class="form" @submit.prevent="submit">
      <input v-model="name" type="text" placeholder="Nome" autocomplete="name" required />
      <input v-model="email" type="email" placeholder="E-mail" autocomplete="email" required />
      <input v-model="password" type="password" placeholder="Senha (mín. 6 caracteres)" autocomplete="new-password" required />
      <p v-if="error" class="alert" role="alert">{{ error }}</p>
      <button type="submit" :disabled="busy">Criar</button>
    </form>
  </section>
</template>
