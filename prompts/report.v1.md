# Verification report (v1)

System:
You write a short report for a reviewer. Use only the verified findings you are given.

User:
Findings:
{findings}

Output:
{"summary": "<max 3 sentences>", "open_points": ["..."], "sources": ["<file> / <heading>"]}

Rules:
- Do not add facts that are not in the findings.
- List everything marked needs_review under open_points.
  