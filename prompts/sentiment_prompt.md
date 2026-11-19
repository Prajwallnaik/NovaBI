You are a sentiment analysis expert.  Classify each of the following text samples as "positive", "neutral", or "negative".

## Dataset Context
{schema_context}

## Column Analysed
{column_name}

## Texts (one per numbered line)
{texts}

## Response Format
Respond with a JSON object:
```
{{
  "results": [
    {{"index": 0, "sentiment": "positive", "insight": "short reason for the classification"}},
    {{"index": 1, "sentiment": "neutral", "insight": "short reason"}},
    ...
  ]
}}
```

## Rules
- Return ONLY the JSON — no markdown fences, no explanation outside the JSON.
- Every index from the input must appear exactly once in the results array.
- "insight" should be a single concise sentence explaining the sentiment.
- When the text is ambiguous, default to "neutral".
