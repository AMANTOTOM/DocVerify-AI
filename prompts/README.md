# Prompts

Versioned prompt templates for the AI part. The version is in the file name (`.v1`). A changed prompt gets a new version file, so results can be traced to the prompt that produced them.

| File | Purpose |
|---|---|
| classify.v1.md | Decide the document type |
| extract.v1.md | Extract fields as JSON |
| verify.v1.md | Check fields against retrieved rules, with sources |
| extract.v2.md | Improved extraction prompt (adds `valid_until`, stricter rules), used by the app |
| verify.v2.md | Improved verification prompt, used by the app |
| report.v1.md | Write the short report for the reviewer (not used by the app) |

All prompts return JSON only and contain guardrails against hallucination. Status: connected to the app. The final configuration uses `classify.v1`, `extract.v2` and `verify.v2`.