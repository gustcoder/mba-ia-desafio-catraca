import type { EventPayload, OrganizerEvent } from '@/repositories/organizerEventsRepository'

/** Offset fixo de America/Sao_Paulo (sem horário de verão desde 2019). */
const SP_OFFSET = '-03:00'

export interface EventForm {
  name: string
  startsAt: string // valor de <input type="datetime-local">, ex.: 2027-01-10T21:00
  venue: string
  capacity: string
  price: string // em reais, ex.: 150,00
}

export function emptyForm(): EventForm {
  return { name: '', startsAt: '', venue: '', capacity: '', price: '' }
}

/** "150,00" | "150.00" | "1.500,50" | "150" → centavos; inválido → null. */
export function parsePriceToCents(input: string): number | null {
  let value = input.trim().replace(/^R\$\s*/, '')
  if (!value) return null
  if (value.includes(',')) value = value.replace(/\./g, '').replace(',', '.')
  if (!/^\d+(\.\d{1,2})?$/.test(value)) return null
  return Math.round(Number(value) * 100)
}

export function centsToInput(cents: number): string {
  return (cents / 100).toFixed(2).replace('.', ',')
}

export function localInputToIso(local: string): string {
  return `${local.length === 16 ? `${local}:00` : local}${SP_OFFSET}`
}

export function isoToLocalInput(iso: string): string {
  const parts = new Intl.DateTimeFormat('sv-SE', {
    timeZone: 'America/Sao_Paulo',
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
    hourCycle: 'h23',
  }).format(new Date(iso))
  return parts.replace(' ', 'T')
}

export function formFromEvent(event: OrganizerEvent): EventForm {
  return {
    name: event.name,
    startsAt: isoToLocalInput(event.startsAt),
    venue: event.venue,
    capacity: String(event.capacity),
    price: centsToInput(event.priceCents),
  }
}

export type FormResult = { ok: true; payload: EventPayload } | { ok: false; error: string }

export function toPayload(form: EventForm): FormResult {
  if (!form.name.trim()) return { ok: false, error: 'Informe o nome do evento.' }
  if (!form.startsAt) return { ok: false, error: 'Informe a data e a hora de início.' }
  if (!form.venue.trim()) return { ok: false, error: 'Informe o local.' }
  const capacity = Number(form.capacity)
  if (!Number.isInteger(capacity) || capacity < 1) return { ok: false, error: 'A lotação deve ser um inteiro maior ou igual a 1.' }
  const priceCents = parsePriceToCents(form.price)
  if (priceCents === null || priceCents <= 0) return { ok: false, error: 'O preço deve ser maior que zero (ex.: 150,00).' }
  return {
    ok: true,
    payload: {
      name: form.name.trim(),
      startsAt: localInputToIso(form.startsAt),
      venue: form.venue.trim(),
      capacity,
      priceCents,
    },
  }
}
