# 📐 SDD - Fundamentos

> 🎓 **MBA Engenharia de Software** · Desenvolvimento em modo Agente

---

## 📑 Sumário

- [Introdução](#-introdução)
- [3 Níveis do SDD](#-3-níveis-do-sdd)
- [Pontos importantes sobre SDD](#-pontos-importantes-sobre-sdd)
- [Limites de SDD com Harness](#️-limites-de-sdd-com-harness)
- [Fases do desenvolvimento do projeto prático](#-fases-do-desenvolvimento-do-projeto-prático)

---

## 📖 Introdução

**Spec Driven Development** é a **especificação como fonte da verdade**, invertendo o fluxo tradicional: a **documentação passa a ser o artefato primário**, e o **código é gerado a partir dela**.

```text
Fluxo tradicional:   código  ──▶  documentação
SDD:                 spec    ──▶  código
```

---

## 🪜 3 Níveis do SDD

| Nível | Como funciona | Quando usar |
|---|---|---|
| 1️⃣ **Spec-First** | Cria a especificação/doc **antes do código** (mas **não necessariamente mantida**). | Protótipos e tarefas isoladas. |
| 2️⃣ **Spec-Anchored** | Spec **mantida junto com o código**, **validada por testes**. | Sistemas que **evoluem ao longo do tempo**. |
| 3️⃣ **Spec-as-Source** | A spec é o **único artefato editado**. O código é gerado a partir dela e **nunca é escrito à mão**. | Domínios onde a **geração automática é confiável**\*. |

---

## 💡 Pontos importantes sobre SDD

> [!NOTE]
> **Birgitta Böckeler** diz que *"o SDD não está bem definido ainda, sendo semanticamente difuso"*.
>
> Pode ser considerado como um **"prompt detalhado"**.

- ✨ SDD **não é mágica**.
- 🤖 **Não precisa ser 100% automatizado**.
- 🧩 Está **longe de resolver** problemas recorrentes no processo de geração de código e validação feitas por IA.
- 🧱 **Desafios de automação vão além da spec**.
- 💻 SDD projeta **principalmente o código**.

---

## ⚖️ Limites de SDD com Harness

A **"zona cinzenta"** sobre até onde vai a spec:

| Pergunta | |
|---|---|
| ✅ Specs definem **O QUE** temos que fazer. | Consenso |
| 🤔 Porém podemos também especificar **COMO** fazer. | Zona cinzenta |

**Qual é o limite do COMO fazer?**

- Especificar **produto**, **arquitetura**, **endpoints**, **padrões** etc.?
- Especificar **o que fazer ao concluir uma tarefa**?

```text
┌────────────────────────────┐                        ┌──────────────────────────────────┐
│          PROJETO           │                        │   Ambiente / Comportamento do    │
│   (docs / specs / ADRs)    │ ◀── Limite do SDD? ──▶ │        Agente (Harness)          │
└────────────────────────────┘                        └──────────────────────────────────┘
```

---

## 🧪 Fases do desenvolvimento do projeto prático

### 1️⃣ Fase 1: Spec Only

- 📋 Geração de um **PRD** (*Product Requirement Document*) com diversas fases de implementação.
- 📐 Geração de **tech spec** para cada fase.
- 🗺️ Geração de um **plano de desenvolvimento** para cada fase.

> 🧰 **Skills:** `prd-writer`, `spec-writer`

### 2️⃣ Fase 2: Spec Only + Tasks

- 🗂️ Artefato para o **controle de estado** do processo de desenvolvimento de forma **mais granular**\*.

> [!WARNING]
> **Granular demais pode piorar o resultado**, dependendo do caso.

> 🧰 **Skills:** `prd-writer`, `spec-writer`, `task-writer`

### 3️⃣ Fase 3: Dependências entre fases e desenvolvimento paralelo

- 👯 Após desenvolver certas fases, podemos **trabalhar outras em paralelo**.
- 🌿 **Isolamento via Git Worktree**.

> 🧰 **Skills:** `prd-writer`, `spec-writer`, `task-writer`

### 📊 Resumo das fases

| Fase | Foco | Skills |
|:---:|---|---|
| **1** | PRD + tech spec + plano por fase | `prd-writer`, `spec-writer` |
| **2** | + controle de estado granular (tasks) | `prd-writer`, `spec-writer`, `task-writer` |
| **3** | + dependências entre fases e paralelismo (worktrees) | `prd-writer`, `spec-writer`, `task-writer` |