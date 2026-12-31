# Sprint documentation

Project: DocVerify AI, an AI document verification web app for German university admissions.
Developer: Anto Tom
Method: Kanban board (Todo, In Progress, Done) combined with short sprints, tracked as milestones on GitHub.
Board: https://github.com/users/AMANTOTOM/projects/2
Repository: https://github.com/AMANTOTOM/DocVerify-AI

## Product backlog

The backlog is the list of issues from the Phase 1 product definition. It is ordered by priority and lives on the project board.

Phase 2 items (non-AI core): user registration, login and roles, document upload and storage, review dashboard, administration, Docker, CI, tests, sprint documentation and README.
Later phases (AI extraction, validation, evaluation) stay in the backlog as Todo.

## Sprint 1 (6 Nov to 9 Nov 2026)

### Planning
Goal: a working repository with a backend skeleton, a README, Docker and a first CI pipeline.
Selected work: backend folder, minimal FastAPI app, README, Dockerfile, docker compose, GitHub Actions build.
Capacity: 4 to 6 hours in the evenings.

### Review
Done: #19 backend folder, #20 simple backend, #21 project README, #22 Dockerfile, #23 docker compose, #24 GitHub Actions build.
Not done: nothing planned was left open.

### Retrospective
Went well: small pull requests, every step tested locally before the commit, Docker and CI running early.
Went badly: pull request reviews and the board were not kept up to date during the sprint. I added the reviews later. There was also a break after this sprint until 17 Nov.
Change: keep the board current and write the PR review on the same day as the merge.

## Sprint 2 (16 Nov to 19 Nov 2026)

### Planning
Goal: vector database service, linting and tests in CI, and the first user features.
Selected work: Qdrant, ruff and pytest in CI, registration, login, roles.
Capacity: <2-4 hours at night>.

### Review
Done: #25 Qdrant, #26 linting and first test in CI, #27 user registration, #28 login with token, #29 roles and protected routes.
Not done: nothing planned was left open.

### Retrospective
Went well: ruff found style problems before they reached main, and secrets are handled with an environment variable and a .env file that is never committed.
Went badly: one commit landed on main instead of a feature branch and had to be moved. The board was still not updated.
Change: protect the main branch so changes can only come through a pull request (done on 21 Nov) and update the board every day.

## Sprint 3 (20 Nov to 21 Nov 2026)

### Planning
Goal: the two core features that use documents.
Selected work: document upload with validation, reviewer dashboard endpoints.
Capacity: <2-4 hr per day>.

### Review
Done: #30 document upload, #31 reviewer dashboard endpoints.
Not done: administration, automated integration tests and the frontend were moved to Sprint 4.

### Retrospective
Went well: upload checks file type, size and empty files, and reviewer routes are protected by role.
Went badly: testing by hand in the API docs was slow.
Change: write automated integration tests so every flow is checked on every pull request.

## Sprint 4 (22 Nov 2026)

### Planning
Goal: finish Phase 2: administration, automated tests, frontend container, documentation.
Selected work: admin functions, unit and integration tests in CI, frontend container, sprint documentation, final README, final checks.
Capacity: <4-6 hours>.

### Review
Done: #32 admin functions and first admin setup, #33 unit and integration tests in CI, #34 frontend container. Sprint documentation and final README are in the pull requests of this sprint.
Not done: AI features (Phase 3).

### Retrospective
Went well: the integration tests found a real bug in the registration route that came from the admin pull request, and it was fixed in the same sprint. All four services start with one command.
Went badly: the admin feature was merged before the tests existed, and a line break error in the CI file blocked the checks for a while.
Change for Phase 3: write the tests together with the feature, not afterwards.

## Individual contribution log

I worked alone, so  each pull request has my self-review comment.The dates are merge dates of the pull requests.

| Date | Sprint | PR | What I did |
| --- | --- | --- | --- |
| 6 Nov | 1 | #19 | Added the backend folder with a short description |
| 8 Nov | 1 | #20 | Added a simple backend that says it is running |
| 8 Nov | 1 | #21 | Added the project README |
| 9 Nov | 1 | #22 | Added a Dockerfile for the backend |
| 9 Nov | 1 | #23 | Added docker compose |
| 9 Nov | 1 | #24 | Added a GitHub Actions workflow that builds the backend |
| 18 Nov | 2 | #25 | Added the Qdrant vector database |
| 18 Nov | 2 | #26 | Added linting and the first test to CI |
| 18 Nov | 2 | #27 | Added user registration |
| 18 Nov | 2 | #28 | Added login with token |
| 18 Nov | 2 | #29 | Added roles and protected routes |
| 21 Nov | 3 | #30 | Added document upload |
| 21 Nov | 3 | #31 | Added reviewer dashboard endpoints |
| 22 Nov | 4 | #32 | Added admin functions and first admin setup |
| 22 Nov | 4 | #33 | Added unit and integration tests to CI |
| 22 Nov | 4 | #34 | Added the frontend container with a simple web page |


## Phase 3 sprint plan (AI features)

Phase 3 is due on 13 December. The last sprint ends on 10 December, and 11 to 13 December are a buffer for fixes, documentation and the final checks. No new features are started in the buffer.

| Sprint | Dates | Issues | Goal |
| --- | --- | --- | --- |
| Sprint 5 | 24 to 28 Nov | #2, #5, #6 | Core AI pipeline: OCR, document checklist check, blurry scan detection, LLM extraction with Ollama |
| Sprint 6 | 29 Nov to 7 Dec | #4 | Knowledge base content, AI pipeline architecture, test cases and evaluation plan |
| Sprint 7 | 8 to 10 Dec | #12, #13, #14 (stretch: #3, #16, #17, #18) | Qdrant, RAG check with source citation, reviewer AI view, confirm or override, tests |
| Buffer | 11 to 13 Dec | none | Fixes, README, sprint documents, final checks, submission |

Not planned for Phase 3 unless there is time: #9 account and data deletion, #10 filter the review queue.

Every issue is worked on in small pull requests. A pull request that finishes a story says "Closes #N", and the steps before it say "Part of #N". Work is committed on the day it is done.
## Sprint 5 review (24 to 28 November)

Goal: build the core of the AI pipeline (OCR, checklist check, blurry scan detection, LLM extraction).

Done:
- Tesseract with English and German language data is installed in the backend image (#39, #40)
- OCR module that reads text and a confidence value from PNG, JPG and PDF files (#41)
- CI installs Tesseract and runs the OCR tests

Not done and moved to Sprint 7: #2 document checklist check, #5 grade extraction, #6 blurry scan detection.

## Sprint 5 retrospective

What went well:
- The OCR module is small and tested with synthetic documents only
- CI runs the OCR tests for real, with Tesseract installed

What did not go well:
- The Dockerfile change was missing from the first pull request, so a second pull request was needed
- Ruff removed imports that were not used yet, which caused extra fixes
- Little free disk space on the development machine slowed down Docker builds

What we change:
- Check `git log` after each commit and before opening a pull request
- Keep Docker data on a drive with more free space

## Sprint 6 (29 November to 7 December)

No pull requests were merged. The planned knowledge base work moved to Sprint 7.

## Sprint 7 review (8 to 13 December)

Goal: bring the AI pipeline to a working state (OCR, checklist check, extraction, knowledge base check, reviewer view).

Done:
- Knowledge base source texts: grade conversion rules and required documents (`knowledge/`)
- README with the Phase 3 status
- Sprint documentation for Phase 3

Not done and listed as next steps: #2 document checklist check, #5 LLM extraction with Ollama, #6 blurry scan detection, #4 knowledge base search with Qdrant, #12, #13 and #14 reviewer view with confirm or override.

Out of scope for Phase 3: #3, #16, #17, #18, #9, #10.

## Sprint 7 retrospective

What went well:
- Every change went through a pull request with green checks
- The knowledge base texts use synthetic examples only and give a source for each rule

What did not go well:
- Too much of the AI work was left for the last sprint
- The sprint plan was larger than what could be built in the time

What we change:
- Build one small working slice first and add features after it works
- Keep sprint goals small enough to finish and review inside the sprint

## Phase 3 contribution log

| PR | Change | Merged |
| --- | --- | --- |
| #37 | Add Phase 3 sprint plan | 2026-11-22 |
| #38 | Update Phase 3 sprint plan | 2026-11-24 |
| #39 | Install Tesseract in the backend image | 2026-11-24 |
| #40 | Install Tesseract with English and German data in the backend image | 2026-11-25 |
| #41 | Add OCR for images and PDFs | 2026-11-29 |
| #42 | Add Sprint 5 review and retrospective | 2026-12-13 |
| #43 | Docs/knowledge base | 2026-12-13 |
| #44 | Add Phase 3 status to the README | 2026-12-13 |

## Sprint 8 (14 to 27 December)

### Planning
Goal: one working AI path from the upload to the decision of a reviewer. Every upload gets OCR, a local language model reads the fields, a knowledge base search finds the matching rules and a verification step names its sources.
Selected work: #48 OCR on every upload, #49 LLM service and prompt loader, #50 classification and field extraction, #51 knowledge base search with Qdrant, #52 verification against the retrieved rules.

### Review
Done: all five items. Every upload is now read with OCR, classified, checked against the knowledge base and saved with a status, findings and sources.
Not done: showing the AI result in the review dashboard. It moved to Sprint 9.

### Retrospective
What went well:
- I built one small working slice first and added features on top of it
- Every finding has to name a retrieved rule, otherwise the code drops it
- The model is replaced by a stub in the tests, so the CI stays fast

What did not go well:
- The small local model needs about 20 seconds per document and never answers "verified"
- My first prompts did not find the expiry date of passports

What I change:
- Measure with a labelled dataset before I change a prompt

## Sprint 9 (28 to 31 December)

### Planning
Goal: evaluate the AI, finish the reviewer and admin views, then write the documentation and deliver the project.
Selected work: #53 evaluation dataset, scripts and prompt version 2, #54 evaluation results, #55 expiry rules enforced by the code, #56 AI result in the review dashboard, #57 dashboard design, #58 admin panel, #59 status filter and required comment, #60 final configuration in the app, usability test, evaluation report, final documentation, final report and video.

### Review
Done: #53 to #63. The evaluation compares five settings on 24 synthetic documents, and the app now runs the best one (setting E). Reviewers see the AI result, can filter the queue by status and have to write a comment for each decision. Administrators change roles in the admin panel. After the usability test with three people I changed some texts and buttons in the page (#61). Then I closed four more user stories: the estimated German grade with the modified Bavarian formula (#5), deleting the own account and data as an applicant (#9), the checklist of missing documents (#2) and the warning for unreadable scans (#6).
Not done: the APS certificate check, the connection to the real Anabin database (#4 is only done for the recognized institutions in the knowledge base), an editor for the knowledge base, an audit log and a preview of the original document for the reviewer. They are future work and are listed in the final report.

### Retrospective
What went well:
- The evaluation showed what really helped: the date facts computed by the code and the rule enforced by the code, more than a better prompt
- All changes went through pull requests with green checks
- The usability test found problems that I did not see myself, for example the empty application that shows "Submitted"

What did not go well:
- I updated the README, the sprint log and the board too late
- The model is very careful, so valid documents also go to a reviewer

What I change:
- Update the documentation in the same pull request as the code
- For future work, try a larger model and a clear rule for when "verified" is allowed

## Contribution log: Sprint 8 and Sprint 9

| PR | Change | Merged |
| --- | --- | --- |
| #45 | Add Sprint 7 review and Phase 3 contribution log | 2026-12-13 |
| #46 | Final documentation polish for Phase 3 | 2026-12-13 |
| #47 | RAG architecture and prompt templates | 2026-12-13 |
| #48 | Run OCR on every upload | 2026-12-22 |
| #49 | Add the LLM service and prompt loader | 2026-12-23 |
| #50 | Classify uploads and extract fields | 2026-12-23 |
| #51 | Add knowledge base search with chunks, embeddings and Qdrant | 2026-12-23 |
| #52 | Verify documents against the retrieved rules with cited sources | 2026-12-25 |
| #53 | Add the evaluation: dataset, script, knowledge files and v2 prompts | 2026-12-28 |
| #54 | Add the evaluation results | 2026-12-28 |
| #55 | Let the code reject documents that are proven expired | 2026-12-29 |
| #56 | Show the AI result in the review dashboard | 2026-12-30 |
| #57 | Improve the look of the dashboard | 2026-12-30 |
| #58 | Add the admin panel to give users the reviewer role and improve the look | 2026-12-30 |
| #59 | Add a status filter to the review queue and require a comment for decisions | 2026-12-30 |
| #60 | Use the final evaluated configuration for uploaded documents | 2026-12-31 |
| #61 | Improve the page after the usability test | 2026-12-31 |
| #62 | Add the estimated German grade and let applicants delete their account | 2026-12-31 |
| #63 | Show missing required documents and warn about unreadable scans | 2026-12-31 |
