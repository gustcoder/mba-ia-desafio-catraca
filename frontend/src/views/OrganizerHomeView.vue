<script setup lang="ts">
import { useSessionStore } from '@/stores/session'

const session = useSessionStore()
</script>

<template>
  <section>
    <h1>Área do organizador</h1>
    <p class="muted">Olá, {{ session.user?.name }}. Seus eventos aparecerão aqui.</p>
  </section>
</template>
