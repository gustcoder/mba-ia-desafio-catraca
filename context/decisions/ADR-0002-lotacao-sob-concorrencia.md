# ADR-0002 — Lotação sob compras simultâneas (R07)

- **Status:** aceito
- **Data:** 2026-12-08

## Contexto

R05 define vagas ocupadas como `pendentes + confirmados`. R07 exige que as ocupadas **nunca** passem da lotação, nem com compras simultâneas, e o fluxo de avaliação dispara 30 compras paralelas num evento de lotação 5 esperando exatamente 5 `202`. A primeira tentativa do produto vendeu 112 ingressos num show de 100 lugares: o clássico *check-then-act* (lê vagas, decide, insere) sem isolamento.

## Opções consideradas

1. **Contador na linha do evento** com `UPDATE ... SET occupied = occupied + 1 WHERE occupied < capacity`. É atômico, mas cria um segundo estado que precisa ser mantido em sincronia com os ingressos (recusa, cancelamento), com risco de divergência.
2. **`SERIALIZABLE`** em toda transação de compra: correto, porém gera falhas de serialização que precisam de retry e deixam o comportamento sob carga menos previsível.
3. **Lock pessimista na linha do evento + contagem**: `SELECT ... FROM events WHERE id = :id FOR UPDATE`, depois `COUNT(*)` de ingressos `pending`/`confirmed`, compara com a lotação e insere, tudo na mesma transação.

## Decisão

Opção 3. A linha do evento é o **ponto de serialização** de tudo que mexe em ocupação ou lotação:

| Operação | Trava | Verifica |
|---|---|---|
| Compra (vitrine e API) | `events` FOR UPDATE | status `published` e `ocupadas < lotação` |
| Editar lotação | `events` FOR UPDATE | `nova_lotação >= ocupadas` |
| Cancelar evento | `events` FOR UPDATE | status `published` |

A contagem é feita sempre a partir dos ingressos, então R05 vale **por construção**. A recusa do gateway libera a vaga só mudando o status do ingresso, sem contador para ajustar.

## Como provar

- Teste automatizado no gate: N threads com conexões independentes compram o mesmo evento contra o Postgres real; o teste afirma `ocupadas == lotação` e `sucessos == lotação`.
- Script `scripts/burst.sh` reproduz o passo de 30 compras paralelas via `curl`/`xargs` contra a stack de pé, repetido em eventos novos.

## Consequências

- Compras do mesmo evento são serializadas (latência de poucos ms por compra). Para eventos pequenos isso é irrelevante.
- Compras de eventos diferentes não disputam lock.
