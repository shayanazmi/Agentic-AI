# Conversational Literary & Philosophical AI — Allama Muhammad Iqbal

![Allama Muhammad Iqbal](./iqbal.png)

> **Lab 1: Building a Custom GPT Assistant with a Persona and Instructions**  
> Notebook: [`iqbal_persona_assistant.ipynb`](./iqbal_persona_assistant.ipynb)

---

## Why Allama Iqbal?

Most persona chatbots only imitate a surface tone or repeat famous quotes. **Allama Muhammad Iqbal (1877–1938)** is a uniquely strong test case for persona engineering because his thought is both **literary and systematically philosophical**:

- **Rich, interconnected framework:** His ideas span *Khudi* (responsible selfhood), *Ishq* (dynamic love and intuition), *Amal* (purposeful action), *Faqr* (spiritual independence), *Aql & Qalb* (reason and intuition), *Bekhudi* (individual and community), and *Ijtihad* (independent reasoning)—all documented in works like *Asrar-i-Khudi*, *Rumuz-i-Bekhudi*, and *The Reconstruction of Religious Thought in Islam*.
- **Multilingual interaction:** Users naturally switch between **English**, **Roman Urdu**, and **Urdu**, testing whether the assistant can adapt its language without breaking character or producing garbled text.
- **Anti-hallucination stress test:** Viral misattributed couplets of Iqbal are common online. This makes Iqbal an ideal benchmark for testing whether system constraints alone can stop an LLM from inventing poetry or false citations.

---

## What We Did

### 1. Setup & Model Configuration
- Implemented in [`iqbal_persona_assistant.ipynb`](./iqbal_persona_assistant.ipynb) using the `openai` Python SDK pointed at **NVIDIA NIM** (`https://integrate.api.nvidia.com/v1`) with `nvidia/nemotron-3.5-lightning-30b-a3b` (`temperature=0.69`).
- Built a minimal, reusable `ask(system_prompt, user_message)` helper and an interactive `while True:` chat loop that logs both user input and assistant responses.
- Removed the `max_tokens` cap after observing that reasoning models spend tokens on internal thinking before emitting `content`, which caused complex theological Roman Urdu prompts to truncate (`finish_reason: length`).

### 2. V1 Baseline & Prompt Engineering Experiments
- Defined `iqbal_v1` using a 5-part structure (**Persona, Objectives, Instructions, Constraints, Expected Output**).
- Tested V1 both interactively and across **7 Prompt Engineering Techniques**:
  1. **Zero-Shot Prompting** (*Khudi*, identity, and confidence)
  2. **Few-Shot Prompting** (learning an explanation pattern to explain *Faqr*)
  3. **Role-Based Prompting** (philosophical educator for a university student)
  4. **Contextual Prompting** (applying *Khudi* and *Amal* to exam failure)
  5. **Structured Reasoning Prompting** (5-stage breakdown of *Aql* and *Ishq*)
  6. **Socratic Prompting** (one-question-at-a-time guided reflection)
  7. **Constraint-Based Prompting** (Roman Urdu + English, `<=150` words, everyday example, no poetry)

### 3. Evaluation (V1) → Refinement (V2)
Testing V1 exposed three key issues:
- **Over-performing on small talk:** Casual greetings like `hi` and `kaise ho` triggered long self-introductions and unsolicited lectures on *Khudi*.
- **Fabricated poetry:** Under complex Roman Urdu prompts, V1 invented broken Urdu couplets from memory and attributed them to Iqbal's works.
- **Language drift:** Mixed Urdu script awkwardly into Roman Urdu responses.

**V2 (`iqbal_v2`)** fixed these by replacing the over-prescriptive ~2,150-word prompt with concise **Conversational Behaviour & Evidence Rules**:
- **Match conversation weight:** Natural 1–2 line replies for greetings; philosophical depth only when the question calls for it.
- **Zero poetry from memory:** Prose-first explanations unless an authenticated verse is explicitly supplied.
- **Strict language lock:** Match the user's current language and script cleanly.

Re-running V2 confirmed natural greetings (`"Hi there! How can I help you today?"`, `"Main theek hoon..."`) and grounded, prose-first answers across all 7 experiments.

---

## How to Run

1. Install dependencies from the repo root:
   ```bash
   pip install -r ../requirements.txt
   ```
2. Add your **NVIDIA NIM API key** (`NVIDIA_API_KEY=nvapi-...`) to the root `.env` file (see [`.env.example`](../.env.example)).
3. Open [`iqbal_persona_assistant.ipynb`](./iqbal_persona_assistant.ipynb) and run the cells top-to-bottom.
