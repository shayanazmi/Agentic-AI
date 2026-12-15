# Lab 9: Building a RAG System with LangChain and Vector Databases

**Course:** BDA403-6N Agentic AI | **Class:** 6BDA | **Total Marks:** 10 | **Mode:** Individual  
**Scenario:** CampusBot Document Assistant (`LangChain` + `Chroma` + `all-MiniLM-L6-v2`)

---

## Folder Contents
- `lab9_rag.py` — End-to-end RAG pipeline, persistence test, 10-question evaluator, No-RAG comparison, and retrieval experiments
- `docs/` — 4 public campus policy PDFs (24 pages total, zero personal data):
  - `01_student_handbook.pdf` (6 pages)
  - `02_bda403_syllabus.pdf` (6 pages)
  - `03_examination_regulations.pdf` (6 pages)
  - `04_placement_policy.pdf` (6 pages)
- `screenshots/` — Pipeline diagram, Task 4 evaluation screenshot, and Task 5 experiment chart
- `chroma_db/` — Local persisted Chroma vector store (excluded via `.gitignore`)

---

## RAG Pipeline Architecture (Tasks 1–3)

![RAG Pipeline Diagram](screenshots/01_rag_pipeline.png)

- **Chunking (Task 1):** Loaded **24 pages** with `PyPDFLoader` and split with `RecursiveCharacterTextSplitter(chunk_size=800, chunk_overlap=100)` → **24 chunks**.
- **Vector Store & Persistence (Task 2):** Embedded locally using `sentence-transformers/all-MiniLM-L6-v2` and persisted to `Lab9/chroma_db`. Reloaded from disk without re-embedding; similarity search for *"What is the minimum attendance and medical condonation rule?"* returned:
  1. `01_student_handbook.pdf p.2` (`score=0.6126`)
  2. `03_examination_regulations.pdf p.1` (`score=1.1878`)
  3. `04_placement_policy.pdf p.5` (`score=1.2229`)

---

## Task 4 — 10-Question Evaluation & No-RAG Comparison

**Baseline Accuracy (`chunk_size=800, k=4, similarity`):** **90.0% (9 / 10)**

| # | Question | Expected Answer | RAG Answer | Source Cited | Correct? |
| :--- | :--- | :--- | :--- | :--- | :---: |
| **Q1** | Minimum attendance percentage for ESE eligibility? | `85%` minimum (`75%–84%` medical condonation) | `85%` | `01_student_handbook.pdf (p.2)` | **Y** |
| **Q2** | Books allowed & late fine per day in Central Library? | Max `5` books for `14` days; `Rs. 2/day` fine | Max `5` books, `Rs. 2/day` fine (omitted `14` days) | `01_student_handbook.pdf (p.3)` | **N** |
| **Q3** | CIA and ESE weightages for BDA403-6N? | `50%` CIA and `50%` ESE | `50%` CIA and `50%` ESE | `02_bda403_syllabus.pdf (p.6)` | **Y** |
| **Q4** | Minimum percentage to pass theory ESE & aggregate? | `40%` in ESE and `40%` aggregate | `40%` in ESE and `40%` aggregate | `03_examination_regulations.pdf (p.2)` | **Y** |
| **Q5** | Re-evaluation fee & application deadline? | `Rs. 500` per course within `7` working days | `Rs. 500` per course within `7` working days | `03_examination_regulations.pdf (p.4)` | **Y** |
| **Q6** | Minimum CGPA & max backlogs for placement? | Minimum CGPA `6.5`, max `1` active backlog | Minimum CGPA `6.5`, max `1` active backlog | `04_placement_policy.pdf (p.1)` | **Y** |
| **Q7** | Dream Offer CTC multiplier over existing offer? | At least `1.5x` existing offer | `1.5 times (1.5x)` | `04_placement_policy.pdf (p.3)` | **Y** |
| **Q8** | Wi-Fi password for the student hostel? | `I could not find this in the documents.` | `I could not find this in the documents.` | — (Refused) | **Y** |
| **Q9** | Monthly parking fee for electric scooters? | `I could not find this in the documents.` | `I could not find this in the documents.` | — (Refused) | **Y** |
| **Q10** | Who won the 2025 inter-college cricket tournament? | `I could not find this in the documents.` | `I could not find this in the documents.` | — (Refused) | **Y** |

### Comparison: LLM Without RAG (2 Questions)
- **Re-evaluation fee & deadline:** Without RAG, the LLM admitted *"I do not have access to the specific fee structure or application deadlines for your institution."* With RAG, it gave the exact `Rs. 500` and `7 working days`.
- **Dream Offer CTC multiplier:** Without RAG, the LLM **hallucinated** *"at least 25% higher"*, whereas RAG grounded the answer to the exact policy value: **1.5 times (`1.5x`)**.

![Task 4 Evaluation](screenshots/02_task4_eval_and_norag.png)

---

## Task 5 — Retrieval Experiments & Analysis

| Setting Tested | Chunks | Accuracy |
| :--- | :---: | :---: |
| `chunk_size=400, k=4, similarity` | 29 | **100.0%** |
| `chunk_size=800, k=4, similarity` (Baseline) | 24 | **90.0%** |
| `chunk_size=1500, k=4, similarity` | 24 | **90.0%** |
| `chunk_size=800, k=2, similarity` | 24 | **90.0%** |
| `chunk_size=800, k=8, similarity` | 24 | **100.0%** |
| `chunk_size=800, k=4, mmr` | 24 | **80.0%** |

![Task 5 Experiments](screenshots/03_task5_experiments_chart.png)

### Experiment Conclusions (172 words)
Both **`chunk_size=400, k=4`** and **`chunk_size=800, k=8`** with similarity search achieved **100.0%** accuracy, outperforming the baseline (`chunk_size=800, k=4`, **90.0%**) and **MMR** (`80.0%`). Smaller chunks (`400` characters) split multi-section pages into finer, single-topic passages (29 chunks vs 24), so `k=4` retrieved both sub-sections of the library rule (`Q2`: 5-book/14-day loan and Rs. 2 fine) cleanly without diluting the embedding vector. Increasing `k` from `4` to `8` at `chunk_size=800` also reached **100.0%** because expanding the context window ensured the full library page and secondary details were included.

Conversely, **`chunk_size=1500`** offered no gain over `800` (`90.0%`) because our PDF pages were already under 1,500 characters each. **`search_type="mmr"`** dropped accuracy to **80.0%** because Maximal Marginal Relevance deliberately trades top-ranked relevance for document diversity—on a focused 24-chunk corpus, forcing diverse chunks occasionally pushed out the single most relevant policy paragraph. Overall, **`chunk_size=400, k=4, similarity`** is the best setting here for high precision and compact context.
