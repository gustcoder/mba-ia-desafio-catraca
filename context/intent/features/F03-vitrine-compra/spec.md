# F03 — Vitrine e compra · Spec

> PRD: [`../../prd.md`](../../prd.md) · Critérios: F03-C01 … F03-C09, X-D02, X-D03a, X-D03b, X-D03c
> Consome: F01 (D02: sessão de participante), F02 (D03: evento publicado, lock e contagem, preço vigente)
> Provê para: F04 (D04: fila `charges`), F05 (D06: `PurchaseService`), F06 (D08), F07 (D12)
> Decisões: ADR-0002 (lock + contagem), ADR-0003 (fila de cobranças)

## Objetivo

Um único caminho de compra (`PurchaseService`) para todos os canais, que garante R07 sob concorrência e deixa a cobrança enfileirada para o gateway. Mais a vitrine pública e "Meus ingressos".

## Modelo (migração `0003`)

`tickets` ganha:

| Coluna | Tipo | Observação |
|---|---|---|
| `code` | `varchar(8)`, único | alfabeto `ABCDEFGHJKLMNPQRSTUVWXYZ23456789` (sem `I`, `O`, `0`, `1`); gerado com `secrets` |
| `price_cents` | int, `> 0` | **cópia do preço vigente no momento da compra** (R03, R12) |
| `buyer_email` | varchar(254) | e-mail da conta (vitrine) ou do corpo (API) |
| `user_id` | FK users, **nullable** | preenchido só na vitrine; compras da API ficam sem conta |
| `channel` | `storefront` \| `partner` | |
| `checked_in` | bool, default `false` | usado pela F07 |
| `checked_in_at` | timestamptz, nulo | |

Nova tabela `charges` (fila do gateway, contrato com a F04):

| Coluna | Tipo |
|---|---|
| `id` | `chg_…` |
| `ticket_id` | FK tickets, único |
| `card_last4` | `char(4)` (o número completo **não** é persistido) |
| `status` | `queued` \| `scheduled` \| `applied` \| `ignored` |
| `outcome` | `approved` \| `declined` \| nulo |
| `respond_at`, `processed_at` | timestamptz, nulos |
| `created_at` | timestamptz |

A F03 só cria cobranças `queued`; os outros estados são da F04.

## `PurchaseService.purchase(event_id, buyer_email, card_number, channel, user_id=None)`

Ordem (a mesma dos erros da API de parceiros):

1. Cartão com exatamente 16 dígitos, senão `InvalidRequest("invalid_request")`, **antes** de tocar o banco.
2. `EventRepository.lock(event_id)`; inexistente ou status ≠ `published` → `NotFound("event_not_available")`.
3. `occupied_seats >= capacity` → `Conflict("sold_out")` (R07).
4. Cria o ingresso `pending` (R06) com código único (até 5 tentativas em colisão, com savepoint) e `price_cents = event.price_cents`.
5. Cria a cobrança `queued` com os 4 últimos dígitos.
6. `commit`, que libera o lock. A resposta não espera o gateway.

## API

| Método | Rota | Acesso | Resposta |
|---|---|---|---|
| `GET` | `/api/events` | público | (F02) eventos à venda com `availableSeats` |
| `GET` | `/api/events/{id}` | público | evento à venda; senão `404 event_not_available` |
| `POST` | `/api/events/{id}/purchases` | participante | `{cardNumber}` → `202 {ticketId, code, status}`; `422 invalid_request`; `404 event_not_available`; `409 sold_out` |
| `GET` | `/api/me/tickets` | participante | `[{ticketId, code, status, checkedIn, eventId, eventName, startsAt, priceCents}]` |

Organizador chamando a compra → `403`; visitante → `401`.

## Frontend

| Rota | Tela |
|---|---|
| `/` | vitrine: cards com nome, data, local, preço e vagas disponíveis; sem vaga, `Ingressos esgotados` **no lugar** do botão Comprar |
| `/eventos/:id` | detalhe + formulário com o número do cartão; sem vaga, `Ingressos esgotados` no lugar do formulário; `409` na tentativa → `Ingressos esgotados`; visitante vê "Entrar para comprar"; organizador vê aviso de que não compra |
| `/meus-ingressos` | participante: tabela com evento, status (rótulo: pendente, confirmado, recusado, cancelado, estornado) e código |

Depois da compra, redireciona para `/meus-ingressos`.
Camadas: `storefrontRepository`, `ticketsRepository` → `purchaseService` (valida cartão, mapeia erros), `ticketStatus` (rótulos) → views.

## Testes

- `PurchaseService`: cartão inválido não cria ingresso; rascunho/inexistente → `event_not_available`; esgotado → `sold_out`; preço copiado; código no alfabeto e único; cobrança `queued` com `last4`.
- **Concorrência (R07):** 30 threads com sessões independentes comprando um evento de lotação 5 → exatamente 5 sucessos e 25 `sold_out`; ocupadas = 5. Repetido em 3 eventos novos.
- API: guards, `Meus ingressos` só com os ingressos da conta.
- Front: rótulos de status, validação do cartão, mapeamento de erros.
- e2e: compra pela vitrine, `Meus ingressos`, esgotado na vitrine e no detalhe, rascunho fora da vitrine, lotação abaixo das ocupadas rejeitada na página de gestão.
