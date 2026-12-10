<script setup lang="ts">
import { onMounted, ref } from 'vue'
import type { MyTicket } from '@/repositories/ticketsRepository'
import { formatBRL, formatDateTime } from '@/services/format'
import { purchaseService } from '@/services/purchaseService'
import { ticketStatusLabel } from '@/services/ticketStatus'

const tickets = ref<MyTicket[]>([])
const loading = ref(true)
const error = ref('')

onMounted(async () => {
  try {
    tickets.value = await purchaseService.myTickets()
  } catch {
    error.value = 'Não foi possível carregar seus ingressos.'
  } finally {
    loading.value = false
  }
})
</script>

<template>
  <section>
    <h1>Meus ingressos</h1>
    <p class="muted">O status muda quando o pagamento é processado; recarregue a página para atualizar.</p>
    <p v-if="error" class="alert">{{ error }}</p>
    <p v-else-if="!loading && tickets.length === 0" class="muted">Você ainda não comprou ingressos.</p>
    <table v-else-if="tickets.length" data-testid="my-tickets">
      <thead>
        <tr><th>Evento</th><th>Início</th><th>Valor</th><th>Status</th><th>Código</th></tr>
      </thead>
      <tbody>
        <tr v-for="t in tickets" :key="t.ticketId" :data-ticket-id="t.ticketId">
          <td>{{ t.eventName }}</td>
          <td>{{ formatDateTime(t.startsAt) }}</td>
          <td>{{ formatBRL(t.priceCents) }}</td>
          <td><span class="badge" :class="t.status" data-testid="ticket-status">{{ ticketStatusLabel(t.status) }}</span></td>
          <td class="code" data-testid="ticket-code">{{ t.code }}</td>
        </tr>
      </tbody>
    </table>
  </section>
</template>
