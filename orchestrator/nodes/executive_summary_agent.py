"""
Executive Summary Agent
========================
Generates a concise executive overview of the dataset using the LLM.
Takes KPI results and anomaly findings as additional context.
"""

from typing import Dict, List

import json
import logging
import os
import re
import textwrap

import pandas as pd

from llm.nvidia_client import chat

logger = logging.getLogger(__name__)

_PROMPT_PATH = os.path.join(
    os.path.dirname(__file__), "..", "..", "prompts", "executive_summary_prompt.md"
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _load_prompt_template() -> str:
    """Load the executive summary prompt template from disk."""
    try:
        with open(_PROMPT_PATH, "r", encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        logger.warning("Prompt template not found at %s — using inline fallback", _PROMPT_PATH)
        return textwrap.dedent("""\
            You are a senior business intelligence analyst.  Write a concise
            executive summary for the following dataset.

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
            {{
              "summary": "<3-5 paragraph executive overview in Markdown>",
              "explanation": "<short paragraph explaining how this dashboard was built>",
              "key_actions": ["<action 1>", "<action 2>", "<action 3>"]
            }}

            Rules:
            - The summary should highlight the most important findings, trends, and
              anomalies.  Write for a C-suite audience.
            - key_actions must have exactly 3 actionable recommendations.
            - Return ONLY the JSON — no markdown fences, no preamble.
        """)


def _format_kpis(kpis: List[Dict]) -> str:
    """Render KPIs as a compact text list for the prompt."""
    if not kpis:
        return "No KPIs computed."
    lines = []
    for k in kpis:
        label = k.get("label", "?")
        formatted = k.get("formatted", str(k.get("value", "")))
        trend = k.get("trend", "flat")
        change = k.get("change", "")
        lines.append(f"- {label}: {formatted} (trend: {trend}, change: {change})")
    return "\n".join(lines)


def _format_anomalies(anomalies: List[Dict]) -> str:
    """Render anomalies as a compact text list for the prompt."""
    if not anomalies:
        return "No anomalies detected."
    lines = []
    for a in anomalies:
        col = a.get("column", "?")
        desc = a.get("description", "")
        severity = a.get("severity", "low")
        lines.append(f"- [{severity.upper()}] {col}: {desc}")
    return "\n".join(lines)


def _parse_response(raw: str) -> Dict:
    """Parse the LLM JSON response, stripping markdown fences if present."""
    raw = re.sub(r"^```(?:json)?\s*", "", raw, flags=re.MULTILINE)
    raw = re.sub(r"```\s*$", "", raw, flags=re.MULTILINE)
    data = json.loads(raw)
    # Validate expected keys
    summary = str(data.get("summary", ""))
    explanation = str(data.get("explanation", ""))
    key_actions = data.get("key_actions", [])
    if not isinstance(key_actions, list):
        key_actions = [str(key_actions)]
    return {
        "summary": summary,
        "explanation": explanation,
        "key_actions": [str(a) for a in key_actions[:5]],
    }


def _fallback_summary(
    df: pd.DataFrame,
    kpis: List[Dict],
    anomalies: List[Dict],
) -> Dict:
    """Generate a basic summary without the LLM."""
    rows, cols = df.shape
    kpi_lines = "; ".join(
        f"{k.get('label', '?')}: {k.get('formatted', '?')}" for k in kpis[:5]
    )
    anomaly_count = len(anomalies)
    summary = (
        f"The dataset contains {rows:,} rows and {cols} columns. "
        f"Key metrics: {kpi_lines}. "
        f"{anomaly_count} anomalies were detected."
    )
    return {
        "summary": summary,
        "explanation": (
            "This dashboard was generated automatically using statistical analysis "
            "of the uploaded dataset.  KPIs were computed from numeric columns, and "
            "anomalies were identified using IQR and Z-score methods."
        ),
        "key_actions": [
            "Review the detected anomalies for data quality issues.",
            "Monitor the top KPIs for period-over-period changes.",
            "Drill down into trend charts for deeper insight.",
        ],
    }


# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------

def run(
    df: pd.DataFrame,
    schema_context: str,
    kpis: list,
    anomalies: list,
) -> Dict:
    """Generate an executive summary of the dataset.

    Parameters
    ----------
    df : pd.DataFrame
        The source data.
    schema_context : str
        Textual description of the dataset schema.
    kpis : list
        KPI dicts produced by kpi_agent.
    anomalies : list
        Anomaly dicts produced by anomaly_agent.

    Returns
    -------
    Dict
        Keys: summary (Markdown str), explanation (str), key_actions (List[str]).
    """
    logger.info(
        "executive_summary_agent.run — %d KPIs, %d anomalies",
        len(kpis),
        len(anomalies),
    )

    template = _load_prompt_template()
    prompt_text = template.format(
        schema_context=schema_context,
        kpis_text=_format_kpis(kpis),
        anomalies_text=_format_anomalies(anomalies),
        row_count=len(df),
        col_count=len(df.columns),
    )

    messages = [
        {
            "role": "system",
            "content": (
                "You are a senior business intelligence analyst. "
                "Return only valid JSON."
            ),
        },
        {"role": "user", "content": prompt_text},
    ]

    try:
        response = chat(messages, temperature=0.3, max_tokens=2000, expect_json=True)
        raw = response if isinstance(response, str) else json.dumps(response)
        result = _parse_response(raw)
        logger.info("executive_summary_agent.run — summary generated via LLM")
        return result
    except Exception:
        logger.error("LLM executive summary failed — using fallback", exc_info=True)
        return _fallback_summary(df, kpis, anomalies)
