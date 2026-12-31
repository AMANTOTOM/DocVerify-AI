# DocVerify AI

DocVerify AI is a web application that helps to check application documents for German university admissions. Applicants upload their documents. The system reads them with OCR, finds out what kind of document it is, extracts the important fields and checks them against a small knowledge base of rules. Every finding names the rule it is based on. A human reviewer always makes the final decision. Administrators manage the users and their roles.

I built the project alone for the MIT 5.2 Senior IT Project. It only works with synthetic data, so please do not upload real personal documents.

## Status

- Phase 1, product definition: done, the documents are in the `docs` folder
- Phase 2, core application, Docker, CI and agile process: done
- Phase 3, AI integration (OCR, local language model, knowledge base search with Qdrant, verification with sources): done
- Phase 4, evaluation and testing: done, see [docs/evaluation-report.md](docs/evaluation-report.md)
- Phase 5, documentation and final delivery: this README, the diagrams, the final report and the video

## Demo video

Video link: TO BE ADDED

## Screenshots

The reviewer dashboard with the AI result. The passport is expired, so it is rejected, and each finding shows its source:

![Reviewer dashboard](docs/images/reviewer-dashboard.png)

The applicant view after an upload. The applicant sees the status, and the AI result is only shown to the reviewer:

![Applicant upload](docs/images/applicant-upload.png)

## Tech stack

- Backend: Python 3.12 with FastAPI
- Database: MongoDB 7
- Vector database: Qdrant
- OCR: Tesseract (English and German) with pytesseract
- Language model: Ollama on the local computer, with `qwen2.5:3b` for the text and `nomic-embed-text` for the embeddings. The documents never leave the computer and there is no API cost.
- Frontend: plain HTML and JavaScript, served by nginx
- Containers: Docker and Docker Compose
- CI: GitHub Actions (build, ruff, pytest)

## Architecture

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

More diagrams:

- System architecture and the flow of an upload: [docs/diagrams.md](docs/diagrams.md)
- ER diagram of the data: [docs/er.md](docs/er.md)
- RAG and AI pipeline, guardrails and the status of each part: [docs/rag-architecture.md](docs/rag-architecture.md)

## How the AI part works

Every upload goes through the same steps:

1. OCR with Tesseract returns the text and a confidence value.
2. A background task classifies the document (`classify.v1`) and extracts the fields as JSON (`extract.v2`).
3. The rules that fit the document are retrieved from the knowledge base in Qdrant, four chunks per check.
4. The model compares the fields with the retrieved rules (`verify.v2`). Every finding must name a retrieved rule with file and heading. A finding without a valid source is dropped.
5. The code adds its own date checks. If a document is proven expired or too old, it is set to `rejected`. The code can only move a document towards `rejected`, never towards `verified`.
6. If the document has a grade, the maximum grade and the lowest passing grade, the code also estimates the German grade with the modified Bavarian formula from `knowledge/grade-conversion.md`. The reviewer sees it as an estimate with its source.
7. The result with status, confidence, findings and sources is saved with the document and shown to the reviewer. The reviewer approves or rejects each document and has to write a comment.

The model may only use the text it gets. Its answers must be valid JSON. A low OCR confidence (below 60) never leads to `verified`, and any error in the pipeline leads to `needs_review`. The AI only makes a suggestion, the reviewer decides.

The prompts are versioned files in `prompts/` (see `prompts/README.md`). The knowledge base is in `knowledge/`: grade conversion, required documents, validity rules, language levels, recognized institutions and document templates. All examples in it are synthetic.

## What else the page does

- Applicants and reviewers see a checklist of the required documents (degree certificate, transcript, language certificate, passport, cv) and which of them are still missing.
- If the OCR confidence of a scan is below 60, the applicant is asked for a clearer scan and the reviewer sees a warning.
- Applicants can delete their own account together with all their applications, documents and uploaded files.

## Roles

| Role | What the role can do |
| --- | --- |
| Applicant | Register, log in, create applications, upload documents, follow the status of the own applications and delete the own account with all data |
| Reviewer | See all applications (with a filter for the status), see the AI result with its sources, approve or reject each document with a comment, set the status of an application |
| Administrator | Everything a reviewer can do, and in the admin panel list users, change roles and delete users |

New users are applicants. The first administrator is the person who registers with the address from `ADMIN_EMAIL`. After that, administrators change roles in the admin panel, for example to create a reviewer.

## Setup and run

### What you need

- Docker Desktop, running
- Git
- Ollama (https://ollama.com) with the two models

### Steps

1. Clone the repository:

        git clone https://github.com/AMANTOTOM/DocVerify-AI.git
        cd DocVerify-AI

2. Download the models once (about 2 GB):

        ollama pull qwen2.5:3b
        ollama pull nomic-embed-text

3. Create your settings file from the example and open it:

        copy .env.example .env

   Set these two values:

        SECRET_KEY=<a long random text>
        ADMIN_EMAIL=<the email you will register with as the first admin>

   You can create a random secret with `python -c "import secrets; print(secrets.token_hex(32))"`. The `.env` file is never committed. `.env.example` only shows the names.

4. Start Ollama and keep it running. If your models are in a custom folder, set `OLLAMA_MODELS` to that folder first (PowerShell):

        $env:OLLAMA_MODELS="D:\OllamaModels"; ollama serve

   In a second window, `ollama list` should show both models.

5. Start everything:

        docker compose up --build -d

6. Open the application:

| What | Address |
| --- | --- |
| Web page | http://localhost:3000 |
| API documentation (Swagger) | http://localhost:8000/docs |
| MongoDB | localhost:27017 |
| Qdrant | http://localhost:6333 |

7. Register with the address from `ADMIN_EMAIL` to become the administrator. Then register a second user and give this user the reviewer role in the admin panel.

8. Stop everything with `docker compose down`. Add `-v` if you also want to delete the stored data.

The backend container reaches Ollama on the host through `host.docker.internal`. The first AI check after starting Ollama takes longer, because the model has to be loaded. If the AI check of a document shows "failed", Ollama is usually not running or it does not know the models.

### Deployment

The whole system runs from `docker-compose.yml` with the backend, the frontend, MongoDB and Qdrant. On a server I would install Docker and Ollama, repeat steps 1 to 5 and open port 3000. The data stays in the Docker volumes `mongo-data`, `qdrant-data` and `uploads-data`. A computer with a graphics card helps a lot for the language model. I built and measured everything on a GTX 1650 with 4 GB.

## Settings

| Name | Default | Purpose |
| --- | --- | --- |
| `SECRET_KEY` | none, required | Signs the login tokens |
| `ADMIN_EMAIL` | none | The user who registers with this address becomes the first administrator |
| `MONGO_URL` | set by docker compose | Address of the database |
| `LLM_URL` | `http://host.docker.internal:11434` in docker compose | Address of Ollama |
| `LLM_MODEL` | `qwen2.5:3b` | Chat model |
| `LLM_TIMEOUT` | `120` | Seconds to wait for the model |
| `EMBED_MODEL` | `nomic-embed-text` | Embedding model |
| `QDRANT_URL` | set by docker compose (empty means an index in memory) | Address of Qdrant |
| `PROMPTS_DIR`, `KNOWLEDGE_DIR` | the `prompts` and `knowledge` folders | Where prompts and rules are read from |

## Upload rules

- File types: PDF, JPG and PNG
- Size: at most 10 MB per file, empty files are refused
- Document types: degree certificate, transcript, language certificate, passport, cv, other
- One application can have several documents, and one upload can have several files
- The files are stored in a Docker volume, the details are stored in MongoDB

## API

While the app runs, the full interactive documentation (Swagger UI) is at http://localhost:8000/docs. This is the overview:

| Method | Path | Who | Purpose |
| --- | --- | --- | --- |
| POST | `/register` | anyone | Create an account |
| POST | `/login` | anyone | Get a login token and the role |
| GET | `/me` | logged in | Show the own email and role |
| DELETE | `/me` | applicant | Delete the own account with all applications, documents and uploaded files |
| POST | `/applications` | applicant | Create an application |
| GET | `/applications` | applicant | List the own applications with their documents |
| POST | `/applications/{id}/documents` | applicant | Upload documents, this starts OCR and the AI check |
| GET | `/review/applications` | reviewer, admin | List all applications, optional `?status=` filter |
| GET | `/review/applications/{id}` | reviewer, admin | Show one application with documents and AI results |
| PATCH | `/review/documents/{id}` | reviewer, admin | Approve or reject a document with a comment |
| PATCH | `/review/applications/{id}` | reviewer, admin | Set the status of an application |
| GET | `/admin/users` | admin | List the users |
| PATCH | `/admin/users/{email}/role` | admin | Change the role of a user (not the own role) |
| DELETE | `/admin/users/{email}` | admin | Delete a user |

## Tests

The integration tests need MongoDB, so I start it first:

    docker compose up -d mongo
    cd backend
    pip install -r requirements-dev.txt
    ruff check .
    pytest -v

`ruff` and `pytest` have to run inside the `backend` folder. Without Tesseract on the computer the OCR tests are skipped, the CI runs them. The AI parts are tested with a stub instead of the real model, so the tests are fast and give the same result every time. There is also an end-to-end test that goes from the upload through OCR and analysis to the saved result.

## CI/CD

GitHub Actions (`.github/workflows/ci.yml`) runs on every pull request and on every push to `main`:

- `build-backend` builds the backend Docker image
- `build-frontend` builds the frontend Docker image
- `lint-and-test` installs Tesseract and then runs ruff, the unit tests, the integration tests (with a MongoDB container) and the OCR tests

The `main` branch is protected. A pull request needs green checks before I can merge it.

## Evaluation

I tested the AI on 24 synthetic documents: valid ones, ones with missing information, expired, inconsistent and manipulated ones. I compared five settings. A is the baseline with simple prompts and two retrieved chunks. E is the final setting with better prompts, four chunks, date facts computed by the code and the expiry rule enforced by the code.

| Measure | A (baseline) | E (final) |
| --- | --- | --- |
| Document type correct | 96% | 96% |
| Fields correct | 92% | 98% |
| Status correct | 50% | 67% |
| Expired documents found | 0 of 4 | 4 of 4 |
| Problem documents wrongly marked verified | 0% | 0% |
| Seconds per document | 20.3 | 16.6 |
| Cost per document | 0 EUR (local model) | 0 EUR (local model) |

One weakness I want to be clear about: the small local model never answers `verified`. Valid documents also go to the reviewer, so the false alarm rate is 100%. Nothing wrong gets accepted, but the reviewer still has to confirm every document.

The method, the typical mistakes and the usability test are in [docs/evaluation-report.md](docs/evaluation-report.md). To repeat the evaluation, Ollama has to run and the backend packages have to be installed:

    py eval\make_dataset.py
    py eval\evaluate.py --configs E --no-ocr --out results-e

## Project structure

    backend/             FastAPI application, AI pipeline, tests and Dockerfile
    frontend/            Web page, nginx settings and Dockerfile
    prompts/             Versioned prompt templates
    knowledge/           Knowledge base files with synthetic rules
    eval/                Dataset generator, evaluation scripts, labels and results
    docs/                Product documents, diagrams, sprint documentation, evaluation report
    .github/workflows/   CI pipeline
    docker-compose.yml   All services (backend, frontend, MongoDB, Qdrant)
    .env.example         Names of the required settings

## Documentation

- Sprint documentation with backlog, planning, review, retrospective and contribution log: [docs/sprints.md](docs/sprints.md)
- Diagrams: [docs/diagrams.md](docs/diagrams.md), [docs/er.md](docs/er.md), [docs/rag-architecture.md](docs/rag-architecture.md)
- Evaluation and testing report: [docs/evaluation-report.md](docs/evaluation-report.md)
- Phase 1 documents (vision, motivation, personas, scenarios, features, user stories): `docs/`
- Project board: https://github.com/users/AMANTOTOM/projects/2

## Git workflow

Every change is made on a feature branch and merged through a pull request. The `main` branch is protected. Each pull request has a description, a review comment from me and green checks. Issues are linked to the pull requests, and the sprints are tracked as milestones.
