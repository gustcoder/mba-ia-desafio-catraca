# F08 — Histórico da compra · Plano

| Etapa | Entrega | Verificação |
|:---:|---|---|
| 1 | `TicketRepository.list_by_user_with_event` traz também a cobrança (outer join) | pytest |
| 2 | `TicketService` monta `history` conforme a spec; schema `MyTicketOut` com `cardLast4` e `history` | pytest (`tests/test_ticket_history.py`) |
| 3 | Front: tipos no `ticketsRepository`, `ticketHistoryService` (textos) e botão **Detalhes** em `MyTicketsView` | vitest (`tests/ticketHistoryService.spec.ts`) |
| 4 | e2e `f08-historico.spec.ts` | `npm run e2e -- f08` |
| 5 | Gates, e2e completo, commits, avaliação isolada | relatório em `evaluations/` |
| 6 | PRD, `state.json`, README/AGENTS se preciso; PR para a `main` | revisão do Gustavo |

Riscos: antecipar o resultado de uma cobrança `scheduled` (coberto por teste); quebrar testes que comparam o corpo de `/api/me/tickets` (só acrescentamos campos).
