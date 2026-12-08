# F01 — Fundação, harness e contas · Plano

| Etapa | Entrega | Verificação local |
|:---:|---|---|
| 1 | `.gitattributes`, `.gitignore`, `package.json` raiz, `scripts/*.sh` | `bash -n scripts/*.sh` |
| 2 | Backend: esqueleto FastAPI, config, db, health, Dockerfile | `docker compose up db api` + `curl /api/health` |
| 3 | Modelos `users`/`sessions` + migração Alembic inicial | `alembic upgrade head` na subida |
| 4 | Repositories + `auth_service` + routers de auth + deps/guards + handler de erros | pytest |
| 5 | Seed idempotente chamada no entrypoint | subir duas vezes; contas únicas |
| 6 | Frontend: Vite + TS + Router + Pinia, tema, cliente HTTP, telas de login/cadastro, guards | vitest + navegador |
| 7 | nginx (SPA + proxy `/api`), Dockerfile multi-stage, serviço `web` com healthcheck | `npm run up` → `http://localhost:8080` |
| 8 | `docker-compose.gates.yml` + `npm run gates` | exit 0 |
| 9 | `AGENTS.md` e `CLAUDE.md` | leitura |
| 10 | Avaliação isolada contra `contract.md` | relatório em `evaluations/` |
