# F01 — Fundação, harness e contas · Spec

> PRD: [`../../prd.md`](../../prd.md) · Critérios: F01-C01 … F01-C09, X-D01, X-D02 (lado provedor)
> Decisões: ADR-0001 (stack e camadas), ADR-0004 (autenticação)

## Objetivo

Deixar o monorepo de pé com um comando, com banco, migrações, seed, contas e sessão. Todas as outras features se apoiam no que esta entrega.

## Estrutura do repositório

```text
package.json              npm run up | down | gates | reset | logs
docker-compose.yml        db, api, web (+ worker a partir da F04)
docker-compose.gates.yml  db-test, backend-tests, frontend-tests
scripts/                  up.sh, down.sh, gates.sh, reset.sh
backend/
  Dockerfile              stages: base → dev (deps de teste) → runtime
  pyproject.toml
  alembic.ini, migrations/
  app/
    main.py               cria o FastAPI e registra os routers
    config.py             Settings (pydantic-settings, variáveis de ambiente)
    db.py                 engine, SessionLocal, Base
    ids.py                gerador de IDs com prefixo
    models/               SQLAlchemy (users, sessions)
    repositories/         acesso a dados (user_repository, session_repository)
    services/             regras (auth_service)
    api/deps.py           get_db, current_user, require_participant, require_organizer
    api/routers/          health, auth
    seed.py               seed idempotente
  tests/                  pytest com Postgres real
frontend/
  Dockerfile              stages: deps → test → build → nginx
  nginx.conf              SPA + proxy /api → api:8000
  src/
    http/client.ts        fetch com credentials e tratamento de erro
    repositories/         authRepository (chamadas HTTP)
    services/             authService (regras de tela)
    stores/session.ts     Pinia (usuário atual)
    router/               rotas + guards por papel
    views/                Vitrine (placeholder), Login, Cadastro, Organizador (placeholder)
    styles/theme.css      paleta e tipografia
  tests/                  Vitest
```

## Backend

### Modelo

| Tabela | Colunas |
|---|---|
| `users` | `id` (`usr_…`, PK), `name`, `email` (único, minúsculo), `password_hash`, `role` (`participant`\|`organizer`), `created_at` |
| `sessions` | `id` (token, PK), `user_id` (FK), `expires_at`, `created_at` |

Migrações via Alembic, aplicadas na subida do container `api` (`alembic upgrade head`).

### Rotas

| Método | Rota | Descrição |
|---|---|---|
| `GET` | `/api/health` | `{"status":"ok"}` e checagem do banco |
| `POST` | `/api/auth/signup` | `{name, email, password}` → cria participante, abre sessão, `201` + usuário |
| `POST` | `/api/auth/login` | `{email, password}` → `200` + cookie; credencial errada → `401` `{"error":"invalid_credentials"}` |
| `POST` | `/api/auth/logout` | apaga a sessão, limpa o cookie, `204` |
| `GET` | `/api/auth/me` | usuário atual ou `401` |
| `GET` | `/api/organizer/ping` | usada pelo guard da área de organizador; `401` sem sessão, `403` se não for organizador |

Validação: nome 1–120 caracteres; e-mail válido (`email-validator`); senha ≥ 6 caracteres. Inválido → `422` `{"error":"invalid_request"}`; e-mail duplicado → `409` `{"error":"email_taken"}`.

Formato de erro padronizado: `{"error": "<codigo>"}` (handler global para `HTTPException` e `RequestValidationError`).

### Seed

`python -m app.seed`, idempotente (busca por e-mail; cria se não existe e reafirma a senha e o papel se existe):

| Papel | Nome | E-mail | Senha |
|---|---|---|---|
| organizer | Organizador A | `org.a@catraca.test` | `catraca123` |
| organizer | Organizador B | `org.b@catraca.test` | `catraca123` |
| participant | Participante | `participante@catraca.test` | `catraca123` |

### Configuração (variáveis do compose, sem `.env` obrigatório)

`DATABASE_URL`, `PARTNER_API_KEY=catraca-partner-dev-key`, `GATEWAY_DELAY_SCALE=1.0`, `SESSION_TTL_DAYS=7`, `COOKIE_SECURE=false`.

## Frontend

- Vue 3 + Vite + TS + Vue Router + Pinia; fonte Source Sans Pro via `@fontsource/source-sans-pro` (sem depender de internet em runtime).
- Tema conforme o guia de estilo (fundo `#1C1C1C`, superfície `#2B2B2B`, destaque `#FFCD00`, placeholder `#9E9E9E` por contraste).
- Rotas: `/` (vitrine), `/entrar`, `/cadastro`, `/meus-ingressos` (participante), `/organizador` (organizador).
- Guard de rota: `meta.role`; sem sessão → `/entrar?next=…`; papel errado → página "Acesso restrito", sem renderizar a área.
- Camadas: `views` → `services` → `repositories` → `http/client`.

## Harness

| Comando | Faz |
|---|---|
| `npm run up` | `docker compose up -d --build --wait` (healthchecks de `db`, `api` e `web`); imprime os endereços |
| `npm run down` | `docker compose down --remove-orphans` (mantém o volume do banco) |
| `npm run gates` | sobe `docker-compose.gates.yml` em projeto isolado (`catraca-gates`): ruff + pytest (backend, Postgres efêmero) e vue-tsc + vitest (frontend); derruba tudo no final; exit code reflete o resultado |
| `npm run reset` | `down` + remove o volume do banco |

`.gitattributes` força `eol=lf` (scripts e entrypoints não podem ter CRLF).

## Testes

- Backend: signup/login/logout/me, e-mail duplicado, senha errada, guards (`401`/`403`), seed idempotente (rodar duas vezes).
- Frontend: guard de rota (visitante/participante não entram em `/organizador`), `authService` (mapeia erros da API para mensagens).
