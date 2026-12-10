<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import type { PublicEvent } from '@/repositories/storefrontRepository'
import { formatBRL, formatDateTime } from '@/services/format'
import {
  isSoldOut,
  formatCardInput,
  isValidCard,
  purchaseErrorMessage,
  purchaseService,
  SOLD_OUT_MESSAGE,
} from '@/services/purchaseService'
import { useSessionStore } from '@/stores/session'

const route = useRoute()
const router = useRouter()
const session = useSessionStore()
const eventId = computed(() => String(route.params.id))
const event = ref<PublicEvent | null>(null)
const unavailable = ref(false)
const card = ref('')
const error = ref('')
const busy = ref(false)

const role = computed(() => session.user?.role ?? null)

onMounted(async () => {
  try {
    event.value = await purchaseService.getOnSale(eventId.value)
  } catch {
    unavailable.value = true
  }
})

function onCardInput(e: Event) {
  const input = e.target as HTMLInputElement
  card.value = formatCardInput(input.value)
  input.value = card.value // mesmo valor de antes (ex.: 17º dígito) não re-renderiza; força a máscara
}

async function buy() {
  error.value = ''
  if (!isValidCard(card.value)) {
    error.value = 'O número do cartão deve ter 16 dígitos.'
    return
  }
  busy.value = true
  try {
    await purchaseService.purchase(eventId.value, card.value)
    await router.push({ name: 'my-tickets' })
  } catch (e) {
    error.value = purchaseErrorMessage(e)
    if (error.value === SOLD_OUT_MESSAGE && event.value) event.value = { ...event.value, availableSeats: 0 }
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <section v-if="unavailable">
    <h1>Evento indisponível</h1>
    <p class="muted">Este evento não está à venda.</p>
    <RouterLink to="/">Voltar para a vitrine</RouterLink>
  </section>

  <section v-else-if="event" data-testid="event-detail">
    <h1>{{ event.name }}</h1>
    <p class="muted">{{ formatDateTime(event.startsAt) }} · {{ event.venue }}</p>
    <p><strong>{{ formatBRL(event.priceCents) }}</strong></p>

    <p v-if="error" :class="error === SOLD_OUT_MESSAGE ? 'notice' : 'alert'" role="alert" data-testid="purchase-error">
      {{ error }}
    </p>

    <p v-if="isSoldOut(event) && error !== SOLD_OUT_MESSAGE" class="notice" data-testid="sold-out">
      {{ SOLD_OUT_MESSAGE }}
    </p>
    <template v-else-if="!isSoldOut(event)">
      <p class="muted">{{ event.availableSeats }} vagas disponíveis</p>
      <RouterLink v-if="!role" :to="{ name: 'login', query: { next: route.fullPath } }">
        <button type="button" class="small">Entrar para comprar</button>
      </RouterLink>
      <p v-else-if="role === 'organizer'" class="muted">Organizadores não compram pela vitrine.</p>
      <form v-else class="form" data-testid="purchase-form" @submit.prevent="buy">
        <input
          :value="card"
          name="cardNumber"
          inputmode="numeric"
          autocomplete="cc-number"
          placeholder="Número do cartão (16 dígitos)"
          maxlength="19"
          required
          @input="onCardInput"
        />
        <button type="submit" :disabled="busy">Comprar</button>
      </form>
    </template>
  </section>
</template>
