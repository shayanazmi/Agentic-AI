# OpenAI-Format Chat Completions via NVIDIA NIM

> **Lab 2: OpenAI SDK Integration for Chat Completions, Memory & Streaming**  
> Notebook: [`openai_chat_completions.ipynb`](./openai_chat_completions.ipynb)

---

## Overview

This lab demonstrates using the standard `openai` Python SDK (`OpenAI` client) pointed at **NVIDIA NIM** (`https://integrate.api.nvidia.com/v1`) with `nvidia/nemotron-3.5-lightning-30b-a3b`:

1. **Secure Credential Loading:** Reads `NVIDIA_API_KEY` from the root `.env` file (via `python-dotenv`) or Google Colab Secrets.
2. **Single-Turn Completions:** Sends a `system` + `user` prompt wrapped in exception handling (`AuthenticationError`, `RateLimitError`, `APIError`).
3. **Multi-Turn Conversation (with Memory):** Maintains a stateful `history` list across turns so the assistant retains context across follow-up questions.
4. **Streaming + Reasoning Output:** Streams `reasoning_content` and `content` tokens using `extra_body={"chat_template_kwargs": {"enable_thinking": True}, "reasoning_budget": 16384}`.
5. **Exception Handling Verification:** Tests invalid-key failure (`AuthenticationError`) against NVIDIA NIM to confirm graceful error recovery.

---

## How to Run

1. Ensure dependencies are installed from the repo root:
   ```bash
   pip install -r ../requirements.txt
   ```
2. Set `NVIDIA_API_KEY` in the root `.env` file (see [`.env.example`](../.env.example)), or in Google Colab Secrets.
3. Open [`openai_chat_completions.ipynb`](./openai_chat_completions.ipynb) and run cells top-to-bottom.
