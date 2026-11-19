"""
LangGraph pipeline — wires all agent nodes into a StateGraph
with conditional edges for the MSME Business Insights pipeline.

Graph topology:
  router_agent → code_generator → execution
                                     │
                                     ├── error ──→ fixer ──→ execution (loop)
                                     │
                                     └── success ──┐
                                                   ▼
                (if diagnostic/prescriptive) ──→ root_cause
                                                   │
                                                   ├── (if prescriptive) ──→ strategy
                                                   │                            │
                                                   └── (if diagnostic) ─────────┤
                                                                                │
                (if comparative/exploratory) ───────────────────────────────────┘
                                                                                ▼
                                                                           synthesis
                                                                                │
                                                                                ▼
                                                                             verifier
                                                                                │
                                                                               END
"""

import logging
from langgraph.graph import StateGraph, END

from orchestrator.state import AnalysisState
from orchestrator.nodes import (
    query_refiner_agent,
    router_agent,
    code_generator,
    execution_layer,
    fixer_agent,
    root_cause_agent,
    strategy_agent,
    synthesis_agent,
    verifier_agent,
)

logger = logging.getLogger(__name__)

DEFAULT_MAX_RETRIES = 3


# ── Routing functions ────────────────────────────────────────────────────────

def _route_after_execution(state: AnalysisState) -> str:
    """Decide the next node after the execution layer runs."""
    if state.get("error_message") is None:
        # Success path
        qtype = state.get("query_type", "exploratory")
        if qtype in ["diagnostic", "prescriptive"]:
            return "root_cause"
        else:
            return "synthesis"

    max_retries = state.get("max_retries", DEFAULT_MAX_RETRIES)
    if state.get("retry_count", 0) < max_retries:
        return "fixer"

    return "fallback"


def _route_after_root_cause(state: AnalysisState) -> str:
    qtype = state.get("query_type", "diagnostic")
    if qtype == "prescriptive":
        return "strategy"
    return "synthesis"


def _route_after_fixer(_state: AnalysisState) -> str:
    """After the fixer produces corrected code, always re-execute."""
    return "execution"


# ── Node wrappers ────────────────────────────────────────────────────────────

def _query_refiner_node(state: AnalysisState) -> dict:
    return query_refiner_agent.run(state)

def _router_node(state: AnalysisState) -> dict:
    return router_agent.run(state)

def _code_generator_node(state: AnalysisState) -> dict:
    return code_generator.run(state)

def _execution_node(state: AnalysisState) -> dict:
    return execution_layer.run(state)

def _fixer_node(state: AnalysisState) -> dict:
    return fixer_agent.run(state)

def _root_cause_node(state: AnalysisState) -> dict:
    return root_cause_agent.run(state)

def _strategy_node(state: AnalysisState) -> dict:
    return strategy_agent.run(state)

def _synthesis_node(state: AnalysisState) -> dict:
    return synthesis_agent.run(state)

def _verifier_node(state: AnalysisState) -> dict:
    return verifier_agent.run(state)


def _fallback_node(state: AnalysisState) -> dict:
    """Terminal node when all retries are exhausted."""
    logger.warning("All retries exhausted — using fallback.")
    return {
        "fallback_used": True,
        "synthesis_text": (
            "I wasn't able to complete this analysis after several attempts. "
            "Here's the raw data instead. You might try rephrasing your question."
        ),
        "insight_text": (
            "I wasn't able to complete this analysis after several attempts. "
            "Here's the raw data instead. You might try rephrasing your question."
        ),
    }


# ── Graph builder ────────────────────────────────────────────────────────────

def build_graph() -> StateGraph:
    graph = StateGraph(AnalysisState)

    # Register nodes
    graph.add_node("query_refiner", _query_refiner_node)
    graph.add_node("router", _router_node)
    graph.add_node("code_generator", _code_generator_node)
    graph.add_node("execution", _execution_node)
    graph.add_node("fixer", _fixer_node)
    graph.add_node("root_cause", _root_cause_node)
    graph.add_node("strategy", _strategy_node)
    graph.add_node("synthesis", _synthesis_node)
    graph.add_node("verifier", _verifier_node)
    graph.add_node("fallback", _fallback_node)

    # Entry point
    graph.set_entry_point("query_refiner")

    # Linear edges
    graph.add_edge("query_refiner", "router")
    graph.add_edge("router", "code_generator")
    graph.add_edge("code_generator", "execution")

    # Conditional edges after execution
    graph.add_conditional_edges(
        "execution",
        _route_after_execution,
        {
            "root_cause": "root_cause",
            "synthesis": "synthesis",
            "fixer": "fixer",
            "fallback": "fallback",
        },
    )

    # Fixer always loops back to execution
    graph.add_edge("fixer", "execution")
    
    # Conditional edges after root cause
    graph.add_conditional_edges(
        "root_cause",
        _route_after_root_cause,
        {
            "strategy": "strategy",
            "synthesis": "synthesis",
        }
    )
    
    # Post strategy
    graph.add_edge("strategy", "synthesis")
    
    # Synthesis -> Verifier
    graph.add_edge("synthesis", "verifier")

    # Terminal edges
    graph.add_edge("verifier", END)
    graph.add_edge("fallback", END)

    return graph.compile()
