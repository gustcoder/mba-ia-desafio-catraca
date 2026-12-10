# AGENTS.md — porta de entrada dos agentes

Catraca: venda de ingressos para eventos pequenos. Monorepo com API FastAPI (`backend/`), front Vue 3 (`frontend/`) e Postgres, tudo em Docker Compose.

## Comandos

| Ação | Comando | Observação |
|---|---|---|
| Subir tudo | `npm run up` | build + migrações + seed; espera os healthchecks |
| Derrubar | `npm run down` | encerra todos os containers; mantém o volume do banco |
| Gates | `npm run gates` | ruff + pytest (Postgres efêmero) + vue-tsc + vitest, em containers isolados (`catraca-gates`) |
| Testes de interface (e2e) | `npm run e2e` | Playwright em container contra a stack de pé; `npm run e2e -- f02` filtra; screenshots em `e2e/artifacts/` |
| Rajada de compras (R07) | `npm run burst` | 30 compras simultâneas pela API de parceiros num evento novo de lotação 5, por rodada (`npm run burst -- 5`); falha se não for 5×202 e 25×409 |
| Zerar banco | `npm run reset` | `down` + apaga o volume |
| Logs | `npm run logs` | |

Endereços: produto e API em `http://localhost:8080` (API em `/api`, parceiros em `/api/partner`).

Para rodar duas cópias ao mesmo tempo (ex.: worktrees da wave paralela), isole com variáveis de ambiente; o padrão continua `catraca` / 8080 / `catraca-gates`:

```bash
export COMPOSE_PROJECT_NAME=catraca-f04 CATRACA_PORT=8081 GATES_PROJECT=catraca-gates-f04
npm run up && npm run gates && npm run e2e
```
Seed: `org.a@catraca.test`, `org.b@catraca.test` (organizadores), `participante@catraca.test` (participante), senha `catraca123`. Chave de parceiro: `catraca-partner-dev-key`.

## Mapa dos artefatos

| Artefato | Caminho |
|---|---|
| PRD (features, Provides/Consumes, grafo, waves, critérios) | `context/intent/prd.md` |
| Spec, plano e contrato de cada feature | `context/intent/features/FNN-*/{spec,plan,contract}.md` |
| Relatórios de avaliação | `context/intent/features/FNN-*/evaluations/` |
| Instruções do avaliador | `context/intent/evaluator.md` |
| Fluxo de aceite completo na `main` (passos 1–17, clone limpo) | `context/intent/acceptance/` |
| Decisões (ADRs) | `context/decisions/` |
| Estado do projeto | `context/state.json` |
| Anotações de referência (SDD, harness) | `context/docs/` |

## Regras do projeto

1. **Spec antes de código.** Toda feature tem `spec.md`, `plan.md` e `contract.md` antes da implementação. Mudança de comportamento começa pela spec.
2. **Camadas.** Backend: `api/routers` → `services` (regras e transações) → `repositories` (SQLAlchemy). Frontend: `views`/`components` → `services` → `repositories` → `http/client`. Router/view nunca acessa banco ou `fetch` direto.
3. **Regras do brief (R01–R13) são invariantes do produto.** Em especial:
   - Lotação: toda operação que mexe em ocupação ou lotação trava a linha do evento (`SELECT ... FOR UPDATE`) e conta `pending + confirmed` (ADR-0002).
   - Transições de ingresso disparadas pelo gateway são condicionais: `WHERE status = 'pending'` (ADR-0003).
   - Recurso de outro organizador responde `404`, sem dados (ADR-0004).
4. **Contrato fixo da API de parceiros.** Não alterar campos, status HTTP nem códigos de erro de `/api/partner/*`.
5. **Gates verdes antes de commitar.** `npm run gates` precisa passar.
6. **Quem implementa não avalia.** A avaliação é feita por um agente de contexto vazio seguindo `context/intent/evaluator.md`; relatórios são imutáveis (ADR-0005).
7. **Estado.** Ao concluir uma etapa, atualize `context/state.json` (status e relatório mais recente).
8. **Waves.** Implementar na ordem do PRD; a wave W4 (F04 ‖ F05) é feita em paralelo, em branches/worktrees separadas, integradas por PR.
9. **Commits.** Conventional Commits em PT-BR, com o ID da feature no escopo (ex.: `feat(F03): ...`).
10. **Idioma.** Código em inglês; docs, mensagens de commit e UI em português.
11. **Line endings.** Sempre LF (`.gitattributes`); scripts rodam em containers Linux.

## Fluxo de trabalho por feature

```text
spec/plan/contract ──▶ implementar ──▶ gates ──▶ commit ──▶ avaliação isolada ──▶ relatório
                                                                   │
                                     item reprovado ◀──────────────┘──▶ corrigir ──▶ nova avaliação
```
