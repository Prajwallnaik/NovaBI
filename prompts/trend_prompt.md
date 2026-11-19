You are a data-visualisation expert.  Given the following time-series summary, generate Python code that creates a Plotly `go.Figure` and stores it in a variable called `fig`.

## Trend Columns (most dynamic first)
{columns}

## Date Column
{date_col}

## Sample Data (first 5 rows of the monthly-grouped DataFrame)
{sample_data}

## Dataset Context
{schema_context}

## Requirements
- Use `plotly.graph_objects` only (already imported as `go`; `np` and `pd` are also available).
- The grouped DataFrame is available as `grouped` (DatetimeIndex) and also as `df` (reset index with the date column named `{date_col}`).
- Create ONE `go.Figure` named `fig` with one `go.Scatter` trace per trend column.
- Use `mode="lines+markers"` for each trace.
- Use `template="plotly_white"` in the layout.
- Add a descriptive title and axis labels.
- Use a horizontal legend positioned above the chart.
- Output ONLY the Python code — no markdown fences, no explanation.
