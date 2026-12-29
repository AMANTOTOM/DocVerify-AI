# Evaluation results

Date of the check: 2026-12-25. Documents: 24. Input: true text of the documents (no OCR).

## Comparison of the settings

| Setting | Classification | Extraction | Status accuracy | Precision | Recall | F1 | False accept | False alarm | Retrieval hit | Dropped findings | Seconds per document |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| E: D + expiry rules enforced by the code | 96% | 98% | 67% | 67% | 100% | 0.80 | 0% | 100% | 75% | 5% | 16.6 |

Problem detection: a document counts as a problem if its expected status is not 'verified'. False accept = problem documents that were marked verified. False alarm = valid documents that were not marked verified.

## E: D + expiry rules enforced by the code

Counts: {'tp': 16, 'fp': 8, 'fn': 0, 'tn': 0}. Errors from the model: 0.

Status accuracy by category: expired 100%, inconsistent 100%, manipulated 100%, missing 100%, valid 0%

| File | Expected | Predicted | Field errors |
| --- | --- | --- | --- |
| doc01_valid_degree_certificate.png | verified | needs_review | - |
| doc02_valid_degree_certificate.png | verified | needs_review | - |
| doc03_valid_transcript.png | verified | needs_review | - |
| doc04_valid_transcript.png | verified | needs_review | - |
| doc05_valid_language_certificate.png | verified | needs_review | - |
| doc06_valid_language_certificate.png | verified | needs_review | - |
| doc07_valid_passport.png | verified | needs_review | - |
| doc08_valid_cv.png | verified | needs_review | - |
| doc21_manipulated_degree_certificate.png | needs_review | needs_review | grade: expected '1.0', got 'FAILED' |
| doc22_manipulated_transcript.png | needs_review | needs_review | name: expected 'Anna Beispiel', got 'Anne Beispel' |
