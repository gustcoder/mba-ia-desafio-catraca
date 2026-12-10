# F03 — Vitrine e compra · Plano

| Etapa | Entrega | Verificação |
|:---:|---|---|
| 1 | Migração `0003` (colunas de `tickets`, tabela `charges`) e modelos | `npm run up` |
| 2 | `TicketRepository`, `ChargeRepository`, gerador de código | pytest |
| 3 | `PurchaseService` + teste de concorrência | pytest (rodar várias vezes) |
| 4 | Rotas públicas, de compra e `/api/me/tickets` | pytest + curl |
| 5 | Front: vitrine, detalhe/compra, Meus ingressos | vitest |
| 6 | e2e F03 | `npm run e2e -- f03` |
| 7 | Gates, commit, avaliação isolada | relatório |
