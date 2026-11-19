"""
Query Refiner Agent — Node 1 (LLM call).

Takes the user's raw natural-language question and refines it.
Fixes grammar, spelling, and restructures it into a clear, explicit query.
"""

import os
import logging

from llm.nvidia_client import chat
from orchestrator.state import AnalysisState

logger = logging.getLogger(__name__)

_PROMPT_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
    "prompts",
    "query_refiner_prompt.md",
)

def _load_prompt() -> str:
    """Load the prompt template from disk."""
    with open(_PROMPT_PATH, "r", encoding="utf-8") as f:
        return f.read()

def run(state: AnalysisState) -> dict:
    """Refine the user's raw query into a structured question.

    Returns
    -------
    dict
        State updates: ``refined_query``.
    """
    logger.info("Query Refiner Agent: cleaning up raw query...")

    user_query = state.get("user_query", "")
    schema_context = state.get("schema_context", "")

    # If the query is extremely short or simple, we could skip, but let's always refine to be safe.
    prompt = _load_prompt()
    prompt = prompt.replace("{schema_context}", schema_context)
    prompt = prompt.replace("{user_query}", user_query)

    messages = [
        {
            "role": "system",
            "content": "You are a Query Refiner for a data analysis assistant.",
        },
        {"role": "user", "content": prompt},
    ]

    raw_response = chat(messages, temperature=0.1)
    
    # Clean the response just in case the LLM adds quotes or extra text
    refined_query = raw_response.strip().strip('"').strip("'")
    
    logger.info("Raw query: %s", user_query)
    logger.info("Refined query: %s", refined_query)

    return {
        "refined_query": refined_query,
    }
