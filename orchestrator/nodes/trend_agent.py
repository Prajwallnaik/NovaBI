"""
Trend Detection Agent
======================
Identifies temporal trends in a DataFrame, then uses the LLM to generate
Plotly chart code for the top 3 trends.  Falls back to heuristic chart
generation if the LLM call fails.
"""

from typing import Dict, List, Optional

import json
import logging
import os
import re
import textwrap

import numpy as np
import pandas as pd
import plotly.graph_objects as go

from llm.nvidia_client import chat

logger = logging.getLogger(__name__)

MAX_TRENDS = 3
_PROMPT_PATH = os.path.join(os.path.dirname(__file__), "..", "..", "prompts", "trend_prompt.md")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _find_date_column(df: pd.DataFrame) -> Optional[str]:
    """Return the name of the best datetime column, or None."""
    for col in df.columns:
        if pd.api.types.is_datetime64_any_dtype(df[col]):
            return col
    for col in df.select_dtypes(include=["object"]).columns:
        sample = df[col].dropna().head(20)
        if sample.empty:
            continue
        try:
            pd.to_datetime(sample, infer_datetime_format=True)
            return col
        except (ValueError, TypeError):
            continue
    return None


def _rank_columns(grouped: pd.DataFrame) -> List[str]:
    """Rank numeric columns by absolute slope magnitude (most dynamic first)."""
    scores: List[tuple] = []
    for col in grouped.columns:
        series = grouped[col].dropna()
        if len(series) < 2:
            continue
        x = np.arange(len(series), dtype=float)
        try:
            slope = np.polyfit(x, series.values.astype(float), 1)[0]
        except Exception:
            slope = 0.0
        scores.append((col, abs(slope)))
    scores.sort(key=lambda t: t[1], reverse=True)
    return [s[0] for s in scores]


def _load_prompt_template() -> str:
    """Load the trend prompt template from disk."""
    try:
        with open(_PROMPT_PATH, "r", encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        logger.warning("Prompt template not found at %s — using inline fallback", _PROMPT_PATH)
        return textwrap.dedent("""\
            You are a data-visualisation expert. Given the following time-series
            summary, generate Python code that creates a Plotly `go.Figure` and
            stores it in a variable called `fig`.

            Columns (top trends): {columns}
            Date column: {date_col}
            Sample data (first 5 rows of grouped DataFrame):
            {sample_data}
            Schema context: {schema_context}

            Requirements:
            - Use `plotly.graph_objects` only (imported as `go`).
            - Create ONE figure with one trace per trend column.
            - Use the `template="plotly_white"` layout.
            - Output ONLY the Python code, no explanation.
        """)


def _build_llm_prompt(
    columns: List[str],
    date_col: str,
    sample_data: str,
    schema_context: str,
) -> str:
    """Fill placeholders in the prompt template."""
    template = _load_prompt_template()
    return template.format(
        columns=", ".join(columns),
        date_col=date_col,
        sample_data=sample_data,
        schema_context=schema_context,
    )


def _exec_plotly_code(code: str, grouped: pd.DataFrame, date_col: str) -> Optional[Dict]:
    """Execute LLM-generated Plotly code in a sandboxed namespace."""
    # Strip markdown fences if present
    code = re.sub(r"^```(?:python)?\s*", "", code, flags=re.MULTILINE)
    code = re.sub(r"```\s*$", "", code, flags=re.MULTILINE)

    namespace = {
        "go": go,
        "np": np,
        "pd": pd,
        "df": grouped.reset_index(),
        "grouped": grouped,
        "date_col": date_col,
    }
    try:
        exec(code, namespace)  # noqa: S102
        fig = namespace.get("fig")
        if fig is None:
            logger.warning("LLM code did not produce a 'fig' variable")
            return None
        if isinstance(fig, go.Figure):
            return json.loads(fig.to_json())
        return None
    except Exception:
        logger.error("Failed to execute LLM-generated Plotly code", exc_info=True)
        return None


def _fallback_chart(
    grouped: pd.DataFrame,
    columns: List[str],
    date_col: str,
) -> Dict:
    """Build a simple multi-line Plotly chart without the LLM."""
    fig = go.Figure()
    dates = grouped.index.astype(str).tolist()
    colors = ["#3B82F6", "#10B981", "#F59E0B", "#EF4444", "#8B5CF6"]
    for i, col in enumerate(columns):
        fig.add_trace(
            go.Scatter(
                x=dates,
                y=grouped[col].tolist(),
                mode="lines+markers",
                name=col,
                line=dict(color=colors[i % len(colors)], width=2),
            )
        )
    fig.update_layout(
        title="Top Trends Over Time",
        xaxis_title=date_col,
        yaxis_title="Value",
        template="plotly_white",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        margin=dict(l=50, r=30, t=60, b=40),
    )
    return json.loads(fig.to_json())


# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------

def run(df: pd.DataFrame, schema_context: str) -> List[Dict]:
    """Detect temporal trends and return Plotly figure dicts.

    Parameters
    ----------
    df : pd.DataFrame
        The source data.
    schema_context : str
        Textual description of the dataset schema.

    Returns
    -------
    List[Dict]
        Each dict has keys: title, type ("plotly"), category ("trend"),
        data (Plotly figure dict).
    """
    logger.info("trend_agent.run — analysing %d rows × %d cols", len(df), len(df.columns))

    date_col = _find_date_column(df)
    if date_col is None:
        logger.warning("No datetime column found — skipping trend analysis")
        return []

    # Ensure datetime type
    df = df.copy()
    df[date_col] = pd.to_datetime(df[date_col], errors="coerce")
    df = df.dropna(subset=[date_col]).sort_values(date_col)

    numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    if not numeric_cols:
        logger.warning("No numeric columns — skipping trend analysis")
        return []

    # Group by month
    df_indexed = df.set_index(date_col)
    try:
        grouped = df_indexed[numeric_cols].resample("M").sum().dropna(how="all")
    except Exception:
        logger.error("Resampling failed", exc_info=True)
        return []

    if len(grouped) < 2:
        logger.warning("Not enough time periods for trend analysis")
        return []

    top_cols = _rank_columns(grouped)[:MAX_TRENDS]
    if not top_cols:
        return []

    # --- Try LLM-generated chart ---
    sample_data = grouped[top_cols].head(5).to_string()
    prompt_text = _build_llm_prompt(top_cols, date_col, sample_data, schema_context)

    fig_dict = None
    try:
        messages = [
            {"role": "system", "content": "You are a Plotly chart code generator. Output only Python code."},
            {"role": "user", "content": prompt_text},
        ]
        response = chat(messages, temperature=0.2, max_tokens=1500, expect_json=False)
        code = response if isinstance(response, str) else str(response)
        fig_dict = _exec_plotly_code(code, grouped[top_cols], date_col)
    except Exception:
        logger.warning("LLM trend chart generation failed — falling back to heuristic", exc_info=True)

    if fig_dict is None:
        fig_dict = _fallback_chart(grouped, top_cols, date_col)

    result = [
        {
            "title": "Top Trends Over Time",
            "type": "plotly",
            "category": "trend",
            "data": fig_dict,
        }
    ]

    logger.info("trend_agent.run — returning %d trend chart(s)", len(result))
    return result
