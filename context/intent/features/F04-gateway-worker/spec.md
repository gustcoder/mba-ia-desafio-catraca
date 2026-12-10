# F04 — Gateway simulado e worker · Spec

> PRD: [`../../prd.md`](../../prd.md) · Critérios: F04-C01 … F04-C07, X-D04
> Consome: F03 (D04: fila `charges` e ingressos `pending`) · Provê para: F06 (D09), F07 (D13)
> Decisão: ADR-0003 · Wave **W4**, em paralelo com a F05 (branch `feat/F04-gateway-worker`)

## Objetivo

Processar a fila de cobranças fora da requisição de compra e aplicar a resposta do gateway ao ingresso **só se ele ainda estiver pendente**.

## Gateway

`app/payments/gateway.py`:

```python
class GatewayDecision(NamedTuple):
    outcome: Literal["approved", "declined"]
    delay_seconds: float

class PaymentGateway(Protocol):
    def authorize(self, card_last4: str) -> GatewayDecision: ...
```

`SimulatedGateway` (modo padrão; sem chave nenhuma):

| Final | Resultado | Atraso sorteado (uniforme) |
|:---:|---|---|
| `0001` | approved | 2,0–4,5 s |
| `0002` | declined | 2,0–4,5 s |
| `0003` | approved | 30–40 s |
| `0004` | declined | 30–40 s |
| outro | declined | 2,0–4,5 s |

A faixa "rápida" usa 2,0–4,5 s, dentro dos 2–5 s da tabela do gateway. Assim, somada ao intervalo de varredura do worker (≤ 0,25 s), a confirmação de ponta a ponta fica **sempre dentro de 5 s**, como o fluxo de aceite exige.
O atraso é multiplicado por `GATEWAY_DELAY_SCALE` (padrão `1.0`; os gates usam `0.01`). O compose do produto não altera o valor.

## Worker

`app/worker.py` (entrypoint `worker` do mesmo container da API) chama em laço, a cada 0,2 s, o `PaymentProcessingService`:

1. `schedule_queued(limit=100)`: `SELECT ... FROM charges WHERE status='queued' FOR UPDATE SKIP LOCKED`; para cada uma, `gateway.authorize(last4)` → `outcome` e `respond_at = charge.created_at + delay`; `status='scheduled'`.
2. `apply_due(limit=100)`: `status='scheduled' AND respond_at <= now()` com `FOR UPDATE SKIP LOCKED`; para cada uma, `TicketRepository.transition_if_pending(ticket_id, confirmed|declined)`, que executa `UPDATE tickets SET status=:s WHERE id=:id AND status='pending'`. Com `rowcount = 1`, a cobrança fica `applied`; com `0` (ingresso já cancelado ou estornado), fica `ignored`. Grava `processed_at`.

- A recusa libera a vaga **por definição** (R05 conta só pending + confirmed); não há contador para ajustar.
- O `respond_at` calculado a partir do `created_at` mantém o tempo de resposta fiel mesmo se o worker atrasar ou reiniciar: no restart, as cobranças `queued`/`scheduled` continuam na tabela e são processadas (F04-C06).
- Heartbeat: o worker grava `/tmp/worker-heartbeat` a cada volta; o healthcheck do compose verifica se o arquivo tem menos de 10 s.

## Compose

Serviço `worker`: mesma imagem `backend` (target `runtime`), `command: ["worker"]`, mesmas variáveis, `depends_on: api (healthy)` (as migrações já rodaram), com healthcheck. O `npm run up --wait` passa a esperar o worker também.

## Camadas

`payments/gateway.py` (integração externa) → `services/payment_processing_service.py` (regras) → `repositories/charge_repository` / `ticket_repository` (SQL). `worker.py` é só o laço e o logging.

## Testes

- Tabela do gateway: resultado e faixa de atraso por final (sem dormir: o sorteio é verificado nos limites).
- Processamento (chamando o serviço direto, com escala 0,01): `0001` → confirmed; `0002` → declined e vaga liberada; outro final → declined; ingresso `cancelled` antes da resposta → continua `cancelled` e a cobrança fica `ignored`; cobranças sobrevivem a um "restart" (serviço novo, mesma tabela).
- e2e (stack com escala 1,0): compra na vitrine com `0001` aparece pendente e, recarregando, confirmada em ≤ 5 s; com `0002`, recusada e a vaga volta na vitrine.
