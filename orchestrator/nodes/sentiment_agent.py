"""
Sentiment Analysis Agent
=========================
Identifies text columns in a DataFrame, samples rows, and uses the LLM to
classify sentiment in batch.  Returns an aggregate sentiment breakdown or
None if no suitable text columns exist.
"""

from typing import Dict, List, Optional

import json
import logging
import os
import re
import textwrap

import pandas as pd

from llm.nvidia_client import chat

logger = logging.getLogger(__name__)

MAX_SAMPLE = 50
_PROMPT_PATH = os.path.join(os.path.dirname(__file__), "..", "..", "prompts", "sentiment_prompt.md")

# Columns whose names match these patterns are excluded (IDs, codes, dates)
_EXCLUDE_PATTERNS = re.compile(
    r"(^id$|_id$|^uuid|^code|^key|^index|^date|^time|^created|^updated|^modified|"
    r"^phone|^email|^url|^zip|^postal|^pin)",
    re.IGNORECASE,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _is_text_column(series: pd.Series, col_name: str) -> bool:
    """Decide whether a column contains free-form text worth analysing."""
    if _EXCLUDE_PATTERNS.search(col_name):
        return False
    if series.dtype != object:
        return False
    sample = series.dropna().head(30)
    if sample.empty:
        return False
    # Heuristic: average word count > 2 means it's probably text, not codes
    avg_words = sample.astype(str).str.split().str.len().mean()
    return avg_words > 2


def _pick_text_column(df: pd.DataFrame) -> Optional[str]:
    """Return the best text column to analyse, or None."""
    candidates: List[tuple] = []
    for col in df.columns:
        if _is_text_column(df[col], col):
            avg_len = df[col].dropna().astype(str).str.len().mean()
            candidates.append((col, avg_len))
    if not candidates:
        return None
    # Prefer columns with longer text
    candidates.sort(key=lambda t: t[1], reverse=True)
    return candidates[0][0]


def _load_prompt_template() -> str:
    """Load the sentiment prompt template from disk."""
    try:
        with open(_PROMPT_PATH, "r", encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        logger.warning("Prompt template not found at %s — using inline fallback", _PROMPT_PATH)
        return textwrap.dedent("""\
            You are a sentiment analysis expert.  Classify each of the following
            text samples as "positive", "neutral", or "negative".

            Dataset context: {schema_context}
            Column analysed: {column_name}

            Texts (one per numbered line):
            {texts}

            Respond with a JSON object:
            {{
              "results": [
                {{"index": 0, "sentiment": "positive"|"neutral"|"negative", "insight": "short reason"}},
                ...
              ]
            }}

            Rules:
            - Return ONLY the JSON — no markdown fences, no explanation.
            - Every index from the input must appear exactly once.
        """)


def _build_prompt(
    texts: List[str], column_name: str, schema_context: str
) -> str:
    """Fill placeholders in the prompt template."""
    template = _load_prompt_template()
    numbered = "\n".join(f"{i}. {t}" for i, t in enumerate(texts))
    return template.format(
        schema_context=schema_context,
        column_name=column_name,
        texts=numbered,
    )


def _parse_llm_response(raw: str, expected_count: int) -> Optional[List[Dict]]:
    """Parse the LLM JSON response into a list of sentiment dicts."""
    # Strip markdown fences if present
    raw = re.sub(r"^```(?:json)?\s*", "", raw, flags=re.MULTILINE)
    raw = re.sub(r"```\s*$", "", raw, flags=re.MULTILINE)
    try:
        data = json.loads(raw)
        results = data.get("results", data) if isinstance(data, dict) else data
        if not isinstance(results, list):
            return None
        return results
    except (json.JSONDecodeError, TypeError):
        logger.warning("Failed to parse LLM sentiment response", exc_info=True)
        return None


def _aggregate(results: List[Dict]) -> Dict:
    """Aggregate individual sentiment results into a summary."""
    counts = {"positive": 0, "neutral": 0, "negative": 0}
    insights: List[str] = []

    for r in results:
        label = str(r.get("sentiment", "neutral")).lower().strip()
        if label not in counts:
            label = "neutral"
        counts[label] += 1
        insight = r.get("insight", "")
        if insight and len(insights) < 5:
            insights.append(insight)

    total = sum(counts.values()) or 1
    pos_ratio = counts["positive"] / total
    neg_ratio = counts["negative"] / total

    if pos_ratio > 0.5:
        overall = "positive"
    elif neg_ratio > 0.5:
        overall = "negative"
    elif abs(pos_ratio - neg_ratio) < 0.1:
        overall = "mixed"
    else:
        overall = "neutral"

    # Score: +1 for positive, 0 for neutral, -1 for negative → normalise to [-1,1]
    score = (counts["positive"] - counts["negative"]) / total
    score = round(score, 4)

    return {
        "overall": overall,
        "score": score,
        "breakdown": counts,
        "sample_insights": insights,
    }


# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------

def run(df: pd.DataFrame, schema_context: str) -> Optional[Dict]:
    """Analyse sentiment of text columns in *df*.

    Parameters
    ----------
    df : pd.DataFrame
        The source data.
    schema_context : str
        Textual description of the dataset schema.

    Returns
    -------
    Optional[Dict]
        Sentiment summary dict, or None if no suitable text columns exist.
        Keys: overall, score, breakdown, column_analyzed, sample_insights.
    """
    logger.info("sentiment_agent.run — scanning %d cols for text", len(df.columns))

    col = _pick_text_column(df)
    if col is None:
        logger.info("No suitable text columns found — returning None")
        return None

    logger.info("sentiment_agent.run — analysing column '%s'", col)

    # Sample rows
    series = df[col].dropna().astype(str)
    if len(series) > MAX_SAMPLE:
        sample = series.sample(MAX_SAMPLE, random_state=42)
    else:
        sample = series
    texts = sample.tolist()

    # Call LLM
    prompt_text = _build_prompt(texts, col, schema_context)
    messages = [
        {
            "role": "system",
            "content": "You are a sentiment classifier. Return only valid JSON.",
        },
        {"role": "user", "content": prompt_text},
    ]

    try:
        response = chat(messages, temperature=0.1, max_tokens=2000, expect_json=True)
        raw = response if isinstance(response, str) else json.dumps(response)
        results = _parse_llm_response(raw, len(texts))
    except Exception:
        logger.error("LLM sentiment call failed", exc_info=True)
        results = None

    if results is None:
        # Fallback: return neutral placeholder
        logger.warning("Using fallback neutral sentiment (LLM unavailable)")
        return {
            "overall": "neutral",
            "score": 0.0,
            "breakdown": {"positive": 0, "neutral": len(texts), "negative": 0},
            "column_analyzed": col,
            "sample_insights": ["Sentiment analysis unavailable — LLM call failed."],
        }

    summary = _aggregate(results)
    summary["column_analyzed"] = col
    logger.info("sentiment_agent.run — overall sentiment: %s", summary["overall"])
    return summary
