import { ApiError } from '@/http/client'
import { storefrontRepository, type PublicEvent } from '@/repositories/storefrontRepository'
import { ticketsRepository } from '@/repositories/ticketsRepository'

export const SOLD_OUT_MESSAGE = 'Ingressos esgotados'

export function normalizeCard(input: string): string {
  return input.replace(/[\s-]/g, '')
}

export function isValidCard(input: string): boolean {
  return /^\d{16}$/.test(normalizeCard(input))
}

export function isSoldOut(event: Pick<PublicEvent, 'availableSeats'>): boolean {
  return event.availableSeats <= 0
}

export function purchaseErrorMessage(error: unknown): string {
  if (error instanceof ApiError) {
    if (error.code === 'sold_out') return SOLD_OUT_MESSAGE
    if (error.code === 'event_not_available') return 'Este evento não está mais à venda.'
    if (error.code === 'invalid_request') return 'O número do cartão deve ter 16 dígitos.'
    if (error.status === 401) return 'Entre na sua conta para comprar.'
    if (error.status === 403) return 'Apenas participantes compram pela vitrine.'
  }
  return 'Não foi possível concluir a compra. Tente novamente.'
}

export const purchaseService = {
  listOnSale: () => storefrontRepository.list(),
  getOnSale: (id: string) => storefrontRepository.get(id),
  purchase: (id: string, card: string) => storefrontRepository.purchase(id, normalizeCard(card)),
  myTickets: () => ticketsRepository.mine(),
}
