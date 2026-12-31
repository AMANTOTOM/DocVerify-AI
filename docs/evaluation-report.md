---
title: "Evaluation and Testing Report"
subtitle: "DocVerify AI – MIT 5.2 Senior IT Project (Retake)"
author: "Anto Tom"
date: "December 2026"
---

# 1. Summary

DocVerify AI helps check application documents for German university admissions. Every uploaded document is read with OCR, classified, and its fields are extracted. The system then looks up the matching rules in a small knowledge base and writes a verification result with a confidence value and findings that name their source. A human reviewer sees this result and makes the final decision.

In this report I measure how well that works. I compared five settings of prompts and retrieval on 24 synthetic documents. These are the main results:

- The final setting (E) gets 67% of the statuses right. The baseline got 50%. It finds all 4 expired documents, the baseline found none. It never accepted a document that had a problem (false accept rate 0%).
- Field extraction went from 92% to 98% with better prompts. Retrieval went from 67% to 75% when I retrieved four rules instead of two.
- The biggest weakness is that the small local model never says "verified". All 8 valid documents went to the reviewer as well. So the system is safe, but it saves the reviewer less work than I hoped.

# 2. Test dataset

All documents are synthetic. The script `eval/make_dataset.py` draws them with invented names, numbers and institutions, so there is no real personal data in the set. The correct answer for every file (type, fields, expected status, expected rule) is stored in `eval/labels.json`. The set can be created again at any time.

| Category | Documents | Expected status | What is wrong |
| --- | --- | --- | --- |
| Valid | 8 | verified | Nothing |
| Missing information | 4 | needs review | A required field is missing |
| Expired | 4 | rejected | Passport expired or language certificate too old |
| Inconsistent | 4 | needs review | Dates or grades contradict each other |
| Manipulated | 4 | needs review | Unrecognized institution, impossible values, changed text |
| Total | 24 | | |

By document type: degree certificate 8, transcript 5, language certificate 6, passport 3, curriculum vitae 2.

The expiry checks use a fixed reference date, 25 December 2026, so the results come out the same on any day.

# 3. Software testing

| Level | What is tested | Tool |
| --- | --- | --- |
| Unit tests | Passwords and tokens, prompt loading, JSON check of the model answers, splitting of the knowledge base, date checks, the guardrails of the verifier (a finding without a valid source is dropped) | pytest |
| Integration tests | The API with a real MongoDB: registration, login, roles, applications, uploads, saved OCR result, saved AI result, reviewer view | pytest with a MongoDB service |
| OCR tests | Reading text from an image and from a PDF | pytest with Tesseract |
| End-to-end test | An applicant uploads a document, OCR and the AI check run, the reviewer sees the AI result and decides, the applicant sees the decision. The model and the OCR are replaced by fixed answers so the test gives the same result every time | pytest with a MongoDB service |

All tests run in GitHub Actions on every push and every pull request. The jobs are `build-backend`, `build-frontend` and `lint-and-test`, which also runs the code style check with ruff. The branch `main` is protected, so a pull request needs three green checks before I can merge it. On my computer the test suite has 39 passing tests. Three more tests are skipped there and run only in the CI.

# 4. AI evaluation

## 4.1 Setup

The language model is `qwen2.5:3b` through Ollama with temperature 0. It runs on my own graphics card, a GTX 1650 with 4 GB. Embeddings come from `nomic-embed-text` and the vector database is Qdrant. The knowledge base has six files: validity rules, document requirements, grade conversion, recognized institutions, language requirements and document templates. The evaluation script is `eval/evaluate.py`. All raw results are in `eval/results` and `eval/results-e`.

I used the true text of the documents as input, not the OCR text. This way I measure the language model alone and not the OCR together with it.

## 4.2 Metrics

- Classification accuracy: the share of documents with the correct document type.
- Extraction accuracy: the share of expected fields that were extracted with the correct value.
- Status accuracy: the share of documents with the expected final status.
- Precision, recall and F1 for problem detection. A problem is every document whose expected status is not "verified". Precision is the share of flagged documents that really have a problem. Recall is the share of real problems that were flagged.
- False accept rate: the share of problem documents that were marked "verified". This is the dangerous mistake.
- False alarm rate: the share of valid documents that were not marked "verified".
- Retrieval hit rate: the share of documents where the expected rule was among the retrieved chunks.
- Dropped findings: the share of findings from the model that were removed because they did not cite a retrieved source. This shows how often the model made something up.
- Processing time and cost per document.

## 4.3 Results

| Metric | A | B | C | D | E |
| --- | --- | --- | --- | --- | --- |
| Classification accuracy | 96% | 96% | 96% | 96% | 96% |
| Extraction accuracy | 92% | 92% | 98% | 98% | 98% |
| Status accuracy | 50% | 50% | 50% | 58% | 67% |
| Expired documents found | 0 of 4 | 0 of 4 | 0 of 4 | 2 of 4 | 4 of 4 |
| Precision | 67% | 67% | 67% | 67% | 67% |
| Recall | 100% | 100% | 100% | 100% | 100% |
| F1 | 0.80 | 0.80 | 0.80 | 0.80 | 0.80 |
| False accept rate | 0% | 0% | 0% | 0% | 0% |
| False alarm rate | 100% | 100% | 100% | 100% | 100% |
| Retrieval hit rate | 67% | 75% | 75% | 75% | 75% |
| Dropped findings | 12% | 2% | 3% | 10% | 5% |
| Seconds per document | 20.3 | 20.0 | 23.9 | 17.7 | 16.6 |

For the final setting E, the status accuracy per category is: valid 0%, missing 100%, expired 100%, inconsistent 100%, manipulated 100%.

Precision, recall and F1 are the same in every setting. The reason is that the model sends every document to the reviewer. Recall is then 100%, and precision is only 67% because 16 of the 24 documents are real problems. So for this model the more useful numbers are the status accuracy, the number of expired documents found and the false accept rate.

About the cost: the model runs on my own computer, so there is no API cost per document (0 €). One document takes between 17 and 24 seconds on the 4 GB card. The price I pay for this is speed and quality compared with a large cloud model. In return, personal documents never leave the computer, which matters a lot for this kind of data.

About faithfulness: the code makes sure that every finding shown to a reviewer cites a rule that was really retrieved. Findings without such a source are removed. Depending on the setting this was between 2% and 12% of all findings. The check can only prove that the cited source exists. It cannot prove that the sentence is true. In one run the model wrote "the name does not match the name in the document" for a valid passport and cited a real rule that does not say that. A finding like this passes the source check. This is the reason why the AI result is only a suggestion and the reviewer decides.

## 4.4 Typical mistakes

- Valid documents are never accepted. The model answers "needs review" even when no rule is broken, in every setting.
- Once the model wrote the language level "German" for a text that said "German scale".
- Some findings say something that no rule in the knowledge base says, for example "correct grade".
- Without help the model did not notice expired dates in the first three settings. It repeated the rule ("a passport is valid when it has not expired") instead of applying it.
- The field errors in the manipulated documents, such as the grade "FAILED" or a name with one changed letter, come from the manipulation itself and are expected.

# 5. Prompt and retrieval optimization

| Setting | Prompts | Retrieved chunks | What changed |
| --- | --- | --- | --- |
| A | extract.v1, verify.v1 | 2 | Baseline, instructions only (zero-shot) |
| B | extract.v1, verify.v1 | 4 | More rules in the context |
| C | extract.v2, verify.v2 | 4 | Field meanings, a checklist and one example (few-shot), new field `valid_until` |
| D | extract.v2, verify.v2 | 4 | The code compares the dates and gives the model the result as a fact it can cite |
| E | extract.v2, verify.v2 | 4 | Like D, and if the code proves that a document is expired or a language certificate is older than two years, the status is set to "rejected" and the model cannot change it |

What I learned from the comparison:

1. More retrieved rules help (A to B). The retrieval hit rate went from 67% to 75% and the dropped findings fell from 12% to 2%. With only two chunks the model often did not see the right rule and made up findings.
2. Better prompts improve the extraction (B to C). Extraction went from 92% to 98% because the prompt explains each field and asks for the expiry date. It costs 3.9 seconds more per document. The status accuracy stayed the same because the model still did not apply the rules.
3. Computing the dates in code helps (C to D). The code compares the dates with the reference date and gives the model the result as a fact. Two of the four expired documents were rejected. The time per document fell to 17.7 seconds because the answers got shorter. The two expired language certificates still went to review.
4. A hard rule closes the gap (D to E). An expiry date is something the code can prove, so the code decides. All four expired documents are rejected, the status accuracy is 67% and the false accept rate stays at 0%. The rule can only move a document to "rejected" when it is proven. It never moves a document to "verified".

My final choice is setting E, with the prompts `extract.v2` and `verify.v2` and four retrieved chunks. It has the best status accuracy and the best speed, and the false accept rate stays at 0%. The older prompt versions stay in the repository so the comparison can be repeated.

# 6. Usability test

Method: three participants (P1, P2, P3) tested the system one after the other on my computer while I watched. Each of them was an applicant first (register, create an application, upload two documents, say what the status is) and then a reviewer (open the application, explain the AI suggestion, say how sure they are, decide with a comment). They thought aloud and I did not help unless they were stuck. All documents were synthetic, and the participants are not named. After the tasks each person answered five questions on a scale from 1 (strongly disagree) to 5 (strongly agree).

In the table, "yes" means the task was done without help, and "partly" means there was a problem or a hint was needed.

| Task | Success (P1 / P2 / P3) | Average time (s) | Main problem |
| --- | --- | --- | --- |
| T1 Register and log in | yes / yes / yes | 8 | none |
| T2 Create an application | yes / yes / yes | 7 | The application shows "Submitted" at once, although it is empty (2 of 3 were surprised) |
| T3 Upload two documents | yes / yes / yes | 12 | none |
| T4 Understand the status | yes / partly / yes | 10 | It is not clear whether the AI check is still running (P2 refreshed and waited) |
| T5 Open the application as reviewer | yes / yes / yes | 17 | none |
| T6 Understand the AI suggestion | yes / yes / yes | 17 | P1 needed help to understand the reviewer role and what the AI gives |
| T7 Judge how sure the AI is | partly / partly / yes | 17 | Two participants wanted to see the original document next to the suggestion |
| T8 Decide and comment | yes / yes / yes | 8 | none |

In total, 21 of 24 task attempts worked without problems, 3 worked partly and none failed. Everybody finished all tasks. The three partly solved attempts are in T4 and T7, the two tasks about understanding the AI.

Questionnaire (average of the three participants):

| Statement | Average |
| --- | --- |
| The program was easy to use | 5.0 |
| I understood what the AI suggestion means | 4.0 |
| The sources made me trust the suggestion more | 3.7 |
| I would use this to prepare my review | 4.3 |
| The page told me what was happening | 4.3 |

What the participants wrote in the open questions:

- Creating an empty application first feels backwards (P1 and P2). P1 missed a "submit" button. P2 suggested a confirmation so that nobody creates empty applications by mistake.
- Nobody could see whether the AI check was still running (P2 and P3). P3 suggested a progress message.
- Reviewers want the original document on the same screen as the AI suggestion (P2 and P3).
- P2 missed a checklist of the required documents that are still missing.

Two short quotes: "Having to create an empty application first before selecting files felt backwards." and "I didn't know if the AI check was still running or already finished after uploading."

The test has limits. The three participants know me, so they are a small and friendly group, and the scores are probably better than they would be with strangers. The test shows where people get stuck. It does not give statistical proof. The anonymised observation sheets are in `docs/usability-observations.md`.

# 7. Improvements based on the findings

| Finding | Change |
| --- | --- |
| The model never marks a document as expired by itself | The code now computes the dates and enforces the expiry rule (settings D and E) |
| The model makes up findings without a source | Every finding must cite a retrieved rule, otherwise it is dropped, and four rules are retrieved instead of two |
| An early observation showed that people did not know they must create an application before uploading, saw no confirmation after an upload and could not tell their role | The page now shows a role banner, explains the three upload steps, selects the new application automatically and confirms the upload. The admin can give the reviewer role in the page and does not need the API for it |
| In the usability test an empty application showed "Submitted", nobody could tell whether the AI check was still running and reviewers needed help to read the AI result | The button is now called "Create application". An empty application shows "empty, add documents below". Applicants have a Refresh button and a hint about how long the AI check takes. Reviewers get a short explanation of rejected, needs review and verified and of the confidence value |
| One participant wanted a checklist of the missing required documents | Applicants and reviewers now see which required documents are still missing (PR #63) |
| Reviewers want to see the original document next to the AI suggestion | Not done yet. It is future work |

# 8. Lessons learned and limits

- A small local model is safe, but it is very careful. It never let a problem document through, and it also never confirmed a valid one. The next steps would be a larger model or more rules checked by the code.
- What the code can prove, the code should decide. Dates and the expiry rule are exact. The language model is good at reading and explaining, and not good at calculating.
- Retrieval matters as much as the prompt. When the right rule is missing from the context, the model makes up findings.
- I measured every change on the whole dataset. This is how I saw the costs too, for example the longer time of the few-shot prompt.
- The evaluation has limits. The set is small, 24 documents, and synthetic, so the percentages are only a rough guide. The documents are drawn images with clean text, which is easier than real scans. Using real documents would need consent and a data protection review.
- On ethics: the AI never decides alone. Every suggestion shows its sources and the reviewer decides. Personal data is processed only on the local computer, and I used only synthetic documents for development and testing.
- Future work: more document types, a larger knowledge base, a stronger model, a connection to the Anabin database, a document preview for the reviewer, an editor for the knowledge base, an audit log, and an evaluation with real documents under proper consent.
