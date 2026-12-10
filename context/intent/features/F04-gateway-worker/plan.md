# F04 — Gateway simulado e worker · Plano

| Etapa | Entrega | Verificação |
|:---:|---|---|
| 1 | `payments/gateway.py` (`PaymentGateway`, `SimulatedGateway`) + testes da tabela | pytest |
| 2 | Repositórios: `ChargeRepository` (fila com SKIP LOCKED), `TicketRepository.transition_if_pending` | pytest |
| 3 | `PaymentProcessingService` (`schedule_queued`, `apply_due`) + testes | pytest |
| 4 | `app/worker.py` + heartbeat + serviço `worker` no compose | `npm run up`; `docker compose ps` |
| 5 | e2e `f04-gateway.spec.ts` | `npm run e2e -- f04` |
| 6 | Gates, commits, avaliação isolada na branch | relatório |
