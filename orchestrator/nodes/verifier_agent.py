"""
Verifier Agent — Node 8.

A lightweight numeric cross-checker (No LLM).
Extracts every numeric claim from the synthesis draft and cross-checks it against 
the structured outputs (execution result, diagnostics, strategy).
If a number doesn't trace back, it flags it.
"""

import re
import logging
import pandas as pd
from orchestrator.state import AnalysisState

logger = logging.getLogger(__name__)

def run(state: AnalysisState) -> dict:
    logger.info("Verifier Agent: cross-checking numbers in synthesis text ...")
    
    text = state.get("synthesis_text", "")
    if not text:
        return {}

    # Extract all numbers from text (integers or floats, with or without commas)
    # E.g. 100, 1,000, 3.14, -50
    matches = set(re.findall(r'\b\d+(?:,\d{3})*(?:\.\d+)?\b', text))
    
    # We want to check if these numbers exist in our structured data
    # Let's stringify everything that we have.
    context_str = ""
    
    res = state.get("execution_result")
    if isinstance(res, pd.DataFrame) or isinstance(res, pd.Series):
        context_str += res.head(50).to_string()
    else:
        context_str += str(res)
        
    diagnostics = state.get("diagnostic_results", [])
    context_str += " ".join(diagnostics)
    
    strategies = state.get("strategy_recommendations", [])
    context_str += " ".join(strategies)
    
    # Also strip commas from context to make matching robust
    context_str_clean = context_str.replace(",", "")
    
    flagged = []
    for num_str in matches:
        num_clean = num_str.replace(",", "")
        
        # Very simple check: does this exact number string appear in the context?
        if num_clean not in context_str_clean:
            # Maybe it's a spelled out number or rounded? This is a naive check.
            # We flag it.
            flagged.append(num_str)
            
    if flagged:
        logger.warning(f"Verifier Agent flagged potentially hallucinated numbers: {flagged}")
        
        # For this simple v1, we will append a warning to the text
        warning = f"\n\n> [!WARNING]\n> The following numbers in the response could not be strictly traced back to the raw data execution: {', '.join(flagged)}. Please double check them."
        new_text = text + warning
        
        return {
            "synthesis_text": new_text,
            "insight_text": new_text
        }
        
    return {}
