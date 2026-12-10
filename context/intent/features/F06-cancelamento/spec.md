# F06 — Cancelamento · Spec

> PRD: [`../../prd.md`](../../prd.md) · Critérios: F06-C01 … F06-C05, X-D07, X-D08, X-D09, X-D10
> Consome: F02 (D07), F03 (D08), F04 (D09), F05 (D10) · Provê para: F07 (D15)
> Decisões: ADR-0002 (lock do evento), ADR-0003 (transição condicional)

## Objetivo

Cancelar um evento publicado de forma irreversível e **imediata**: ele some da vitrine e da API, para de vender, não pode mais ser editado nem republicado, e os ingressos mudam de status na mesma transação. Respostas tardias do gateway não alteram nada.

## Regras (`EventService.cancel`)

Numa única transação:

1. `_owned` (outro dono ou inexistente → `404 event_not_found`).
2. `EventRepository.lock(event_id)` (`FOR UPDATE`): serializa com compras, edição de lotação e outro cancelamento.
3. Status `draft` → `409 event_not_published`; `cancelled` → `409 event_cancelled`.
4. `status = 'cancelled'`, `cancelled_at = now()`.
5. `TicketRepository.bulk_transition(event_id, 'confirmed' → 'refunded')` e `('pending' → 'cancelled')`, ambos `UPDATE ... WHERE event_id = :e AND status = :from`.
6. `commit`.

Consequências, todas vindas de regras que já existem:

| Efeito | Onde já é garantido |
|---|---|
| Sai da vitrine e da API | `list_on_sale` / `get_on_sale` filtram `published` (F02/F03/F05) |
| Não vende | `PurchaseService` exige `published` sob o lock → `404 event_not_available` |
| Não edita nem republica | `EventService.update/publish` → `409 event_cancelled` (F02) |
| Vagas = 0 | `seat_rules.available_seats` (F02) |
| Resposta tardia ignorada | worker aplica só `WHERE status='pending'` e marca a cobrança `ignored` (F04) |

Os estornos ficam registrados só como status `refunded`. Não há gateway real para estornar (fora de escopo).

## API

`POST /api/organizer/events/{id}/cancel` → `200` com o evento (`status: "cancelled"`, `availableSeats: 0`).

## Frontend

Página de gestão:

- Evento `published`: botão **Cancelar evento**, que abre uma confirmação na própria página com o texto "O cancelamento é irreversível: confirmados serão estornados e pendentes cancelados." e os botões **Confirmar cancelamento** e **Voltar**.
- Evento `cancelled`: selo "cancelado", aviso "Evento cancelado: não pode ser editado nem republicado.", formulário desabilitado e sem botão Salvar, sem Publicar e sem Cancelar.
- Camadas: `organizerEventsRepository.cancel` → `organizerEventsService.cancel` → view.

## Testes

- Serviço/API: cancelar publicado; rascunho → `409 event_not_published`; duas vezes → `409 event_cancelled`; outro organizador → `404`; edição e publicação após o cancelamento → `409 event_cancelled`; vitrine, detalhe, `GET /api/partner/events` e compra (vitrine e API) após o cancelamento.
- Transições: confirmados → `refunded`, pendentes → `cancelled`, recusados inalterados.
- Resposta tardia: ingresso `pending` (cobrança agendada) → cancelar → processar a fila após o vencimento → continua `cancelled`, cobrança `ignored`.
- Concorrência: compras e cancelamento disparados juntos → nenhum ingresso `pending`/`confirmed` sobra num evento cancelado.
- e2e: cancelar pela página de gestão; o evento some da vitrine; Meus ingressos mostra estornado/cancelado; o formulário fica bloqueado.
