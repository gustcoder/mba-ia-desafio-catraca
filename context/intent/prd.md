# PRD — Catraca MVP

> Documento de requisitos do produto. Fonte da verdade para specs, planos e contratos de cada feature.
> As regras de negócio são referenciadas pelos identificadores **R01–R13**, descritos na seção [Regras](#2-regras-de-negócio).

---

## 1. Visão

A **Catraca** vende ingressos para eventos pequenos (shows em bar, workshops, meetups). O MVP cobre o ciclo completo de um evento: o organizador cria e publica, o participante (ou um parceiro, via API) compra, o pagamento é confirmado por um gateway assíncrono, o organizador faz o check-in na porta, acompanha o painel e, se preciso, cancela o evento.

A primeira tentativa de construção falhou **na integração**: cada feature funcionava sozinha e quebrava ao encontrar as outras (evento cancelado liberando entrada, estorno somado como receita, lotação estourada sob pico). Por isso este PRD dá o mesmo peso aos **critérios cross-feature** e aos critérios de cada feature.

### Perfis

| Perfil | Como entra | O que faz |
|---|---|---|
| Visitante | sem login | vê a vitrine |
| Participante | cria a própria conta (nome, e-mail, senha) | entra, sai, compra ingressos, vê "Meus ingressos" |
| Organizador | conta criada pela seed (não há cadastro) | cria e opera **os próprios** eventos |
| Parceiro | chave `X-Api-Key` | lista eventos, compra e consulta ingressos pela API |

### Status do ingresso

| Rótulo (UI) | Valor (API) | Quando |
|---|---|---|
| pendente | `pending` | compra criada, aguardando gateway |
| confirmado | `confirmed` | gateway aprovou |
| recusado | `declined` | gateway recusou |
| cancelado | `cancelled` | estava pendente quando o evento foi cancelado |
| estornado | `refunded` | estava confirmado quando o evento foi cancelado |

Check-in **não é status**: é o campo booleano `checkedIn`.

---

## 2. Regras de negócio

| ID | Regra |
|:---:|---|
| R01 | Evento tem nome, data/hora de início, local, lotação (inteiro ≥ 1) e preço (reais, > 0). Data de início no futuro ao criar **e** ao editar. |
| R02 | Evento nasce rascunho. Só **publicado e não cancelado** aparece na vitrine e na API de parceiros e aceita compras. |
| R03 | Lotação nunca fica menor que as vagas ocupadas. Mudança de preço vale só para compras posteriores. |
| R04 | Cada evento tem página de gestão com URL própria (editar, publicar, cancelar, check-in, painel). |
| R05 | Ocupadas = pendentes + confirmados. Disponíveis = lotação − ocupadas; evento cancelado: 0. |
| R06 | Compra de um ingresso (vitrine ou API) nasce pendente, já ocupa vaga e responde sem esperar o gateway. |
| R07 | Sem vaga: vitrine exibe `Ingressos esgotados`, API responde `sold_out`. Ocupadas nunca passam da lotação, nem com compras simultâneas. |
| R08 | Gateway aprova → confirmado. Recusa → recusado e a vaga é liberada. |
| R09 | Ingresso tem código único (usado no check-in). "Meus ingressos" mostra evento, status e código. |
| R10 | Check-in por código; primeira situação verdadeira, em ordem: inexistente/outro evento → `Ingresso inválido para este evento`; evento cancelado → `Evento cancelado`; não confirmado → `Ingresso não confirmado`; já usado → `Ingresso já utilizado`; senão → `Entrada liberada`. |
| R11 | Cancelar evento publicado é irreversível: sai da vitrine e da API, não vende, não edita nem republica; em ≤ 10 s confirmados → estornados e pendentes → cancelados; resposta tardia do gateway não muda nada. |
| R12 | Painel por evento (vitrine + API): Confirmados (inclui check-in), Pendentes, Check-ins, Vagas disponíveis (R05), Receita (soma dos confirmados ao preço vigente na compra), Estornados. |
| R13 | Organizador só vê e opera os próprios eventos, inclusive por URL direta. Participante e visitante não acessam a área de organizador. |

### Gateway simulado (modo padrão)

| Final do cartão | Resultado | Tempo |
|:---:|---|---|
| `0001` | aprovado | 2–5 s |
| `0002` | recusado | 2–5 s |
| `0003` | aprovado | 30–40 s |
| `0004` | recusado | 30–40 s |
| outro | recusado | 2–5 s |

Cartão precisa ter 16 dígitos; fora disso, a compra é rejeitada **antes** de criar o ingresso.

---

## 3. Decisões que atravessam o produto

| Tema | Decisão | Registro |
|---|---|---|
| Stack | FastAPI + SQLAlchemy 2 + Alembic + PostgreSQL; Vue 3 + Vite + TypeScript + Pinia; nginx; Docker Compose | ADR-0001 |
| Endereços | `$WEB` = `$API` = `http://localhost:8080` (nginx serve o front e faz proxy de `/api`) | ADR-0001 |
| Camadas | Backend e frontend separam **services** (regras) de **repositories** (acesso a dados / HTTP) | ADR-0001 |
| Lotação sob concorrência (R07) | Toda operação que altera ocupação ou lotação trava a linha do evento (`SELECT ... FOR UPDATE`) e conta pendentes + confirmados na mesma transação | ADR-0002 |
| Gateway assíncrono (R06, R08, R11) | Fila de cobranças no Postgres processada por um container `worker`; transições do ingresso são `UPDATE ... WHERE status = 'pending'` | ADR-0003 |
| Autenticação | Sessão no banco + cookie httpOnly | ADR-0004 |
| IDs | Strings com prefixo: `usr_…`, `evt_…`, `tkt_…` | ADR-0001 |
| Dinheiro | Inteiro em centavos (`price_cents`); a UI aceita e exibe reais | ADR-0001 |
| Avaliação | Cada feature é avaliada por um subagente de contexto vazio, que recebe só o contrato e o commit | ADR-0005 |

### Definições complementares de produto

Pontos que as regras não fixam e foram definidos para o MVP:

1. Só evento **publicado** pode ser cancelado; rascunho não tem cancelar nem excluir.
2. Visitante que tenta comprar é levado ao login; organizador não compra pela vitrine.
3. O formulário de compra pede só o número do cartão (16 dígitos); sem nome, validade ou CVV.
4. Rascunho e publicado podem ser editados (todos os campos, respeitando R01 e R03); cancelado não.
5. O check-in ignora espaços nas pontas e diferença entre maiúsculas e minúsculas no código.
6. Fuso fixo `America/Sao_Paulo`.

---

## 4. Features

### Visão geral

| ID | Feature | Regras |
|:---:|---|---|
| F01 | Fundação, harness e contas | R13 (parcial) |
| F02 | Eventos do organizador | R01, R02, R03, R04, R13 |
| F03 | Vitrine e compra | R02, R03, R05, R06, R07, R09 |
| F04 | Gateway simulado e worker | R05, R06, R08 |
| F05 | API de parceiros | R02, R05, R06, R07, R09 |
| F06 | Cancelamento | R05, R10, R11 |
| F07 | Operação do evento (check-in e painel) | R03, R10, R12, R13 |
| F08 | Histórico da compra em "Meus ingressos" (pós-entrega) | R06, R08, R09, R10, R11 |

### Provides / Consumes

| Feature | Provides | Consumes |
|---|---|---|
| **F01** | Ambiente Docker Compose (`db`, `api`, `web`); migrações automáticas; seed idempotente (org A, org B, participante); cadastro/login/logout; sessão por cookie; guards `require_organizer` e `require_participant`; shell do frontend (layout, roteador, cliente HTTP, store de sessão); harness (`npm run up/down/gates`, `AGENTS.md`) | — |
| **F02** | Entidade `Event` (status `draft`/`published`/`cancelled`, lotação, preço em centavos); CRUD e publicação pelo organizador dono; área do organizador (`/organizador`) e página de gestão (`/organizador/eventos/:id`); consulta de eventos à venda (`published` e não cancelado); `lock_event_for_update` e contagem de ocupadas (R05) | F01 (sessão de organizador, banco) |
| **F03** | `PurchaseService.purchase(...)`, usado por todos os canais (valida cartão, trava evento, checa vaga, cria ingresso `pending` com código único e preço da compra, enfileira cobrança); entidades `Ticket` e `Charge` (fila); vitrine pública; compra pela vitrine; "Meus ingressos"; mensagem `Ingressos esgotados` | F01 (sessão de participante), F02 (evento publicado, lock e contagem de vagas, preço vigente) |
| **F04** | Interface `PaymentGateway` e implementação simulada (tabela de cartões, atraso configurável só em teste); container `worker` que agenda e aplica respostas; transição condicional `pending → confirmed/declined` (recusa libera vaga por definição de R05) | F03 (fila `Charge`, ingressos `pending`) |
| **F05** | `GET /api/partner/events`, `POST /api/partner/events/{id}/purchases`, `GET /api/partner/tickets/{id}`; autenticação por `X-Api-Key`; mapeamento de erros na ordem do contrato | F02 (eventos à venda, vagas disponíveis), F03 (`PurchaseService`, ingressos) |
| **F06** | Cancelamento de evento publicado (irreversível, imediato); transição em massa `confirmed → refunded` e `pending → cancelled`; bloqueio de edição/republicação; vagas disponíveis = 0 | F02 (página de gestão, status do evento), F03 (ingressos), F04 (transição condicional que ignora resposta tardia), F05 (API reflete o cancelamento) |
| **F07** | Check-in por código na página de gestão (mensagens de R10, nessa ordem); painel do evento (R12) | F02 (página de gestão, isolamento por dono), F03 (código, preço da compra), F04 (status confirmado), F05 (compras via API), F06 (evento cancelado, estornados) |
| **F08** | Histórico da compra em "Meus ingressos" (`cardLast4` e `history` em `GET /api/me/tickets`; botão **Detalhes**) | F03 ("Meus ingressos", ingresso e cobrança), F04 (estado da cobrança), F06 (cancelamento), F07 (check-in) |

### Grafo de dependências

```mermaid
graph LR
  F01 --> F02 --> F03
  F01 --> F03
  F03 --> F04
  F02 --> F05
  F03 --> F05
  F02 --> F06
  F03 --> F06
  F04 --> F06
  F05 --> F06
  F02 --> F07
  F03 --> F07
  F04 --> F07
  F05 --> F07
  F06 --> F07
  F03 --> F08
  F04 --> F08
  F06 --> F08
  F07 --> F08
```

A seta vai do **provedor** ao **consumidor**. Cada aresta tem um ID, citado pelos critérios cross-feature da seção 6.

| Aresta | Provedor → Consumidor | O que atravessa |
|:---:|---|---|
| D01 | F01 → F02 | sessão e guard de organizador |
| D02 | F01 → F03 | sessão de participante |
| D03 | F02 → F03 | evento publicado, lock/contagem de vagas, preço vigente |
| D04 | F03 → F04 | fila de cobranças e ingressos `pending` |
| D05 | F02 → F05 | eventos à venda e vagas disponíveis |
| D06 | F03 → F05 | `PurchaseService` e ingressos |
| D07 | F02 → F06 | página de gestão e status do evento |
| D08 | F03 → F06 | ingressos da vitrine |
| D09 | F04 → F06 | transição condicional (resposta tardia ignorada) |
| D10 | F05 → F06 | API reflete o cancelamento |
| D11 | F02 → F07 | página de gestão e isolamento por dono |
| D12 | F03 → F07 | código do ingresso e preço da compra |
| D13 | F04 → F07 | status confirmado |
| D14 | F05 → F07 | compras via API |
| D15 | F06 → F07 | evento cancelado e estornados |
| D16 | F04 → F08 | estado da cobrança (agendada, aplicada, ignorada) |
| D17 | F06 → F08 | cancelamento do evento (estorno ou cancelamento sem cobrança) |
| D18 | F03 → F08 | "Meus ingressos" (`GET /api/me/tickets`), ingresso e cobrança |
| D19 | F07 → F08 | check-in do ingresso |

### Waves

| Wave | Features | Execução |
|:---:|---|---|
| W1 | F01 | sequencial, direto na `main` |
| W2 | F02 | sequencial, direto na `main` |
| W3 | F03 | sequencial, direto na `main` |
| **W4** | **F04 ‖ F05** | **em paralelo**, uma branch/worktree por feature, integradas por PR |
| W5 | F06 | sequencial, direto na `main` |
| W6 | F07 | sequencial, direto na `main` |
| W7 | F08 | pós-entrega, pedido depois da W6; branch própria integrada por PR |

F04 e F05 só dependem de F01–F03 e não dependem uma da outra, por isso podem ser feitas em paralelo.

---

## 5. Critérios de aceite por feature

> Formato: `FNN-Cxx`. Todo critério é verificável por comando ou efeito observável.

### F01 — Fundação, harness e contas

| ID | Critério | Regras |
|---|---|---|
| F01-C01 | Em um clone limpo, `npm run up` sobe `db`, `api` e `web`, aplica as migrações e roda a seed sem nenhum outro passo; `http://localhost:8080` responde. | — |
| F01-C02 | `npm run down` encerra tudo que a subida iniciou: `docker ps` não lista container do projeto e a porta 8080 não responde. | — |
| F01-C03 | Depois de `down`, um novo `up` sobe sem erro e a seed roda de novo sem erro nem duplicar contas. | — |
| F01-C04 | A seed cria `org.a@catraca.test`, `org.b@catraca.test` (organizadores) e `participante@catraca.test` (participante), todos com a senha `catraca123`. | — |
| F01-C05 | Um visitante cria conta de participante (nome, e-mail, senha), entra e sai pela interface; e-mail duplicado e campos inválidos são rejeitados. | — |
| F01-C06 | Login com credencial errada é rejeitado; após logout, rotas autenticadas respondem `401`. | — |
| F01-C07 | Visitante e participante não acessam a área de organizador: as rotas `/api/organizer/*` respondem `401`/`403` e a rota `/organizador` da interface não exibe a área. | R13 |
| F01-C08 | `npm run gates` roda lint e testes automatizados (backend e frontend) dentro de containers e termina com código 0. | — |
| F01-C09 | `AGENTS.md` na raiz traz os comandos de subir, derrubar e gates, as regras do projeto e o mapa dos artefatos; `CLAUDE.md` aponta para ele. | — |

### F02 — Eventos do organizador

| ID | Critério | Regras |
|---|---|---|
| F02-C01 | O organizador cria evento com nome, data/hora, local, lotação e preço; o evento nasce `draft`. | R01, R02 |
| F02-C02 | Lotação < 1, preço ≤ 0 ou campo faltando são rejeitados. | R01 |
| F02-C03 | Data de início no passado é rejeitada ao criar e ao editar. | R01 |
| F02-C04 | O organizador publica um rascunho; o evento passa a `published`. | R02 |
| F02-C05 | A consulta de eventos à venda inclui só eventos `published` (nunca `draft` nem `cancelled`). | R02 |
| F02-C06 | Editar a lotação para um valor menor que as vagas ocupadas é rejeitado; para um valor maior ou igual é aceito. | R03, R05 |
| F02-C07 | Cada evento tem uma página de gestão em `/organizador/eventos/{id}`, com edição e publicação; ela continua acessível ao recarregar ou abrir o endereço direto. | R04 |
| F02-C08 | A lista da área de organizador mostra só os eventos do organizador logado. | R13 |
| F02-C09 | Abrir a página de gestão (ou chamar a API de organizador) de um evento de outro organizador não exibe nenhum dado do evento (`404`). | R13 |

### F03 — Vitrine e compra

| ID | Critério | Regras |
|---|---|---|
| F03-C01 | A vitrine pública (sem login) lista eventos publicados com nome, data, local, preço e vagas disponíveis. | R02, R05 |
| F03-C02 | Participante logado compra um ingresso com cartão de 16 dígitos; a resposta chega sem esperar o gateway e o ingresso nasce `pending`, com código único de 8 caracteres. | R06, R09 |
| F03-C03 | Cartão que não tem exatamente 16 dígitos é rejeitado e nenhum ingresso é criado. | R06 |
| F03-C04 | Um ingresso `pending` ocupa vaga: as vagas disponíveis caem em 1 logo após a compra. | R05, R06 |
| F03-C05 | Sem vaga disponível, a vitrine exibe `Ingressos esgotados` no lugar da compra e como resposta a uma tentativa. | R07 |
| F03-C06 | Com N compras simultâneas, as vagas ocupadas nunca passam da lotação (teste automatizado de concorrência contra o Postgres). | R07 |
| F03-C07 | O ingresso guarda o preço vigente no momento da compra; mudar o preço do evento não altera ingressos já comprados. | R03 |
| F03-C08 | "Meus ingressos" mostra, para cada ingresso do participante logado, o evento, o status (rótulo em português) e o código. | R09 |
| F03-C09 | Visitante que tenta comprar é levado ao login; organizador não compra pela vitrine. | — |

### F04 — Gateway simulado e worker

| ID | Critério | Regras |
|---|---|---|
| F04-C01 | O gateway simulado decide pelo final do cartão: `0001`/`0003` aprovam, `0002`/`0004`/outros recusam; `0003`/`0004` respondem em 30–40 s e os demais em 2–5 s (modo padrão). | R08 |
| F04-C02 | Com cartão `0001`, o ingresso sai de `pending` para `confirmed` em até 5 s. | R08 |
| F04-C03 | Com cartão `0002`, o ingresso vai para `declined` e a vaga volta a ficar disponível. | R05, R08 |
| F04-C04 | Enquanto o gateway não responde, o ingresso continua `pending` e ocupando vaga. | R05, R06 |
| F04-C05 | A resposta do gateway só altera ingressos `pending` (atualização condicional); um ingresso em outro status não muda. | R08 |
| F04-C06 | Cobranças pendentes sobrevivem a restart do `worker` e são processadas quando ele volta. | R08 |
| F04-C07 | O atraso pode ser reduzido por variável de ambiente só no ambiente de testes; o modo padrão segue a tabela. | — |

### F05 — API de parceiros

| ID | Critério | Regras |
|---|---|---|
| F05-C01 | Sem `X-Api-Key` ou com chave inválida, as três rotas respondem `401` com `{"error":"unauthorized"}`. | — |
| F05-C02 | `GET /api/partner/events` responde `200` com `id`, `name`, `startsAt`, `priceCents` e `availableSeats` só de eventos publicados e não cancelados. | R02, R05 |
| F05-C03 | `POST /api/partner/events/{id}/purchases` válido responde `202` com `ticketId`, `code` e `status: "pending"`. | R06, R09 |
| F05-C04 | Corpo inválido (campo faltando, e-mail mal formado, cartão sem 16 dígitos) → `422` `invalid_request`, antes de qualquer outra verificação de negócio. | R06 |
| F05-C05 | Evento inexistente, rascunho ou cancelado → `404` `event_not_available`. | R02 |
| F05-C06 | Sem vaga → `409` `sold_out`. | R07 |
| F05-C07 | 30 compras simultâneas em evento novo de lotação 5 resultam em exatamente 5 `202` e 25 `409`, em duas rodadas com eventos diferentes. | R07 |
| F05-C08 | `GET /api/partner/tickets/{id}` responde `200` com `ticketId`, `code`, `eventId`, `status` e `checkedIn` para ingressos de qualquer canal; inexistente → `404` `ticket_not_found`. | R09 |
| F05-C09 | Compras pela API não ficam vinculadas a conta de participante. | — |

### F06 — Cancelamento

| ID | Critério | Regras |
|---|---|---|
| F06-C01 | O organizador dono cancela um evento `published` pela página de gestão; rascunho não tem cancelamento. | R11 |
| F06-C02 | Logo após o cancelamento, ingressos `confirmed` ficam `refunded` e `pending` ficam `cancelled` (em até 10 s). | R11 |
| F06-C03 | O evento cancelado não pode ser editado nem republicado (interface e API de organizador recusam). | R11 |
| F06-C04 | Vagas disponíveis de evento cancelado são 0. | R05 |
| F06-C05 | Cancelamento concorrente com compra não deixa ingresso `pending` em evento cancelado. | R11 |

### F07 — Operação do evento (check-in e painel)

| ID | Critério | Regras |
|---|---|---|
| F07-C01 | Código inexistente ou de outro evento → `Ingresso inválido para este evento`. | R10 |
| F07-C02 | Evento cancelado → `Evento cancelado` (vale antes das verificações de status do ingresso). | R10 |
| F07-C03 | Ingresso não `confirmed` → `Ingresso não confirmado`. | R10 |
| F07-C04 | Ingresso já com check-in → `Ingresso já utilizado`. | R10 |
| F07-C05 | Caso contrário → `Entrada liberada` e o ingresso passa a `checkedIn = true`. | R10 |
| F07-C06 | O painel mostra Confirmados (inclui check-ins), Pendentes, Check-ins, Vagas disponíveis, Receita e Estornados conforme as definições de R12. | R12 |
| F07-C07 | A receita soma só ingressos `confirmed`, cada um pelo preço da própria compra; estornados não entram. | R03, R12 |
| F07-C08 | Check-in e painel de evento de outro organizador não estão acessíveis (`404`, sem dados). | R13 |

### F08 — Histórico da compra em "Meus ingressos" (pós-entrega)

> Pedido depois da entrega das F01–F07; implementada em branch própria, com PR. Spec em `features/F08-historico-compra/`.

| ID | Critério | Regras |
|---|---|---|
| F08-C01 | Cada ingresso de "Meus ingressos" tem **Detalhes** com o histórico da compra em ordem cronológica, horários em `America/Sao_Paulo`. | R09 |
| F08-C02 | Compra recusada mostra o final do cartão e que o pagamento foi recusado pela operadora, sem cobrança. | R08 |
| F08-C03 | Enquanto o gateway não respondeu, o histórico mostra só a espera, sem antecipar o resultado já agendado. | R06, R08 |
| F08-C04 | Cancelamento do evento aparece como estorno (confirmado) ou cancelamento sem cobrança (pendente); resposta tardia desconsiderada também aparece. | R11 |
| F08-C05 | O check-in aparece no histórico. | R10 |
| F08-C06 | Só o próprio participante vê o histórico; o número completo do cartão nunca é exposto; o contrato da API de parceiros não muda. | R09 |

---

## 6. Critérios cross-feature

> Formato: `X-Dnn` — um ou mais por aresta do grafo. Provam que o que o provedor entrega **chega e funciona** no consumidor.

| ID | Aresta | Critério | Regras |
|---|---|---|---|
| X-D01 | F01 → F02 | Organizador da seed entra e vê a área de organizador; participante da seed e visitante não veem nenhum dado dela. | R13 |
| X-D02 | F01 → F03 | Uma conta de participante criada pela interface compra na vitrine e vê o ingresso em "Meus ingressos"; o participante da seed não vê ingressos de outra conta. | R09 |
| X-D03a | F02 → F03 | Rascunho criado pelo organizador não aparece na vitrine; após publicar, aparece com as vagas de R05. | R02, R05 |
| X-D03b | F02 → F03 | Com ingressos `pending` comprados na vitrine, reduzir a lotação abaixo das ocupadas é rejeitado na página de gestão; aumentar é aceito. | R03, R05 |
| X-D03c | F02 → F03 | Depois de mudar o preço do evento, uma nova compra guarda o preço novo e as anteriores mantêm o antigo. | R03 |
| X-D04 | F03 → F04 | Compra na vitrine com `0001` aparece `pending` e, em até 5 s, `confirmed` em "Meus ingressos"; com `0002`, `declined` e a vaga volta na vitrine. | R06, R08, R09 |
| X-D05 | F02 → F05 | Rascunho não aparece em `GET /api/partner/events` e compra nele responde `404`; após publicar, aparece com `priceCents` e `availableSeats` corretos. | R02, R05 |
| X-D06 | F03 → F05 | Compra pela API ocupa a mesma vaga da vitrine: esgotado por compras da API, a vitrine exibe `Ingressos esgotados`; esgotado pela vitrine, a API responde `sold_out`. | R05, R07 |
| X-D07 | F02 → F06 | Após o cancelamento, a página de gestão não oferece edição nem publicação e a API de organizador recusa a edição. | R11 |
| X-D08 | F03 → F06 | Evento cancelado some da vitrine; ingressos da vitrine viram estornado/cancelado em "Meus ingressos". | R02, R11 |
| X-D09 | F04 → F06 | Ingresso `pending` com cartão lento (`0003`) cancelado junto com o evento continua `cancelled` depois que o gateway responde (≥ 45 s). | R11 |
| X-D10 | F05 → F06 | Evento cancelado some de `GET /api/partner/events`; compra responde `404` `event_not_available`; `GET /api/partner/tickets/{id}` mostra `refunded`/`cancelled`. | R11 |
| X-D11 | F02 → F07 | Organizador B não acessa check-in nem painel do evento de A pela URL direta; participante e visitante também não. | R13 |
| X-D12a | F03 → F07 | O código de uma compra da vitrine, confirmado, libera entrada; o código de ingresso de outro evento resulta em `Ingresso inválido para este evento`. | R09, R10 |
| X-D12b | F03 → F07 | Receita do painel = soma dos preços vigentes em cada compra confirmada (ex.: 2 × R$ 100,00 + 1 × R$ 150,00 = R$ 350,00). | R03, R12 |
| X-D13 | F04 → F07 | Ingresso ainda `pending` (cartão lento) resulta em `Ingresso não confirmado`; o painel o conta em Pendentes e, após a aprovação, em Confirmados. | R10, R12 |
| X-D14 | F05 → F07 | Compras pela API aparecem no painel e seus códigos funcionam no check-in como os da vitrine. | R10, R12 |
| X-D15 | F06 → F07 | Em evento cancelado, um código antes confirmado resulta em `Evento cancelado`; o painel mostra Confirmados 0, Pendentes 0, Vagas 0, Receita R$ 0,00 e Estornados = número de estornos. | R10, R11, R12 |
| X-D16 | F04 → F08 | O histórico reflete o estado da cobrança: aprovado/recusado só depois de aplicado; `ignored` vira "resposta desconsiderada". | R06, R08, R11 |
| X-D17 | F06 → F08 | Cancelar o evento acrescenta ao histórico o estorno (confirmados) ou o cancelamento sem cobrança (pendentes), com o horário do cancelamento. | R11 |
| X-D18 | F03 → F08 | "Meus ingressos" continua com os mesmos campos (evento, status, código, valor) e ganha o histórico de cada compra da conta, sem mostrar compras de outra conta. | R09 |
| X-D19 | F07 → F08 | O check-in feito na porta aparece no histórico do ingresso como "Entrada registrada no evento". | R10 |

### Rastreabilidade das regras

| Regra | Critérios |
|:---:|---|
| R01 | F02-C01, F02-C02, F02-C03 |
| R02 | F02-C01, F02-C04, F02-C05, F03-C01, F05-C02, F05-C05, X-D03a, X-D05, X-D08 |
| R03 | F02-C06, F03-C07, F07-C07, X-D03b, X-D03c, X-D12b |
| R04 | F02-C07 |
| R05 | F02-C06, F03-C01, F03-C04, F04-C03, F04-C04, F05-C02, F06-C04, X-D03a, X-D03b, X-D05, X-D06 |
| R06 | F03-C02, F03-C03, F03-C04, F04-C04, F05-C03, F05-C04, X-D04, F08-C03 |
| R07 | F03-C05, F03-C06, F05-C06, F05-C07, X-D06 |
| R08 | F04-C01 … F04-C06, X-D04, F08-C02, F08-C03, X-D16 |
| R09 | F03-C02, F03-C08, F05-C03, F05-C08, X-D02, X-D04, X-D12a, F08-C01, F08-C06, X-D18 |
| R10 | F07-C01 … F07-C05, X-D12a, X-D13, X-D14, X-D15, F08-C05, X-D19 |
| R11 | F06-C01, F06-C02, F06-C03, F06-C05, X-D07, X-D08, X-D09, X-D10, X-D15, F08-C04, X-D16, X-D17 |
| R12 | F07-C06, F07-C07, X-D12b, X-D13, X-D14, X-D15 |
| R13 | F01-C07, F02-C08, F02-C09, F07-C08, X-D01, X-D11 |

---

## 7. Fora de escopo

- Deploy ou qualquer ambiente além do local.
- Gateway de pagamento real, e-mail e notificações.
- App mobile e acabamento visual além do tema definido (nenhum critério avalia design).
- Cadastro de organizador pelo produto (contas vêm da seed).
- Mais de um ingresso por compra, mapa de assentos, cancelamento ou transferência de ingresso pelo participante.
- Despublicar evento, cancelar rascunho, excluir evento.
- Atualização em tempo real (recarregar a página basta).
- Fuso horário configurável: o produto usa `America/Sao_Paulo`.
- Recuperação de senha, edição de perfil, paginação e busca na vitrine.
