# 🧠 Prompt Engineering

> 🎓 **MBA Engenharia de Software**

---

## 📑 Sumário

- [Estruturação de Prompts](#️-estruturação-de-prompts)
- [Prompts no Processo de Desenvolvimento](#-prompts-no-processo-de-desenvolvimento)
  - [Casos importantes](#-casos-importantes)
  - [Guidelines e trade-offs](#️-guidelines-e-trade-offs)
  - [System vs. User Prompt](#-system-vs-user-prompt)
  - [Exemplo estruturado de prompt](#-exemplo-estruturado-de-prompt)
- [Regras de Ouro](#-regras-de-ouro)

---

## 🏗️ Estruturação de Prompts

- 🚀 Prompts **não colocam limites** no que queremos desenvolver.
- 🔄 Sempre ao **atualizar um modelo**, **tudo pode mudar**.
- 🎯 É necessário **sempre especificar o resultado final**.

---

## 💻 Prompts no Processo de Desenvolvimento

### 📌 Casos importantes

| Cenário | Orientação |
|---|---|
| 🧪 O problema **não** será respondido pela IA **em larga escala** | **Não economize em tokens** |
| 🏭 O problema será respondido **em larga escala** | É necessário **economizar**, mas existem **trade-offs** |

### ⚖️ Guidelines e trade-offs

- 📜 **Regras** para serem inseridas no prompt.

| Situação | Técnica |
|---|---|
| Tarefas simples / alto volume | **Zero-Shot** |
| Especificidade ou resultado/formato específico | **Few-Shot** |

> [!NOTE]
> **Trade-offs:** balancear **performance**, **resultado**, **assertividade** e **custos**.

### 🧭 System vs. User Prompt

| | ⚙️ System | 🙋 User |
|---|---|---|
| **Papel** | As **regras do jogo** | A **pergunta/tarefa** |
| **O que faz** | Define **comportamento**, **tom** e **restrições** do modelo | Descreve o que o usuário quer **naquele momento**, já respeitando as regras definidas no system prompt |
| **Natureza** | Deve ser um **manual de instruções permanente** para aquela conversa | Pode **mudar a cada interação** |
| **Frequência de mudança** | Geralmente **não muda muito** | Muda com frequência |
| **Prioridade** | O modelo tende a ler como **"mais prioritário"** do que está no user | — |

> [!TIP]
> **🧠 Nota mental**
> - **System:** configuração **global** da conversa.
> - **User:** pedido **específico** que queremos que o modelo execute.

### 🧩 Exemplo estruturado de prompt

#### 1. 🎭 Persona e escopo

- Definir **quem o modelo "é"** e **o que NÃO deve fazer**.
  - Reduz improvisos e garante alinhamento técnico.

#### 2. 🎯 Objetivo

- Descreva de forma **direta**, **sem ambiguidade**, o que precisa ser feito.

#### 3. 📥 Entradas

- Liste **somente o necessário** para resolver a tarefa.
- Mantenha a **separação visual**.
- Evite **colar arquivos inteiros** se só uma parte é relevante.

#### 4. 📤 Formato de saída

- Defina o **formato exato** para minimizar riscos de respostas fora do padrão.

#### 5. ✅ Critérios de qualidade

- Especifique as **regras que definem uma boa resposta**.

#### 6. ❓ Tratamento de ambiguidades e *assumptions*

- Diga **o que fazer se faltar informação**.

#### 7. 🚫 Instruções negativas

- Liste **o que não pode aparecer** na resposta.

#### 8. ⚠️ Tratamento de erros

- Explique **como retornar** se não foi possível cumprir o solicitado.

#### 🗂️ Esqueleto do prompt

```text
# Persona e escopo
<quem o modelo é e o que NÃO deve fazer>

# Objetivo
<o que precisa ser feito, de forma direta>

# Entradas
<somente o necessário, separado visualmente>

# Formato de saída
<formato exato da resposta>

# Critérios de qualidade
<regras que definem uma boa resposta>

# Ambiguidades e assumptions
<o que fazer se faltar informação>

# Instruções negativas
<o que não pode aparecer na resposta>

# Tratamento de erros
<como retornar se não for possível cumprir>
```

---

## 🏆 Regras de Ouro

| # | Regra |
|:---:|---|
| 1 | 🎭 **Definir persona e escopo** |
| 2 | 🎯 **Objetivo direto** |
| 3 | 📥 **Fornecer entradas separadas e mínimas** |
| 4 | 📤 **Definir formato de saída** |
| 5 | ✅ **Listar critérios claros** |
| 6 | ⚠️ **Tratar ambiguidade e erros** |
| 7 | 🚫 **Incluir proibições necessárias** |