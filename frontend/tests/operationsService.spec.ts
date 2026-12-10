import { describe, expect, it } from 'vitest'
import { dashboardItems } from '@/services/operationsService'

describe('operationsService', () => {
  it('lista os seis indicadores do painel na ordem, com a receita em reais', () => {
    const items = dashboardItems({
      confirmed: 3,
      pending: 0,
      checkIns: 1,
      availableSeats: 0,
      revenueCents: 35000,
      refunded: 0,
    })
    expect(items.map((i) => i.label)).toEqual([
      'Confirmados',
      'Pendentes',
      'Check-ins',
      'Vagas disponíveis',
      'Receita',
      'Estornados',
    ])
    expect(items.find((i) => i.key === 'revenueCents')?.value).toMatch(/^R\$\s350,00$/)
  })
})
