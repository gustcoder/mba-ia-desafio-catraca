# F01 — Fundação, harness e contas · Contrato

> O que o avaliador exercita. Cada item é verificável por comando ou efeito observável.

## Pré-requisitos de ambiente

- Linux ou macOS (ou WSL2) com Docker (Compose v2), Git, Node.js LTS e `curl`.
- Porta `8080` livre.
- Sem dados de execuções anteriores: o nome do projeto compose é fixo (`catraca`), então rode `npm run reset` antes de I01 se já houver um volume `catraca_db-data` na máquina.
- Nenhum outro passo além dos comandos abaixo.
- Variáveis usadas nos itens: `WEB=http://localhost:8080`.

## Itens

| ID | Item | Como verificar | Esperado |
|---|---|---|---|
| I01 | Subida a partir de clone limpo | `git clone <repo> /tmp/x && cd /tmp/x && npm run up` | termina com código 0; `curl -s $WEB/api/health` → `{"status":"ok"}`; `curl -s -o /dev/null -w '%{http_code}' $WEB/` → `200` |
| I02 | Seed carregada na subida | login de cada conta da seed (`POST /api/auth/login`) | `200` para `org.a@catraca.test`, `org.b@catraca.test`, `participante@catraca.test` com `catraca123`; `role` correto em `/api/auth/me` |
| I03 | Derrubar encerra tudo | `npm run down`; `docker ps --filter name=catraca`; `curl -s -m 3 $WEB/` | nenhum container do projeto; curl falha (conexão recusada) |
| I04 | Subir de novo (seed idempotente) | `npm run up` após I03; logins de I02 de novo; `docker compose exec db psql -U catraca -c "select email, count(*) from users group by email having count(*)>1"` | sobe com código 0; logins `200`; consulta sem linhas |
| I05 | Cadastro de participante | `POST /api/auth/signup` com nome/e-mail/senha novos | `201`, cookie `catraca_session` (`HttpOnly`), `role = participant` |
| I06 | Cadastro inválido | e-mail repetido; e-mail mal formado; senha curta; campo faltando | `409 email_taken`; `422 invalid_request` nos demais |
| I07 | Login errado | `POST /api/auth/login` com senha errada | `401 invalid_credentials`, sem cookie |
| I08 | Logout invalida a sessão | login → `POST /api/auth/logout` → `GET /api/auth/me` com o mesmo cookie | `204`; depois `401` |
| I09 | Guard da área de organizador (API) | `GET /api/organizer/ping` sem cookie; com cookie de participante; com cookie de organizador | `401`; `403`; `200` |
| I10 | Guard da área de organizador (UI) | no navegador, `$WEB/organizador` deslogado e como participante; depois como `org.a` | deslogado vai para `/entrar`; participante vê "Acesso restrito" sem dados; organizador vê a área |
| I11 | Cadastro, entrada e saída pela interface | `$WEB/cadastro` → criar conta → sair → `/entrar` → entrar | nome do usuário no cabeçalho após entrar; botão "Sair" encerra a sessão |
| I12 | Gates | `npm run gates; echo $?` | lint e testes backend e frontend executados (saída lista os testes); código `0`; nenhum container `catraca-gates` restante |
| I13 | `AGENTS.md` e `CLAUDE.md` | leitura | `AGENTS.md` tem comandos de subir/derrubar/gates, regras e mapa de artefatos; `CLAUDE.md` aponta para `AGENTS.md` |

## Mapeamento critério → itens

| Critério | Itens |
|---|---|
| F01-C01 | I01, I02 |
| F01-C02 | I03 |
| F01-C03 | I04 |
| F01-C04 | I02 |
| F01-C05 | I05, I06, I11 |
| F01-C06 | I07, I08 |
| F01-C07 | I09, I10 |
| F01-C08 | I12 |
| F01-C09 | I13 |
| X-D01 (lado provedor: guard de organizador) | I09, I10 |

> X-D01 e X-D02 são verificados por completo nos contratos de F02 e F03, que consomem esta feature.
