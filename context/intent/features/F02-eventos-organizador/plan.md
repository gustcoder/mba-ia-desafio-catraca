# F02 — Eventos do organizador · Plano

| Etapa | Entrega | Verificação |
|:---:|---|---|
| 1 | Migração `0002`: `events` + `tickets` mínima com `CHECK`s e índices | `npm run up` aplica |
| 2 | `models/event.py`, `models/ticket.py`, `EventRepository` (lock, ocupadas, à venda) | pytest |
| 3 | `seat_rules` + `EventService` (criar, editar, publicar, ler, listar) | pytest |
| 4 | Router `/api/organizer/events*` e `/api/events` | pytest + curl |
| 5 | Front: repository, services, lista, criação, página de gestão | vitest + navegador |
| 6 | Gates verdes, commit | `npm run gates` |
| 7 | Avaliação isolada | relatório |
