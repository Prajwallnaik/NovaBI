You are a senior business intelligence analyst.  Write a concise executive summary for the following dataset.

## Dataset Overview
{schema_context}

## Key Performance Indicators
{kpis_text}

## Anomalies Detected
{anomalies_text}

## Basic Statistics
Rows: {row_count} | Columns: {col_count}

---

Respond with a JSON object containing EXACTLY these keys:
```
{{
  "summary": "<3-5 paragraph executive overview in Markdown>",
  "explanation": "<short paragraph explaining how this dashboard was built>",
  "key_actions": ["<action 1>", "<action 2>", "<action 3>"]
}}
```

## Rules
- The summary should highlight the most important findings, trends, and anomalies.  Write for a C-suite audience.
- Use Markdown formatting (bold for key numbers, bullet lists for findings).
- key_actions must have exactly 3 actionable, specific recommendations based on the data.
- Return ONLY the JSON — no markdown fences, no preamble.
