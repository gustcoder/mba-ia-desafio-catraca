import type { TicketStatus } from '@/repositories/ticketsRepository'

/** Na interface aparece o rótulo; na API, o valor. */
export const TICKET_STATUS_LABEL: Record<TicketStatus, string> = {
  pending: 'pendente',
  confirmed: 'confirmado',
  declined: 'recusado',
  cancelled: 'cancelado',
  refunded: 'estornado',
}

export function ticketStatusLabel(status: string): string {
  return TICKET_STATUS_LABEL[status as TicketStatus] ?? status
}
