"""Evaluate the AI pipeline on the synthetic test dataset.

Run from the repository root (or inside the backend container):

    python eval/evaluate.py --no-ocr       use the true text of each document
    python eval/evaluate.py                run OCR on the images first
    python eval/evaluate.py --configs A,C  only some settings
    python eval/evaluate.py --quick        only every third document (fast check)
    python eval/evaluate.py --out my-run   write to eval/my-run/ instead of eval/results/

Results are written to results.md and results.json in the output folder.
"""

import argparse
import json
import re
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "backend"))

import analysis  # noqa: E402
from llm import LLMError  # noqa: E402

TODAY = "2026-12-25"  # fixed date of every check, so results can be repeated

CONFIGS = {
    "A": {"name": "A: zero-shot prompts, top-k 2", "extract": "extract.v1", "verify": "verify.v1", "top_k": 2},
    "B": {"name": "B: zero-shot prompts, top-k 4", "extract": "extract.v1", "verify": "verify.v1", "top_k": 4},
    "C": {"name": "C: few-shot + checklist, top-k 4", "extract": "extract.v2", "verify": "verify.v2", "top_k": 4},
    "D": {"name": "D: C + date facts computed in code", "extract": "extract.v2", "verify": "verify.v2",
          "top_k": 4, "computed": True},
    "E": {"name": "E: D + expiry rules enforced by the code", "extract": "extract.v2", "verify": "verify.v2",
          "top_k": 4, "computed": True, "enforce": True},
}


def norm(value):
    return re.sub(r"[^a-z0-9]", "", str(value).lower())


def words(text):
    return re.findall(r"[a-z0-9]+", text.lower())


def run_document(doc, config, use_ocr):
    """Run one document through the pipeline and compare the result with its label."""
    started = time.perf_counter()
    ocr_recall = ocr_confidence = None
    if use_ocr:
        from ocr import read_document

        result = read_document((HERE / "dataset" / doc["file"]).read_bytes(), doc["file"])
        text, confidence = result.text, result.confidence
        got = set(words(text))
        truth = words(doc["text"])
        ocr_recall = sum(word in got for word in truth) / len(truth)
        ocr_confidence = confidence
    else:
        text, confidence = doc["text"], 95.0

    error = None
    found = None
    try:
        found = analysis.analyze_text(text, config["extract"])
        verdict = analysis.verify(
            found["type"],
            found["fields"],
            confidence,
            verify_prompt=config["verify"],
            top_k=config["top_k"],
            today=TODAY,
            computed_checks=config.get("computed", False),
            enforce_dates=config.get("enforce", False),
        )
    except LLMError as problem:
        error = str(problem)[:120]
        verdict = {"status": "needs_review", "findings": [], "dropped": 0, "sources": []}
    seconds = time.perf_counter() - started

    wrong = []
    total = correct = 0
    for key, expected in doc["fields"].items():
        total += 1
        value = found["fields"].get(key) if found else None
        if value is not None and norm(value) == norm(expected):
            correct += 1
        else:
            wrong.append(f"{key}: expected {expected!r}, got {value!r}")
    return {
        "file": doc["file"],
        "category": doc["category"],
        "expected_type": doc["type"],
        "predicted_type": found["type"] if found else None,
        "expected_status": doc["expected_status"],
        "predicted_status": verdict["status"],
        "fields_total": total,
        "fields_correct": correct,
        "wrong_fields": wrong,
        "retrieval_hit": doc["expected_rule"] in verdict["sources"],
        "findings": len(verdict["findings"]),
        "dropped": verdict.get("dropped", 0),
        "seconds": round(seconds, 2),
        "error": error,
        "ocr_recall": ocr_recall,
        "ocr_confidence": ocr_confidence,
    }


def mean(values):
    values = list(values)
    return sum(values) / len(values) if values else 0.0


def summarize(rows):
    problem = [r["expected_status"] != "verified" for r in rows]
    flagged = [r["predicted_status"] != "verified" for r in rows]
    tp = sum(p and f for p, f in zip(problem, flagged, strict=True))
    fp = sum((not p) and f for p, f in zip(problem, flagged, strict=True))
    fn = sum(p and (not f) for p, f in zip(problem, flagged, strict=True))
    tn = sum((not p) and (not f) for p, f in zip(problem, flagged, strict=True))
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    raw = sum(r["findings"] + r["dropped"] for r in rows)
    categories = sorted({r["category"] for r in rows})
    ocr_rows = [r for r in rows if r["ocr_recall"] is not None]
    return {
        "documents": len(rows),
        "classification_accuracy": mean(r["predicted_type"] == r["expected_type"] for r in rows),
        "extraction_accuracy": sum(r["fields_correct"] for r in rows) / sum(r["fields_total"] for r in rows),
        "status_accuracy": mean(r["predicted_status"] == r["expected_status"] for r in rows),
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "false_accept_rate": fn / (tp + fn) if tp + fn else 0.0,
        "false_alarm_rate": fp / (fp + tn) if fp + tn else 0.0,
        "retrieval_hit_rate": mean(r["retrieval_hit"] for r in rows),
        "dropped_findings_rate": sum(r["dropped"] for r in rows) / raw if raw else 0.0,
        "seconds_per_document": mean(r["seconds"] for r in rows),
        "errors": sum(r["error"] is not None for r in rows),
        "counts": {"tp": tp, "fp": fp, "fn": fn, "tn": tn},
        "status_accuracy_by_category": {
            c: mean(r["predicted_status"] == r["expected_status"] for r in rows if r["category"] == c)
            for c in categories
        },
        "ocr_word_recall": mean(r["ocr_recall"] for r in ocr_rows) if ocr_rows else None,
        "ocr_confidence": mean(r["ocr_confidence"] for r in ocr_rows) if ocr_rows else None,
    }


def pct(value):
    return f"{value * 100:.0f}%"


def write_report(results, use_ocr, folder):
    lines = ["# Evaluation results", "", f"Date of the check: {TODAY}. Documents: "
             f"{next(iter(results.values()))['summary']['documents']}. "
             f"Input: {'OCR text of the images' if use_ocr else 'true text of the documents (no OCR)'}.", ""]
    lines += ["## Comparison of the settings", "",
              "| Setting | Classification | Extraction | Status accuracy | Precision | Recall | F1 | "
              "False accept | False alarm | Retrieval hit | Dropped findings | Seconds per document |",
              "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for item in results.values():
        s = item["summary"]
        lines.append(
            f"| {item['name']} | {pct(s['classification_accuracy'])} | {pct(s['extraction_accuracy'])} | "
            f"{pct(s['status_accuracy'])} | {pct(s['precision'])} | {pct(s['recall'])} | {s['f1']:.2f} | "
            f"{pct(s['false_accept_rate'])} | {pct(s['false_alarm_rate'])} | {pct(s['retrieval_hit_rate'])} | "
            f"{pct(s['dropped_findings_rate'])} | {s['seconds_per_document']:.1f} |"
        )
    lines += ["", "Problem detection: a document counts as a problem if its expected status is not "
              "'verified'. False accept = problem documents that were marked verified. False alarm = valid "
              "documents that were not marked verified.", ""]
    for item in results.values():
        s = item["summary"]
        lines += [f"## {item['name']}", "",
                  f"Counts: {s['counts']}. Errors from the model: {s['errors']}.", "",
                  "Status accuracy by category: "
                  + ", ".join(f"{k} {pct(v)}" for k, v in s["status_accuracy_by_category"].items()), ""]
        if s["ocr_word_recall"] is not None:
            lines += [f"OCR: word recall {pct(s['ocr_word_recall'])}, mean confidence "
                      f"{s['ocr_confidence']:.0f}.", ""]
        mistakes = [r for r in item["rows"] if r["predicted_status"] != r["expected_status"] or r["wrong_fields"]]
        if mistakes:
            lines += ["| File | Expected | Predicted | Field errors |", "| --- | --- | --- | --- |"]
            for r in mistakes:
                lines.append(f"| {r['file']} | {r['expected_status']} | {r['predicted_status']} | "
                             f"{'; '.join(r['wrong_fields']) or '-'} |")
            lines.append("")
    folder.mkdir(exist_ok=True)
    (folder / "results.md").write_text("\n".join(lines), encoding="utf-8")
    (folder / "results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--configs", default="A,B,C")  # D is the improvement step, run it later
    parser.add_argument("--no-ocr", action="store_true")
    parser.add_argument("--quick", action="store_true")
    parser.add_argument("--out", default="results")
    args = parser.parse_args()

    labels = json.loads((HERE / "labels.json").read_text(encoding="utf-8"))
    if args.quick:
        labels = labels[::3]
    results = {}
    for key in args.configs.split(","):
        config = CONFIGS[key.strip()]
        rows = []
        for number, doc in enumerate(labels, start=1):
            row = run_document(doc, config, use_ocr=not args.no_ocr)
            rows.append(row)
            print(f"[{key}] {number:02d}/{len(labels)} {doc['file']}: expected "
                  f"{row['expected_status']}, got {row['predicted_status']} ({row['seconds']} s)", flush=True)
        results[key] = {"name": config["name"], "rows": rows, "summary": summarize(rows)}
    write_report(results, not args.no_ocr, HERE / args.out)
    print(f"Done. See eval/{args.out}/results.md")


if __name__ == "__main__":
    main()