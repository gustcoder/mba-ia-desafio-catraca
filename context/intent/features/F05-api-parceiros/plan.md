# F05 — API de parceiros · Plano

| Etapa | Entrega | Verificação |
|:---:|---|---|
| 1 | `require_partner_key` + router `/api/partner` com listagem | pytest |
| 2 | Compra pela API (corpo manual, ordem de erros) | pytest |
| 3 | Consulta de ingresso | pytest |
| 4 | Teste de concorrência pela API + `scripts/burst.sh` (`npm run burst`) | pytest + script |
| 5 | e2e `f05-api-parceiros.spec.ts` (X-D06) | `npm run e2e -- f05` |
| 6 | Gates, commits, avaliação isolada na branch | relatório |
