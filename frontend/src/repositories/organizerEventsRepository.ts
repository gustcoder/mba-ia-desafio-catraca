import { http } from '@/http/client'

export type EventStatus = 'draft' | 'published' | 'cancelled'

export interface OrganizerEvent {
  id: string
  name: string
  startsAt: string
  venue: string
  capacity: number
  priceCents: number
  status: EventStatus
  occupiedSeats: number
  availableSeats: number
}

export interface EventPayload {
  name: string
  startsAt: string
  venue: string
  capacity: number
  priceCents: number
}

const base = '/api/organizer/events'

export const organizerEventsRepository = {
  list: () => http.get<OrganizerEvent[]>(base),
  get: (id: string) => http.get<OrganizerEvent>(`${base}/${encodeURIComponent(id)}`),
  create: (payload: EventPayload) => http.post<OrganizerEvent>(base, payload),
  update: (id: string, payload: Partial<EventPayload>) =>
    http.patch<OrganizerEvent>(`${base}/${encodeURIComponent(id)}`, payload),
  publish: (id: string) => http.post<OrganizerEvent>(`${base}/${encodeURIComponent(id)}/publish`),
  cancel: (id: string) => http.post<OrganizerEvent>(`${base}/${encodeURIComponent(id)}/cancel`),
}
