"""
Synthesis Agent — Node 7.

Takes the raw outputs (diagnostics, strategy, execution result) and formats
a cohesive, plain-language markdown response (stripping technical jargon).
"""

import os
import logging
import pandas as pd

from llm.nvidia_client import chat
from orchestrator.state import AnalysisState

logger = logging.getLogger(__name__)

_PROMPT_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
    "prompts",
    "synthesis_prompt.md",
)


def _load_prompt() -> str:
    with open(_PROMPT_PATH, "r", encoding="utf-8") as f:
        return f.read()


def run(state: AnalysisState) -> dict:
    logger.info("Synthesis Agent: generating final plain-language report …")

    prompt = _load_prompt()
    query_to_use = state.get("refined_query") or state.get("user_query", "")
    prompt = prompt.replace("{user_query}", query_to_use)
    
    # 1. format execution result
    res = state.get("execution_result")
    if isinstance(res, pd.DataFrame):
        res_str = res.head(50).to_string()
    elif isinstance(res, pd.Series):
        res_str = res.head(50).to_string()
    else:
        res_str = str(res)
    prompt = prompt.replace("{execution_result}", res_str[:3000])

    # 2. format diagnostics
    diagnostics = state.get("diagnostic_results")
    if diagnostics:
        diag_str = "\n".join([f"- {d}" for d in diagnostics])
    else:
        diag_str = "None"
    prompt = prompt.replace("{diagnostic_results}", diag_str)

    # 3. format recommendations
    recommendations = state.get("strategy_recommendations")
    if recommendations:
        rec_str = "\n".join([f"- {r}" for r in recommendations])
    else:
        rec_str = "None"
    prompt = prompt.replace("{strategy_recommendations}", rec_str)

    messages = [
        {
            "role": "system",
            "content": (
                "You are a world-class business analyst writing for a non-technical small business owner. "
                "Your responses must feel like a polished, premium report — similar to how a top-tier AI assistant like Claude formats its answers.\n\n"
                "CRITICAL FORMATTING RULES:\n"
                "- Start with a direct 1-2 sentence answer as a plain paragraph (NO heading first)\n"
                "- Use ## headings to separate major sections\n"
                "- Use ### sub-headings to group findings by category (region, product, etc.)\n"
                "- Use bullet points (- ) for lists, each on its own line with a blank line before the list\n"
                "- Bold **key numbers** and **important terms**\n"
                "- Round large numbers for readability: use **$6.3M** not **$6,336,545.48**\n"
                "- Keep paragraphs to 2-3 sentences max\n"
                "- Separate every heading, paragraph, and list with blank lines\n"
                "- Number recommendations (1., 2., 3.) with specific data-backed reasons\n"
                "- End with a ## Bottom Line section — one punchy sentence\n"
                "- Never use jargon like YoY, DataFrame, correlation, or mix effect\n"
                "- Never use decorative separators like ====== or ------\n"
                "- Every claim must cite a specific number from the data\n"
                "- Do NOT wrap output in JSON or code fences — return clean markdown only"
            ),
        },
        {"role": "user", "content": prompt},
    ]

    raw = chat(messages, temperature=0.3, max_tokens=2048)
    
    # Clean possible markdown wrap
    if raw.startswith("```markdown"):
        raw = raw[11:]
    if raw.startswith("```"):
        raw = raw[3:]
    if raw.endswith("```"):
        raw = raw[:-3]
    
    raw = raw.strip()

    return {
        "synthesis_text": raw,
        "insight_text": raw  # For frontend compatibility, populate insight_text!
    }

