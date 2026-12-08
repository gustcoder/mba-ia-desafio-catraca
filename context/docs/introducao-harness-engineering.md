# 🧰 Introdução a Harness Engineering

> 🎓 **MBA Engenharia de Software** · Desenvolvimento em modo Agente

---

## 📑 Sumário

- [Introdução](#-introdução)
- [Outer Harness / User Harness](#-outer-harness--user-harness)
- [Harness Engineering](#️-harness-engineering)
  - [Prompt Engineering × Context Engineering × Harness](#-prompt-engineering--context-engineering--harness)
  - [Armadilhas dos agentes](#️-armadilhas-dos-agentes)

---

## 📖 Introdução

```text
Agente = Model + Harness
```

- 🏗️ É **como nós construímos sistemas em volta de modelos** para transformá-los em **"motores de trabalho"**.
- 🧠 O **modelo** tem a **inteligência**, e o **harness** faz com que essa inteligência seja **útil**.
- 🔄 **Evolui junto com o modelo**.

| Componente | Papel |
|---|---|
| 🧠 **Model** | A inteligência |
| 🧰 **Harness** | Torna a inteligência útil |

---

## 🌐 Outer Harness / User Harness

- 🧱 Ambiente que o **usuário constrói em cima do que o coding agent expõe**.
- 🎯 Pode ser **genérico** ou **específico** para um determinado projeto.

> [!IMPORTANT]
> **Harness não é algo fixo.** Ele é todo o ambiente que contém e controla o ambiente. **Se o ambiente muda, ele também pode mudar.**

---

## ⚙️ Harness Engineering

- 🛠️ **Processo de design de execução do ambiente** onde os agentes vão trabalhar.
- 📋 Define **processos**, **ferramentas**, **processo de validação** etc.

### 🔀 Prompt Engineering × Context Engineering × Harness

| Disciplina | Foco | Exemplos |
|---|---|---|
| 💬 **Prompt Engineering** | **Comunicação**, com o foco na troca de informação | Few-shot, CoT etc. |
| 📚 **Context Engineering** | **Acesso a dados e documentos** | Context window: o que entra, o que sai, histórico etc. |
| 🧰 **Harness** | **Agente desenvolvendo de forma autônoma** | Ferramentas, arquitetura etc. |

### ⚠️ Armadilhas dos agentes

| Armadilha | O que acontece |
|---|---|
| 😰 **Context-Anxiety** | O agente percebe que sua **janela de contexto está prestes a se esgotar**, **ignora certas tarefas** e **começa a se perder**. |
| 🪞 **Self-Evaluation-Bias** | Na revisão, ele tende a **dizer que fez certo mesmo que esteja tudo errado**. |