# Agentic AI — Labs & Applied Experiments

> *"Sitaron se aage jahan aur bhi hain,*  
> *Abhi ishq ke imtihan aur bhi hain."*  
> — **Allama Muhammad Iqbal** (*Bal-e-Jibril*)  
> *(Beyond the stars, there are more worlds yet; still more trials of passion and discovery await.)*

---

## About This Repository

A collection of experimental lab work from my Bachelor's coursework at **CHRIST University**, spanning core concepts in **Agentic AI**.

The motivation behind this repository is to **experiment, build, and learn** by applying AI across interdisciplinary fields to tackle multidimensional problems—going beyond standard lab templates into iterative evaluation, failure analysis, and clean engineering practices. Each module is organized as a self-contained project with its own documentation, runnable notebooks, and key takeaways.

---

## Lab Navigation

| Lab | Topic & Project | Key Concepts | Notebook | Docs |
| :--- | :--- | :--- | :--- | :--- |
| **Lab 01** | **Persona-Based Conversational AI** — *Allama Muhammad Iqbal* | System prompt design, 7 prompting techniques, V1 → V2 evaluation, anti-hallucination constraints, multilingual lock | [`iqbal_persona_assistant.ipynb`](./lab-01-persona-based-conv-ai/iqbal_persona_assistant.ipynb) | [README](./lab-01-persona-based-conv-ai/README.md) |
| **Lab 02** | **OpenAI-Format Chat Completions (NVIDIA NIM)** | Single-turn & multi-turn memory, `messages` history, streaming reasoning tokens, structured exception handling | [`openai_chat_completions.ipynb`](./lab-02-openai-chat-completions/openai_chat_completions.ipynb) | [README](./lab-02-openai-chat-completions/README.md) |
| **Lab 03** | **FastAPI Service with Custom Actions & OpenAPI** — *Discount Bleed Profit Auditor* | FastAPI, Uvicorn, Pandas preprocessing & imputation, Pydantic validation, custom POST actions, OpenAPI & Swagger UI | [`main.py`](./Lab03-FastAPI-DataScience/main.py) | [README](./Lab03-FastAPI-DataScience/README.md) |
| **Lab 04** | **Semantic Kernel Service Wrapper & Function Chains** — *Retail Discount Bleed Pipeline* | Microsoft Semantic Kernel (`@kernel_function`), sequential function chaining, JSON envelopes, NVIDIA NIM + fallback, `pytest` | [`main.py`](./Lab04-SemanticKernel-FunctionChains/main.py) | [README](./Lab04-SemanticKernel-FunctionChains/README.md) |
| **LCA 02** | **LCA Activity 2** — *Built on Lab 01 Agent* | Applied persona-based agent activity extending Lab 01 | [`lca_activity_2_shayanazmi (1).ipynb`](./lca_activity_2_shayanazmi%20(1).ipynb) | — |

---

## What Makes These Labs Different

- **Evaluate → Refine:** Rather than stopping at a working first draft, each experiment documents failure modes (such as prompt over-prescription or hallucinated citations) and validates fixes in subsequent iterations.
- **Zero Hardcoded Secrets:** All notebooks share a single root `.env` configuration via `python-dotenv` (with Google Colab Secrets fallback where applicable).
- **Self-Contained Modules:** Every lab folder includes a dedicated `README.md` summarizing the motivation, methodology, and observations alongside the notebook.

---

## Repository Structure

```text
Agentic-AI/
├── .env.example                           # Template for API keys (copy to .env)
├── .gitignore                             # Excludes .env, checkpoints, and OS files
├── requirements.txt                       # Shared Python dependencies
├── README.md                              # Lab index & setup guide
├── lab-01-persona-based-conv-ai/          # Lab 01: Custom Persona Assistant (Iqbal)
│   ├── README.md
│   ├── iqbal_persona_assistant.ipynb
│   └── iqbal.png
├── lab-02-openai-chat-completions/        # Lab 02: OpenAI Chat Completions & Memory
│   ├── README.md
│   └── openai_chat_completions.ipynb
├── Lab03-FastAPI-DataScience/             # Lab 03: FastAPI Service & OpenAPI Spec
│   ├── README.md
│   ├── reflection.md
│   ├── main.py
│   ├── openapi.json
│   ├── requirements.txt
│   ├── data/
│   └── screenshots/
├── Lab04-SemanticKernel-FunctionChains/   # Lab 04: Semantic Kernel Function Chains
│   ├── README.md
│   ├── reflection.md
│   ├── main.py
│   ├── service_wrapper.py
│   ├── requirements.txt
│   ├── plugins/
│   ├── data/
│   ├── outputs/
│   ├── screenshots/
│   └── tests/
└── lca_activity_2_shayanazmi (1).ipynb    # LCA Activity 2 (using Lab 01 agent)
```

---

## Quick Setup

All labs share a single `.env` file at the repository root:

1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```
2. **Configure API keys:**
   ```bash
   cp .env.example .env
   ```
   Add your keys to `.env`:
   - `NVIDIA_API_KEY` — used in Lab 01 & Lab 02 via NVIDIA NIM (or use Google Colab Secrets)
3. **Run any lab:** Open the desired `.ipynb` file and run cells top-to-bottom. Each notebook automatically locates the root `.env`.
