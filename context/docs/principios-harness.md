# 🧭 Princípios de Harness Engineering

> 🎓 **MBA Engenharia de Software** · Desenvolvimento em modo Agente

---

## 📑 Sumário

- [Princípios e Ambiente](#-princípios-e-ambiente)
- [Orquestração de Subagentes](#-orquestração-de-subagentes)
- [Artefatos](#-artefatos)

---

## 🌍 Princípios e Ambiente

> [!IMPORTANT]
> ### *"O Ambiente é mais importante que o Modelo."*

---

## 🤖 Orquestração de Subagentes

- 🍴 **Fork**
- 🤝 **TeamMate**
- 🌿 **Worktree**
- 🧰 **Agent-as-Tools**
- 🐣 **Spawn Agents**
- 📦 `/batch`
- 🚢 `/fleet`
- 🌐 **A2A**, para conexão com agentes remotos

---

## 📂 Artefatos

> **Estrutura como mecanismo de estudo.**

| Tema | Detalhe |
|---|---|
| 📄 **Artefatos** | Design Docs, Specs, Planos de Execução, ADRs etc. |
| 🪶 **`CLAUDE.md` e `AGENTS.md` enxutos** | Linkando os artefatos em uma pasta `/docs`, por exemplo. |
| 🗂️ **Artefato Central de Estado** | Marca cada feature como `passing`/`failing`. |

```text
.
├── AGENTS.md          (enxuto: índice que aponta para docs/)
├── CLAUDE.md          (enxuto: aponta para AGENTS.md / docs/)
└── docs/
    ├── design-docs/
    ├── specs/
    ├── planos/
    ├── adrs/
    └── estado.json    (cada feature: passing / failing)
```

> *Estrutura ilustrativa, só para visualizar a ideia; os nomes das pastas e do arquivo de estado são exemplos.*