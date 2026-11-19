"""
Anomaly Detection Agent
========================
Detects statistical anomalies in a DataFrame using IQR and Z-score methods.
Pure heuristic — no LLM calls.
"""

from typing import Any, Dict, List

import logging
import math

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)

MAX_ANOMALIES = 10


def _iqr_outliers(series: pd.Series) -> pd.Series:
    """Return a boolean mask of rows that are IQR outliers."""
    q1 = series.quantile(0.25)
    q3 = series.quantile(0.75)
    iqr = q3 - q1
    lower = q1 - 1.5 * iqr
    upper = q3 + 1.5 * iqr
    return (series < lower) | (series > upper)


def _zscore_outliers(series: pd.Series, threshold: float = 3.0) -> pd.Series:
    """Return a boolean mask of rows where |Z-score| > threshold."""
    mean = series.mean()
    std = series.std()
    if std == 0 or np.isnan(std):
        return pd.Series(False, index=series.index)
    z = ((series - mean) / std).abs()
    return z > threshold


def _severity(z_abs: float) -> str:
    """Map absolute Z-score to severity label."""
    if z_abs > 5:
        return "high"
    if z_abs > 3.5:
        return "medium"
    return "low"


def _safe_value(val: Any) -> Any:
    """Make a value JSON-safe (handle numpy types)."""
    if isinstance(val, (np.integer,)):
        return int(val)
    if isinstance(val, (np.floating,)):
        v = float(val)
        if math.isnan(v) or math.isinf(v):
            return str(v)
        return round(v, 4)
    return val


# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------

def run(df: pd.DataFrame) -> List[Dict]:
    """Detect statistical anomalies across all numeric columns.

    Parameters
    ----------
    df : pd.DataFrame
        The source data.

    Returns
    -------
    List[Dict]
        Up to 10 anomaly records, each with keys: column, description,
        severity, value, expected_range, row_count.
    """
    logger.info("anomaly_agent.run — scanning %d rows × %d cols", len(df), len(df.columns))

    numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    if not numeric_cols:
        logger.warning("No numeric columns — returning empty anomaly list")
        return []

    anomalies: List[Dict] = []

    for col in numeric_cols:
        series = df[col].dropna()
        if series.empty or len(series) < 5:
            continue

        # Combine IQR + Z-score for robust detection
        iqr_mask = _iqr_outliers(series)
        z_mask = _zscore_outliers(series)
        combined = iqr_mask | z_mask
        outlier_rows = series[combined]

        if outlier_rows.empty:
            continue

        # Statistics for the expected range
        q1 = float(series.quantile(0.25))
        q3 = float(series.quantile(0.75))
        iqr = q3 - q1
        lower_bound = round(q1 - 1.5 * iqr, 4)
        upper_bound = round(q3 + 1.5 * iqr, 4)

        mean = float(series.mean())
        std = float(series.std())

        # Pick the most extreme outlier as the representative value
        deviations = (outlier_rows - mean).abs()
        worst_idx = deviations.idxmax()
        worst_val = series.loc[worst_idx]
        z_abs = abs((float(worst_val) - mean) / std) if std > 0 else 0.0

        anomalies.append(
            {
                "column": col,
                "description": (
                    f"{len(outlier_rows)} outlier(s) detected in '{col}'. "
                    f"Most extreme value: {_safe_value(worst_val)} "
                    f"(Z-score ≈ {z_abs:.1f})."
                ),
                "severity": _severity(z_abs),
                "value": _safe_value(worst_val),
                "expected_range": f"[{lower_bound}, {upper_bound}]",
                "row_count": int(len(outlier_rows)),
            }
        )

    # Sort by severity (high first), then by row_count desc
    severity_order = {"high": 0, "medium": 1, "low": 2}
    anomalies.sort(key=lambda a: (severity_order.get(a["severity"], 3), -a["row_count"]))

    result = anomalies[:MAX_ANOMALIES]
    logger.info("anomaly_agent.run — returning %d anomalies", len(result))
    return result
