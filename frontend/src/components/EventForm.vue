<script setup lang="ts">
import type { EventForm } from '@/services/eventFormService'

defineProps<{ submitLabel: string; busy?: boolean; disabled?: boolean }>()
const form = defineModel<EventForm>({ required: true })
const emit = defineEmits<{ submit: [] }>()
</script>

<template>
  <form class="form wide" data-testid="event-form" @submit.prevent="emit('submit')">
    <label>Nome<input v-model="form.name" name="name" :disabled="disabled" required /></label>
    <label>Data e hora de início<input v-model="form.startsAt" name="startsAt" type="datetime-local" :disabled="disabled" required /></label>
    <label>Local<input v-model="form.venue" name="venue" :disabled="disabled" required /></label>
    <label>Lotação<input v-model="form.capacity" name="capacity" type="number" min="1" step="1" :disabled="disabled" required /></label>
    <label>Preço (R$)<input v-model="form.price" name="price" inputmode="decimal" placeholder="150,00" :disabled="disabled" required /></label>
    <slot />
    <button v-if="!disabled" type="submit" :disabled="busy">{{ submitLabel }}</button>
  </form>
</template>
