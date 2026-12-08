# ADR-0003 — Resposta assíncrona do gateway (R06, R08, R11)

- **Status:** aceito
- **Data:** 2026-12-08

## Contexto

A compra precisa responder **sem esperar** o gateway (R06). O gateway responde em 2–5 s ou 30–40 s. Quando o evento é cancelado, uma resposta que chegue depois **não pode** mudar o ingresso (R11). Uma das falhas da primeira tentativa foi justamente o evento cancelado continuar deixando gente entrar.

## Decisão

- A compra grava, na mesma transação do ingresso, uma linha em `charges` (`status = queued`, últimos 4 dígitos do cartão; o número completo não é persistido).
- Um container **`worker`** (mesmo código da API, outro entrypoint) roda um laço curto (~250 ms):
  1. pega cobranças `queued` com `FOR UPDATE SKIP LOCKED`, consulta o `PaymentGateway` e grava `outcome` e `respond_at = agora + atraso` (`status = scheduled`);
  2. pega cobranças `scheduled` com `respond_at <= agora` e aplica o resultado.
- A aplicação do resultado é uma **transição condicional**: `UPDATE tickets SET status = :novo WHERE id = :id AND status = 'pending'`. Se o ingresso já estiver `cancelled` (evento cancelado), nada muda e a cobrança é marcada como `ignored`.
- `PaymentGateway` é uma interface; o modo padrão usa `SimulatedGateway` (tabela de finais de cartão). Atrasos vêm de `GATEWAY_DELAY_SCALE` (padrão `1.0`); só o ambiente de testes usa valores menores.
- O cancelamento (R11) atualiza os ingressos **na mesma transação** que marca o evento como cancelado, ou seja, imediatamente e bem dentro dos 10 s.

## Consequências

- Estado durável: restart do `worker` não perde cobranças (elas continuam na tabela).
- Sem broker extra (Redis/RabbitMQ) no compose.
- A corrida "gateway × cancelamento" é resolvida pelo lock de linha do Postgres em `READ COMMITTED`: quem chega por último reavalia o `WHERE` e não encontra o ingresso `pending`.
