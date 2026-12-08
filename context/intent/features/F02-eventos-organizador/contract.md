# F02 — Eventos do organizador · Contrato

## Pré-requisitos de ambiente

- Os mesmos da F01. Testes de interface: `npm run e2e` (Playwright em container; requer a stack de pé; screenshots em `e2e/artifacts/`).
- Stack de pé com `npm run reset && npm run up` (banco limpo, só seed).
- `WEB=http://localhost:8080`. Cookies de sessão em arquivos: `curl -c a.txt -b a.txt` (org A), `b.txt` (org B), `p.txt` (participante), obtidos via `POST /api/auth/login`.
- Datas: `FUT` = um mês à frente (ex.: `date -d '+30 days' +%Y-%m-%dT21:00:00-03:00`); `PAST` = ontem.
- Ocupação simulada (até a F03 existir): `docker compose exec -T db psql -U catraca -c "insert into tickets (id, event_id, status, created_at) values ('tkt_t1','<id>','pending',now()), ('tkt_t2','<id>','confirmed',now())"`.

## Itens

| ID | Item | Como verificar | Esperado |
|---|---|---|---|
| I01 | Criar evento nasce rascunho | org A: `POST /api/organizer/events` `{"name":"Jazz","startsAt":FUT,"venue":"Porão","capacity":2,"priceCents":10000}` | `201`; `status: "draft"`; `id` começa com `evt_`; `startsAt` com offset `-03:00` |
| I02 | Validação de campos | criar com `capacity:0`; `priceCents:0`; sem `name`; `venue` vazio | `422 invalid_request` em todos |
| I03 | Data passada ao criar | criar com `startsAt: PAST` | `422 starts_at_in_past` |
| I04 | Data passada ao editar | `PATCH` do evento de I01 com `startsAt: PAST` | `422 starts_at_in_past`; evento inalterado |
| I05 | Publicar | `POST /api/organizer/events/{id}/publish`; de novo | `200 status: "published"`; segunda vez `409 already_published` |
| I06 | Eventos à venda só publicados | `GET /api/events` com um rascunho e um publicado | só o publicado aparece, com `availableSeats` = lotação − ocupadas |
| I07 | Lotação vs ocupadas (R03) | inserir 2 tickets (`pending` + `confirmed`) no evento de lotação 2; `PATCH capacity:1`; `PATCH capacity:2`; `PATCH capacity:3`; inserir ticket `declined` e conferir que não conta | `409 capacity_below_occupied`; `200`; `200`; `occupiedSeats` = 2 |
| I08 | Mudar preço | `PATCH priceCents:15000` | `200`, `priceCents: 15000` |
| I09 | Página de gestão com URL própria | `curl -s -o /dev/null -w '%{http_code}' $WEB/organizador/eventos/{id}`; `npm run e2e -- f02-eventos` (teste "criar rascunho, publicar e editar pela página de gestão") | `200` (SPA); o e2e cria, publica e edita pela página `/organizador/eventos/{id}`, recarrega e vê os dados salvos |
| I10 | Lista só do dono | `GET /api/organizer/events` como A e como B | A vê os seus; B não vê nenhum evento de A |
| I11 | URL direta de evento de outro dono | como B: `GET`, `PATCH` e `publish` em `/api/organizer/events/{id de A}` | `404 event_not_found` nos três; corpo sem nenhum dado do evento |
| I12 | Participante e visitante | `GET /api/organizer/events/{id}` sem cookie e com `p.txt` | `401` e `403`, sem dados |
| I13 | Testes automatizados | `npm run gates` | passa; a saída inclui os testes de eventos (`tests/test_events.py`) |
| I14 | Interface: data passada e isolamento | `npm run e2e -- f02-eventos` | passam os testes "data no passado é rejeitada" e "outro organizador, participante e visitante não veem dados do evento pela URL direta" |

## Mapeamento critério → itens

| Critério | Itens |
|---|---|
| F02-C01 | I01 |
| F02-C02 | I02 |
| F02-C03 | I03, I04, I14 |
| F02-C04 | I05 |
| F02-C05 | I06 |
| F02-C06 | I07 |
| F02-C07 | I09 |
| F02-C08 | I10 |
| F02-C09 | I11, I14 |
| X-D01 (F01 → F02) | I10, I11, I12, I14 |
