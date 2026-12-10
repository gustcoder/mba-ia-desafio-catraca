import type { HistoryEntry, HistoryType, MyTicket } from '@/repositories/ticketsRepository'
import { formatDateTime } from '@/services/format'

const TEXT: Record<Exclude<HistoryType, 'purchased'>, string> = {
  awaiting_payment: 'Aguardando a resposta da operadora do cartão',
  payment_approved: 'Pagamento aprovado',
  payment_declined:
    'Pagamento recusado pela operadora do cartão. Nenhum valor foi cobrado; para tentar de novo, faça uma nova compra com outro cartão.',
  event_cancelled_refunded: 'Evento cancelado pelo organizador. O valor pago foi estornado.',
  event_cancelled_unpaid:
    'Evento cancelado pelo organizador antes da confirmação do pagamento. Nenhum valor foi cobrado.',
  late_response_ignored: 'A resposta da operadora chegou depois do cancelamento e foi desconsiderada.',
  checked_in: 'Entrada registrada no evento',
}

export interface HistoryLine {
  type: HistoryType
  when: string
  text: string
}

export function historyText(entry: HistoryEntry, cardLast4: string | null): string {
  if (entry.type === 'purchased') {
    return cardLast4 ? `Compra registrada com o cartão final ${cardLast4}` : 'Compra registrada'
  }
  return TEXT[entry.type] ?? entry.type
}

/** F08: linhas do histórico na ordem que vem da API (já cronológica). */
export function historyLines(ticket: Pick<MyTicket, 'history' | 'cardLast4'>): HistoryLine[] {
  return ticket.history.map((entry) => ({
    type: entry.type,
    when: entry.at ? formatDateTime(entry.at) : '',
    text: historyText(entry, ticket.cardLast4),
  }))
}
