# Diagrams

## System architecture

```mermaid
flowchart LR
    U[Applicant, reviewer or admin in the browser] -->|HTTP| F[Frontend: nginx, port 3000]
    F -->|/api/ proxy| B[Backend: FastAPI, port 8000]
    B --> M[(MongoDB: users, applications, documents)]
    B --> Q[(Qdrant: knowledge chunks)]
    B -->|OCR| T[Tesseract in the backend image]
    B -->|chat and embeddings| O[Ollama on the host: qwen2.5:3b, nomic-embed-text]
    B --- K[knowledge/ and prompts/ folders, read only]
```

## Upload and review flow

```mermaid
sequenceDiagram
    actor A as Applicant
    participant B as Backend
    participant AI as Analysis task (background)
    actor R as Reviewer
    A->>B: Upload document
    B->>B: Validate and store file, run OCR
    B-->>A: 201 Created (status Submitted)
    B->>AI: Start analysis
    AI->>AI: Classify, extract fields, retrieve rules, verify, computed date checks
    AI->>B: Save ai_status and ai_result on the document
    R->>B: Open application
    B-->>R: Status, confidence, findings with sources
    R->>B: Approve or reject with a comment
    A->>B: Follow the status
```

The RAG and AI pipeline is described in [rag-architecture.md](rag-architecture.md). The data model is in [er.md](er.md).
