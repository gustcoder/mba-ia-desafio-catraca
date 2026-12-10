# F05 — API de parceiros · Spec

> PRD: [`../../prd.md`](../../prd.md) · Critérios: F05-C01 … F05-C09, X-D05, X-D06
> Consome: F02 (D05: eventos à venda, vagas), F03 (D06: `PurchaseService`, ingressos) · Provê para: F06 (D10), F07 (D14)
> Decisões: ADR-0002, ADR-0004 · Wave **W4**, em paralelo com a F04 (branch `feat/F05-api-parceiros`)

## Contrato fixo

Base `/api/partner`. **Toda** rota exige `X-Api-Key` igual a `PARTNER_API_KEY` (padrão `catraca-partner-dev-key`), comparada com `hmac.compare_digest`. Sem a chave ou com chave inválida: `401 {"error":"unauthorized"}`.

| Método | Rota | Sucesso |
|---|---|---|
| `GET` | `/events` | `200` `[{id, name, startsAt, priceCents, availableSeats}]`: só publicados e não cancelados; **apenas esses campos** |
| `POST` | `/events/{eventId}/purchases` | `202 {ticketId, code, status:"pending"}` |
| `GET` | `/tickets/{ticketId}` | `200 {ticketId, code, eventId, status, checkedIn}`: ingressos de qualquer canal |

Erros da compra, **nesta ordem**: `401 unauthorized` → `422 invalid_request` (JSON inválido, campo faltando, tipo errado, e-mail mal formado, cartão sem exatamente 16 dígitos) → `404 event_not_available` (inexistente, rascunho, cancelado) → `409 sold_out`.
Consulta: `404 ticket_not_found`.

## Implementação

- `api/routers/partner.py`: a dependência de router `require_partner_key` roda antes de tudo. O corpo da compra é lido **manualmente** (`await request.json()` + `PartnerPurchaseIn.model_validate`), e qualquer falha vira `422 invalid_request`. Isso garante a ordem 401 → 422 → 404 → 409 independentemente da ordem interna de validação do FastAPI.
- `PartnerPurchaseIn`: `buyerEmail: Email` (mesmo validador do cadastro), `cardNumber: str` (o formato de 16 dígitos é validado no `PurchaseService`, que já devolve `invalid_request` antes de tocar o banco).
- Compra: `PurchaseService.purchase(event_id, buyer_email, card_number, channel="partner", user_id=None)`, o **mesmo** caminho da vitrine (R07 garantida pelo lock do evento; compra não vinculada a conta).
- Listagem: `EventService.list_on_sale()` (F02) → mapeamento para os 5 campos do contrato.
- Consulta: `PartnerService.get_ticket(id)` → `TicketRepository.get`.

## Prova de R07 pela linha de comando

`scripts/burst.sh` (`npm run burst`, aceita `-- <rodadas>`, padrão 2): faz login como org A, cria e publica um evento novo de lotação 5 por rodada e dispara 30 compras simultâneas com `xargs -P 30` + `curl`, como no fluxo de aceite. Imprime a contagem de status por rodada e falha se não for exatamente `5×202` e `25×409`.

## Testes

- Contrato: campos exatos, status HTTP e corpos de erro das três rotas; 401 sem chave e com chave errada (nas três); ordem dos erros (`422` em evento inexistente com corpo inválido; `404` em rascunho com corpo válido; `409` esgotado).
- Concorrência pela API: 30 threads com `TestClient` independentes → 5×`202`, 25×`409`.
- Integração: compra pela API ocupa a mesma vaga da vitrine (X-D06); rascunho fora da listagem e publicado dentro, com `priceCents`/`availableSeats` (X-D05); ingresso da vitrine consultável pela API; compra pela API sem `user_id`.
- e2e: esgotado por compras da API → vitrine mostra `Ingressos esgotados`.
