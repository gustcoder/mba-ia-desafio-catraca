# F03 — Vitrine e compra · Contrato

## Pré-requisitos de ambiente

- Os da F01/F02. `npm run reset && npm run up`; testes de interface com `npm run e2e`.
- `WEB=http://localhost:8080`; cookies `a.txt` (org A) e `p.txt` (participante da seed) via `POST /api/auth/login`.
- Sem gateway nesta feature: os ingressos permanecem `pending` (a confirmação é da F04).
- Cartão válido de exemplo: `4000000000000001`.

## Itens

| ID | Item | Como verificar | Esperado |
|---|---|---|---|
| I01 | Vitrine pública | org A cria e publica evento (lotação 2, R$ 100,00); deslogado: `GET /api/events` e `npm run e2e -- f03` | evento listado com `availableSeats: 2`, `priceCents: 10000`; e2e mostra o card na vitrine |
| I02 | Rascunho fora da vitrine (X-D03a) | org A cria rascunho; `GET /api/events`; `GET /api/events/{id}`; publica; repete | antes: ausente e `404 event_not_available`; depois: presente |
| I03 | Compra nasce pendente e ocupa vaga | `POST /api/events/{id}/purchases` com `p.txt` e `{"cardNumber":"4000000000000001"}`; `GET /api/events` | `202` com `ticketId`, `code` (8 caracteres, `[A-HJ-NP-Z2-9]`), `status: "pending"`; `availableSeats` cai de 2 para 1 |
| I04 | Cartão inválido não cria ingresso | compras com `"123"`, `"40000000000000011"`, `"400000000000000a"`; contar ingressos do evento no banco antes/depois | `422 invalid_request`; contagem inalterada |
| I05 | Esgotado na API da vitrine | completar a lotação; nova compra | `409 sold_out` |
| I06 | Esgotado na interface | `npm run e2e -- f03` (teste "esgotado") | o card da vitrine mostra `Ingressos esgotados` no lugar de Comprar; a tentativa no detalhe mostra `Ingressos esgotados` |
| I07 | Concorrência (R07) | `npm run gates` (teste `test_concurrent_purchases_never_oversell`) | passa: 30 compras simultâneas, lotação 5 → 5 sucessos, 25 `sold_out`, em 3 eventos |
| I08 | Preço da compra (X-D03c) | compra a R$ 100,00; org A muda o preço para R$ 150,00; nova compra; consultar `price_cents` dos dois ingressos no banco | `10000` e `15000` |
| I09 | Lotação vs pendentes da vitrine (X-D03b) | evento de lotação 3 com 2 compras pendentes pela vitrine; org A: `PATCH capacity:1` e `PATCH capacity:4` | `409 capacity_below_occupied`; `200` |
| I10 | Meus ingressos | `GET /api/me/tickets` com `p.txt`; `npm run e2e -- f03` | lista com evento, status e código de cada compra; na interface, rótulo `pendente` e o código |
| I11 | Conta nova compra e vê os ingressos (X-D02) | e2e: cadastro de conta nova → compra → Meus ingressos; participante da seed não vê o ingresso da conta nova | passa |
| I12 | Guards | compra sem cookie; com cookie de organizador; `GET /api/me/tickets` sem cookie | `401`; `403`; `401` |
| I13 | Cobrança enfileirada | após I03: `select status, card_last4 from charges where ticket_id = '<ticketId>'` | `queued`, `0001`; nenhuma coluna com o número completo |

## Mapeamento critério → itens

| Critério | Itens |
|---|---|
| F03-C01 | I01 |
| F03-C02 | I03, I13 |
| F03-C03 | I04 |
| F03-C04 | I03 |
| F03-C05 | I06 |
| F03-C06 | I07 |
| F03-C07 | I08 |
| F03-C08 | I10 |
| F03-C09 | I12, I06 |
| X-D02 (F01 → F03) | I11 |
| X-D03a (F02 → F03) | I02 |
| X-D03b (F02 → F03) | I09 |
| X-D03c (F02 → F03) | I08 |
