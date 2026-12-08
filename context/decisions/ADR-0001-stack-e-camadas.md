# ADR-0001 — Stack, endereços e camadas

- **Status:** aceito
- **Data:** 2026-12-08

## Contexto

O produto precisa subir com um único comando numa máquina que só tem Linux/macOS, Docker, Git e Node.js LTS. Qualquer runtime além do Node roda em container. A stack de produto foi definida como Python/FastAPI na API e Vue no front, em monorepo.

## Decisão

| Camada | Escolha |
|---|---|
| API | Python 3.12, FastAPI, SQLAlchemy 2 (sync), Alembic, Pydantic v2 |
| Banco | PostgreSQL 16 (container, porta não exposta ao host) |
| Worker | Mesmo código da API, outro processo/container (`worker`) |
| Front | Vue 3, Vite, TypeScript, Vue Router, Pinia |
| Borda | nginx servindo o build do front e fazendo proxy de `/api` para a API |
| Testes | pytest (+ Postgres real), Vitest, ruff, vue-tsc |
| Orquestração | Docker Compose; `npm run up / down / gates` na raiz chamam `scripts/*.sh` |

**Endereços:** `$WEB` = `$API` = `http://localhost:8080`. Uma única porta publicada simplifica o cookie de sessão (mesma origem, sem CORS) e o "derrubar".

**Camadas:**

- Backend: `api/routers` (HTTP, validação de entrada) → `services` (regras de negócio, transações) → `repositories` (SQLAlchemy). Routers nunca acessam o banco direto; repositories não decidem regra.
- Frontend: `views`/`components` → `services` (regras de tela, formatação, estado via Pinia) → `repositories` (chamadas HTTP com o cliente `http`). Componentes não chamam `fetch` direto.

**Convenções:** IDs como string com prefixo (`usr_`, `evt_`, `tkt_`, `chg_`) + 12 caracteres aleatórios; dinheiro em centavos inteiros; datas `timestamptz`, exibidas em `America/Sao_Paulo`; código em inglês, docs e UI em português.

## Consequências

- SQLAlchemy sync é mais simples de testar e suficiente para a carga do produto; a concorrência real está no Postgres (ver ADR-0002).
- O evaluator precisa só de `curl` e navegador apontando para a porta 8080.
