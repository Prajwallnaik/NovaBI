"""
Data Preparation Agent — Runs during file upload.

Uses an LLM to generate a pandas script that cleans the DataFrame,
imputes missing values, and engineers common features.
"""

import os
import logging
import pandas as pd
import numpy as np

from llm.nvidia_client import chat

logger = logging.getLogger(__name__)

_PROMPT_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
    "prompts",
    "data_prep_prompt.md",
)


def _load_prompt() -> str:
    with open(_PROMPT_PATH, "r", encoding="utf-8") as f:
        return f.read()


def run(df: pd.DataFrame, schema_context: str) -> pd.DataFrame:
    """Generate and execute a data cleaning script on the dataframe."""
    logger.info("Data Prep Agent: generating cleaning script...")

    prompt = _load_prompt()
    prompt = prompt.replace("{schema_context}", schema_context)

    messages = [
        {
            "role": "system",
            "content": (
                "You are an expert pandas data engineer. "
                "Write clean, safe pandas code to prep the dataframe. "
                "Return only the python code without any markdown formatting or explanations."
            ),
        },
        {"role": "user", "content": prompt},
    ]

    raw_code = chat(messages, temperature=0.1, max_tokens=1024)

    # Clean markdown fences if any
    code = raw_code.strip()
    if code.startswith("```python"):
        code = code[9:]
    elif code.startswith("```"):
        code = code[3:]
    if code.endswith("```"):
        code = code[:-3]
    code = code.strip()

    logger.debug("Generated Data Prep Code:\n%s", code)

    # Execute the generated code
    local_env = {
        "pd": pd,
        "np": np,
        "df": df.copy(deep=True)
    }

    try:
        # Execute the function definition
        exec(code, local_env)
        
        # Call the function
        if "clean_data" in local_env:
            cleaned_df = local_env["clean_data"](local_env["df"])
            logger.info("Data Prep Agent: execution successful.")
            return cleaned_df
        else:
            logger.warning("Data Prep Agent: 'clean_data' function not found in generated code.")
            return df
    except Exception as exc:
        logger.warning("Data Prep Agent: execution failed: %s", exc)
        return df
