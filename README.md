# Agentic AI — Labs & Applied Experiments

A curated repository of **Agentic AI** lab implementations, prompt engineering experiments, and LLM API integrations. Each module is organized as a self-contained project with its own documentation, notebooks, and takeaways.

---

## Lab Navigation

| Lab | Topic & Project | Key Concepts | Notebook | Docs |
| :--- | :--- | :--- | :--- | :--- |
| **Lab 01** | **Persona-Based Conversational AI** — *Allama Muhammad Iqbal* | System prompts, 7 prompting techniques, V1 → V2 evaluation, anti-hallucination constraints, multilingual lock | [`iqbal_persona_assistant.ipynb`](./lab-01-persona-based-conv-ai/iqbal_persona_assistant.ipynb) | [README](./lab-01-persona-based-conv-ai/README.md) |
| **Lab 02** | **OpenAI Chat Completions & Conversation State** | Single-turn & multi-turn memory, `messages` history, structured exception handling (`AuthenticationError`, `RateLimitError`, `APIError`) | [`openai_chat_completions.ipynb`](./lab-02-openai-chat-completions/openai_chat_completions.ipynb) | [README](./lab-02-openai-chat-completions/README.md) |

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
└── lab-02-openai-chat-completions/        # Lab 02: OpenAI Chat Completions & Memory
    ├── README.md
    └── openai_chat_completions.ipynb
```

---

## Quick Setup (Global `.env`)

All labs share a single `.env` file at the repository root so API keys are never hardcoded inside notebooks:

1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```
2. **Configure environment variables:**
   ```bash
   cp .env.example .env
   ```
   Open `.env` and add your keys:
   - `NVIDIA_API_KEY` (used in Lab 01 via NVIDIA NIM)
   - `OPENAI_API_KEY` (used in Lab 02; in Google Colab you can also use Colab Secrets)
3. **Run any lab:** Open the desired `.ipynb` file and run cells top-to-bottom. Each notebook automatically locates the root `.env` via `python-dotenv`.
