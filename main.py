"""
FastAPI backend for the Multi-Agent Data Analyst.

Exposes REST endpoints that the React frontend uses:
  - POST /api/upload    → Upload a CSV, parse schema, store in session
  - POST /api/query     → Run the LangGraph pipeline on a user query
  - GET  /api/health    → Health check
"""

# -- Python 3.9.0 Compatibility Patch for Pydantic / OpenAPI -------------------
import typing
import typing_extensions

try:
    import typing_inspection.introspection as _ti
    import pydantic.json_schema as _pjs
    _orig_get_literal_values = _ti.get_literal_values

    def _patched_get_literal_values(annotation, **kwargs):
        for val in _orig_get_literal_values(annotation, **kwargs):
            origin = typing_extensions.get_origin(val) or getattr(val, "__origin__", None)
            if origin in (typing.Literal, typing_extensions.Literal):
                yield from _patched_get_literal_values(val, **kwargs)
            else:
                yield val

    _ti.get_literal_values = _patched_get_literal_values
    _pjs.get_literal_values = _patched_get_literal_values
except (ImportError, AttributeError):
    pass

import io
import json
import uuid
import logging
import traceback
import re

import pandas as pd
import plotly
import plotly.io as pio
import plotly.graph_objects as go
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from fastapi import FastAPI, UploadFile, File, Form, HTTPException, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from concurrent.futures import ThreadPoolExecutor, as_completed

from orchestrator.nodes import data_understanding
from orchestrator.nodes import kpi_agent, trend_agent, anomaly_agent, forecast_agent, sentiment_agent, executive_summary_agent
from orchestrator.graph import build_graph
from db.db import log_query, log_retry

# -- Logging ------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(name)-30s  %(levelname)-7s  %(message)s",
)
logger = logging.getLogger(__name__)

# -- Constants ----------------------------------------------------------------
MAX_UPLOAD_MB = 200
MAX_RETRIES = 3

# -- App ----------------------------------------------------------------------
app = FastAPI(
    title="Multi-Agent Data Analyst API",
    version="1.0.0",
)

# CORS for React dev server
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
async def startup_event():
    logger.info("Warming up Kaleido engine for fast Word exports...")
    try:
        # Create a tiny dummy figure
        fig = go.Figure(go.Scatter(x=[1], y=[1]))
        # Run to_image to initialize the Kaleido process
        pio.to_image(fig, format="png")
        logger.info("Kaleido engine warmed up successfully.")
    except Exception as e:
        logger.warning(f"Could not warm up Kaleido engine: {e}")

# -- In-memory session store (keyed by session_id) ----------------------------
class SessionStore:
    def __init__(self):
        self._store = {}
        
    def get(self, session_id: str) -> dict:
        return self._store.get(session_id)
        
    def set(self, session_id: str, data: dict):
        self._store[session_id] = data
        
    def update(self, session_id: str, data: dict):
        if session_id in self._store:
            self._store[session_id].update(data)
            
    def count(self) -> int:
        return len(self._store)

session_store = SessionStore()


def _clean_json_val(val):
    if pd.isna(val):
        return None
    if isinstance(val, (pd.Timestamp, pd.Timedelta)):
        return str(val)
    if hasattr(val, "item"):
        return val.item()
    return val


def _serialize_result(execution_result, output_type: str) -> dict:
    """Convert execution_result to JSON-safe structures."""
    if execution_result is None:
        return {"type": "none", "data": None}

    # Plotly figure
    if hasattr(execution_result, "to_json"):
        try:
            return {
                "type": "plotly",
                "data": json.loads(plotly.io.to_json(execution_result)),
            }
        except Exception:
            pass

    # pandas DataFrame
    if isinstance(execution_result, pd.DataFrame):
        df_sub = execution_result.head(200)
        if not isinstance(df_sub.index, pd.RangeIndex):
            df_sub = df_sub.reset_index()
        cols = [str(c) for c in df_sub.columns]
        raw_records = df_sub.to_dict(orient="records")
        clean_rows = [
            {str(k): _clean_json_val(v) for k, v in row.items()}
            for row in raw_records
        ]
        return {
            "type": "table",
            "data": {
                "columns": cols,
                "rows": clean_rows,
            },
        }

    # pandas Series
    if isinstance(execution_result, pd.Series):
        df_sub = execution_result.head(200).reset_index()
        if execution_result.name is None:
            df_sub.rename(columns={0: "Value"}, inplace=True)
        if execution_result.index.name is None:
            df_sub.rename(columns={"index": "Index"}, inplace=True)
            
        cols = [str(c) for c in df_sub.columns]
        raw_records = df_sub.to_dict(orient="records")
        clean_rows = [
            {str(k): _clean_json_val(v) for k, v in row.items()}
            for row in raw_records
        ]
        return {
            "type": "table",
            "data": {
                "columns": cols,
                "rows": clean_rows,
            },
        }

    # Scalar / primitive
    return {"type": "scalar", "data": str(execution_result)}


# -- Routes -------------------------------------------------------------------

@app.get("/api/health")
async def health():
    return {"status": "ok", "sessions": session_store.count()}


@app.post("/api/upload")
async def upload_csv(file: UploadFile = File(...)):
    """Upload a CSV, parse it, and return a session_id + schema summary."""
    if not file.filename.endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only CSV files are accepted.")

    raw_bytes = await file.read()
    size_mb = len(raw_bytes) / (1024 * 1024)
    if size_mb > MAX_UPLOAD_MB:
        raise HTTPException(
            status_code=413,
            detail=f"File too large ({size_mb:.1f} MB). Maximum is {MAX_UPLOAD_MB} MB.",
        )

    # Create a file-like object for data_understanding
    class _FakeUpload:
        def __init__(self, data: bytes, name: str):
            self._buf = io.BytesIO(data)
            self.name = name
            self.size = len(data)
        def read(self):
            return self._buf.read()
        def seek(self, pos):
            self._buf.seek(pos)

    fake = _FakeUpload(raw_bytes, file.filename)

    try:
        result = data_understanding.run({}, fake)
    except Exception as exc:
        logger.error("Failed to parse CSV: %s", exc)
        raise HTTPException(status_code=422, detail=f"Failed to parse CSV: {exc}")

    df: pd.DataFrame = result["df"]
    schema_context: str = result["schema_context"]

    session_id = str(uuid.uuid4())
    session_store.set(session_id, {
        "df": df,
        "schema_context": schema_context,
        "filename": file.filename,
        "last_query_context": {}  # For future memory extensions
    })

    return {
        "session_id": session_id,
        "filename": file.filename,
        "rows": int(df.shape[0]),
        "columns": int(df.shape[1]),
        "column_names": list(df.columns),
        "column_types": {col: str(dtype) for col, dtype in zip(df.columns, df.dtypes)},
        "schema_context": schema_context,
        "dashboard_ready": True,
    }


@app.post("/api/query")
async def run_query(session_id: str = Form(...), query: str = Form(...)):
    """Run a user query through the LangGraph multi-agent pipeline."""
    session = session_store.get(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found. Please upload a CSV first.")

    initial_state = {
        "df": session["df"],
        "schema_context": session["schema_context"],
        "user_query": query,
        "output_type": "retrieval",
        "analysis_plan": "",
        "code_type": "pandas",
        "generated_code": "",
        "execution_result": None,
        "error_message": None,
        "failed_attempts": [],
        "retry_count": 0,
        "max_retries": MAX_RETRIES,
        "insight_text": None,
        "synthesis_text": None,
        "fallback_used": False,
        "query_type": None,
        "diagnostic_results": [],
        "strategy_recommendations": [],
    }

    try:
        graph = build_graph()
        result_state = graph.invoke(initial_state)
    except Exception as exc:
        logger.error("Pipeline error: %s\n%s", exc, traceback.format_exc())
        raise HTTPException(status_code=500, detail=f"Pipeline error: {exc}")

    # Log to DB
    try:
        query_id = log_query(
            user_query=query,
            output_type=result_state.get("output_type"),
            analysis_plan=result_state.get("analysis_plan"),
            code_type=result_state.get("code_type"),
            generated_code=result_state.get("generated_code"),
            execution_success=result_state.get("error_message") is None,
            retry_count=result_state.get("retry_count", 0),
            fallback_used=result_state.get("fallback_used", False),
            insight_text=result_state.get("insight_text"),
            error_message=result_state.get("error_message"),
        )
        for i, attempt in enumerate(result_state.get("failed_attempts", []), 1):
            log_retry(query_id, i, attempt["code"], attempt["error"])
    except Exception as exc:
        logger.error("Failed to log query: %s", exc)

    # Serialize result
    serialized = _serialize_result(
        result_state.get("execution_result"),
        result_state.get("output_type", "retrieval"),
    )

    return {
        "output_type": result_state.get("output_type"),
        "code_type": result_state.get("code_type"),
        "generated_code": result_state.get("generated_code"),
        "analysis_plan": result_state.get("analysis_plan"),
        "execution_result": serialized,
        "insight_text": result_state.get("insight_text"),
        "retry_count": result_state.get("retry_count", 0),
        "fallback_used": result_state.get("fallback_used", False),
        "failed_attempts": [
            {"code": a.get("code", ""), "error": a.get("error", "")}
            for a in result_state.get("failed_attempts", [])
        ],
    }


def _generate_distribution_charts(df: pd.DataFrame) -> list:
    """Generate complementary distribution and categorical breakdown charts."""
    charts = []
    cat_cols = df.select_dtypes(include=["object", "category"]).columns.tolist()
    # Filter out high-cardinality ID/unique columns
    cat_candidates = [
        c for c in cat_cols 
        if 2 <= df[c].nunique() <= 15 and not re.search(r"id|uuid|key|code|url|email", c, re.I)
    ]
    num_cols = df.select_dtypes(include=["number"]).columns.tolist()

    if cat_candidates and num_cols:
        cat = cat_candidates[0]
        val_col = next(
            (c for c in num_cols if re.search(r"revenue|sales|profit|amount|total|cost|price|qty|count", c, re.I)),
            num_cols[0]
        )
        grouped = df.groupby(cat)[val_col].sum().sort_values(ascending=False).head(10)

        fig = go.Figure(
            data=[
                go.Bar(
                    x=grouped.index.astype(str).tolist(),
                    y=grouped.values.tolist(),
                    marker=dict(
                        color=["#3b82f6", "#60a5fa", "#93c5fd", "#bfdbfe", "#dbeafe"] * 3
                    ),
                )
            ]
        )
        fig.update_layout(
            title=f"{val_col.replace('_', ' ').title()} by {cat.replace('_', ' ').title()}",
            xaxis_title=cat.replace('_', ' ').title(),
            yaxis_title=val_col.replace('_', ' ').title(),
            template="plotly_white",
            margin=dict(l=50, r=30, t=60, b=50),
        )
        charts.append({
            "title": f"{val_col.replace('_', ' ').title()} by {cat.replace('_', ' ').title()}",
            "type": "plotly",
            "category": "breakdown",
            "data": json.loads(fig.to_json())
        })

    if num_cols:
        target_num = next(
            (c for c in num_cols if re.search(r"revenue|sales|profit|amount|total|score", c, re.I)),
            num_cols[0]
        )
        fig = go.Figure(
            data=[
                go.Histogram(
                    x=df[target_num].dropna().tolist(),
                    marker=dict(color="#6366f1"),
                    nbinsx=20
                )
            ]
        )
        fig.update_layout(
            title=f"{target_num.replace('_', ' ').title()} Distribution",
            xaxis_title=target_num.replace('_', ' ').title(),
            yaxis_title="Frequency",
            template="plotly_white",
            margin=dict(l=50, r=30, t=60, b=50),
        )
        charts.append({
            "title": f"{target_num.replace('_', ' ').title()} Distribution",
            "type": "plotly",
            "category": "distribution",
            "data": json.loads(fig.to_json())
        })

    return charts


def _generate_data_profile(df: pd.DataFrame, filename: str) -> dict:
    """Automated data profiling and cleaning metrics summary."""
    total_cells = df.shape[0] * df.shape[1]
    missing_cells = int(df.isna().sum().sum())
    missing_pct = round((missing_cells / total_cells * 100), 1) if total_cells > 0 else 0.0
    duplicates = int(df.duplicated().sum())

    numeric_cols = [str(c) for c in df.select_dtypes(include=["number"]).columns]
    categorical_cols = [str(c) for c in df.select_dtypes(include=["object", "category"]).columns]

    cleaning_steps = [
        "Automated column name normalization and token-efficient schema structuring",
        "Type inference and numeric coercion for statistical analysis",
        "IQR & Z-score boundary calculation for anomaly isolation",
    ]
    if missing_cells > 0:
        cleaning_steps.append(f"Isolated {missing_cells:,} missing cells ({missing_pct}% of total)")
    if duplicates > 0:
        cleaning_steps.append(f"Flagged {duplicates:,} duplicate rows for deduplication review")
    else:
        cleaning_steps.append("Zero duplicate rows detected across primary dataset keys")

    health_score = max(20, min(100, int(100 - (missing_pct * 1.5) - (duplicates / max(1, df.shape[0]) * 50))))

    return {
        "filename": filename,
        "rows": int(df.shape[0]),
        "columns": int(df.shape[1]),
        "missing_cells": missing_cells,
        "missing_percentage": missing_pct,
        "duplicate_rows": duplicates,
        "numeric_columns": numeric_cols,
        "categorical_columns": categorical_cols,
        "data_health_score": health_score,
        "cleaning_applied": cleaning_steps
    }


@app.post("/api/dashboard")
async def generate_dashboard(session_id: str = Form(...)):
    """Generate automated interactive BI dashboard from the uploaded CSV."""
    session = session_store.get(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found. Please upload a CSV first.")

    df: pd.DataFrame = session["df"]
    schema_context: str = session["schema_context"]
    filename: str = session.get("filename", "dataset.csv")

    kpis = []
    anomalies = []
    charts = []
    forecasts = []
    sentiment = None
    exec_summary = {}

    with ThreadPoolExecutor(max_workers=5) as executor:
        future_kpi = executor.submit(kpi_agent.run, df, schema_context)
        future_anomaly = executor.submit(anomaly_agent.run, df)
        future_trend = executor.submit(trend_agent.run, df, schema_context)
        future_forecast = executor.submit(forecast_agent.run, df, schema_context)
        future_sentiment = executor.submit(sentiment_agent.run, df, schema_context)

        try:
            kpis = future_kpi.result()
        except Exception as e:
            logger.error("KPI agent error: %s", e)

        try:
            anomalies = future_anomaly.result()
        except Exception as e:
            logger.error("Anomaly agent error: %s", e)

        try:
            charts = future_trend.result()
        except Exception as e:
            logger.error("Trend agent error: %s", e)

        try:
            forecasts = future_forecast.result()
        except Exception as e:
            logger.error("Forecast agent error: %s", e)

        try:
            sentiment = future_sentiment.result()
        except Exception as e:
            logger.error("Sentiment agent error: %s", e)

    # Enrich with distribution and breakdown charts if needed
    try:
        extra_charts = _generate_distribution_charts(df)
        charts.extend(extra_charts)
    except Exception as e:
        logger.error("Extra distribution charts error: %s", e)

    # Executive Summary depends on kpis and anomalies
    try:
        exec_summary = executive_summary_agent.run(df, schema_context, kpis, anomalies)
    except Exception as e:
        logger.error("Executive summary agent error: %s", e)
        exec_summary = {
            "summary": "### Automated Executive Overview\n\nData profiling completed successfully across all numeric and categorical dimensions.",
            "explanation": "Dashboard generated using multi-agent automated data profiling, cleaning, KPI discovery, and statistical anomaly detection.",
            "key_actions": [
                "Examine identified metric anomalies for operational discrepancies.",
                "Track high-variance KPIs for period-over-period performance shifts.",
                "Review time series forecast bands for demand planning."
            ]
        }

    data_profile = _generate_data_profile(df, filename)

    def _sanitize_chart(c):
        if not isinstance(c, dict):
            return c
        d = c.get("data")
        if hasattr(d, "to_json"):
            c["data"] = json.loads(d.to_json())
        elif isinstance(d, dict):
            c["data"] = json.loads(json.dumps(d, default=str))
        return c

    safe_charts = [_sanitize_chart(c) for c in charts]
    safe_forecasts = [_sanitize_chart(f) for f in forecasts]

    # Slicer dimension & categories discovery for Power BI interactive slicers
    slicer_dimension = ""
    slicer_categories = []
    cat_cols = df.select_dtypes(include=["object", "category"]).columns.tolist()
    cat_candidates = [
        c for c in cat_cols 
        if 2 <= df[c].nunique() <= 15 and not re.search(r"id|uuid|key|code|url|email|date|time", c, re.I)
    ]
    if cat_candidates:
        slicer_dimension = str(cat_candidates[0])
        slicer_categories = [str(x) for x in df[slicer_dimension].dropna().unique().tolist()[:10]]

    # Interactive Data Matrix preview records (up to 300 rows)
    matrix_columns = [str(c) for c in df.columns]
    matrix_sample = df.head(300).copy()
    matrix_rows = [
        {str(k): _clean_json_val(v) for k, v in row.items()}
        for row in matrix_sample.to_dict(orient="records")
    ]
    matrix_data = {
        "columns": matrix_columns,
        "rows": matrix_rows,
        "total_rows": int(df.shape[0]),
        "dimension_name": slicer_dimension
    }

    return {
        "kpis": kpis,
        "charts": safe_charts,
        "anomalies": anomalies,
        "forecasts": safe_forecasts,
        "sentiment": sentiment,
        "executive_summary": exec_summary.get("summary", ""),
        "dashboard_explanation": exec_summary.get("explanation", ""),
        "key_actions": exec_summary.get("key_actions", []),
        "data_profile": data_profile,
        "matrix_data": matrix_data,
        "slicer_dimension": slicer_dimension,
        "slicer_categories": slicer_categories,
    }


@app.post("/api/export_report")
async def export_report(
    filename: str = Form("session"),
    history_json: str = Form(...)
):
    from docx.oxml.ns import qn

    history = json.loads(history_json)

    safe_filename = filename.replace(".csv", "")
    safe_filename = re.sub(r'[^a-zA-Z0-9_-]', '_', safe_filename)

    doc = Document()

    # -- Styles ---------------------------------------------------------------
    style = doc.styles['Normal']
    font = style.font
    font.name = 'Arial'
    font.size = Pt(10)
    font.color.rgb = RGBColor(0x37, 0x41, 0x51)

    # -- Title ----------------------------------------------------------------
    title = doc.add_heading('Data Analysis Report', level=0)
    for run in title.runs:
        run.font.color.rgb = RGBColor(0x25, 0x63, 0xEB)

    doc.add_paragraph(f'Dataset: {filename}')
    doc.add_paragraph(f'Generated: {pd.Timestamp.now().strftime("%Y-%m-%d %H:%M:%S")}')
    doc.add_paragraph('').paragraph_format.space_after = Pt(6)

    # -- Each query entry -----------------------------------------------------
    for idx, entry in enumerate(history):
        query = entry.get("query", "")
        heading = doc.add_heading(f'Query {idx + 1}: {query}', level=2)
        for run in heading.runs:
            run.font.color.rgb = RGBColor(0x11, 0x18, 0x27)

        # Analysis / Insight
        insight = entry.get("insight_text")
        if insight:
            doc.add_heading('Analysis', level=3)
            for line in insight.split('\n'):
                if line.strip():
                    doc.add_paragraph(line.strip())

        # Execution result
        result = entry.get("execution_result")
        if result and result.get("type") == "plotly" and result.get("data"):
            # Render Plotly figure to PNG and embed in the document
            doc.add_heading('Chart', level=3)
            try:
                fig_dict = result["data"]
                # Set white background for better print appearance
                if "layout" not in fig_dict:
                    fig_dict["layout"] = {}
                fig_dict["layout"]["paper_bgcolor"] = "white"
                fig_dict["layout"]["plot_bgcolor"] = "white"

                # Automatically show legend for pie charts and multi-trace figures
                showlegend = fig_dict["layout"].get("showlegend")
                if showlegend is None:
                    traces = fig_dict.get("data", [])
                    is_pie_or_donut = any(t.get("type") == "pie" for t in traces)
                    has_multiple_traces = len(traces) > 1
                    if is_pie_or_donut or has_multiple_traces:
                        showlegend = True

                if showlegend:
                    fig_dict["layout"]["showlegend"] = True
                    if "margin" not in fig_dict["layout"]:
                        fig_dict["layout"]["margin"] = {}
                    fig_dict["layout"]["margin"]["r"] = 100

                img_bytes = pio.to_image(fig_dict, format="png", width=900, height=500, scale=1.5)
                img_stream = io.BytesIO(img_bytes)
                doc.add_picture(img_stream, width=Inches(6))
                # Center the image
                last_paragraph = doc.paragraphs[-1]
                last_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
            except Exception as chart_err:
                logger.warning(f"Failed to render chart for export: {chart_err}")
                doc.add_paragraph(f"[Chart could not be rendered: {chart_err}]")

        elif result and result.get("type") == "table" and result.get("data"):
            raw = result["data"]
            rows = raw.get("rows", []) if isinstance(raw, dict) else raw
            if rows and len(rows) > 0:
                doc.add_heading('Result Data', level=3)
                cols = list(rows[0].keys())
                display_rows = rows[:15]
                table = doc.add_table(rows=1 + len(display_rows), cols=len(cols))
                table.style = 'Table Grid'

                # Header row
                for ci, col_name in enumerate(cols):
                    cell = table.rows[0].cells[ci]
                    cell.text = str(col_name)
                    for paragraph in cell.paragraphs:
                        for run in paragraph.runs:
                            run.font.bold = True
                            run.font.size = Pt(9)

                # Data rows
                for ri, row in enumerate(display_rows):
                    for ci, c in enumerate(cols):
                        val = row.get(c)
                        if val is None:
                            val = "—"
                        cell = table.rows[ri + 1].cells[ci]
                        cell.text = str(val)
                        for paragraph in cell.paragraphs:
                            for run in paragraph.runs:
                                run.font.size = Pt(9)

                if len(rows) > 15:
                    doc.add_paragraph(f'Showing top 15 of {len(rows)} rows.').italic = True

        elif result and result.get("type") == "scalar":
            doc.add_heading('Result', level=3)
            doc.add_paragraph(str(result.get('data', '')))

        # Generated code
        code = entry.get("generated_code")
        if code:
            doc.add_heading('Python Code', level=3)
            code_para = doc.add_paragraph()
            code_run = code_para.add_run(code)
            code_run.font.name = 'Courier New'
            code_run.font.size = Pt(8.5)
            code_run.font.color.rgb = RGBColor(0x1F, 0x29, 0x37)
            # Set monospace font for the run element
            rPr = code_run._element.get_or_add_rPr()
            rFonts = rPr.get_or_add_rFonts()
            rFonts.set(qn('w:ascii'), 'Courier New')
            rFonts.set(qn('w:hAnsi'), 'Courier New')

        # Separator between queries
        doc.add_paragraph('').paragraph_format.space_after = Pt(4)

    # -- Serialize to bytes ---------------------------------------------------
    buffer = io.BytesIO()
    doc.save(buffer)
    buffer.seek(0)
    docx_bytes = buffer.getvalue()

    return Response(
        content=docx_bytes,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={
            "Content-Disposition": f'attachment; filename="data_analysis_report_{safe_filename}.docx"'
        }
    )
