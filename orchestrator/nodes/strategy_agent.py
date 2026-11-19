"""
Strategy Agent — Node 6.

Executed if the query_type is 'prescriptive'.
Takes the diagnostic findings and produces prioritized, specific recommendations.
"""

import json
import os
import logging

from llm.nvidia_client import chat
from orchestrator.state import AnalysisState

logger = logging.getLogger(__name__)

_PROMPT_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
    "prompts",
    "strategy_prompt.md",
)

def _load_prompt() -> str:
    with open(_PROMPT_PATH, "r", encoding="utf-8") as f:
        return f.read()

def run(state: AnalysisState) -> dict:
    logger.info("Strategy Agent: generating recommendations …")
    
    prompt = _load_prompt()
    query_to_use = state.get("refined_query") or state.get("user_query", "")
    prompt = prompt.replace("{user_query}", query_to_use)
    
    # Format the diagnostic results for the prompt
    diagnostics = state.get("diagnostic_results", [])
    if not diagnostics:
        diagnostics_str = "No specific diagnostic findings available."
    else:
        diagnostics_str = "\n".join([f"- {d}" for d in diagnostics])
        
    prompt = prompt.replace("{diagnostic_results}", diagnostics_str)

    messages = [
        {
            "role": "system",
            "content": (
                "You are an expert business strategy advisor for MSMEs. "
                "Based on the provided diagnostic findings, recommend actionable steps. "
                "Output ONLY a valid JSON array of strings, where each string is a specific recommendation."
            ),
        },
        {"role": "user", "content": prompt},
    ]

    raw = chat(messages, temperature=0.3, expect_json=True)
    try:
        recommendations = json.loads(raw)
        if not isinstance(recommendations, list):
            recommendations = [str(recommendations)]
    except json.JSONDecodeError:
        logger.error("Failed to parse JSON from Strategy Agent.")
        recommendations = ["Could not cleanly parse recommendations."]

    logger.debug("Recommendations generated: %s", recommendations)

    return {
        "strategy_recommendations": recommendations
    }
