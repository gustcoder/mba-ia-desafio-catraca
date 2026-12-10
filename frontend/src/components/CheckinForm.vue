<script setup lang="ts">
import { ref } from 'vue'
import { operationsService } from '@/services/operationsService'

const props = defineProps<{ eventId: string }>()
const emit = defineEmits<{ checked: [] }>()
const code = ref('')
const message = ref('')
const admitted = ref(false)
const busy = ref(false)

async function submit() {
  busy.value = true
  try {
    const result = await operationsService.checkIn(props.eventId, code.value)
    message.value = result.message
    admitted.value = result.result === 'admitted'
    code.value = ''
    emit('checked')
  } catch {
    message.value = 'Não foi possível validar o ingresso.'
    admitted.value = false
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <section data-testid="checkin">
    <h2>Check-in</h2>
    <form class="form" @submit.prevent="submit">
      <input v-model="code" name="code" placeholder="Código do ingresso" autocomplete="off" />
      <button type="submit" class="small" :disabled="busy">Validar</button>
    </form>
    <p v-if="message" :class="admitted ? 'notice' : 'alert'" role="status" data-testid="checkin-message">{{ message }}</p>
  </section>
</template>
