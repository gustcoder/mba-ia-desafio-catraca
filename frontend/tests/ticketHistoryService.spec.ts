import { describe, expect, it } from 'vitest'
import { historyLines, historyText } from '@/services/ticketHistoryService'

describe('ticketHistoryService', () => {
  it('explica a recusa com o final do cartão', () => {
    const lines = historyLines({
      cardLast4: '4567',
      history: [
        { type: 'purchased', at: '2026-12-10T12:04:48-03:00' },
        { type: 'payment_declined', at: '2026-12-10T12:04:53-03:00' },
      ],
    })
    expect(lines.map((l) => l.text)).toEqual([
      'Compra registrada com o cartão final 4567',
      'Pagamento recusado pela operadora do cartão. Nenhum valor foi cobrado; para tentar de novo, faça uma nova compra com outro cartão.',
    ])
    expect(lines[0].when).toContain('12:04')
  })

  it('pendente mostra a espera sem horário', () => {
    const [, waiting] = historyLines({
      cardLast4: '0003',
      history: [
        { type: 'purchased', at: '2026-12-10T12:00:00-03:00' },
        { type: 'awaiting_payment', at: null },
      ],
    })
    expect(waiting).toEqual({
      type: 'awaiting_payment',
      when: '',
      text: 'Aguardando a resposta da operadora do cartão',
    })
  })

  it('textos de cancelamento, resposta tardia e check-in', () => {
    expect(historyText({ type: 'event_cancelled_refunded', at: null }, null)).toBe(
      'Evento cancelado pelo organizador. O valor pago foi estornado.',
    )
    expect(historyText({ type: 'event_cancelled_unpaid', at: null }, null)).toBe(
      'Evento cancelado pelo organizador antes da confirmação do pagamento. Nenhum valor foi cobrado.',
    )
    expect(historyText({ type: 'late_response_ignored', at: null }, null)).toBe(
      'A resposta da operadora chegou depois do cancelamento e foi desconsiderada.',
    )
    expect(historyText({ type: 'checked_in', at: null }, null)).toBe('Entrada registrada no evento')
    expect(historyText({ type: 'purchased', at: null }, null)).toBe('Compra registrada')
  })
})
