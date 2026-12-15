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
| **Lab 05** | **AutoGen Multi-Agent System with Group Chat** — *Customer Feedback Analysis* | `autogen-agentchat` (`RoundRobinGroupChat`, `SelectorGroupChat`), 3 specialist agents, Pydantic & quote guards, termination, NVIDIA NIM + fallback, `pytest` | [`lab05_customer_feedback.ipynb`](./Lab05-AutoGen-CustomerFeedback/lab05_customer_feedback.ipynb) | [README](./Lab05-AutoGen-CustomerFeedback/README.md) |
| **Lab 06** | **CrewAI Role-Based Agents & Task Coordination** — *Placement Preparation Crew* | CrewAI (`Agent`, `Task`, `Crew`), `Process.sequential` vs `Process.hierarchical`, `context` chaining, `Placement Officer` manager, observability (`output_log_file`, `task_callback`, `usage_metrics`), NVIDIA NIM | [`lab6_crew.ipynb`](./Lab6/lab6_crew.ipynb) | [README](./Lab6/README.md) |
| **Lab 07** | **Behavior Trees for Autonomous Agents** — *Campus Delivery Robot* | `py_trees` (`Selector`, `Sequence`), custom Conditions & Actions, shared `Blackboard`, `Inverter`/`Retry`/`OneShot` decorators, Graphviz tree rendering, BT vs FSM | [`lab7_behavior_trees.ipynb`](./Lab7-BehaviorTrees/lab7_behavior_trees.ipynb) | [README](./Lab7-BehaviorTrees/README.md) |
| **Lab 08** | **GPT Assistant with Actions & Control Barriers** — *CampusBot* | OpenAI-compatible function calling, Control Barrier Functions (`h(x) >= 0`), human confirmation (`Confirm?`), `actions_log.csv`, prompt vs barrier comparison | [`lab8_assistant.py`](./Lab8/lab8_assistant.py) | [README](./Lab8/README.md) |
| **Lab 09** | **RAG System with LangChain & Vector DBs** — *CampusBot Document Assistant* | `PyPDFLoader`, `RecursiveCharacterTextSplitter`, `all-MiniLM-L6-v2`, `ChromaDB` persistence, LCEL chain with citations, 10-Q eval + No-RAG, chunk/k/MMR experiments | [`lab9_rag.py`](./Lab9/lab9_rag.py) | [README](./Lab9/README.md) |
| **Lab 10** | **Systematic Prompt Engineering with Evaluation Rubrics** — *CampusBot Quiz Generator* | 5 prompt versions (`v1`–`v5`), 75 runs (`5×5×3`), automated JSON checks, 5-criterion rubric (Human vs LLM-as-Judge), `scores_chart.png` | [`lab10_prompts.py`](./Lab10/lab10_prompts.py) | [README](./Lab10/README.md) |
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
├── requirements.txt                       # Shared Python dependencies (Labs 01–02; Labs 03–05 use per-lab requirements.txt)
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
├── Lab05-AutoGen-CustomerFeedback/        # Lab 05: AutoGen Group Chat Multi-Agent System
│   ├── BLUEPRINT.md
│   ├── README.md
│   ├── reflection.md
│   ├── docs/
│   │   ├── AGENT_PERSONAS.md
│   │   └── TESTING_AND_EVALUATION.md
│   ├── main.py
│   ├── lab05_customer_feedback.ipynb
│   ├── agents.py
│   ├── orchestrator.py
│   ├── config.py
│   ├── schemas.py
│   ├── validator.py
│   ├── fallback.py
│   ├── generate_diagram.py
│   ├── requirements.txt
│   ├── data/
│   ├── logs/
│   ├── outputs/
│   │   ├── architecture_diagram.png
│   │   ├── sequence_and_refinement_diagram.png
│   │   ├── state_lifecycle_diagram.png
│   │   └── scenario_metrics_chart.png
│   ├── screenshots/
│   │   ├── 01_tests_1_to_4a_live_execution.jpg
│   │   └── 02_tests_4a_to_5_selector_and_fallback.jpg
│   └── tests/
├── Lab6/                                  # Lab 06: CrewAI Role-Based Agents & Coordination
│   ├── README.md
│   ├── lab6_crew.ipynb
│   ├── outputs/
│   │   ├── riya_plan.md
│   │   ├── riya_plan_hierarchical.md
│   │   └── crew_log.txt
│   └── screenshots/
├── Lab7-BehaviorTrees/                    # Lab 07: Behavior Trees (Campus Delivery Robot)
│   ├── README.md
│   ├── lab7_behavior_trees.ipynb
│   └── outputs/
│       ├── tree_diagram.png
│       ├── tree_structure.txt
│       ├── scenario_a_normal.txt
│       ├── scenario_b_low_battery.txt
│       └── scenario_c_obstacle.txt
├── Lab8/                                  # Lab 08: CampusBot with Control Barriers
│   ├── README.md
│   ├── lab8_assistant.py
│   ├── actions_log.csv
│   └── screenshots/
├── Lab9/                                  # Lab 09: RAG with LangChain & ChromaDB
│   ├── README.md
│   ├── lab9_rag.py
│   ├── docs/
│   └── screenshots/
├── Lab10/                                 # Lab 10: Systematic Prompt Engineering
│   ├── README.md
│   ├── lab10_prompts.py
│   ├── prompts/
│   ├── results.csv
│   ├── human_scores.csv
│   ├── judge_scores.csv
│   └── scores_chart.png
└── lca_activity_2_shayanazmi (1).ipynb    # LCA Activity 2 (using Lab 01 agent)
```

### Lab 05 Highlights & Screenshots

- **Architecture Diagram:** [`architecture_diagram.png`](./Lab05-AutoGen-CustomerFeedback/outputs/architecture_diagram.png)
- **Live Terminal Output (Tests 1–4a):** [`01_tests_1_to_4a_live_execution.jpg`](./Lab05-AutoGen-CustomerFeedback/screenshots/01_tests_1_to_4a_live_execution.jpg)
- **Live Terminal Output (Tests 4a–5, `SelectorGroupChat` & 429 Fallback):** [`02_tests_4a_to_5_selector_and_fallback.jpg`](./Lab05-AutoGen-CustomerFeedback/screenshots/02_tests_4a_to_5_selector_and_fallback.jpg)

![Lab 05 Output Part 1 (Tests 1–4a)](./Lab05-AutoGen-CustomerFeedback/screenshots/01_tests_1_to_4a_live_execution.jpg)
![Lab 05 Output Part 2 (Tests 4a–5, Selector Comparison & 429 Fallback)](./Lab05-AutoGen-CustomerFeedback/screenshots/02_tests_4a_to_5_selector_and_fallback.jpg)

---

## Quick Setup

All API-backed labs share a single `.env` file at the repository root (while Labs 03, 04, and 05 also maintain isolated per-lab `requirements.txt` files):

1. **Install dependencies:**
   - **Labs 01 & 02 (shared root dependencies):**
     ```bash
     pip install -r requirements.txt
     ```
   - **Labs 03, 04, and 05 (recommended isolated per-lab `.venv`):**
     ```bash
     cd Lab05-AutoGen-CustomerFeedback   # or Lab03-FastAPI-DataScience / Lab04-SemanticKernel-FunctionChains
     python3.10 -m venv .venv
     source .venv/bin/activate
     pip install -r requirements.txt
     ```
2. **Configure API keys:**
   ```bash
   cp .env.example .env
   ```
   Add your key to `.env`:
   - `NVIDIA_API_KEY` — used in **Lab 01, Lab 02, Lab 04, and Lab 05** via NVIDIA NIM (or via **Google Colab Secrets** in Labs 01, 02, and 05). Labs 04 and 05 also include deterministic offline fallback engines when no API key is present or on rate limits.
3. **Run or verify any lab:**
   - **Notebooks:** Open the desired `.ipynb` file (Labs 01, 02, 05, LCA 02) and run cells top-to-bottom. Each notebook automatically locates the root `.env` or Colab Secrets.
   - **Automated tests (`pytest`):**
     - Lab 04: `Lab04-SemanticKernel-FunctionChains/.venv/bin/pytest -v Lab04-SemanticKernel-FunctionChains/tests/test_workflow.py`
     - Lab 05: `Lab05-AutoGen-CustomerFeedback/.venv/bin/pytest -v Lab05-AutoGen-CustomerFeedback/tests/test_scenarios.py`

---

## GitHub & Security Hygiene

- **Ignored Secret & Local Artifacts (`.gitignore`):** `.env`, `.env.*` (except `.env.example`), `OAI_CONFIG_LIST`, `.venv/`, `__pycache__/`, and `.ipynb_checkpoints/` are excluded at both the root and per-lab levels so no API keys or local environments are committed.
- **Submission Verification:** Before pushing updates to GitHub, verify zero tracked secrets and re-run `pytest` for modified modules:
  ```bash
  git status --short
  Lab05-AutoGen-CustomerFeedback/.venv/bin/pytest -v Lab05-AutoGen-CustomerFeedback/tests/test_scenarios.py
  ```
