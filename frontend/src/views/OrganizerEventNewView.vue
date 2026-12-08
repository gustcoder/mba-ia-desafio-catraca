<script setup lang="ts">
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import EventForm from '@/components/EventForm.vue'
import { emptyForm, toPayload } from '@/services/eventFormService'
import { eventErrorMessage, organizerEventsService } from '@/services/organizerEventsService'

const router = useRouter()
const form = ref(emptyForm())
const error = ref('')
const busy = ref(false)

async function submit() {
  error.value = ''
  const result = toPayload(form.value)
  if (!result.ok) {
    error.value = result.error
    return
  }
  busy.value = true
  try {
    const created = await organizerEventsService.create(result.payload)
    await router.push(`/organizador/eventos/${created.id}`)
  } catch (e) {
    error.value = eventErrorMessage(e)
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <section>
    <h1>Novo evento</h1>
    <p class="muted">O evento nasce como rascunho; publique-o na página de gestão para abrir as vendas.</p>
    <EventForm v-model="form" submit-label="Criar" :busy="busy" @submit="submit">
      <p v-if="error" class="alert" role="alert">{{ error }}</p>
    </EventForm>
  </section>
</template>
