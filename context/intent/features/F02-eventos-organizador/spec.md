# F02 — Eventos do organizador · Spec

> PRD: [`../../prd.md`](../../prd.md) · Critérios: F02-C01 … F02-C09 · Consome: F01 (D01) · Provê para: F03 (D03), F05 (D05), F06 (D07), F07 (D11)
> Decisões: ADR-0001, ADR-0002 (lock + contagem), ADR-0004 (404 para recurso de outro dono)

## Objetivo

O organizador cria, edita e publica os próprios eventos numa página de gestão com URL própria. Esta feature é dona da entidade `Event` e da **regra de ocupação** (R05), usada por compra, cancelamento e painel.

## Modelo

| Tabela | Colunas |
|---|---|
| `events` | `id` (`evt_…`), `organizer_id` (FK users), `name` (1–120), `starts_at` (timestamptz), `venue` (1–200), `capacity` (int, `CHECK >= 1`), `price_cents` (int, `CHECK > 0`), `status` (`draft`\|`published`\|`cancelled`, `CHECK`), `created_at`, `updated_at`, `published_at`, `cancelled_at` |
| `tickets` (mínima) | `id` (`tkt_…`), `event_id` (FK events), `status` (`pending`\|`confirmed`\|`declined`\|`cancelled`\|`refunded`, `CHECK`), `created_at`; índice `(event_id, status)` |

A tabela `tickets` nasce aqui só com o necessário para contar ocupação. A F03 acrescenta código, preço da compra, comprador e canal.

## Regra de ocupação (R05)

`EventRepository`:

- `lock(event_id)`: `SELECT ... FROM events WHERE id = :id FOR UPDATE`.
- `occupied_seats(event_id)`: `COUNT(*) FROM tickets WHERE event_id = :id AND status IN ('pending','confirmed')`.
- `list_on_sale()`: eventos `published` com `available_seats = capacity - ocupadas` (subconsulta agregada, uma query).

`seat_rules.available_seats(event, occupied)`: `0` se `cancelled`, senão `max(capacity - occupied, 0)`.

## Regras na camada de serviço (`EventService`)

| Operação | Regras | Erros |
|---|---|---|
| criar | R01 (campos, lotação ≥ 1, preço > 0, `starts_at > agora`); nasce `draft` | `422 invalid_request`; `422 starts_at_in_past` |
| editar (parcial) | dono; não `cancelled`; `starts_at` resultante `> agora` (R01, sempre ao editar); com lock do evento, `capacity >= ocupadas` (R03) | `404 event_not_found`; `409 event_cancelled`; `422 starts_at_in_past`; `409 capacity_below_occupied` |
| publicar | dono; `draft → published` | `404`; `409 event_cancelled`; `409 already_published` |
| ler / listar | só do dono (R13) | `404 event_not_found` para evento de outro dono ou inexistente |

Mudança de preço não toca ingressos: o preço é copiado para o ingresso no momento da compra (F03).

## API

Prefixo `/api/organizer` (exige `require_organizer`):

| Método | Rota | Corpo / resposta |
|---|---|---|
| `GET` | `/events` | lista dos eventos do organizador |
| `POST` | `/events` | `{name, startsAt, venue, capacity, priceCents}` → `201` evento |
| `GET` | `/events/{id}` | evento (com `occupiedSeats`, `availableSeats`) |
| `PATCH` | `/events/{id}` | campos parciais → `200` evento |
| `POST` | `/events/{id}/publish` | `200` evento |

Pública:

| Método | Rota | Descrição |
|---|---|---|
| `GET` | `/api/events` | eventos à venda (publicados e não cancelados): `id`, `name`, `startsAt`, `venue`, `priceCents`, `availableSeats` |

Formato do evento (organizador): `id`, `name`, `startsAt` (ISO-8601 com offset `-03:00`), `venue`, `capacity`, `priceCents`, `status`, `occupiedSeats`, `availableSeats`.

## Frontend

| Rota | Tela |
|---|---|
| `/organizador` | lista dos próprios eventos (nome, data, status, vagas) + "Novo evento" |
| `/organizador/eventos/novo` | formulário de criação |
| `/organizador/eventos/:id` | **página de gestão** (R04): dados, formulário de edição, botão Publicar; seções reservadas para cancelamento (F06), check-in e painel (F07) |

- Preço digitado em reais (`150,00` ou `150.00`) e convertido em centavos no `eventFormService`; data em `datetime-local`, interpretada como `America/Sao_Paulo` (`-03:00`).
- `404` da API → "Evento não encontrado", sem nenhum dado do evento.
- Camadas: `organizerEventsRepository` (HTTP) → `eventFormService`/`organizerEventsService` → views.

## Testes

- Serviço/API: criação válida/inválida, data passada (criar e editar), publicação, edição de lotação abaixo/igual/acima das ocupadas (com tickets inseridos), isolamento entre organizadores (lista, GET, PATCH, publish → 404), `/api/events` só com publicados.
- Concorrência: edição de lotação concorrente com inserção de ocupação respeita o lock (teste com duas conexões).
- Front: conversão reais ↔ centavos e `datetime-local` ↔ ISO.
