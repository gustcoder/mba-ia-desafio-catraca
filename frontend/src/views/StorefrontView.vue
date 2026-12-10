<script setup lang="ts">
import { onMounted, ref } from 'vue'
import type { PublicEvent } from '@/repositories/storefrontRepository'
import { formatBRL, formatDateTime } from '@/services/format'
import { isSoldOut, purchaseService, SOLD_OUT_MESSAGE } from '@/services/purchaseService'

const events = ref<PublicEvent[]>([])
const loading = ref(true)
const error = ref('')

onMounted(async () => {
  try {
    events.value = await purchaseService.listOnSale()
  } catch {
    error.value = 'Não foi possível carregar a vitrine.'
  } finally {
    loading.value = false
  }
})
</script>

<template>
  <section>
    <h1>Vitrine</h1>
    <p v-if="error" class="alert">{{ error }}</p>
    <p v-else-if="!loading && events.length === 0" class="muted">Nenhum evento à venda no momento.</p>
    <div class="cards" data-testid="storefront">
      <article v-for="event in events" :key="event.id" class="card" :data-event-id="event.id">
        <h3>{{ event.name }}</h3>
        <span class="muted">{{ formatDateTime(event.startsAt) }} · {{ event.venue }}</span>
        <strong>{{ formatBRL(event.priceCents) }}</strong>
        <template v-if="isSoldOut(event)">
          <p class="notice" data-testid="sold-out">{{ SOLD_OUT_MESSAGE }}</p>
        </template>
        <template v-else>
          <span class="muted">{{ event.availableSeats }} vagas disponíveis</span>
          <RouterLink :to="`/eventos/${event.id}`"><button class="small" type="button">Comprar</button></RouterLink>
        </template>
      </article>
    </div>
  </section>
</template>
