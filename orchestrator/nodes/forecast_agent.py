"""
Forecast Agent
===============
Simple time-series forecasting using linear trend projection with numpy.
Generates Plotly figure dicts containing historical data and a dashed
forecast line projected 3-6 periods ahead.
"""

from typing import Dict, List, Optional, Tuple

import json
import logging

import numpy as np
import pandas as pd
import plotly.graph_objects as go

logger = logging.getLogger(__name__)

FORECAST_PERIODS = 6
MAX_FORECASTS = 5


def _find_date_column(df: pd.DataFrame) -> Optional[str]:
    """Return the best datetime column name or None."""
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


def _infer_freq(dates: pd.DatetimeIndex) -> Tuple[str, str]:
    """Infer whether data is monthly, weekly, or daily and return
    (pandas offset alias, human label)."""
    if len(dates) < 2:
        return "M", "month"
    median_delta = pd.Series(dates).diff().dropna().median()
    days = median_delta.days if hasattr(median_delta, "days") else 30
    if days >= 25:
        return "M", "month"
    if days >= 5:
        return "W", "week"
    return "D", "day"


def _linear_forecast(
    dates: pd.DatetimeIndex,
    values: np.ndarray,
    periods: int,
    freq: str,
) -> Tuple[pd.DatetimeIndex, np.ndarray, np.poly1d]:
    """Fit a linear trend and project forward *periods* steps."""
    # Convert dates to ordinal for regression
    ordinals = np.array([d.toordinal() for d in dates])
    coeffs = np.polyfit(ordinals, values, deg=1)
    trend = np.poly1d(coeffs)

    # Generate future dates
    last_date = dates[-1]
    future_dates = pd.date_range(start=last_date, periods=periods + 1, freq=freq)[1:]
    future_ordinals = np.array([d.toordinal() for d in future_dates])
    future_values = trend(future_ordinals)

    return future_dates, future_values, trend


def _build_plotly_figure(
    col_name: str,
    hist_dates: pd.DatetimeIndex,
    hist_values: np.ndarray,
    fore_dates: pd.DatetimeIndex,
    fore_values: np.ndarray,
    freq_label: str,
) -> Dict:
    """Build a Plotly figure dict with historical + forecast lines."""
    fig = go.Figure()

    # Historical line
    fig.add_trace(
        go.Scatter(
            x=hist_dates.strftime("%Y-%m-%d").tolist(),
            y=hist_values.tolist(),
            mode="lines+markers",
            name="Historical",
            line=dict(color="#3B82F6", width=2),
        )
    )

    # Forecast line (dashed)
    fig.add_trace(
        go.Scatter(
            x=fore_dates.strftime("%Y-%m-%d").tolist(),
            y=[round(float(v), 2) for v in fore_values],
            mode="lines+markers",
            name="Forecast",
            line=dict(color="#F59E0B", width=2, dash="dash"),
            marker=dict(symbol="diamond"),
        )
    )

    fig.update_layout(
        title=f"{col_name} — {FORECAST_PERIODS}-{freq_label} Forecast",
        xaxis_title="Date",
        yaxis_title=col_name,
        template="plotly_white",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        margin=dict(l=50, r=30, t=60, b=40),
    )

    return json.loads(fig.to_json())


# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------

def run(df: pd.DataFrame, schema_context: str) -> List[Dict]:
    """Generate linear-trend forecasts for datetime + numeric column pairs.

    Parameters
    ----------
    df : pd.DataFrame
        The source data.
    schema_context : str
        Textual schema description (kept for interface consistency).

    Returns
    -------
    List[Dict]
        Each dict has keys: title, type ("plotly"), category ("forecast"),
        data (Plotly figure dict).
    """
    logger.info("forecast_agent.run — analysing %d rows × %d cols", len(df), len(df.columns))

    date_col = _find_date_column(df)
    if date_col is None:
        logger.warning("No datetime column found — skipping forecast")
        return []

    # Ensure the column is proper datetime
    try:
        df = df.copy()
        df[date_col] = pd.to_datetime(df[date_col], errors="coerce")
        df = df.dropna(subset=[date_col]).sort_values(date_col)
    except Exception:
        logger.error("Failed to parse date column '%s'", date_col, exc_info=True)
        return []

    numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    if not numeric_cols:
        logger.warning("No numeric columns — skipping forecast")
        return []

    freq_alias, freq_label = _infer_freq(pd.DatetimeIndex(df[date_col]))

    # Aggregate by period
    df_indexed = df.set_index(date_col)
    try:
        grouped = df_indexed[numeric_cols].resample(freq_alias).sum().dropna(how="all")
    except Exception:
        logger.error("Resampling failed", exc_info=True)
        return []

    if len(grouped) < 3:
        logger.warning("Not enough periods (%d) for forecasting", len(grouped))
        return []

    results: List[Dict] = []
    for col in numeric_cols[:MAX_FORECASTS]:
        series = grouped[col].dropna()
        if len(series) < 3:
            continue

        try:
            hist_dates = pd.DatetimeIndex(series.index)
            hist_values = series.values.astype(float)

            fore_dates, fore_values, _ = _linear_forecast(
                hist_dates, hist_values, FORECAST_PERIODS, freq_alias
            )

            fig_dict = _build_plotly_figure(
                col, hist_dates, hist_values, fore_dates, fore_values, freq_label
            )

            results.append(
                {
                    "title": f"{col} — {FORECAST_PERIODS}-{freq_label} Forecast",
                    "type": "plotly",
                    "category": "forecast",
                    "data": fig_dict,
                }
            )
        except Exception:
            logger.error("Forecast failed for column '%s'", col, exc_info=True)

    logger.info("forecast_agent.run — returning %d forecast charts", len(results))
    return results
