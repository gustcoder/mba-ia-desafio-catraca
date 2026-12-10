# F06 — Cancelamento · Contrato

## Pré-requisitos de ambiente

- Stack completa (F01–F05 integradas): `npm run reset && npm run up` (modo padrão do gateway). e2e: `npm run e2e`.
- `API=WEB=http://localhost:8080`, `KEY=catraca-partner-dev-key`; cookies `a.txt` (org A), `b.txt` (org B), `p.txt` (participante).
- Evento `$E3` de org A, publicado, lotação 5, R$ 50,00.

## Itens

| ID | Item | Como verificar | Esperado |
|---|---|---|---|
| I01 | Preparação | comprar `$E3` pela API com `4000000000000003` (`$T5`) e logo depois com `4000000000000001` (`$T6`); esperar `$T6` ficar `confirmed` | `$T5` `pending`, `$T6` `confirmed` |
| I02 | Cancelar (< 30 s da compra de `$T5`) | org A: `POST /api/organizer/events/$E3/cancel` | `200`, `status: "cancelled"`, `availableSeats: 0` |
| I03 | Transições em ≤ 10 s | `GET /api/partner/tickets/$T6` e `$T5` imediatamente | `refunded` e `cancelled` |
| I04 | Resposta tardia ignorada (X-D09) | 45 s após a compra de `$T5`: consultar `$T5`; `select status from charges where ticket_id='$T5'` | `$T5` continua `cancelled`; cobrança `ignored` |
| I05 | Sai da API e não vende (X-D10) | `GET /api/partner/events`; `POST /api/partner/events/$E3/purchases` com corpo válido | `$E3` ausente; `404 {"error":"event_not_available"}` |
| I06 | Sai da vitrine (X-D08) | `GET /api/events`; `GET /api/events/$E3`; compra pela vitrine com `p.txt` | ausente; `404 event_not_available`; `404 event_not_available` |
| I07 | Não edita nem republica (X-D07) | org A: `PATCH` (nome) e `POST .../publish` em `$E3`; `npm run e2e -- f06` (teste "página de gestão bloqueia edição") | `409 event_cancelled` nos dois; e2e passa |
| I08 | Só publicado cancela | cancelar um rascunho; cancelar `$E3` de novo; org B cancelando evento de A | `409 event_not_published`; `409 event_cancelled`; `404 event_not_found` |
| I09 | Interface (X-D08) | `npm run e2e -- f06` | passam "cancelar pela página de gestão tira o evento da vitrine" e "Meus ingressos mostra estornado e cancelado" |
| I10 | Concorrência compra × cancelamento | `npm run gates` (teste `test_cancel_concurrent_with_purchases`) | passa |
| I11 | Testes automatizados | `npm run gates` | passa; inclui `tests/test_cancellation.py` |

## Mapeamento critério → itens

| Critério | Itens |
|---|---|
| F06-C01 | I02, I08, I09 |
| F06-C02 | I03 |
| F06-C03 | I07 |
| F06-C04 | I02 |
| F06-C05 | I10 |
| X-D07 (F02 → F06) | I07 |
| X-D08 (F03 → F06) | I06, I09 |
| X-D09 (F04 → F06) | I04 |
| X-D10 (F05 → F06) | I03, I05 |
