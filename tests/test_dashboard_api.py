"""
End-to-End Test for the AI-Based BI Dashboard API.
Tests data profiling, cleaning, KPI discovery, trend analysis,
forecasting, anomaly detection, sentiment analysis, and executive summary.
"""

import io
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pandas as pd
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

def test_dashboard_generation():
    # Construct a realistic business dataset
    csv_data = """Date,Region,Product,Sales,Cost,Profit,Units_Sold,Customer_Feedback
2025-01-01,North,Electronics,12000,8000,4000,45,"The product works exceptionally well!"
2025-02-01,North,Electronics,14500,8500,6000,52,"Great build quality and very fast shipping."
2025-03-01,North,Electronics,13200,8100,5100,48,"Good value for money."
2025-04-01,North,Electronics,18000,9000,9000,65,"Outstanding customer service and support!"
2025-05-01,North,Electronics,95000,10000,85000,70,"Massive enterprise bulk order."
2025-06-01,South,Furniture,8500,5000,3500,20,"Slight delay in delivery but item is solid."
2025-07-01,South,Furniture,9200,5200,4000,22,"Decent quality wood, looks elegant."
2025-08-01,South,Furniture,11000,6000,5000,25,"Love this piece in our living room!"
2025-09-01,West,Clothing,5400,2000,3400,110,"Fabric feels nice and comfortable."
2025-10-01,West,Clothing,6200,2200,4000,125,"Color faded slightly after first wash."
2025-11-01,West,Clothing,7100,2500,4600,140,"Fits as expected, very stylish."
2025-12-01,West,Clothing,8900,2900,6000,165,"Super happy with the purchase."
"""

    # 1. Test CSV Upload
    upload_res = client.post(
        "/api/upload",
        files={"file": ("business_metrics.csv", io.BytesIO(csv_data.encode("utf-8")), "text/csv")}
    )
    assert upload_res.status_code == 200, f"Upload failed: {upload_res.text}"
    upload_json = upload_res.json()
    session_id = upload_json["session_id"]
    assert upload_json["dashboard_ready"] is True
    assert upload_json["rows"] == 12
    assert upload_json["columns"] == 8

    # 2. Test Automated Dashboard Generation
    dash_res = client.post(
        "/api/dashboard",
        data={"session_id": session_id}
    )
    assert dash_res.status_code == 200, f"Dashboard generation failed: {dash_res.text}"
    dash_json = dash_res.json()

    # Verify Data Profile & Automated Cleaning
    profile = dash_json.get("data_profile")
    assert profile is not None
    assert profile["rows"] == 12
    assert profile["columns"] == 8
    assert "cleaning_applied" in profile
    assert len(profile["cleaning_applied"]) >= 2
    print(f"Data Profile Health: {profile['data_health_score']}%")

    # Verify KPI Discovery
    kpis = dash_json.get("kpis", [])
    assert len(kpis) > 0, "No KPIs discovered"
    print(f"Discovered {len(kpis)} KPIs: {[k['label'] for k in kpis]}")
    for kpi in kpis:
        assert "label" in kpi
        assert "formatted" in kpi
        assert "trend" in kpi
        assert "sparkline" in kpi

    # Verify Anomaly Detection
    anomalies = dash_json.get("anomalies", [])
    print(f"Detected {len(anomalies)} anomalies: {[a['column'] for a in anomalies]}")
    # Row 5 has 95,000 sales / 85,000 profit which is a statistical outlier
    assert len(anomalies) > 0

    # Verify Trend Analysis & Visualizations
    charts = dash_json.get("charts", [])
    assert len(charts) > 0, "No charts generated"
    print(f"Generated {len(charts)} charts: {[c['title'] for c in charts]}")

    # Verify Forecasting
    forecasts = dash_json.get("forecasts", [])
    print(f"Generated {len(forecasts)} forecasts: {[f['title'] for f in forecasts]}")

    # Verify Sentiment Analysis
    sentiment = dash_json.get("sentiment")
    if sentiment:
        print(f"Sentiment Analysis: {sentiment.get('overall')}, score={sentiment.get('score')}")

    # Verify Executive Summary & Explanation
    exec_summary = dash_json.get("executive_summary")
    explanation = dash_json.get("dashboard_explanation")
    actions = dash_json.get("key_actions", [])
    assert exec_summary is not None
    assert len(exec_summary) > 0
    assert explanation is not None
    assert len(actions) > 0
    print(f"Executive Actions: {actions}")

    # Verify Power BI Data Matrix and Slicers
    matrix = dash_json.get("matrix_data")
    assert matrix is not None, "matrix_data missing from response"
    assert "columns" in matrix and len(matrix["columns"]) == 8
    assert "rows" in matrix and len(matrix["rows"]) == 12
    print(f"Data Matrix: {len(matrix['rows'])} rows x {len(matrix['columns'])} cols")

    slicer_dim = dash_json.get("slicer_dimension")
    slicer_cats = dash_json.get("slicer_categories", [])
    print(f"Slicers: Dimension='{slicer_dim}', Categories={slicer_cats}")
    assert slicer_dim in ["Region", "Product"], f"Unexpected slicer dim: {slicer_dim}"
    assert len(slicer_cats) > 0

    print("\nALL BI DASHBOARD GENERATION CHECKS PASSED SUCCESSFULLY!")

if __name__ == "__main__":
    test_dashboard_generation()
