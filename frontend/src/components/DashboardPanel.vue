<script setup lang="ts">
import { computed } from 'vue'
import type { Dashboard } from '@/repositories/organizerEventsRepository'
import { dashboardItems } from '@/services/operationsService'

const props = defineProps<{ dashboard: Dashboard }>()
const emit = defineEmits<{ refresh: [] }>()
const items = computed(() => dashboardItems(props.dashboard))
</script>

<template>
  <section data-testid="dashboard">
    <div class="row" style="justify-content: space-between">
      <h2>Painel</h2>
      <button type="button" class="small secondary" @click="emit('refresh')">Atualizar</button>
    </div>
    <dl class="stats">
      <div v-for="item in items" :key="item.key" class="stat" :data-testid="`stat-${item.key}`">
        <dt>{{ item.label }}</dt>
        <dd>{{ item.value }}</dd>
      </div>
    </dl>
  </section>
</template>
