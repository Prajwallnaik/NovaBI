# AI-Based Multi-Agent Business Intelligence (BI) Platform

<div align="center">

**Production-Grade AI-Powered BI Platform for Autonomous Data Profiling, Cleaning, KPI Discovery, and Interactive Dashboards**
*Orchestrated with LangGraph, powered by NVIDIA Nemotron / Llama, and secured via custom Python sandboxing execution engines.*

[![Python](https://img.shields.io/badge/Python-3.9%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-19-61DAFB?style=for-the-badge&logo=react&logoColor=black)](https://react.dev/)
[![uv](https://img.shields.io/badge/uv-Package_Manager-DE5FE9?style=for-the-badge&logo=python&logoColor=white)](https://astral.sh/uv)
[![LangGraph](https://img.shields.io/badge/LangGraph-Orchestration-1C3D5A?style=for-the-badge)](https://github.com/langchain-ai/langgraph)
[![Plotly](https://img.shields.io/badge/Plotly-Interactive_Visuals-3F4F75?style=for-the-badge&logo=plotly&logoColor=white)](https://plotly.com/)
[![SQLite](https://img.shields.io/badge/SQLite-Database-003B57?style=for-the-badge&logo=sqlite&logoColor=white)](https://sqlite.org/)

</div>

---

## Key Highlights

- **Automated Interactive BI Dashboards**: Turns raw uploaded CSV files directly into executive-ready interactive dashboards without manual configuration.
- **Multi-Agent Profiling & Cleaning**: Heuristic and LLM workflows automatically profile schemas, infer types, normalize columns, calculate health metrics, and isolate anomalies.
- **Automated KPI Discovery**: Automatically scores and extracts critical business metrics (revenue, margins, volume, order sizes) with sparklines and period-over-period trend analysis.
- **Advanced Predictive & Diagnostic Analytics**:
  - **Trend Analysis**: Discovers time-series velocity and multi-dimensional distribution patterns.
  - **Forecasting**: Deterministic linear and polynomial trend projections with future confidence horizons.
  - **Statistical Anomaly Detection**: Outlier identification utilizing Interquartile Range (IQR) and Z-score methods.
  - **Sentiment Analysis**: Qualitative sentiment scoring and thematic extraction on textual feedback columns.
- **Executive Summaries & Actionable Insights**: Synthesizes complex multi-agent execution findings into C-level summaries, dashboard architecture explanations, and prioritized business recommendations.
- **Conversational Deep-Dives**: Seamlessly transition from any dashboard metric or chart into conversational chat to ask deep-dive follow-up questions.

---

## Multi-Agent Architecture

The platform operates using specialized analytical agents coordinated via FastAPI and LangGraph:

| Agent / Engine | Implementation | Type | Responsibility |
|:---|:---|:---|:---|
| **Data Understanding** | `data_understanding.py` | Heuristic | Parses uploaded CSVs, calculates basic distributions and builds schema context. |
| **Data Profiler & Cleaning** | `main.py` (`_generate_data_profile`) | Heuristic | Identifies missing cells, duplicate records, type boundaries, and health scores. |
| **KPI Discovery Agent** | `kpi_agent.py` | Heuristic | Discovers key metrics, formats values, computes sparkline curves and period changes. |
| **Trend Analysis Agent** | `trend_agent.py` | Hybrid / LLM | Groups time-series dimensions and generates interactive Plotly visualizations. |
| **Forecasting Agent** | `forecast_agent.py` | Deterministic | Fits regression trendlines to project metrics 3-6 periods into the future. |
| **Anomaly Detection Agent** | `anomaly_agent.py` | Statistical | Identifies distribution outliers via IQR and absolute Z-scores (>3.0). |
| **Sentiment Analysis Agent** | `sentiment_agent.py` | LLM / Heuristic | Classifies sentiment distributions and surfaces qualitative voice-of-customer insights. |
| **Executive Summary Agent** | `executive_summary_agent.py` | LLM | Formulates C-level summaries, architecture explanations, and actionable next steps. |
| **Query Refiner & Router** | `query_refiner_agent.py`, `router_agent.py` | LLM | Interprets conversational queries and selects analytical plans for custom questions. |
| **Code Generator & Safe Exec** | `code_generator.py`, `safe_exec.py` | Sandboxed Python | Writes and safely executes deterministic pandas/SQL code inside virtual namespaces. |
| **Self-Healing Fixer** | `fixer_agent.py` | LLM | Automatically patches execution or syntax errors in an iterative compiler loop. |
| **Synthesis & Verifier** | `synthesis_agent.py`, `verifier_agent.py` | LLM | Cross-checks generated claims directly against execution outputs before rendering. |

---

## Technical Specifications

- **Backend:** FastAPI, Python 3.9 managed via `uv`, ThreadPool parallel execution
- **Frontend:** React 19, Vite, Tailwind CSS 4, Framer Motion, Lucide icons, Plotly.js
- **Orchestration Layer:** LangGraph State Machine & Multi-Agent Dispatcher
- **Inference Engines:** NVIDIA Build API (Nemotron and Llama models) with deterministic fallbacks
- **Execution Boundaries:** Virtual namespace Python `exec()`, `sqlite3` in-memory structures
- **Telemetry & Logging:** SQLite database logging queries, retry loops, and code generation traces

---

## Setup and Development

### Prerequisites
- Python 3.9+ with `uv` installed (`pip install uv` or `winget install astral-sh.uv`)
- Node.js 18+ and `npm`
- NVIDIA Build API key (optional — deterministic fallbacks provided)

### 1. Credentials Setup
Create a `.env` file in the root directory:
```env
NVIDIA_API_KEY=nvapi-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
```

### 2. Backend (FastAPI with uv)
Install dependencies and sync the virtual environment:
```bash
uv sync
```
Start the backend development server:
```bash
uv run fastapi dev main.py
```

### 3. Frontend (React / Vite)
In a separate terminal:
```bash
cd frontend
npm install
npm run dev
```

---

## Resume Highlights

- **Built an AI-based BI platform** that turns uploaded CSV files into interactive dashboards using multi-agent workflows for automated data profiling, cleaning, KPI discovery, and visualization.
- **Integrated trend analysis, forecasting, sentiment analysis, and anomaly detection** to provide executive summaries, dashboard explanations, and actionable business insights.
- **Designed a Power BI-style enterprise BI canvas** featuring interactive multi-dimensional slicers, Power BI New Card visuals with top color accents, AI Smart Narratives, predictive forecast horizons, and an interactive Data Matrix with in-cell conditional formatting data bars.

---

## Directory Schema

```text
MSME/
  main.py                     # FastAPI backend application with /api/dashboard & /api/upload
  pyproject.toml              # uv project specification and dependencies
  uv.lock                     # Deterministic lockfile
  .python-version             # Pinned Python version (3.9)
  frontend/                   # React 19 / Vite frontend UI
    src/
      components/
        DashboardView.jsx     # Master Executive BI Dashboard grid container & Power BI Page Tabs
        SlicerRibbon.jsx      # Power BI multi-dimensional interactive slicer ribbon
        SmartNarrative.jsx    # Power BI AI Smart Narrative tile with actionable recommendations
        DataMatrixView.jsx    # Power BI Data Matrix with in-cell conditional formatting data bars
        KpiCard.jsx           # Animated KPI metric card with sparklines & trend arrows
        TrendChart.jsx        # Interactive Plotly time-series and breakdown chart
        ForecastChart.jsx     # Linear trend projection chart with horizon markers
        AnomalyAlert.jsx      # Statistical outlier detection alert panel
        SentimentGauge.jsx    # Text sentiment analysis breakdown & highlights
        DashboardExplanation.jsx # Multi-agent execution trace and explanation
        DataProfileBadge.jsx  # Health score & automated cleaning indicators
        HeroSection.jsx       # Landing screen with upload & query bar
        Sidebar.jsx           # Sidebar navigation with Dashboard & Chat switchers
        DataTable.jsx         # Paginated interactive data table
        PlotlyChart.jsx       # Plotly chart canvas with fullscreen and export
      App.jsx                 # Primary app state coordinator (Dashboard, Chat, Projects)
  orchestrator/               # LangGraph state machine and agent nodes
    nodes/
      kpi_agent.py            # Automated KPI discovery engine
      trend_agent.py          # Time series trend analysis engine
      anomaly_agent.py        # Statistical IQR & Z-score outlier detector
      forecast_agent.py       # Linear trend forecasting model
      sentiment_agent.py      # LLM batch sentiment classifier
      executive_summary_agent.py # Executive briefing & dashboard explanation synthesizer
      data_understanding.py   # Dataset ingestion & schema summarizer
      code_generator.py       # Sandboxed code writer
      execution_layer.py      # Sandboxed runner
      fixer_agent.py          # Self-healing code repair agent
  prompts/                    # System templates for LLM agents
  tests/                      # Automated end-to-end and integration tests
    test_dashboard_api.py     # BI Dashboard end-to-end integration test
```
