# F05 — API de parceiros · Contrato

## Pré-requisitos de ambiente

- Os da F01–F03. `npm run reset && npm run up`; e2e com `npm run e2e`.
- `API=http://localhost:8080` (ou `CATRACA_PORT`), `KEY=catraca-partner-dev-key`. Cookie `a.txt` (org A) para criar/publicar eventos pela API de organizador.
- Nesta branch não há worker: ingressos ficam `pending` (a confirmação é da F04).

## Itens

| ID | Item | Como verificar | Esperado |
|---|---|---|---|
| I01 | 401 nas três rotas | `GET /api/partner/events`, `POST .../purchases`, `GET /api/partner/tickets/x`, sem `X-Api-Key` e com `X-Api-Key: errada` | `401 {"error":"unauthorized"}` nos 6 casos |
| I02 | Listagem segue o contrato | org A cria rascunho e publica outro (lotação 2, R$ 100,00); `curl -s -H "X-Api-Key: $KEY" $API/api/partner/events` | só o publicado; objeto com exatamente `id`, `name`, `startsAt`, `priceCents: 10000`, `availableSeats: 2`; `id` string |
| I03 | Compra válida | `POST /api/partner/events/$E/purchases` `{"buyerEmail":"t2@example.com","cardNumber":"4000000000000004"}` | `202 {"ticketId":…,"code":…,"status":"pending"}`; listagem passa a `availableSeats: 1` |
| I04 | Corpo inválido | `cardNumber:"123"`; sem `buyerEmail`; `buyerEmail:"x"`; corpo `{}`; JSON quebrado | `422 {"error":"invalid_request"}` em todos |
| I05 | Ordem 422 antes de 404 | corpo inválido em `eventId` inexistente | `422 invalid_request` |
| I06 | Evento indisponível | corpo válido em: inexistente; rascunho | `404 {"error":"event_not_available"}` |
| I07 | Esgotado | completar a lotação; nova compra | `409 {"error":"sold_out"}` |
| I08 | Rajada (R07) | `npm run burst` (2 rodadas, eventos novos de lotação 5; 30 compras com `xargs -P 30`) e o comando literal do fluxo de aceite num evento novo | em cada rodada, exatamente `5 202` e `25 409` |
| I09 | Consulta de ingresso | `GET /api/partner/tickets/$T` (compra da API) e de um ingresso comprado na vitrine; `GET .../tickets/tkt_naoexiste` | `200` com exatamente `ticketId`, `code`, `eventId`, `status`, `checkedIn:false`; inexistente → `404 {"error":"ticket_not_found"}` |
| I10 | Compra da API sem conta | `select user_id, channel from tickets where id='$T'` | `user_id` nulo; `channel = partner` |
| I11 | Mesma vaga da vitrine (X-D06) | `npm run e2e -- f05`; e via curl: evento de lotação 1 comprado pela vitrine → compra pela API | e2e: esgotado pela API → vitrine mostra `Ingressos esgotados`; curl: `409 sold_out` |
| I12 | Testes automatizados | `npm run gates` | passa; inclui `tests/test_partner_api.py` |

## Mapeamento critério → itens

| Critério | Itens |
|---|---|
| F05-C01 | I01 |
| F05-C02 | I02 |
| F05-C03 | I03 |
| F05-C04 | I04, I05 |
| F05-C05 | I06 |
| F05-C06 | I07 |
| F05-C07 | I08, I12 |
| F05-C08 | I09 |
| F05-C09 | I10 |
| X-D05 (F02 → F05) | I02, I06 |
| X-D06 (F03 → F05) | I11 |
