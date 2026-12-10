import { http } from '@/http/client'

export type TicketStatus = 'pending' | 'confirmed' | 'declined' | 'cancelled' | 'refunded'

export interface MyTicket {
  ticketId: string
  code: string
  status: TicketStatus
  checkedIn: boolean
  eventId: string
  eventName: string
  startsAt: string
  priceCents: number
}

export const ticketsRepository = {
  mine: () => http.get<MyTicket[]>('/api/me/tickets'),
}
