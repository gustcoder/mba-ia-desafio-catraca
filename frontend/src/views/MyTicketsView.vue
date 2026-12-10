<script setup lang="ts">
import { onMounted, ref } from 'vue'
import type { MyTicket } from '@/repositories/ticketsRepository'
import { formatBRL, formatDateTime } from '@/services/format'
import { purchaseService } from '@/services/purchaseService'
import { historyLines } from '@/services/ticketHistoryService'
import { ticketStatusLabel } from '@/services/ticketStatus'

const tickets = ref<MyTicket[]>([])
const loading = ref(true)
const error = ref('')
const open = ref<Set<string>>(new Set())

function toggle(id: string) {
  const next = new Set(open.value)
  if (next.has(id)) next.delete(id)
  else next.add(id)
  open.value = next
}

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
        <tr><th>Evento</th><th>Início</th><th>Valor</th><th>Status</th><th>Código</th><th></th></tr>
      </thead>
      <tbody>
        <template v-for="t in tickets" :key="t.ticketId">
          <tr :data-ticket-id="t.ticketId">
            <td>{{ t.eventName }}</td>
            <td>{{ formatDateTime(t.startsAt) }}</td>
            <td>{{ formatBRL(t.priceCents) }}</td>
            <td><span class="badge" :class="t.status" data-testid="ticket-status">{{ ticketStatusLabel(t.status) }}</span></td>
            <td class="code" data-testid="ticket-code">{{ t.code }}</td>
            <td>
              <button
                type="button"
                class="small secondary"
                :aria-expanded="open.has(t.ticketId)"
                data-testid="ticket-details"
                @click="toggle(t.ticketId)"
              >
                {{ open.has(t.ticketId) ? 'Ocultar' : 'Detalhes' }}
              </button>
            </td>
          </tr>
          <tr v-if="open.has(t.ticketId)" class="history-row" :data-history-for="t.ticketId">
            <td colspan="6">
              <ol class="history" data-testid="ticket-history">
                <li v-for="(line, i) in historyLines(t)" :key="i" :class="line.type" data-testid="history-entry">
                  <span v-if="line.when" class="muted history-when">{{ line.when }}</span>
                  <span>{{ line.text }}</span>
                </li>
              </ol>
            </td>
          </tr>
        </template>
      </tbody>
    </table>
  </section>
</template>

<style scoped>
.history {
  margin: 0;
  padding-left: 1.2rem;
  display: grid;
  gap: 0.35rem;
}
.history-when {
  margin-right: 0.6rem;
  font-variant-numeric: tabular-nums;
}
.history .payment_declined,
.history .event_cancelled_refunded,
.history .event_cancelled_unpaid {
  font-weight: 600;
}
</style>
