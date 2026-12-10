import { describe, expect, it } from 'vitest'
import { ApiError } from '@/http/client'
import {
  isSoldOut,
  formatCardInput,
  isValidCard,
  normalizeCard,
  purchaseErrorMessage,
  SOLD_OUT_MESSAGE,
} from '@/services/purchaseService'
import { ticketStatusLabel } from '@/services/ticketStatus'

describe('purchaseService', () => {
  it('valida cartão de 16 dígitos', () => {
    expect(isValidCard('4000000000000001')).toBe(true)
    expect(isValidCard('4000 0000 0000 0001')).toBe(true)
    expect(normalizeCard('4000-0000-0000-0001')).toBe('4000000000000001')
    expect(isValidCard('123')).toBe(false)
    expect(isValidCard('40000000000000011')).toBe(false)
    expect(isValidCard('400000000000000a')).toBe(false)
  })

  it('mapeia sold_out para a mensagem exata', () => {
    expect(purchaseErrorMessage(new ApiError(409, 'sold_out'))).toBe('Ingressos esgotados')
    expect(SOLD_OUT_MESSAGE).toBe('Ingressos esgotados')
    expect(isSoldOut({ availableSeats: 0 })).toBe(true)
    expect(isSoldOut({ availableSeats: 1 })).toBe(false)
  })
})

describe('ticketStatus', () => {
  it('usa os rótulos em português', () => {
    expect(['pending', 'confirmed', 'declined', 'cancelled', 'refunded'].map(ticketStatusLabel)).toEqual([
      'pendente',
      'confirmado',
      'recusado',
      'cancelado',
      'estornado',
    ])
  })

  it('máscara do cartão: só dígitos, no máximo 16, em grupos de 4', () => {
    expect(formatCardInput('4000000000000001')).toBe('4000 0000 0000 0001')
    expect(formatCardInput('4000 0000 0000 0001 234')).toBe('4000 0000 0000 0001')
    expect(formatCardInput('4000-0000-0000-0001')).toBe('4000 0000 0000 0001')
    expect(formatCardInput('40a00')).toBe('4000')
    expect(formatCardInput('40000')).toBe('4000 0')
    expect(formatCardInput('')).toBe('')
    expect(isValidCard(formatCardInput('4111111111114567999'))).toBe(true)
  })
})
