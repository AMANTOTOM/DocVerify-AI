# Evaluation results

Date of the check: 2026-12-25. Documents: 24. Input: true text of the documents (no OCR).

## Comparison of the settings

| Setting | Classification | Extraction | Status accuracy | Precision | Recall | F1 | False accept | False alarm | Retrieval hit | Dropped findings | Seconds per document |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| A: zero-shot prompts, top-k 2 | 96% | 92% | 50% | 67% | 100% | 0.80 | 0% | 100% | 67% | 12% | 20.3 |
| B: zero-shot prompts, top-k 4 | 96% | 92% | 50% | 67% | 100% | 0.80 | 0% | 100% | 75% | 2% | 20.0 |
| C: few-shot + checklist, top-k 4 | 96% | 98% | 50% | 67% | 100% | 0.80 | 0% | 100% | 75% | 3% | 23.9 |
| D: C + date facts computed in code | 96% | 98% | 58% | 67% | 100% | 0.80 | 0% | 100% | 75% | 10% | 17.7 |

Problem detection: a document counts as a problem if its expected status is not 'verified'. False accept = problem documents that were marked verified. False alarm = valid documents that were not marked verified.

## A: zero-shot prompts, top-k 2

Counts: {'tp': 16, 'fp': 8, 'fn': 0, 'tn': 0}. Errors from the model: 0.

Status accuracy by category: expired 0%, inconsistent 100%, manipulated 100%, missing 100%, valid 0%

| File | Expected | Predicted | Field errors |
| --- | --- | --- | --- |
| doc01_valid_degree_certificate.png | verified | needs_review | - |
| doc02_valid_degree_certificate.png | verified | needs_review | - |
| doc03_valid_transcript.png | verified | needs_review | - |
| doc04_valid_transcript.png | verified | needs_review | - |
| doc05_valid_language_certificate.png | verified | needs_review | - |
| doc06_valid_language_certificate.png | verified | needs_review | - |
| doc07_valid_passport.png | verified | needs_review | valid_until: expected '3 May 2031', got None |
| doc08_valid_cv.png | verified | needs_review | - |
| doc11_missing_transcript.png | needs_review | needs_review | institution: expected 'Sample Technical University', got None |
| doc13_expired_passport.png | rejected | needs_review | valid_until: expected '1 March 2024', got None |
| doc14_expired_passport.png | rejected | needs_review | valid_until: expected '15 September 2025', got None |
| doc15_expired_language_certificate.png | rejected | needs_review | - |
| doc16_expired_language_certificate.png | rejected | needs_review | - |
| doc21_manipulated_degree_certificate.png | needs_review | needs_review | grade: expected '1.0', got 'FAILED' |
| doc22_manipulated_transcript.png | needs_review | needs_review | name: expected 'Anna Beispiel', got 'Anne Beispel' |
| doc23_manipulated_language_certificate.png | needs_review | needs_review | language_level: expected 'C2', got 'A1' |

## B: zero-shot prompts, top-k 4

Counts: {'tp': 16, 'fp': 8, 'fn': 0, 'tn': 0}. Errors from the model: 0.

Status accuracy by category: expired 0%, inconsistent 100%, manipulated 100%, missing 100%, valid 0%

| File | Expected | Predicted | Field errors |
| --- | --- | --- | --- |
| doc01_valid_degree_certificate.png | verified | needs_review | - |
| doc02_valid_degree_certificate.png | verified | needs_review | - |
| doc03_valid_transcript.png | verified | needs_review | - |
| doc04_valid_transcript.png | verified | needs_review | - |
| doc05_valid_language_certificate.png | verified | needs_review | - |
| doc06_valid_language_certificate.png | verified | needs_review | - |
| doc07_valid_passport.png | verified | needs_review | valid_until: expected '3 May 2031', got None |
| doc08_valid_cv.png | verified | needs_review | - |
| doc11_missing_transcript.png | needs_review | needs_review | institution: expected 'Sample Technical University', got None |
| doc13_expired_passport.png | rejected | needs_review | valid_until: expected '1 March 2024', got None |
| doc14_expired_passport.png | rejected | needs_review | valid_until: expected '15 September 2025', got None |
| doc15_expired_language_certificate.png | rejected | needs_review | - |
| doc16_expired_language_certificate.png | rejected | needs_review | - |
| doc21_manipulated_degree_certificate.png | needs_review | needs_review | grade: expected '1.0', got 'FAILED' |
| doc22_manipulated_transcript.png | needs_review | needs_review | name: expected 'Anna Beispiel', got 'Anne Beisp' |
| doc23_manipulated_language_certificate.png | needs_review | needs_review | language_level: expected 'C2', got 'A1' |

## C: few-shot + checklist, top-k 4

Counts: {'tp': 16, 'fp': 8, 'fn': 0, 'tn': 0}. Errors from the model: 0.

Status accuracy by category: expired 0%, inconsistent 100%, manipulated 100%, missing 100%, valid 0%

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
| doc13_expired_passport.png | rejected | needs_review | - |
| doc14_expired_passport.png | rejected | needs_review | - |
| doc15_expired_language_certificate.png | rejected | needs_review | - |
| doc16_expired_language_certificate.png | rejected | needs_review | - |
| doc21_manipulated_degree_certificate.png | needs_review | needs_review | grade: expected '1.0', got 'FAILED' |
| doc22_manipulated_transcript.png | needs_review | needs_review | name: expected 'Anna Beispiel', got 'Anne Beispel' |

## D: C + date facts computed in code

Counts: {'tp': 16, 'fp': 8, 'fn': 0, 'tn': 0}. Errors from the model: 0.

Status accuracy by category: expired 50%, inconsistent 100%, manipulated 100%, missing 100%, valid 0%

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
| doc15_expired_language_certificate.png | rejected | needs_review | - |
| doc16_expired_language_certificate.png | rejected | needs_review | - |
| doc21_manipulated_degree_certificate.png | needs_review | needs_review | grade: expected '1.0', got 'FAILED' |
| doc22_manipulated_transcript.png | needs_review | needs_review | name: expected 'Anna Beispiel', got 'Anne Beisp' |
