# F07 — Operação do evento (check-in e painel) · Contrato

## Pré-requisitos de ambiente

- Stack completa (F01–F06): `npm run reset && npm run up` (gateway no modo padrão). e2e: `npm run e2e`.
- `API=WEB=http://localhost:8080`, `KEY=catraca-partner-dev-key`; cookies `a.txt` (org A), `b.txt` (org B), `p.txt` (participante).
- Cenário (passos 4–10 do fluxo de aceite): `$E1` de org A, publicado, lotação 2, R$ 100,00; compra na vitrine com `0001` (C1); compra pela API com `0004` (`$T2`, C2); após 45 s, compra pela API com `0001` (T3); org A muda para lotação 3 e R$ 150,00; compra pela API com `0001` (T4); esperar as confirmações.

## Itens

| ID | Item | Como verificar | Esperado |
|---|---|---|---|
| I01 | Painel do cenário (X-D12b, X-D14) | `GET /api/organizer/events/$E1/dashboard` com `a.txt`; e2e | `confirmed 3, pending 0, checkIns 0, availableSeats 0, revenueCents 35000, refunded 0`; na interface, "R$ 350,00" |
| I02 | Check-in: liberado e já utilizado | `POST .../checkin` `{"code":"C1"}` duas vezes | `Entrada liberada`; `Ingresso já utilizado` |
| I03 | Check-in: não confirmado (X-D13) | `{"code":"C2"}` (`$T2` recusado) e um ingresso ainda `pending` (compra com `0003` em outro evento de A, validado nesse evento) | `Ingresso não confirmado` nos dois |
| I04 | Check-in: inválido | `ZZZZZZZZ`; código de ingresso de outro evento (`E2` de org B) | `Ingresso inválido para este evento` |
| I05 | Painel após check-in | dashboard | `checkIns 1`, `confirmed 3` |
| I06 | Normalização | `{"code":"  c1  "}` em minúsculas (C1 já usado) | `Ingresso já utilizado` |
| I07 | Compras da API no check-in e no painel (X-D14) | T3/T4 (API) no check-in; contagem do painel | `Entrada liberada`; contam em `confirmed` e `revenueCents` |
| I08 | Evento cancelado (X-D15) | evento `$E3` com T6 confirmado (`0001`) e T5 pendente (`0003`) → cancelar → após 45 s: check-in de C6; dashboard | `Evento cancelado`; `confirmed 0, pending 0, checkIns 0, availableSeats 0, revenueCents 0, refunded 1` |
| I09 | Isolamento (X-D11) | org B: `POST .../checkin` e `GET .../dashboard` de `$E1`; participante e visitante idem | `404 event_not_found`; `403`; `401`; nenhum dado de `$E1` |
| I10 | Interface | `npm run e2e -- f07` | passam "check-in exibe a mensagem exata de cada situação", "painel bate com os ingressos" e "outro organizador, participante e visitante não veem o painel" |
| I11 | Testes automatizados | `npm run gates` | passa; inclui `tests/test_checkin.py` e `tests/test_dashboard.py` |

## Mapeamento critério → itens

| Critério | Itens |
|---|---|
| F07-C01 | I04, I10 |
| F07-C02 | I08 |
| F07-C03 | I03 |
| F07-C04 | I02, I06 |
| F07-C05 | I02, I07 |
| F07-C06 | I01, I05, I10 |
| F07-C07 | I01, I08 |
| F07-C08 | I09, I10 |
| X-D11 (F02 → F07) | I09 |
| X-D12a (F03 → F07) | I02, I04 |
| X-D12b (F03 → F07) | I01 |
| X-D13 (F04 → F07) | I03 |
| X-D14 (F05 → F07) | I01, I07 |
| X-D15 (F06 → F07) | I08 |
