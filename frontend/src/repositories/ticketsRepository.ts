import { http } from '@/http/client'

export type TicketStatus = 'pending' | 'confirmed' | 'declined' | 'cancelled' | 'refunded'

export type HistoryType =
  | 'purchased'
  | 'awaiting_payment'
  | 'payment_approved'
  | 'payment_declined'
  | 'event_cancelled_refunded'
  | 'event_cancelled_unpaid'
  | 'late_response_ignored'
  | 'checked_in'

export interface HistoryEntry {
  type: HistoryType
  at: string | null
}

export interface MyTicket {
  ticketId: string
  code: string
  status: TicketStatus
  checkedIn: boolean
  eventId: string
  eventName: string
  startsAt: string
  priceCents: number
  cardLast4: string | null
  history: HistoryEntry[]
}

export const ticketsRepository = {
  mine: () => http.get<MyTicket[]>('/api/me/tickets'),
}
