# F06 — Cancelamento · Plano

| Etapa | Entrega | Verificação |
|:---:|---|---|
| 1 | `TicketRepository.bulk_transition` + `EventService.cancel` | pytest |
| 2 | Rota `POST /api/organizer/events/{id}/cancel` | pytest |
| 3 | Testes de integração com compra, API de parceiros e worker (resposta tardia) + concorrência | pytest |
| 4 | Front: botão, confirmação e bloqueio da página de gestão | vitest + e2e |
| 5 | e2e `f06-cancelamento.spec.ts` | `npm run e2e -- f06` |
| 6 | Gates, commit, avaliação isolada | relatório |
