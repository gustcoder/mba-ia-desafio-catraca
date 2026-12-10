import { http } from '@/http/client'

export interface PublicEvent {
  id: string
  name: string
  startsAt: string
  venue: string
  priceCents: number
  availableSeats: number
}

export interface PurchaseResponse {
  ticketId: string
  code: string
  status: string
}

export const storefrontRepository = {
  list: () => http.get<PublicEvent[]>('/api/events'),
  get: (id: string) => http.get<PublicEvent>(`/api/events/${encodeURIComponent(id)}`),
  purchase: (id: string, cardNumber: string) =>
    http.post<PurchaseResponse>(`/api/events/${encodeURIComponent(id)}/purchases`, { cardNumber }),
}
