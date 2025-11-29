from backend.agents.state import VerificationState
from backend.tools.search_tools import perform_web_search, perform_reverse_image_search

def tool_node(state: VerificationState):
    """
    Executes the tools decided by the Agent Brain.
    """
    print("--- 🛠️ NODE: Tool Execution ---")
    
    # Get the last plan from the Brain (we will build the Brain next)
    # For now, we look at 'current_plan' or just execute based on inputs
    current_plan = state.get("current_plan", [])
    
    web_results = []
    image_results = {}
    
    # 1. EXECUTE WEB SEARCH
    # If the plan says "web_search" OR if we just want to test it
    if "web_search" in current_plan or not current_plan: 
        # Use the primary claim as the search query
        query = state.get("primary_claim", "")
        if query:
            web_results = perform_web_search(query)
            
    # 2. EXECUTE REVERSE IMAGE SEARCH
    media_file = state.get("media_file")
    if media_file and "image_search" in current_plan:
        # In a real app, you'd upload the file to a server to get a URL.
        # For Hackathon/Local, SerpAPI needs a public URL. 
        # We will skip the actual API call for local files unless we have a public URL helper.
        # For now, we just log it.
        image_results = perform_reverse_image_search("https://example.com/placeholder.jpg")

    return {
        "web_search_results": web_results,
        "reverse_image_results": image_results,
        "tools_executed": ["web_search"] if web_results else [],
        "reasoning_steps": [f"🛠️ Executed search for: {state.get('primary_claim')}"]
    }