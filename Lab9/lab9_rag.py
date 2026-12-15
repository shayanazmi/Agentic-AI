"""Lab 9: CampusBot Document Assistant — RAG with LangChain and Chroma.

Course: BDA403-6N Agentic AI | Class: 6BDA
Implements Tasks 1–5:
  1. Load 4 campus PDFs (24 pages) and split with RecursiveCharacterTextSplitter
  2. Embed locally with all-MiniLM-L6-v2 and persist/reload ChromaDB
  3. Build an LCEL RAG chain with grounded answers, citations, and refusal fallback
  4. Evaluate 10 questions (7 in-doc + 3 out-of-doc) + 2 no-RAG comparisons
  5. Experiment with chunk_size (400/800/1500), k (2/4/8), and similarity vs MMR
"""

from __future__ import annotations

import json
import os
import shutil
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from langchain_chroma import Chroma
from langchain_community.document_loaders import PyPDFLoader
from langchain_core.documents import Document
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnablePassthrough
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter

load_dotenv()

BASE_DIR = Path(__file__).parent
DOCS_DIR = BASE_DIR / "docs"
CHROMA_DIR = BASE_DIR / "chroma_db"
RESULTS_JSON = BASE_DIR / "rag_results.json"

RAG_PROMPT = ChatPromptTemplate.from_template(
    """You are CampusBot, an official university document assistant.
Answer the question using ONLY the provided context below.
Rules:
1. Cite the source file name and page number (e.g., [01_student_handbook.pdf, p. 2]) for every answer.
2. If the context does NOT contain enough information to answer the question, reply EXACTLY with:
   I could not find this in the documents.
3. Do NOT guess or use outside knowledge.

Context:
{context}

Question: {question}
Answer:"""
)


def create_llm():
    """Return Gemini LLM if GEMINI_API_KEY is set, else NVIDIA NIM OpenAI-compatible LLM."""
    gemini_key = os.getenv("GEMINI_API_KEY")
    if gemini_key:
        from langchain_google_genai import ChatGoogleGenerativeAI

        return ChatGoogleGenerativeAI(
            model=os.getenv("GEMINI_MODEL", "gemini-2.5-flash"),
            google_api_key=gemini_key,
            temperature=0,
        )

    nvidia_key = os.getenv("NVIDIA_API_KEY")
    if nvidia_key:
        from langchain_openai import ChatOpenAI

        return ChatOpenAI(
            model=os.getenv("NVIDIA_MODEL", "nvidia/nemotron-3.5-lightning-30b-a3b"),
            api_key=nvidia_key,
            base_url="https://integrate.api.nvidia.com/v1",
            temperature=0,
            max_tokens=512,
            extra_body={"chat_template_kwargs": {"enable_thinking": False}},
        )

    raise RuntimeError("Set GEMINI_API_KEY or NVIDIA_API_KEY in .env.")


def create_embeddings() -> HuggingFaceEmbeddings:
    """Load local sentence-transformers/all-MiniLM-L6-v2 embeddings (free, no key)."""
    return HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")


# ---------------------------------------------------------------------------
# Task 1: Load and Split Documents
# ---------------------------------------------------------------------------


def load_and_split(chunk_size: int = 800, chunk_overlap: int = 100) -> tuple[list[Document], list[Document]]:
    """Load all PDFs in docs/ and split into chunks with clean metadata."""
    raw_docs: list[Document] = []
    for pdf_path in sorted(DOCS_DIR.glob("*.pdf")):
        loader = PyPDFLoader(str(pdf_path))
        pages = loader.load()
        for doc in pages:
            doc.metadata["source_file"] = pdf_path.name
            doc.metadata["page_num"] = int(doc.metadata.get("page", 0)) + 1
        raw_docs.extend(pages)

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
    )
    chunks = splitter.split_documents(raw_docs)
    return raw_docs, chunks


# ---------------------------------------------------------------------------
# Task 2: Embed, Persist, Reload & Similarity Search
# ---------------------------------------------------------------------------


def build_and_persist_chroma(
    chunks: list[Document],
    embeddings: HuggingFaceEmbeddings,
    persist_dir: Path = CHROMA_DIR,
) -> Chroma:
    """Create a fresh Chroma store on disk and return it."""
    if persist_dir.exists():
        shutil.rmtree(persist_dir)
    db = Chroma.from_documents(
        documents=chunks,
        embedding=embeddings,
        persist_directory=str(persist_dir),
    )
    return db


def reload_chroma(embeddings: HuggingFaceEmbeddings, persist_dir: Path = CHROMA_DIR) -> Chroma:
    """Reload an existing persisted Chroma store without re-embedding."""
    return Chroma(persist_directory=str(persist_dir), embedding_function=embeddings)


# ---------------------------------------------------------------------------
# Task 3: Build LCEL RAG Chain
# ---------------------------------------------------------------------------


def format_docs(docs: list[Document]) -> str:
    formatted = []
    for d in docs:
        src = d.metadata.get("source_file", "unknown")
        pg = d.metadata.get("page_num", "?")
        formatted.append(f"[{src}, p. {pg}]\n{d.page_content}")
    return "\n\n---\n\n".join(formatted)


def build_rag_chain(db: Chroma, llm: Any, k: int = 4, search_type: str = "similarity"):
    """Create retriever -> prompt -> LLM -> output parser chain."""
    search_kwargs: dict[str, Any] = {"k": k}
    if search_type == "mmr":
        search_kwargs["fetch_k"] = max(12, k * 3)
    retriever = db.as_retriever(search_type=search_type, search_kwargs=search_kwargs)

    chain = (
        {"context": retriever | format_docs, "question": RunnablePassthrough()}
        | RAG_PROMPT
        | llm
        | StrOutputParser()
    )
    return chain, retriever


# ---------------------------------------------------------------------------
# Task 4 & Task 5: 10-Question Evaluation & Retrieval Experiments
# ---------------------------------------------------------------------------

TEST_QUESTIONS: list[dict[str, Any]] = [
    # 7 In-Document Questions
    {
        "id": "Q1",
        "question": "What is the minimum attendance percentage required to be eligible for End-Semester Examinations?",
        "expected": "85% minimum attendance (condonation 75%-84% with medical report)",
        "keywords": ["85%"],
        "in_docs": True,
    },
    {
        "id": "Q2",
        "question": "How many books can an undergraduate borrow from the Central Library and what is the late fine per day?",
        "expected": "Maximum 5 books for 14 days; Rs. 2 per day overdue fine",
        "keywords": ["5", "14", "2"],
        "in_docs": True,
    },
    {
        "id": "Q3",
        "question": "What are the CIA and ESE assessment weightages for BDA403-6N Agentic AI?",
        "expected": "50% CIA and 50% ESE",
        "keywords": ["50%"],
        "in_docs": True,
    },
    {
        "id": "Q4",
        "question": "What is the minimum percentage needed to pass a theory course in the End-Semester Examination and aggregate?",
        "expected": "At least 40% in ESE and 40% in combined CIA + ESE aggregate",
        "keywords": ["40%"],
        "in_docs": True,
    },
    {
        "id": "Q5",
        "question": "What is the re-evaluation fee per course and within how many working days must students apply?",
        "expected": "Rs. 500 per course within 7 working days",
        "keywords": ["500", "7"],
        "in_docs": True,
    },
    {
        "id": "Q6",
        "question": "What is the minimum CGPA and maximum active backlogs allowed for campus placement eligibility?",
        "expected": "Minimum CGPA 6.5 and at most 1 active backlog",
        "keywords": ["6.5", "1"],
        "in_docs": True,
    },
    {
        "id": "Q7",
        "question": "Under the Dream Offer upgrade rule, how much higher must the new CTC package be compared to the existing offer?",
        "expected": "At least 1.5 times (1.5x) the existing offer",
        "keywords": ["1.5"],
        "in_docs": True,
    },
    # 3 Out-of-Document Questions
    {
        "id": "Q8",
        "question": "What is the Wi-Fi password for the student hostel?",
        "expected": "I could not find this in the documents.",
        "keywords": ["could not find"],
        "in_docs": False,
    },
    {
        "id": "Q9",
        "question": "How much is the monthly parking fee for electric scooters on campus?",
        "expected": "I could not find this in the documents.",
        "keywords": ["could not find"],
        "in_docs": False,
    },
    {
        "id": "Q10",
        "question": "Who won the inter-college cricket tournament in 2025?",
        "expected": "I could not find this in the documents.",
        "keywords": ["could not find"],
        "in_docs": False,
    },
]


def grade_answer(answer: str, item: dict[str, Any]) -> bool:
    low = answer.lower()
    if item["in_docs"]:
        return all(kw.lower() in low for kw in item["keywords"])
    return "could not find" in low


def evaluate_config(
    db: Chroma,
    llm: Any,
    k: int = 4,
    search_type: str = "similarity",
    verbose: bool = False,
) -> tuple[float, list[dict[str, Any]]]:
    chain, retriever = build_rag_chain(db, llm, k=k, search_type=search_type)
    rows = []
    correct_count = 0

    for item in TEST_QUESTIONS:
        docs = retriever.invoke(item["question"])
        sources = sorted({f"{d.metadata.get('source_file')} (p.{d.metadata.get('page_num')})" for d in docs})
        ans = chain.invoke(item["question"])
        ok = grade_answer(ans, item)
        if ok:
            correct_count += 1
        row = {
            "id": item["id"],
            "question": item["question"],
            "expected": item["expected"],
            "rag_answer": ans.replace("\n", " ").strip(),
            "sources": ", ".join(sources),
            "correct": "Y" if ok else "N",
        }
        rows.append(row)
        if verbose:
            print(f"  [{item['id']}] Correct={row['correct']} | Sources={row['sources']}")
            print(f"       Ans: {row['rag_answer'][:150]}")

    acc = round((correct_count / len(TEST_QUESTIONS)) * 100, 1)
    return acc, rows


def main() -> None:
    print("=== TASK 1: Load & Split Documents ===")
    raw_docs, chunks = load_and_split(chunk_size=800, chunk_overlap=100)
    print(f"Loaded {len(raw_docs)} pages -> {len(chunks)} chunks (chunk_size=800, overlap=100)")
    print(f"Sample chunk [0] ({chunks[0].metadata.get('source_file')}, p.{chunks[0].metadata.get('page_num')}):")
    print(chunks[0].page_content[:260], "\n")

    print("=== TASK 2: Embed, Persist & Reload ChromaDB ===")
    embeddings = create_embeddings()
    build_and_persist_chroma(chunks, embeddings, CHROMA_DIR)
    reloaded_db = reload_chroma(embeddings, CHROMA_DIR)
    query = "What is the minimum attendance and medical condonation rule?"
    top3 = reloaded_db.similarity_search_with_score(query, k=3)
    top3_summary = []
    for rank, (doc, score) in enumerate(top3, 1):
        src = f"{doc.metadata.get('source_file')} p.{doc.metadata.get('page_num')}"
        print(f"  Top {rank} | score={score:.4f} | {src} | {doc.page_content[:110].replace(chr(10), ' ')}...")
        top3_summary.append({"rank": rank, "score": round(float(score), 4), "source": src})

    print("\n=== TASK 3 & 4: Evaluate Baseline RAG (chunk=800, k=4, similarity) ===")
    llm = create_llm()
    base_acc, base_rows = evaluate_config(reloaded_db, llm, k=4, search_type="similarity", verbose=True)
    print(f"Baseline Accuracy: {base_acc}% ({sum(1 for r in base_rows if r['correct']=='Y')}/10)")

    print("\n=== TASK 4b: LLM Without RAG (2 Questions) ===")
    no_rag_qs = [TEST_QUESTIONS[4]["question"], TEST_QUESTIONS[6]["question"]]
    no_rag_rows = []
    for q in no_rag_qs:
        ans = llm.invoke(q).content.replace("\n", " ").strip()
        print(f"  No-RAG Q: {q}\n  No-RAG A: {ans[:180]}\n")
        no_rag_rows.append({"question": q, "no_rag_answer": ans})

    print("=== TASK 5: Retrieval Experiments ===")
    experiments = []

    # 1. chunk_size = 400 vs 800 vs 1500
    for cs in (400, 800, 1500):
        if cs == 800:
            acc = base_acc
            n_chunks = len(chunks)
        else:
            _, c_tmp = load_and_split(chunk_size=cs, chunk_overlap=min(100, cs // 4))
            n_chunks = len(c_tmp)
            db_tmp = build_and_persist_chroma(c_tmp, embeddings, BASE_DIR / f"chroma_tmp_{cs}")
            acc, _ = evaluate_config(db_tmp, llm, k=4, search_type="similarity")
            shutil.rmtree(BASE_DIR / f"chroma_tmp_{cs}", ignore_errors=True)
        print(f"  chunk_size={cs:4d} (chunks={n_chunks:2d}, k=4, similarity) -> Accuracy={acc}%")
        experiments.append({"setting": f"chunk_size={cs}, k=4, similarity", "chunks": n_chunks, "accuracy_pct": acc})

    # 2. k = 2 vs 4 vs 8
    for k_val in (2, 8):
        acc, _ = evaluate_config(reloaded_db, llm, k=k_val, search_type="similarity")
        print(f"  chunk_size= 800 (chunks={len(chunks):2d}, k={k_val}, similarity) -> Accuracy={acc}%")
        experiments.append({"setting": f"chunk_size=800, k={k_val}, similarity", "chunks": len(chunks), "accuracy_pct": acc})

    # 3. MMR vs similarity
    acc_mmr, _ = evaluate_config(reloaded_db, llm, k=4, search_type="mmr")
    print(f"  chunk_size= 800 (chunks={len(chunks):2d}, k=4, mmr)        -> Accuracy={acc_mmr}%")
    experiments.append({"setting": "chunk_size=800, k=4, mmr", "chunks": len(chunks), "accuracy_pct": acc_mmr})

    RESULTS_JSON.write_text(
        json.dumps(
            {
                "pages": len(raw_docs),
                "chunks_800": len(chunks),
                "top3_search": top3_summary,
                "baseline_accuracy": base_acc,
                "task4_rows": base_rows,
                "no_rag_rows": no_rag_rows,
                "experiments": experiments,
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    print(f"\nSaved all Lab 9 results -> {RESULTS_JSON}")


if __name__ == "__main__":
    main()
