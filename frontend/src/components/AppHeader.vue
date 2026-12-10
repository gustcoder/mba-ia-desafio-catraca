<script setup lang="ts">
import { useRouter } from 'vue-router'
import { useSessionStore } from '@/stores/session'

const session = useSessionStore()
const router = useRouter()

async function logout() {
  // Sai da página atual antes de limpar a sessão: assim ela não chega a renderizar a versão de visitante
  // (ex.: "Entrar para comprar" no detalhe do evento) durante a navegação.
  await router.push({ name: 'storefront' })
  await session.logout()
}
</script>

<template>
  <header class="header">
    <RouterLink to="/" class="logo">catra<span>ca</span></RouterLink>
    <nav class="nav">
      <RouterLink to="/">Vitrine</RouterLink>
      <template v-if="session.user?.role === 'participant'">
        <RouterLink to="/meus-ingressos">Meus ingressos</RouterLink>
      </template>
      <template v-if="session.user?.role === 'organizer'">
        <RouterLink to="/organizador">Meus eventos</RouterLink>
      </template>
      <template v-if="session.user">
        <span class="user" data-testid="current-user">{{ session.user.name }}</span>
        <button class="btn-link" type="button" @click="logout">Sair</button>
      </template>
      <template v-else>
        <RouterLink to="/entrar">Entrar</RouterLink>
        <RouterLink to="/cadastro">Criar conta</RouterLink>
      </template>
    </nav>
  </header>
</template>
