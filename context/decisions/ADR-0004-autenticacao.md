# ADR-0004 — Autenticação por sessão

- **Status:** aceito
- **Data:** 2026-12-08

## Decisão

- Senhas com hash `bcrypt` (passlib/bcrypt).
- Login cria uma linha em `sessions` (token aleatório de 32 bytes, expiração de 7 dias) e devolve o cookie `catraca_session` (`HttpOnly`, `SameSite=Lax`, `Path=/`).
- Logout apaga a sessão no banco.
- Dependências FastAPI: `current_user` (opcional), `require_participant`, `require_organizer`.
- Papéis: `participant` (cadastro público) e `organizer` (apenas seed).
- Recursos de organizador de outro dono respondem **`404`** (não `403`), para não confirmar nem a existência do evento (R13).
- A API de parceiros não usa sessão: exige `X-Api-Key`, comparada em tempo constante com `PARTNER_API_KEY`.

## Consequências

- Front e API na mesma origem (ADR-0001), então sem CORS nem token exposto ao JavaScript.
