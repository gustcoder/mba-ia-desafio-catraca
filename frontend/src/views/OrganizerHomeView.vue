<script setup lang="ts">
import { onMounted, ref } from 'vue'
import type { OrganizerEvent } from '@/repositories/organizerEventsRepository'
import { formatBRL, formatDateTime } from '@/services/format'
import { eventErrorMessage, organizerEventsService, STATUS_LABEL } from '@/services/organizerEventsService'
import { useSessionStore } from '@/stores/session'

const session = useSessionStore()
const events = ref<OrganizerEvent[]>([])
const error = ref('')
const loading = ref(true)

onMounted(async () => {
  try {
    events.value = await organizerEventsService.list()
  } catch (e) {
    error.value = eventErrorMessage(e)
  } finally {
    loading.value = false
  }
})
</script>

<template>
  <section>
    <div class="row" style="justify-content: space-between">
      <h1>Meus eventos</h1>
      <RouterLink to="/organizador/eventos/novo"><button class="small" type="button">Novo evento</button></RouterLink>
    </div>
    <p class="muted">Olá, {{ session.user?.name }}.</p>
    <p v-if="error" class="alert">{{ error }}</p>
    <p v-else-if="!loading && events.length === 0" class="muted">Você ainda não criou eventos.</p>
    <table v-else-if="events.length" data-testid="organizer-events">
      <thead>
        <tr><th>Evento</th><th>Início</th><th>Status</th><th>Preço</th><th>Vagas disponíveis</th></tr>
      </thead>
      <tbody>
        <tr v-for="event in events" :key="event.id">
          <td><RouterLink :to="`/organizador/eventos/${event.id}`">{{ event.name }}</RouterLink></td>
          <td>{{ formatDateTime(event.startsAt) }}</td>
          <td><span class="badge" :class="event.status">{{ STATUS_LABEL[event.status] }}</span></td>
          <td>{{ formatBRL(event.priceCents) }}</td>
          <td>{{ event.availableSeats }} / {{ event.capacity }}</td>
        </tr>
      </tbody>
    </table>
  </section>
</template>
