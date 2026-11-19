"""
Router Agent — Node 2 (LLM call).

Takes the user's natural-language question + schema_context and returns:
  • query_type   — diagnostic, prescriptive, comparative, exploratory
  • analysis_plan — a short step-by-step plan for the code generator
  • code_type     — "pandas"
"""

import json
import os
import logging

from llm.nvidia_client import chat
from orchestrator.state import AnalysisState

logger = logging.getLogger(__name__)

# Load the prompt template once
_PROMPT_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
    "prompts",
    "router_prompt.md",
)

def _load_prompt() -> str:
    """Load the prompt template from disk."""
    with open(_PROMPT_PATH, "r", encoding="utf-8") as f:
        return f.read()


def run(state: AnalysisState) -> dict:
    """Classify intent and create an analysis plan.

    Returns
    -------
    dict
        State updates: ``query_type``, ``analysis_plan``, ``code_type``.
    """
    logger.info("Router Agent: classifying query …")

    prompt = _load_prompt()
    prompt = prompt.replace("{schema_context}", state.get("schema_context", ""))
    query_to_use = state.get("refined_query") or state.get("user_query", "")
    prompt = prompt.replace("{user_query}", query_to_use)

    messages = [
        {
            "role": "system",
            "content": (
                "You are a precise data analysis planner. "
                "Classify the query into one of: diagnostic, prescriptive, comparative, exploratory. "
                "Respond ONLY with valid JSON."
            ),
        },
        {"role": "user", "content": prompt},
    ]

    raw = chat(messages, temperature=0.1, expect_json=True)
    try:
        plan = json.loads(raw)
    except json.JSONDecodeError:
        logger.error("Failed to parse JSON from Router Agent.")
        plan = {}

    query_type = plan.get("query_type", "exploratory")
    if query_type not in ["diagnostic", "prescriptive", "comparative", "exploratory"]:
        logger.warning(
            "LLM returned unknown query_type '%s' — defaulting to 'exploratory'.",
            query_type,
        )
        query_type = "exploratory"

    code_type = plan.get("code_type", "pandas")
    analysis_plan = plan.get("analysis_plan", "Analyze the data based on the user's question.")
    generated_code = plan.get("generated_code", "")

    # Clean code fences if present inside JSON string (just in case)
    if generated_code.startswith("```"):
        first_nl = generated_code.find("\n")
        if first_nl != -1:
            generated_code = generated_code[first_nl + 1:]
    if generated_code.endswith("```"):
        generated_code = generated_code[:-3]
    generated_code = generated_code.strip()

    logger.info("Classified as query_type=%s, code_type=%s", query_type, code_type)
    logger.debug("Analysis plan: %s", analysis_plan)

    return {
        "query_type": query_type,
        "output_type": "visualization", # Fallback for compatibility
        "analysis_plan": analysis_plan,
        "code_type": code_type,
        "generated_code": generated_code,
    }
