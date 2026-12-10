# F07 — Operação do evento (check-in e painel) · Spec

> PRD: [`../../prd.md`](../../prd.md) · Critérios: F07-C01 … F07-C08, X-D11 … X-D15
> Consome: F02 (D11), F03 (D12), F04 (D13), F05 (D14), F06 (D15)

## Objetivo

Na página de gestão, o organizador valida os ingressos na porta (R10) e acompanha o painel (R12), contando a vitrine e a API.

## Check-in (`CheckinService.check_in(organizer, event_id, raw_code)`)

1. `_owned` (outro dono ou inexistente → `404 event_not_found`, sem dados).
2. `code = raw_code.strip().upper()`.
3. Primeira situação verdadeira, **nesta ordem** (R10):

| # | Situação | `result` | `message` |
|:---:|---|---|---|
| 1 | código não existe ou é de outro evento | `invalid` | `Ingresso inválido para este evento` |
| 2 | evento cancelado | `event_cancelled` | `Evento cancelado` |
| 3 | ingresso não `confirmed` | `not_confirmed` | `Ingresso não confirmado` |
| 4 | já com check-in | `already_used` | `Ingresso já utilizado` |
| 5 | nenhuma das anteriores | `admitted` | `Entrada liberada` |

O passo 5 é atômico: `UPDATE tickets SET checked_in = true, checked_in_at = now() WHERE id = :id AND status = 'confirmed' AND checked_in = false`. Com `rowcount = 0` (duas portas validando ao mesmo tempo ou mudança de status), a situação é reavaliada e a resposta é a mensagem correspondente.

`POST /api/organizer/events/{id}/checkin` `{code}` → `200 {result, message}`. As mensagens saem do backend e a interface as exibe **sem alterar o texto**.

O campo de check-in continua disponível em evento cancelado (opção permitida pelo brief): a lista vale do mesmo jeito e o código válido resulta em `Evento cancelado`.

## Painel (`DashboardService.for_event`)

Uma consulta agregada por evento (vitrine + API, sem filtro de canal):

| Indicador | Definição |
|---|---|
| `confirmed` | `count(*) filter (status = 'confirmed')`, com check-in ou não |
| `pending` | `count(*) filter (status = 'pending')` |
| `checkIns` | `count(*) filter (status = 'confirmed' and checked_in)` |
| `availableSeats` | `seat_rules.available_seats` (R05; cancelado = 0) |
| `revenueCents` | `sum(price_cents) filter (status = 'confirmed')`, com o preço **de cada compra** (R03) |
| `refunded` | `count(*) filter (status = 'refunded')` |

`GET /api/organizer/events/{id}/dashboard` → `200` com esses campos; outro dono → `404`.

## Frontend

Na página de gestão (`/organizador/eventos/:id`):

- seção **Painel**: seis indicadores (Confirmados, Pendentes, Check-ins, Vagas disponíveis, Receita em R$, Estornados), com o botão "Atualizar";
- seção **Check-in**: campo "Código do ingresso" e botão **Validar**; a mensagem do backend aparece logo abaixo; depois de cada validação o painel é recarregado.

Camadas: `organizerEventsRepository.checkIn/dashboard` → `operationsService` (formatação da receita) → componentes `DashboardPanel.vue` e `CheckinForm.vue`.

## Testes

- Check-in: as cinco situações, na ordem (incluindo código de outro evento, código em minúsculas com espaços, cancelado antes de não confirmado); dupla validação concorrente → uma `admitted` e uma `already_used`.
- Painel: cenário do fluxo de aceite (2 compras a R$ 100,00, mudança para R$ 150,00, 1 compra → receita 35000; pendente não entra; recusado não entra; estornado não entra e conta em `refunded`; check-in conta em confirmados e em check-ins); compras da API contam; evento cancelado → 0/0/0/0/0/estornos.
- Isolamento: org B → `404` no check-in e no painel do evento de A.
- e2e: check-in com as mensagens exatas e painel na interface; org B, participante e visitante sem acesso pela URL.
