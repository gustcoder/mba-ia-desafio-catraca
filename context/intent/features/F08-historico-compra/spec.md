# F08 — Histórico da compra em "Meus ingressos" · Spec

> PRD: [`../../prd.md`](../../prd.md) · Critérios: F08-C01 … F08-C06, X-D16 … X-D19
> Consome: F03 (D18: ingresso e cobrança), F04 (D16: estado da cobrança), F06 (D17: cancelamento), F07 (D19: check-in)
> Origem: pedido do Gustavo em 2026-12-10, depois da entrega das F01–F07. Implementada fora das waves, em branch própria com PR.

## Objetivo

Hoje "Meus ingressos" mostra só o status (ex.: `recusado`). O participante não sabe o que aconteceu com o pedido. A F08 acrescenta a cada ingresso um **histórico** com os passos da compra, para que uma recusa ou um cancelamento se expliquem sozinhos.

O gateway simulado devolve apenas aprovado/recusado, sem código de motivo; o histórico explica o que o produto sabe: final do cartão, horários e o resultado.

## Backend

`GET /api/me/tickets` (R09: só ingressos da própria conta) ganha dois campos em cada item; os campos existentes não mudam:

| Campo | Tipo | Conteúdo |
|---|---|---|
| `cardLast4` | `string \| null` | final do cartão da cobrança (`null` só se o ingresso não tiver cobrança) |
| `history` | `{type, at}[]` | passos em ordem cronológica; `at` em ISO-8601 com offset de `America/Sao_Paulo`, ou `null` |

Regras de montagem (`TicketService.history`), nesta ordem:

| `type` | Quando entra | `at` |
|---|---|---|
| `purchased` | sempre | `tickets.created_at` |
| `payment_approved` | cobrança `applied` com `outcome = approved` | `charges.processed_at` |
| `payment_declined` | cobrança `applied` com `outcome = declined` | `charges.processed_at` |
| `event_cancelled_refunded` | ingresso `refunded` | `events.cancelled_at` |
| `event_cancelled_unpaid` | ingresso `cancelled` | `events.cancelled_at` |
| `late_response_ignored` | cobrança `ignored` | `charges.processed_at` |
| `checked_in` | `checked_in = true` | `tickets.checked_in_at` |
| `awaiting_payment` | ingresso `pending` (cobrança ainda não aplicada) | `null`, sempre por último |

- O resultado do gateway **não é antecipado**: uma cobrança `scheduled` já tem `outcome` gravado, mas enquanto não for `applied` o histórico mostra só `awaiting_payment` (o status do ingresso continua `pending`, R06/R08).
- Itens com `at` são ordenados por `at`; `awaiting_payment` fica no fim.
- O número completo do cartão nunca é gravado nem exposto; só o final.
- A API de parceiros (contrato fixo) não muda.

## Frontend

- Camadas: `ticketsRepository` (tipos novos) → `ticketHistoryService` (texto de cada passo; função pura testada com vitest) → `MyTicketsView`.
- Cada linha de "Meus ingressos" ganha o botão **Detalhes**, que abre/fecha logo abaixo a lista do histórico (`data-testid="ticket-history"`, itens `history-entry`), com o horário formatado em `America/Sao_Paulo`.

Textos (exibidos exatamente assim):

| `type` | Texto |
|---|---|
| `purchased` | `Compra registrada com o cartão final XXXX` (sem cartão: `Compra registrada`) |
| `awaiting_payment` | `Aguardando a resposta da operadora do cartão` |
| `payment_approved` | `Pagamento aprovado` |
| `payment_declined` | `Pagamento recusado pela operadora do cartão. Nenhum valor foi cobrado; para tentar de novo, faça uma nova compra com outro cartão.` |
| `event_cancelled_refunded` | `Evento cancelado pelo organizador. O valor pago foi estornado.` |
| `event_cancelled_unpaid` | `Evento cancelado pelo organizador antes da confirmação do pagamento. Nenhum valor foi cobrado.` |
| `late_response_ignored` | `A resposta da operadora chegou depois do cancelamento e foi desconsiderada.` |
| `checked_in` | `Entrada registrada no evento` |

## Fora de escopo

Página separada de transações, filtros, exportação, atualização em tempo real, motivo detalhado de recusa (o gateway não fornece) e qualquer visão para organizador ou parceiro.
