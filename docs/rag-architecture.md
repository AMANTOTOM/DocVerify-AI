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
| OCR (`backend/ocr.py`) | Reads text and a confidence value from images and PDFs | Done, tested in CI, not connected to the upload yet |
| Knowledge base (`knowledge/`) | Grade conversion and document requirements as Markdown files | Done (2 files) |
| Chunks and embeddings | Splits the knowledge files by heading, creates embeddings | Planned |
| Vector database | Qdrant (already in `docker-compose.yml`) stores the chunks | Service present, not used yet |
| LLM service | Separate configurable service (local Ollama model, small because of 4 GB VRAM) | Planned |
| Checker | Compares extracted fields with the retrieved rules | Planned |
| Reviewer dashboard | Shows Verified / Needs Review / Rejected, confidence, explanation, sources | Planned |

## Flow of one check

1. The applicant uploads a document.
2. OCR returns the text and a confidence value.
3. The LLM classifies the document type and extracts fields as JSON (prompts in `prompts/`).
4. For each check, the question is turned into an embedding and the most relevant knowledge chunks are retrieved from Qdrant.
5. The LLM gets the extracted fields and only the retrieved chunks, and answers in JSON with the source file and heading for every statement.
6. The result is stored and shown to the reviewer with a status, a confidence score and the sources.

## Guardrails against hallucination

- The LLM may only use the text it is given. If the answer is not in the context, it must answer "unknown" and the status becomes Needs Review.
- Every statement needs a source (file and heading). No source means the statement is dropped.
- Output is JSON only and is validated before it is stored.
- Low OCR confidence always leads to Needs Review, never to Verified.
- The LLM never makes the final decision alone. The reviewer confirms.

## Prompts

Prompt templates are versioned files in `prompts/`, not hard-coded in the code. See `prompts/README.md`.