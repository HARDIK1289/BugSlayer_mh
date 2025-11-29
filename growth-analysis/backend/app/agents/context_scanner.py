from backend.app.models.state import AnalysisState
from backend.app.agents.data_orchestrator import add_timeline_event
from backend.app.utils.logger import logger
import requests
from typing import Dict, Any, List

# --- Helper Functions ---

def mock_search_web(query: str) -> List[Dict[str, str]]:
    """
    Simulates a web search for external catalysts.
    If searching for Rick Astley, simulate a catalyst found to test the logic path.
    """
    if "Rick Astley" in query:
        return [
            {"source": "Reddit r/videos", "title": "Rickroll reaches 1.7 Billion views", "url": "reddit.com/r/videos"},
        ]
    return []

# --- AGENT FUNCTION ---

async def context_scanner_agent(state: AnalysisState) -> AnalysisState:
    """
    Scans the web for external catalysts (news, trending posts) to validate virality.
    """
    state["current_agent"] = "context_scanner"
    
    post_title = state["normalized_data"].post.title
    
    # 1. Formulate Search Query
    search_query = f'"{post_title}" OR "{state["normalized_data"].post.postId}" AND (reddit OR news)'
    
    # 2. Execute Mock Web Search
    search_results = mock_search_web(search_query) 
    
    external_catalyst_found = len(search_results) > 0
    
    # 3. Update State and Signals
    state["findings"]["externalCatalystFound"] = external_catalyst_found
    state["findings"]["catalystDetails"] = search_results
    
    # Signal: 1.0 if catalyst found, 0.0 if not.
    state["signals"]["externalCatalystScore"] = 1.0 if external_catalyst_found else 0.0

    # 4. Agentic Decision: Score Adjustment
    if external_catalyst_found:
        # If catalyst found, increase confidence and reduce suspicion score in anomaly_scorer
        state["intermediate_scores"]["catalyst_bonus"] = -15 # Reduce final score by 15 points
        action = f"External catalyst found (Source: {search_results[0]['source']}). Score adjustment applied."
    else:
        state["intermediate_scores"]["catalyst_bonus"] = 0
        action = "No external catalyst found for the viral spike."

    add_timeline_event(state, action, "completed")
    
    # Next step is always to generate the final explanation
    state["next_action"] = "explanation_generator"
    
    return state