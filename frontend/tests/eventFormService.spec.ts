import { describe, expect, it } from 'vitest'
import {
  centsToInput,
  isoToLocalInput,
  localInputToIso,
  parsePriceToCents,
  toPayload,
} from '@/services/eventFormService'

describe('eventFormService', () => {
  it('converte preço em reais para centavos', () => {
    expect(parsePriceToCents('150,00')).toBe(15000)
    expect(parsePriceToCents('150.00')).toBe(15000)
    expect(parsePriceToCents('R$ 1.500,50')).toBe(150050)
    expect(parsePriceToCents('20')).toBe(2000)
    expect(parsePriceToCents('abc')).toBeNull()
    expect(parsePriceToCents('')).toBeNull()
    expect(centsToInput(15000)).toBe('150,00')
  })

  it('interpreta datetime-local no fuso de São Paulo', () => {
    expect(localInputToIso('2027-01-10T21:00')).toBe('2027-01-10T21:00:00-03:00')
    expect(isoToLocalInput('2027-01-11T00:00:00Z')).toBe('2027-01-10T21:00')
  })

  it('valida lotação e preço', () => {
    const base = { name: 'X', startsAt: '2027-01-10T21:00', venue: 'Y', capacity: '2', price: '100,00' }
    expect(toPayload(base)).toEqual({
      ok: true,
      payload: { name: 'X', startsAt: '2027-01-10T21:00:00-03:00', venue: 'Y', capacity: 2, priceCents: 10000 },
    })
    expect(toPayload({ ...base, capacity: '0' }).ok).toBe(false)
    expect(toPayload({ ...base, capacity: '1.5' }).ok).toBe(false)
    expect(toPayload({ ...base, price: '0' }).ok).toBe(false)
  })
})
