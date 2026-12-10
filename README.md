# 🚀 Desafio MBA Engenharia de Software com IA - Full Cycle

![Status](https://img.shields.io/badge/Status-Concluido-green?style=for-the-badge&logo=github)
![IA](https://img.shields.io/badge/Focus-AI%20Engineering-blueviolet?style=for-the-badge&logo=openai)
![FullCycle](https://img.shields.io/badge/School-FullCycle-yellow?style=for-the-badge)

## Catraca

MVP de venda de ingressos para eventos pequenos (shows em bar, workshops, meetups). O organizador cria e publica eventos, vende pela vitrine e por uma API de parceiros, faz o check-in na porta e acompanha tudo num painel. O pagamento passa por um gateway simulado que responde de forma assíncrona.

O projeto foi construído em modo agente, feature por feature, com especificação antes do código e com cada feature aprovada por um avaliador que não participou da implementação.

## Como rodar

**Pré-requisitos:** Docker com Compose v2, Git e Node.js LTS (o `npm` só dispara os scripts; tudo o mais roda em containers). Os scripts usam `bash`; a rajada de compras usa também `curl` e `xargs`.

```bash
git clone https://github.com/gustcoder/mba-ia-desafio-catraca.git
cd mba-ia-desafio-catraca
npm run up
```

| Ação | Comando |
|---|---|
| Subir (build, migrações e seed; espera os healthchecks) | `npm run up` |
| Derrubar (para todos os containers, mantém o banco) | `npm run down` |
| Gates (ruff, pytest com Postgres real, vue-tsc e vitest, em containers isolados) | `npm run gates` |
| Testes de interface com Playwright, contra a stack de pé | `npm run e2e` (ou `npm run e2e -- f03` para filtrar) |
| Rajada de 30 compras simultâneas num evento de lotação 5 | `npm run burst` |
| Zerar o banco | `npm run reset` |

A seed é idempotente: subir de novo não duplica nada.

## Endereços

| | Endereço |
|---|---|
| Produto (`$WEB`) | http://localhost:8080 |
| API de parceiros (`$API`) | http://localhost:8080 (rotas em `/api/partner/...`) |

Front e API ficam na mesma origem: o nginx serve o build do Vue e repassa `/api` para a API.

## Credenciais

| Papel | E-mail | Senha |
|---|---|---|
| Organizador A | `org.a@catraca.test` | `catraca123` |
| Organizador B | `org.b@catraca.test` | `catraca123` |
| Participante | `participante@catraca.test` | `catraca123` |

Chave de parceiro (`$KEY`, cabeçalho `X-Api-Key`): `catraca-partner-dev-key`.

Cartões de teste do gateway simulado (16 dígitos, vale o final):

| Final | Resultado | Tempo de resposta |
|---|---|---|
| `0001` | aprovado | 2 a 4,5 s |
| `0002` | recusado | 2 a 4,5 s |
| `0003` | aprovado | 30 a 40 s |
| `0004` | recusado | 30 a 40 s |
| outro | recusado | 2 a 4,5 s |

## Mapa dos artefatos

| Artefato | Onde está |
|---|---|
| PRD (features, Provides/Consumes, grafo de dependências, waves e critérios) | [`context/intent/prd.md`](context/intent/prd.md) |
| Spec, plano e contrato de cada feature | [`context/intent/features/`](context/intent/features), uma pasta por feature com `spec.md`, `plan.md` e `contract.md` |
| Relatórios de avaliação | `context/intent/features/FNN-*/evaluations/` |
| Instruções do avaliador | [`context/intent/evaluator.md`](context/intent/evaluator.md) |
| Fluxo de aceite completo na `main` | [`context/intent/acceptance/`](context/intent/acceptance) |
| Decisões de arquitetura (ADRs) | [`context/decisions/`](context/decisions) |
| Estado do projeto | [`context/state.json`](context/state.json) |
| Instruções para agentes | [`AGENTS.md`](AGENTS.md) |
| Anotações de referência do curso | [`context/docs/`](context/docs) |

| Feature | Pasta |
|---|---|
| F01 Fundação, harness e contas | [`F01-fundacao-harness-contas`](context/intent/features/F01-fundacao-harness-contas) |
| F02 Eventos do organizador | [`F02-eventos-organizador`](context/intent/features/F02-eventos-organizador) |
| F03 Vitrine e compra | [`F03-vitrine-compra`](context/intent/features/F03-vitrine-compra) |
| F04 Gateway simulado e worker | [`F04-gateway-worker`](context/intent/features/F04-gateway-worker) |
| F05 API de parceiros | [`F05-api-parceiros`](context/intent/features/F05-api-parceiros) |
| F06 Cancelamento | [`F06-cancelamento`](context/intent/features/F06-cancelamento) |
| F07 Check-in e painel | [`F07-operacao-evento`](context/intent/features/F07-operacao-evento) |
| F08 Histórico da compra em "Meus ingressos" (pós-entrega, [PR #3](https://github.com/gustcoder/mba-ia-desafio-catraca/pull/3)) | [`F08-historico-compra`](context/intent/features/F08-historico-compra) |

**Wave paralela (W4: F04 ‖ F05)**, implementada em branches separadas ao mesmo tempo:

- [PR #1: F04 gateway simulado e worker](https://github.com/gustcoder/mba-ia-desafio-catraca/pull/1)
- [PR #2: F05 API de parceiros](https://github.com/gustcoder/mba-ia-desafio-catraca/pull/2)

### ContextMesh e `context/`

A organização de `context/` segue as ideias de um framework que gosto de utilizar chamado [**ContextMesh**](https://www.context-mesh.org/pt/docs/getting-started): a intenção do produto (PRD, specs, planos, contratos e avaliações) fica em `context/intent`, as decisões em `context/decisions` como ADRs, e o estado de cada feature em `context/state.json`. Assim um agente novo, sem histórico de conversa, encontra o que precisa no próprio repositório (`AGENTS.md` contém as referências aos arquivos).

A pasta `context/docs` guarda anotações feitas durante o MBA (fundamentos de SDD, harness engineering e prompt engineering). Elas não fazem parte do produto; serviram de apoio na hora de montar as specs e o harness.

## Decisões

**Stack.** API em Python 3.12 com FastAPI, SQLAlchemy 2 e Alembic; front em Vue 3 com TypeScript e Pinia; PostgreSQL 16; nginx na borda; tudo em Docker Compose. Além de eu gostar e utilizar estas stacks no dia-a-dia, ela possui fit com que o problema pede: as regras críticas (lotação, transições de ingresso) dependem de transações e locks, e o Postgres resolve isso de forma direta e testável. SQLAlchemy síncrono deixa o código e os testes mais simples, e a concorrência real fica no banco. Uma única porta (front e API na mesma origem) evita CORS e simplifica o cookie de sessão. Nas duas pontas, regra de negócio fica em `services` e acesso a banco ou HTTP em `repositories` ([ADR-0001](context/decisions/ADR-0001-stack-e-camadas.md)).

**Lotação sob concorrência (R07).** Toda compra, seja via vitrine ou via API, passa pelo mesmo serviço: abre uma transação, trava a linha do evento com `SELECT ... FOR UPDATE`, conta os ingressos pendentes e confirmados e só então cria o ingresso. Compras simultâneas do mesmo evento entram em fila no lock, então a contagem nunca fica velha. Edição de lotação e cancelamento usam o mesmo lock. A garantia é testada com 30 compras simultâneas em várias rodadas, nos gates e no `npm run burst` ([ADR-0002](context/decisions/ADR-0002-lotacao-sob-concorrencia.md)).

**Resposta assíncrona do gateway.** A compra responde `202` com o ingresso pendente e grava uma cobrança numa fila no próprio banco (tabela `charges`). Um container `worker` consulta essa fila com `FOR UPDATE SKIP LOCKED`, agenda a resposta conforme o cartão e, quando chega a hora, aplica o resultado com `UPDATE ... WHERE status = 'pending'`. Se o evento foi cancelado antes, o ingresso já não está pendente, a atualização não pega nenhuma linha e a cobrança fica marcada como ignorada. Por estar no banco, a fila sobrevive a um reinício do worker ([ADR-0003](context/decisions/ADR-0003-gateway-assincrono.md)).

**Avaliação isolada.** Quem implementa não avalia. Cada feature foi avaliada por um subagente novo, de contexto vazio, que recebe só o commit, a pasta da feature e as [instruções do avaliador](context/intent/evaluator.md). Ele clona o repositório numa pasta limpa, sobe o produto, verifica cada item do contrato com evidência real (respostas HTTP, consultas ao banco, testes de interface) e grava um relatório que não é mais editado; se algo reprova, a correção vira um commit novo e uma nova avaliação. No fim, o fluxo de aceite completo foi rodado do mesmo jeito contra a `main` ([ADR-0005](context/decisions/ADR-0005-avaliacao-isolada.md)).

## Sobre o processo

O código, os testes e boa parte da documentação foram produzidos por agentes de IA (Claude Code). O meu trabalho foi de orquestração: definir o produto e as decisões em aberto, conduzir as etapas, acompanhar as implementações e revisar cada entrega antes de ela seguir para o repositório.

A base para isso veio das anotações que fiz como aluno ao longo das disciplinas do MBA, reunidas em [`context/docs`](context/docs). São resumos próprios sobre SDD, harness engineering e prompt engineering, escritos durante as aulas e não gerados pelos agentes, que serviram de referência para montar as specs, o harness e as regras de avaliação deste projeto.

## Testes e Evidências
Além dos scripts para automatizados, fiz o processo de logar como Organizador/Participante em diferentes sessões e foram realizados testes manuais/regressão para validar o fluxo de ponta a ponta.

P.S. Qualquer semelhança no design é mera coincidência 😄

<img width="1906" height="546" alt="image" src="https://github.com/user-attachments/assets/e341cd62-0460-4caa-8f6d-84e90523c47e" />

<img width="1899" height="978" alt="image" src="https://github.com/user-attachments/assets/4f63bdee-0243-4c40-ae90-4da2dc4b271d" />
<img width="1903" height="464" alt="image" src="https://github.com/user-attachments/assets/b740966a-8a75-4057-ae62-e35471041cf9" />
<img width="1900" height="579" alt="image" src="https://github.com/user-attachments/assets/668c566f-49b8-4415-94fc-b2a4b750bb1f" />


