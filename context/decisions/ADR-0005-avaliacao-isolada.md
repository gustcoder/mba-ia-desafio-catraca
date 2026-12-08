# ADR-0005 — Avaliação isolada do implementador

- **Status:** aceito
- **Data:** 2026-12-08

## Contexto

Agentes tendem a aprovar o próprio trabalho (*self-evaluation bias*). Cada feature precisa ser aprovada por um avaliador que não foi quem a implementou.

## Decisão

- O implementador (sessão orquestradora ou subagente de implementação) **nunca** escreve relatório de avaliação.
- Cada avaliação roda num **subagente novo, de contexto vazio**, que recebe apenas:
  - o caminho do `contract.md` da feature;
  - o hash do commit avaliado;
  - as instruções de avaliação (`context/intent/evaluator.md`).
- O avaliador sobe o ambiente com os comandos do harness, exercita cada item do contrato e grava um relatório **novo** em `context/intent/features/FNN-*/evaluations/AAAA-MM-DD_<commit>.md`, com data, commit, ferramenta/modelo e veredito por item com evidência.
- Relatórios são imutáveis: um relatório reprovado leva a correção e **nova** avaliação, com outro arquivo.
- `context/state.json` aponta para o relatório mais recente de cada feature.

## Consequências

- O histórico de reprovações fica visível no repositório.
- `git log -- <relatório>` mostra um único commit por relatório.
