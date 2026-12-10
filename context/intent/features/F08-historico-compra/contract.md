# F08 — Histórico da compra · Contrato

## Pré-requisitos de ambiente

- Stack completa: `npm run reset && npm run up` (gateway no modo padrão). e2e: `npm run e2e`.
- `WEB=API=http://localhost:8080`, `KEY=catraca-partner-dev-key`; cookies: `p.txt` (participante da seed), `a.txt` (org A).
- Cenário: org A cria e publica `$E1` (lotação 5, R$ 50,00) e `$E2` (lotação 5, R$ 30,00). Com `p.txt`, compras na vitrine (`POST /api/events/{id}/purchases`):
  `$TA` em E1 com `4000000000000001`; `$TB` em E1 com `4111111111114567`; `$TC` em E2 com `4000000000000003`; `$TD` em E2 com `4000000000000001`.
  Logo após a compra de `$TC` (antes de 30 s), consultar o histórico; depois esperar `$TD` confirmar e org A cancelar E2 (antes de 30 s da compra de `$TC`); esperar 45 s da compra de `$TC`. Org A faz o check-in do código de `$TA` em E1.

## Itens

| ID | Item | Como verificar | Esperado |
|---|---|---|---|
| I01 | Campos novos sem mudar os antigos | `GET /api/me/tickets` com `p.txt` | cada item tem os campos anteriores + `cardLast4` e `history`; `$TA` com `cardLast4 "0001"` |
| I02 | Aprovado e check-in | histórico de `$TA` | `purchased`, `payment_approved`, `checked_in`, nessa ordem, com `at` crescente e offset `-03:00` |
| I03 | Recusado (motivo do pedido) | histórico de `$TB` | `cardLast4 "4567"`; `purchased`, `payment_declined`; status `declined` |
| I04 | Pendente não antecipa resultado | histórico de `$TC` consultado antes de 30 s, conferindo no banco que a cobrança já está `scheduled` com `outcome` | só `purchased` e `awaiting_payment` (`at null`, por último) |
| I05 | Cancelamento com estorno | histórico de `$TD` após o cancelamento | `purchased`, `payment_approved`, `event_cancelled_refunded`; status `refunded` |
| I06 | Cancelamento antes do pagamento e resposta tardia | histórico de `$TC` após 45 s | `purchased`, `event_cancelled_unpaid`, `late_response_ignored`; status `cancelled`; cobrança `ignored` no banco |
| I07 | Isolamento (R09) | `GET /api/me/tickets` com outra conta de participante; visitante; org A | outra conta não vê `$TA`…`$TD`; `401`; `403` |
| I08 | Contrato da API de parceiros intacto | `GET /api/partner/tickets/{id}` de uma compra pela API | exatamente os campos de antes, sem `history` nem `cardLast4` |
| I09 | Interface | `npm run e2e -- f08` | passam "detalhes explicam a recusa", "detalhes de pagamento aprovado e check-in" e "detalhes de evento cancelado" |
| I10 | Testes automatizados | `npm run gates` | passa; inclui `tests/test_ticket_history.py` e `tests/ticketHistoryService.spec.ts` |

## Mapeamento critério → itens

| Critério | Itens |
|---|---|
| F08-C01 | I01, I02, I09 |
| F08-C02 | I03, I09 |
| F08-C03 | I04 |
| F08-C04 | I05, I06, I09 |
| F08-C05 | I02 |
| F08-C06 | I07, I08 |
| X-D16 (F04 → F08) | I03, I04, I06 |
| X-D17 (F06 → F08) | I05, I06 |
| X-D18 (F03 → F08) | I01, I07 |
| X-D19 (F07 → F08) | I02 |
