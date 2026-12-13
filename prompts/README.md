# Prompts

Versioned prompt templates for the AI part. The version is in the file name (`.v1`). A changed prompt gets a new version file, so results can be traced to the prompt that produced them.

| File | Purpose |
|---|---|
| classify.v1.md | Decide the document type |
| extract.v1.md | Extract fields as JSON |
| verify.v1.md | Check fields against retrieved rules, with sources |
| report.v1.md | Write the short report for the reviewer |

All prompts return JSON only and contain guardrails against hallucination. Status: written, not connected to an LLM yet.