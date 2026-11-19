import asyncio
from orchestrator.nodes import router_agent, code_generator
from orchestrator.state import AnalysisState

state: AnalysisState = {
    "user_query": "give me the pie chart of Honduras sale in total sales",
    "refined_query": "Give me the pie chart of Honduras sales in total sales",
    "schema_context": "Table: df\nColumns: Country (string), Sales (numeric)",
    "output_type": "visualization",
    "df": None
}

print("Running router...")
state.update(router_agent.run(state))
print(f"Router Output Analysis Plan: {state['analysis_plan']}")

print("\nRunning code generator...")
state.update(code_generator.run(state))
print(f"Generated Code:\n{state['generated_code']}")
