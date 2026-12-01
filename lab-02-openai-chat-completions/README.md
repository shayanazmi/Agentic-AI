# OpenAI API Integration — Chat Completions & Conversation Memory

> **Lab 2: OpenAI API Integration with Python for Chat Completions**  
> Notebook: [`openai_chat_completions.ipynb`](./openai_chat_completions.ipynb)

---

## Overview

This lab covers foundational patterns for building reliable LLM applications with the `openai` Python SDK:

1. **Secure Credential Loading:** Reads `OPENAI_API_KEY` from the root `.env` file (via `python-dotenv`) or Google Colab Secrets.
2. **Single-Turn Completions:** Sends a single `system` + `user` prompt wrapped in exception handling (`AuthenticationError`, `RateLimitError`, `APIError`).
3. **Multi-Turn Conversation (with Memory):** Maintains a stateful `messages` list across turns so the assistant retains context across follow-up questions.
4. **Exception Handling Verification:** Tests invalid-key failure (`AuthenticationError`) to confirm graceful error recovery.

---

## How to Run

1. Ensure dependencies are installed from the repo root:
   ```bash
   pip install -r ../requirements.txt
   ```
2. Set `OPENAI_API_KEY` in the root `.env` file (see [`.env.example`](../.env.example)), or in Google Colab Secrets.
3. Open [`openai_chat_completions.ipynb`](./openai_chat_completions.ipynb) and run cells top-to-bottom.
