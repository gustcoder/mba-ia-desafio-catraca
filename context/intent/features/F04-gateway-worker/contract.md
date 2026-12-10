# F04 — Gateway simulado e worker · Contrato

## Pré-requisitos de ambiente

- Os da F01–F03. `npm run reset && npm run up` (modo padrão: `GATEWAY_DELAY_SCALE=1.0`). e2e: `npm run e2e`.
- `WEB=http://localhost:8080` (ou a porta indicada em `CATRACA_PORT`). Cookies: `a.txt` (org A), `p.txt` (participante da seed).
- Evento publicado de lotação ≥ 5 criado por org A (`$E`). Compra: `POST /api/events/$E/purchases` com `p.txt`. Status: `GET /api/me/tickets` com `p.txt`.

## Itens

| ID | Item | Como verificar | Esperado |
|---|---|---|---|
| I01 | Worker no ar | `docker compose ps` | serviço `worker` `running (healthy)` |
| I02 | Sem chave real | `docker compose config` / variáveis de `api` e `worker` | nenhuma chave de gateway; `GATEWAY_DELAY_SCALE=1.0` |
| I03 | Cartão `0001` confirma em ≤ 5 s | comprar com `4000000000000001`; consultar o status imediatamente e depois a cada 0,5 s | `pending` na resposta; `confirmed` em ≤ 5 s |
| I04 | Cartão `0002` recusa e libera vaga | anotar `availableSeats`; comprar com `4000000000000002`; após ≤ 5 s | `declined`; `availableSeats` volta ao valor anterior |
| I05 | Outro final recusa | comprar com `4000000000000009` | `declined` em ≤ 5 s |
| I06 | Cartão `0003`: lento e aprovado | comprar com `4000000000000003`; status em ~25 s e em ~45 s | `pending` em 25 s (ocupando vaga); `confirmed` em 45 s |
| I07 | Cartão `0004`: lento e recusado | comprar com `4000000000000004`; status em ~25 s e em ~45 s | `pending` em 25 s; `declined` em 45 s; vaga liberada |
| I08 | Resposta tardia não muda ingresso não pendente | comprar com `0003`; em seguida, via SQL, `update tickets set status='cancelled' where id='<id>'`; após 45 s | ingresso continua `cancelled`; `charges.status='ignored'` |
| I09 | Fila durável | comprar com `0003`; `docker compose restart worker` logo depois; após 45 s | `confirmed` |
| I10 | Testes automatizados | `npm run gates` | passa; inclui `tests/test_gateway.py` e `tests/test_payment_processing.py` |
| I11 | Interface (X-D04) | `npm run e2e -- f04` | passam "0001 confirma em até 5 s em Meus ingressos" e "0002 recusa e devolve a vaga na vitrine" |

## Mapeamento critério → itens

| Critério | Itens |
|---|---|
| F04-C01 | I03, I04, I05, I06, I07, I10 |
| F04-C02 | I03, I11 |
| F04-C03 | I04, I07, I11 |
| F04-C04 | I06 |
| F04-C05 | I08, I10 |
| F04-C06 | I09, I10 |
| F04-C07 | I02, I10 |
| X-D04 (F03 → F04) | I11 |
