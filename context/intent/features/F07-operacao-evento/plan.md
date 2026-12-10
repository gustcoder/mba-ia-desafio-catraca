# F07 — Operação do evento · Plano

| Etapa | Entrega | Verificação |
|:---:|---|---|
| 1 | `TicketRepository.check_in_if_eligible` e consulta agregada do painel | pytest |
| 2 | `CheckinService` e `DashboardService` | pytest |
| 3 | Rotas `checkin` e `dashboard` | pytest |
| 4 | Front: `DashboardPanel` e `CheckinForm` na página de gestão | vitest |
| 5 | e2e `f07-operacao.spec.ts` | `npm run e2e -- f07` |
| 6 | Gates, commit, avaliação isolada | relatório |
