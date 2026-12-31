# RAG architecture

This document describes how the AI part of DocVerify AI is designed. Status is marked for every part.

## Overview

```mermaid
flowchart LR
    A[Upload] --> B[OCR: Tesseract]
    B --> C[Extracted text and confidence]
    C --> D[LLM: classify and extract fields]
    D --> E[Checker]
    K[(Knowledge base files)] --> F[Chunks and embeddings]
    F --> G[(Qdrant)]
    G -->|relevant rules| E
    E --> H[LLM: verification report with sources]
    H --> I[Reviewer dashboard: status, confidence, sources]
```

## Parts and status

| Part | What it does | Status |
|---|---|---|
| Upload | Stores PDF, PNG, JPG files with validation | Done |
| OCR (`backend/ocr.py`) | Reads text and a confidence value from images and PDFs | Done, runs on every upload, tested in CI |
| Knowledge base (`knowledge/`) | Grade conversion, document requirements, validity rules, language levels, recognized institutions and templates as Markdown files | Done (6 files) |
| Chunks and embeddings (`backend/rag.py`) | Splits the knowledge files by heading, creates embeddings with `nomic-embed-text` | Done |
| Vector database | Qdrant stores the chunks and returns the most relevant ones | Done |
| LLM service (`backend/llm.py`) | Separate configurable service (local Ollama model `qwen2.5:3b`, small because of 4 GB VRAM) | Done |
| Analysis and checker (`backend/analysis.py`) | Classifies the document, extracts fields, compares them with the retrieved rules and with computed date checks | Done |
| Reviewer dashboard | Shows verified / needs review / rejected, confidence, findings and sources | Done |

## Final configuration (setting E)

The evaluation compared five settings (see [evaluation-report.md](evaluation-report.md)). The app uses the best one, setting E:

- prompts `extract.v2` and `verify.v2`
- four retrieved knowledge chunks per check (top k = 4)
- computed date facts: the code compares the dates of the document with today and gives the model facts such as "The document is expired."
- expiry enforced by the code: a proven expired or too old document is set to `rejected` with the finding source `computed-checks / Dates`. The code can only move a document towards `rejected`, never towards `verified`.

## Flow of one check

1. The applicant uploads a document.
2. OCR returns the text and a confidence value.
3. The LLM classifies the document type and extracts fields as JSON (prompts in `prompts/`).
4. For each check, the question is turned into an embedding and the most relevant knowledge chunks are retrieved from Qdrant.
5. The LLM gets the extracted fields and only the retrieved chunks, and answers in JSON with the source file and heading for every statement.
6. The code adds computed date checks. A proven expired or too old document becomes `rejected`.
7. The result is stored on the document and shown to the reviewer with a status, a confidence score and the sources. The applicant only sees the document status.

## Guardrails against hallucination

- The LLM may only use the text it is given. If the answer is not in the context, it must answer "unknown" and the status becomes Needs Review. Any error in the pipeline also leads to Needs Review.
- Every statement needs a source (file and heading). No source means the statement is dropped.
- Output is JSON only and is validated before it is stored.
- Low OCR confidence (below 60) always leads to Needs Review, never to Verified. A document is only verified with at least one valid finding.
- The LLM never makes the final decision alone. The reviewer confirms.

## Prompts

Prompt templates are versioned files in `prompts/`, not hard-coded in the code. See `prompts/README.md`.