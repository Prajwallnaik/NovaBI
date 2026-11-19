# BRAIN.md — MSME Multi-Agent Business Insights System

> This file is the single source of truth for the project. Feed it to the AI IDE
> (Antigravity) as persistent context so every generated file, agent, and decision
> stays consistent with this spec. Update this file as the project evolves —
> it should always reflect the current, real state of the system, not the aspirational one.

---

## 1. Project Overview

**Name:** MSME Business Insights Agent (working title)

**One-liner:** A multi-agent system that lets MSME (Micro, Small & Medium Enterprise)
owners upload raw business data (sales, expenses, inventory) and ask natural-language
questions about their business — and get back grounded, visual, actionable answers
instead of raw spreadsheets.

**Problem it solves:** MSME owners have data (POS exports, Excel sheets, accounting
tool exports) but no analyst on staff to interpret it. They can't answer "why did Q2
sales drop" or "what should I fix" without hiring someone. This system acts as that
analyst.

**Target user:** Non-technical small business owner. Assume zero data/analytics
background. Every output must be understandable without jargon.

**Core promise to the user:** Not just "here's a chart" — but *why* something
happened, *how confident* we are in that explanation, and *what to do about it*,
in plain language.

---

## 2. Example Queries the System Must Handle

- "Why did Q2 sales decrease?"
- "What mistakes caused Q3 sales to dip compared to the previous quarter?"
- "What strategies can I apply to increase sales?"
- "Show me the trend for [product/region] over the last 6 months."
- "Which product/region is underperforming?"
- Follow-ups: "What about region-wise?" / "Why did that happen?" (context-aware,
  no re-upload needed)

Query types to classify and route on: **diagnostic** (why), **prescriptive**
(what should I do), **comparative** (X vs Y), **exploratory** (show me trends).

---

## 3. Non-Negotiable Design Principles

These are the rules that separate this from a toy LLM-wrapper demo. Every agent
must respect them.

1. **Grounding — no hallucinated numbers.** No agent may state a figure it did not
   receive from actual code execution on the uploaded data. Numbers flow
   *data → sandboxed code → structured JSON → LLM narration*. Never the reverse.
2. **Deterministic math, not LLM guesswork.** Any decomposition (price vs volume
   vs mix effect, % change, contribution ranking) is computed in pandas/code.
   The LLM's job is to *narrate* the result, never to derive it.
3. **Confidence gating.** Any causal claim built on a small sample or thin data
   must be flagged or suppressed — not stated as fact. Seasonality must be
   checked before anything is called an "anomaly."
4. **Multi-hypothesis reasoning.** For diagnostic queries, generate 2–3 competing
   explanations, test each with code, rank by evidence — don't anchor on the
   first plausible story.
5. **Recommendations must cite the specific number that motivated them.** No
   generic "increase marketing spend" — every suggestion ties back to a finding.
6. **Plain-language output.** Final answers go through a jargon-stripping pass.
   No "YoY," "mix effect," "churn" without explanation, unless the user has shown
   technical fluency.
7. **Verify before showing.** A final check compares the synthesized answer
   against the raw computed numbers before it reaches the user.

---

## 4. Agent Architecture

Built as a graph (LangGraph), not a strict linear pipeline — conditional edges
let simple queries skip expensive steps.

### 4.1 Ingestion & Profiling Agent
- Parses uploaded CSV/Excel (multi-sheet aware) via pandas.
- Detects schema: date columns, revenue, quantity, region, product/category, cost.
- Builds a compact **"data card"** (column types, date range, granularity, missing
  values, row count) — passed to every downstream agent instead of raw data, to
  save tokens.
- Flags data quality issues immediately (e.g., missing months) — this alone is
  often the real answer to "why does this look off."
- **Caches** the profiling result per session; never re-profiled on every query.

### 4.2 Router / Query Understanding Agent
- Classifies incoming NL query → {diagnostic, prescriptive, comparative, exploratory}.
- Resolves follow-up queries against session/conversation state ("what about
  region-wise?" → inherits prior query's metric + time window).
- Decides which downstream agents to invoke (conditional graph edges).

### 4.3 Analysis / Code-Gen Agent
- Generates pandas code to answer the specific data question (group-by, % change,
  breakdowns by dimension).
- Executes in a **sandboxed environment** (reuse pattern from prior Multi-Agent
  Data Analyst project).
- Hands off to the **Fixer Agent** (self-correcting) on execution failure —
  reuse existing self-correction loop rather than rebuilding.
- Output: structured JSON of computed results only — no prose.

### 4.4 Root-Cause / Diagnostic Agent
- Consumes structured results from 4.3.
- Runs/orchestrates deterministic decomposition (price vs volume vs mix,
  contribution-by-segment ranking).
- Generates 2–3 candidate hypotheses, requests code to test each from the
  Analysis Agent, ranks by evidence strength.
- Runs a basic seasonality/baseline check before calling anything anomalous.
- Applies a confidence threshold — low-confidence claims are caveated or dropped.

### 4.5 Strategy / Recommendation Agent
- Takes the ranked diagnosis and produces prioritized, specific recommendations.
- Each recommendation must reference the exact finding it's responding to.
- Scores each recommendation on effort (low/med/high) and impact (low/med/high)
  so the user knows what to act on first.

### 4.6 Visualization Agent
- Generates chart specs from the Analysis Agent's computed results (not raw data).
- Chart type selection logic:
  - Root-cause decomposition → **waterfall chart**
  - Trend over time → line chart
  - Category/region comparison → bar chart
  - Distribution → histogram/box plot (only if relevant to query)
- Plotly preferred (interactive, embeds cleanly in frontend).

### 4.7 Verifier / Critic Agent
- Re-checks the draft synthesis against the raw computed JSON before release.
- Rejects/flags any claim not traceable to a computed number.
- This is the agent most responsible for user trust — do not skip in MVP.

### 4.8 Synthesis Agent
- Merges narrative + chart + recommendations into one cohesive, plain-language
  answer.
- Applies progressive disclosure: leads with plain-English answer + one chart;
  full breakdown available on expand, not dumped all at once.
- Applies jargon-stripping pass.

### Orchestration graph (conditional)

```
Ingestion → Router ─┬─(diagnostic)──→ Analysis → RootCause ─┐
                     ├─(comparative)─→ Analysis ─────────────┤
                     ├─(prescriptive)→ Analysis → RootCause ─┤→ Strategy → Visualization → Verifier → Synthesis
                     └─(exploratory)─→ Analysis ─────────────┘   (skip Strategy if not prescriptive)
```

---

## 5. Tech Stack

| Layer | Choice | Notes |
|---|---|---|
| Orchestration | LangGraph | matches prior project experience |
| LLM | Free-tier OpenRouter models | route cheap/fast model for classification+synthesis, strongest free model for code-gen + root-cause reasoning |
| Code execution | Sandboxed pandas execution | reuse existing sandbox from Multi-Agent Data Analyst project |
| Charts | Plotly | interactive, exports cleanly to frontend |
| Frontend | Streamlit (MVP) → React (portfolio-polish pass later) | Streamlit first for speed |
| Data upload | CSV + multi-sheet Excel | real MSME data is messy Excel, not clean CSV |
| Session/state storage | In-memory/session for MVP; SQLite if persistence needed | |
| Export | PDF/report export of insights | MSME owners want to share with a partner/accountant |

---

## 6. Evaluation Harness (build this early, not last)

Without this, there's no way to know if the system is actually good — this is
what elevates the project beyond a demo.

- Build **synthetic MSME datasets with known, injected causes** (e.g., inject a
  deliberate price cut causing a Q2 revenue drop) and verify the system correctly
  identifies the injected cause.
- This becomes the regression suite for prompt/agent iteration.
- Score every run on two axes (LLM-as-judge rubric is fine to start):
  - **Groundedness** — does every claim map to a computed number?
  - **Actionability** — is the recommendation specific vs generic boilerplate?

---

## 7. Feature Roadmap

### MVP (build first)
- [ ] File upload (CSV, single-sheet Excel)
- [ ] Ingestion & Profiling Agent + data card
- [ ] Router Agent (query classification)
- [ ] Analysis/Code-Gen Agent + Fixer Agent (sandboxed execution)
- [ ] Root-Cause Agent (deterministic decomposition, single hypothesis first)
- [ ] Strategy Agent (basic, number-grounded recommendations)
- [ ] Visualization Agent (line + bar charts minimum)
- [ ] Synthesis Agent (plain-language final answer)
- [ ] Streamlit frontend

### V2 (quality/trust layer)
- [ ] Verifier/Critic Agent
- [ ] Multi-hypothesis root-cause reasoning
- [ ] Confidence gating + seasonality checks
- [ ] Effort/impact scoring on recommendations
- [ ] Follow-up query memory (conversation state)
- [ ] Evaluation harness with synthetic datasets

### V3 (polish/portfolio)
- [ ] Multi-sheet Excel support
- [ ] PDF/report export
- [ ] Waterfall chart for root-cause decomposition
- [ ] Progressive disclosure UI (plain answer → expandable detail)
- [ ] React frontend
- [ ] Benchmarking against generic industry/seasonal norms
- [ ] Cost optimization: model routing by query complexity

---

## 8. Explicit Non-Goals (for MVP)

- Not a general-purpose BI tool — scoped to the query types in Section 2.
- Not doing real industry benchmarking with external data sources initially —
  heuristic-based only, clearly labeled as such.
- Not building auth/multi-tenant infra for MVP — single-session, local use is fine.
- Not optimizing for datasets beyond typical MSME scale (assume thousands, not
  millions, of rows).

---

## 9. Open Decisions (fill in as the project develops)

- [ ] Exact OpenRouter models to use per agent (cheap vs strong split)
- [ ] Sandbox execution method (subprocess? restricted exec? existing pattern from prior project?)
- [ ] Session state mechanism (Streamlit session_state vs SQLite)
- [ ] Confidence threshold value for gating claims
- [ ] Chart library finalization (Plotly assumed, confirm no frontend conflicts)

---

## 10. Context: Prior Related Work

This project builds directly on the **Multi-Agent Data Analyst** project
(LangGraph, free-tier OpenRouter, sandboxed code execution, self-correcting
Fixer Agent) — reuse that architecture and code patterns rather than starting
from scratch, particularly the sandbox and Fixer Agent logic.
