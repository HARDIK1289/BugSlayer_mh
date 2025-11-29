from langgraph.graph import StateGraph, END, START
from backend.agents.state import VerificationState

# Import all our nodes
from backend.agents.nodes.extraction_node import extraction_node
from backend.agents.nodes.claim_synthesizer import claim_synthesizer
from backend.agents.nodes.agent_brain import agent_brain
from backend.agents.nodes.tool_node import tool_node
from backend.agents.nodes.report_node import report_node

# 1. Initialize Graph
workflow = StateGraph(VerificationState)

# 2. Add Nodes
workflow.add_node("extraction", extraction_node)
workflow.add_node("claim_synthesis", claim_synthesizer)
workflow.add_node("tool_node", tool_node)
workflow.add_node("report_node", report_node)

# 3. Define Edges (The Flow)

# START -> Extraction
workflow.add_edge(START, "extraction")

# Extraction -> Claim Synthesis
workflow.add_edge("extraction", "claim_synthesis")

# Claim Synthesis -> Brain Decision
# This is a CONDITIONAL EDGE. The 'agent_brain' function decides where to go next.
workflow.add_conditional_edges(
    "claim_synthesis",   # From here...
    agent_brain,         # Run this logic...
    {                    # Map the return value to a Node
        "tool_node": "tool_node",
        "report_node": "report_node"
    }
)

# Tool Node -> Brain Decision (Loop back!)
# After tools run, we go back to the brain to see if we need more.
workflow.add_conditional_edges(
    "tool_node",
    agent_brain,
    {
        "tool_node": "tool_node",
        "report_node": "report_node"
    }
)

# Report -> END
workflow.add_edge("report_node", END)

# 4. Compile
app = workflow.compile()