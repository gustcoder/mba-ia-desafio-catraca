<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import CheckinForm from '@/components/CheckinForm.vue'
import DashboardPanel from '@/components/DashboardPanel.vue'
import EventForm from '@/components/EventForm.vue'
import type { Dashboard, OrganizerEvent } from '@/repositories/organizerEventsRepository'
import { emptyForm, formFromEvent, toPayload } from '@/services/eventFormService'
import { formatBRL, formatDateTime } from '@/services/format'
import { operationsService } from '@/services/operationsService'
import {
  eventErrorMessage,
  isNotFound,
  organizerEventsService,
  STATUS_LABEL,
} from '@/services/organizerEventsService'

const route = useRoute()
const eventId = computed(() => String(route.params.id))
const event = ref<OrganizerEvent | null>(null)
const notFound = ref(false)
const form = ref(emptyForm())
const error = ref('')
const notice = ref('')
const busy = ref(false)

const isCancelled = computed(() => event.value?.status === 'cancelled')
const dashboard = ref<Dashboard | null>(null)

async function loadDashboard() {
  dashboard.value = await operationsService.dashboard(eventId.value).catch(() => null)
}

function apply(updated: OrganizerEvent) {
  event.value = updated
  form.value = formFromEvent(updated)
}

async function load() {
  try {
    apply(await organizerEventsService.get(eventId.value))
    await loadDashboard()
  } catch (e) {
    if (isNotFound(e)) notFound.value = true
    else error.value = eventErrorMessage(e)
  }
}

async function run(action: () => Promise<OrganizerEvent>, success: string) {
  error.value = ''
  notice.value = ''
  busy.value = true
  try {
    apply(await action())
    notice.value = success
    await loadDashboard()
  } catch (e) {
    error.value = eventErrorMessage(e)
  } finally {
    busy.value = false
  }
}

async function save() {
  const result = toPayload(form.value)
  if (!result.ok) {
    error.value = result.error
    return
  }
  await run(() => organizerEventsService.update(eventId.value, result.payload), 'Alterações salvas.')
}

const publish = () => run(() => organizerEventsService.publish(eventId.value), 'Evento publicado.')

const confirmingCancel = ref(false)
async function cancelEvent() {
  await run(() => organizerEventsService.cancel(eventId.value), 'Evento cancelado.')
  confirmingCancel.value = false
}

onMounted(load)
</script>

<template>
  <section v-if="notFound">
    <h1>Evento não encontrado</h1>
    <p class="muted">Este evento não existe ou não pertence à sua conta.</p>
    <RouterLink to="/organizador">Voltar para meus eventos</RouterLink>
  </section>

  <section v-else-if="event" data-testid="event-manage">
    <div class="row" style="justify-content: space-between">
      <h1>{{ event.name }}</h1>
      <span class="badge" :class="event.status" data-testid="event-status">{{ STATUS_LABEL[event.status] }}</span>
    </div>
    <p class="muted">
      {{ formatDateTime(event.startsAt) }} · {{ event.venue }} · {{ formatBRL(event.priceCents) }} ·
      lotação {{ event.capacity }} · {{ event.availableSeats }} vagas disponíveis
    </p>

    <p v-if="notice" class="notice" role="status">{{ notice }}</p>
    <p v-if="error" class="alert" role="alert">{{ error }}</p>

    <div v-if="event.status === 'draft'" class="row">
      <button type="button" class="small" :disabled="busy" data-testid="publish" @click="publish">Publicar</button>
    </div>

    <div v-if="event.status === 'published'" class="row" data-testid="cancel-area">
      <button
        v-if="!confirmingCancel"
        type="button"
        class="small danger"
        data-testid="cancel"
        @click="confirmingCancel = true"
      >
        Cancelar evento
      </button>
      <template v-else>
        <p class="alert">O cancelamento é irreversível: confirmados serão estornados e pendentes cancelados.</p>
        <button type="button" class="small danger" :disabled="busy" data-testid="confirm-cancel" @click="cancelEvent">
          Confirmar cancelamento
        </button>
        <button type="button" class="small secondary" @click="confirmingCancel = false">Voltar</button>
      </template>
    </div>

    <DashboardPanel v-if="dashboard" :dashboard="dashboard" @refresh="loadDashboard" />

    <CheckinForm :event-id="event.id" @checked="loadDashboard" />

    <h2>Dados do evento</h2>
    <p v-if="isCancelled" class="muted" data-testid="edit-locked">Evento cancelado: não pode ser editado nem republicado.</p>
    <EventForm v-model="form" submit-label="Salvar" :busy="busy" :disabled="isCancelled" @submit="save" />
  </section>
</template>
