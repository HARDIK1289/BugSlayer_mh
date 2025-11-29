from typing import Literal
from backend.agents.state import VerificationState

# This is the "Decision Logic" - it returns the NAME of the next node
def agent_brain(state: VerificationState) -> Literal["tool_node", "report_node"]:
    """
    Decides the next step based on the current evidence.
    """
    print("--- 🧠 NODE: Agent Brain (Deciding Next Step) ---")
    
    tools_executed = state.get("tools_executed", [])
    current_plan = state.get("current_plan", [])
    
    # 1. CHECK: Have we done enough? (Stop condition)
    # If we have run tools 2 times, stop to prevent infinite loops (Hackathon Safety)
    if len(tools_executed) >= 2:
        print("DECISION: Max steps reached. Generating Report.")
        return "report_node"

    # 2. CHECK: Logic for First Step
    if not tools_executed:
        new_plan = []
        
        # If we have an image, prioritize image search
        if state.get("media_file") and "test" not in state.get("media_file", ""):
             new_plan.append("image_search")
        
        # Always verify the claim text if it exists
        if state.get("primary_claim"):
            new_plan.append("web_search")
            
        # UPDATE STATE: Save the plan
        state["current_plan"] = new_plan
        print(f"DECISION: Starting investigation. Plan: {new_plan}")
        return "tool_node"

    # 3. CHECK: Logic After Tools Run
    # If we just ran tools, let's check if we need more or are done.
    # For MVP: If we have ANY results, we go to report.
    web_results = state.get("web_search_results", [])
    img_results = state.get("reverse_image_results", {})
    
    if web_results or (img_results and img_results.get("results")):
        print("DECISION: Evidence found. Generating Report.")
        return "report_node"
    
    # 4. FALLBACK: If tools failed, force report (or retry in V2)
    print("DECISION: No strong evidence, but moving to report.")
    return "report_node"