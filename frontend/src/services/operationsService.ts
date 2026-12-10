import { organizerEventsRepository, type Dashboard } from '@/repositories/organizerEventsRepository'
import { formatBRL } from '@/services/format'

export interface DashboardItem {
  key: keyof Dashboard
  label: string
  value: string
}

/** Ordem e rótulos dos indicadores do painel (R12). */
export function dashboardItems(d: Dashboard): DashboardItem[] {
  return [
    { key: 'confirmed', label: 'Confirmados', value: String(d.confirmed) },
    { key: 'pending', label: 'Pendentes', value: String(d.pending) },
    { key: 'checkIns', label: 'Check-ins', value: String(d.checkIns) },
    { key: 'availableSeats', label: 'Vagas disponíveis', value: String(d.availableSeats) },
    { key: 'revenueCents', label: 'Receita', value: formatBRL(d.revenueCents) },
    { key: 'refunded', label: 'Estornados', value: String(d.refunded) },
  ]
}

export const operationsService = {
  dashboard: (eventId: string) => organizerEventsRepository.dashboard(eventId),
  /** A mensagem vem pronta do backend e é exibida sem alteração (R10). */
  checkIn: (eventId: string, code: string) => organizerEventsRepository.checkIn(eventId, code),
}
