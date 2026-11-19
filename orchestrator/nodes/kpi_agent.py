"""
KPI Discovery Agent
====================
Discovers key performance indicators from a DataFrame using pure heuristic
analysis.  No LLM calls are made — statistics are computed directly from the
numeric columns, prioritising revenue / sales / profit / count metrics.
"""

from typing import Dict, List, Optional, Tuple

import logging
import math
import re

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Column-importance heuristics
# ---------------------------------------------------------------------------
_PRIORITY_PATTERNS: List[Tuple[re.Pattern, int]] = [
    (re.compile(r"revenue|turnover|gross", re.I), 100),
    (re.compile(r"sales|sold", re.I), 90),
    (re.compile(r"profit|margin|earning", re.I), 85),
    (re.compile(r"cost|expense|spend", re.I), 75),
    (re.compile(r"count|quantity|qty|num|number", re.I), 70),
    (re.compile(r"total|amount|value", re.I), 65),
    (re.compile(r"price|rate|avg|average", re.I), 60),
]

MAX_KPIS = 8
SPARKLINE_BUCKETS = 10


def _priority_score(col_name: str) -> int:
    """Return a priority score for a column name based on keyword matching."""
    for pattern, score in _PRIORITY_PATTERNS:
        if pattern.search(col_name):
            return score
    return 0


def _format_number(value: float) -> str:
    """Human-readable number formatting (e.g. 1.2M, 3.5K)."""
    if value is None or math.isnan(value) or math.isinf(value):
        return "N/A"
    abs_val = abs(value)
    if abs_val >= 1_000_000_000:
        return f"{value / 1_000_000_000:,.2f}B"
    if abs_val >= 1_000_000:
        return f"{value / 1_000_000:,.2f}M"
    if abs_val >= 1_000:
        return f"{value / 1_000:,.2f}K"
    if abs_val == int(abs_val):
        return f"{int(value):,}"
    return f"{value:,.2f}"


def _compute_sparkline(series: pd.Series, buckets: int = SPARKLINE_BUCKETS) -> List[float]:
    """Divide the series into *buckets* equal-sized windows and return the
    mean of each window — a tiny trend line suitable for sparkline rendering."""
    clean = series.dropna().reset_index(drop=True)
    if len(clean) < 2:
        return []
    chunk_size = max(1, len(clean) // buckets)
    means: List[float] = []
    for i in range(0, len(clean), chunk_size):
        window = clean.iloc[i : i + chunk_size]
        means.append(round(float(window.mean()), 4))
    return means[:buckets]


def _detect_date_column(df: pd.DataFrame) -> Optional[str]:
    """Return the name of the best datetime column, or None."""
    for col in df.columns:
        if pd.api.types.is_datetime64_any_dtype(df[col]):
            return col
    # Try to parse object columns that look like dates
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


def _period_change(
    df: pd.DataFrame, date_col: str, value_col: str
) -> Tuple[str, float, List[float]]:
    """Compute period-over-period change and return (trend, change_pct, sparkline).

    Groups by month and compares the last two complete periods.
    """
    tmp = df[[date_col, value_col]].dropna()
    if tmp.empty:
        return "flat", 0.0, []

    dates = pd.to_datetime(tmp[date_col], errors="coerce")
    tmp = tmp.assign(__dt=dates).dropna(subset=["__dt"])
    if tmp.empty:
        return "flat", 0.0, []

    grouped = tmp.set_index("__dt").resample("M")[value_col].sum().dropna()
    sparkline = [round(float(v), 4) for v in grouped.values[-SPARKLINE_BUCKETS:]]

    if len(grouped) < 2:
        return "flat", 0.0, sparkline

    prev, curr = float(grouped.iloc[-2]), float(grouped.iloc[-1])
    if prev == 0:
        return ("up" if curr > 0 else "flat"), 0.0, sparkline

    change_pct = round(((curr - prev) / abs(prev)) * 100, 2)
    if change_pct > 1:
        trend = "up"
    elif change_pct < -1:
        trend = "down"
    else:
        trend = "flat"
    return trend, change_pct, sparkline


# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------

def run(df: pd.DataFrame, schema_context: str) -> List[Dict]:
    """Discover up to 8 KPIs from *df*.

    Parameters
    ----------
    df : pd.DataFrame
        The source data.
    schema_context : str
        A textual description of the schema (unused in heuristic mode but
        kept for interface consistency).

    Returns
    -------
    List[Dict]
        Each dict has keys: label, value, formatted, trend, change, change_pct,
        sparkline.
    """
    logger.info("kpi_agent.run — analysing %d rows × %d cols", len(df), len(df.columns))

    numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    if not numeric_cols:
        logger.warning("No numeric columns found — returning empty KPI list")
        return []

    # Sort columns by priority (keyword match) then by coefficient of variation
    scored: List[Tuple[str, int, float]] = []
    for col in numeric_cols:
        prio = _priority_score(col)
        std = float(df[col].std(skipna=True) or 0)
        mean_val = float(df[col].mean(skipna=True) or 0)
        cv = abs(std / mean_val) if mean_val != 0 else 0.0
        scored.append((col, prio, cv))

    # Primary sort by priority desc, secondary by CV desc
    scored.sort(key=lambda t: (t[1], t[2]), reverse=True)
    top_cols = [s[0] for s in scored[:MAX_KPIS]]

    date_col = _detect_date_column(df)

    kpis: List[Dict] = []
    for col in top_cols:
        series = df[col].dropna()
        if series.empty:
            continue

        total = float(series.sum())
        mean = float(series.mean())

        # Choose representative value: sum for count-like, mean otherwise
        if _priority_score(col) >= 70 or "count" in col.lower() or "total" in col.lower():
            value = total
        else:
            value = mean

        # Trend / change
        trend = "flat"
        change_pct = 0.0
        sparkline: List[float] = _compute_sparkline(series)

        if date_col is not None:
            try:
                trend, change_pct, period_sparkline = _period_change(df, date_col, col)
                if period_sparkline:
                    sparkline = period_sparkline
            except Exception:
                logger.debug("Period change failed for %s", col, exc_info=True)

        change_str = f"{'+' if change_pct >= 0 else ''}{change_pct}%"

        kpis.append(
            {
                "label": col.replace("_", " ").title(),
                "value": round(value, 4),
                "formatted": _format_number(value),
                "trend": trend,
                "change": change_str,
                "change_pct": change_pct,
                "sparkline": sparkline,
            }
        )

    logger.info("kpi_agent.run — returning %d KPIs", len(kpis))
    return kpis
