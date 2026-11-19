"""
Root Cause Agent — Node 5.

Executed if the query_type is 'diagnostic' or 'prescriptive'.
Analyzes the structured results from execution_layer to form deterministic diagnostic hypotheses.
"""

import json
import os
import logging
import pandas as pd

from llm.nvidia_client import chat
from orchestrator.state import AnalysisState

logger = logging.getLogger(__name__)

_PROMPT_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
    "prompts",
    "root_cause_prompt.md",
)

def _load_prompt() -> str:
    with open(_PROMPT_PATH, "r", encoding="utf-8") as f:
        return f.read()

def run(state: AnalysisState) -> dict:
    logger.info("Root Cause Agent: analyzing diagnostic hypotheses …")
    
    prompt = _load_prompt()
    prompt = prompt.replace("{analysis_plan}", state.get("analysis_plan", ""))
    query_to_use = state.get("refined_query") or state.get("user_query", "")
    prompt = prompt.replace("{user_query}", query_to_use)
    
    # Safely convert execution result to string to pass to LLM
    res = state.get("execution_result")
    if isinstance(res, pd.DataFrame):
        res_str = res.head(50).to_string()
    elif isinstance(res, pd.Series):
        res_str = res.head(50).to_string()
    else:
        res_str = str(res)
        
    # We only send a subset or the structural info so we don't blow up the context
    prompt = prompt.replace("{execution_result}", res_str[:2000]) 

    messages = [
        {
            "role": "system",
            "content": (
                "You are an expert diagnostic data analyst. "
                "Analyze the user's question and the computed data results to form a root cause diagnosis. "
                "Output ONLY a valid JSON array of strings, where each string is a hypothesis or a determined root cause based strictly on the provided data."
            ),
        },
        {"role": "user", "content": prompt},
    ]

    raw = chat(messages, temperature=0.2, expect_json=True)
    try:
        diagnostics = json.loads(raw)
        if not isinstance(diagnostics, list):
            diagnostics = [str(diagnostics)]
    except json.JSONDecodeError:
        logger.error("Failed to parse JSON from Root Cause Agent.")
        diagnostics = ["Could not cleanly parse diagnostic hypothesis."]

    logger.debug("Diagnostics generated: %s", diagnostics)

    return {
        "diagnostic_results": diagnostics
    }
