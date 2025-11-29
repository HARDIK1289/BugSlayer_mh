from backend.app.models.state import AnalysisState
from backend.app.utils.logger import logger
from backend.app.tools.youtube_fetcher import fetch_youtube_data
from backend.app.tools.normalizer import normalize_manual_data
# VITAL FIX: Import List, Dict, Optional, Literal, and datetime from their modules
from typing import Dict, Any, Literal, List, Optional 
from datetime import datetime
import uuid 

# --- Helper Function for Agent Execution ---

def add_timeline_event(state: AnalysisState, action: str, status: Literal["completed", "failed", "pending"], findings: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
    """Helper function to record an event in the process timeline."""
    new_event = {
        "step": len(state["process_timeline"]) + 1,
        "agent": state["current_agent"],
        "action": action,
        "timestamp": datetime.now().isoformat(), # FIXED: datetime is now imported
        "status": status,
    }
    if findings:
        new_event["findings"] = findings
        
    # FIXED: List is now imported
    state["process_timeline"].append(new_event)
    return state["process_timeline"]

# --- AGENT FUNCTIONS ---

def data_source_router_agent(state: AnalysisState) -> AnalysisState:
    """
    Determines the source type and sets up the initial state structure.
    """
    state["current_agent"] = "data_source_router"
    
    # Initialize necessary lists/dicts if they are None (safe start)
    if state.get("process_timeline") is None:
        state["process_timeline"] = []
    if state.get("findings") is None:
        state["findings"] = {}
    if state.get("signals") is None:
        state["signals"] = {}
    if state.get("intermediate_scores") is None:
        state["intermediate_scores"] = {}
    if state.get("reasoning_bullets") is None:
        state["reasoning_bullets"] = []
        
    logger.info("Routing request", session_id=state["sessionId"], input_type=state["input_type"])
    
    source_type = state["input_type"]
    action = f"Identified input type as {source_type}."

    if source_type == "youtube_url":
        state["next_action"] = "fetch_youtube"
    elif source_type == "reddit_url":
        state["next_action"] = "fetch_reddit" 
    elif source_type == "json_file":
        state["next_action"] = "process_manual"
    else:
        state["next_action"] = "terminate_error"
        action = f"Unsupported input type: {source_type}"
    
    add_timeline_event(state, action, "completed")
    return state


def data_ingestion_agent(state: AnalysisState) -> AnalysisState:
    """
    Fetches raw data based on the route determined by the router and normalizes it.
    """
    state["current_agent"] = "data_ingestion_agent"
    
    try:
        source_type = state["input_type"]
        input_value = state["input_value"]

        if source_type == "youtube_url":
            normalized_data = fetch_youtube_data(input_value)
            action = f"Fetched and normalized YouTube data for URL: {input_value}"
        
        elif source_type == "reddit_url":
            raise NotImplementedError("Reddit data ingestion requires the Reddit Fetcher tool.")

        elif source_type == "json_file":
            # Assuming input_value is the raw data dict for manual processing
            normalized_data = normalize_manual_data(input_value, state)
            action = "Processed and normalized manual JSON file data."

        else:
            raise ValueError(f"Unknown source type encountered: {source_type}")

        state["normalized_data"] = normalized_data
        state["next_action"] = "channel_profiler" # Move to the next agent
        add_timeline_event(state, action, "completed")
        logger.info("Data ingestion completed successfully", post_id=normalized_data.post.postId)
        
    except (ConnectionError, ValueError, NotImplementedError, Exception) as e:
        error_msg = f"Data Ingestion failed: {type(e).__name__} - {str(e)}"
        logger.error(error_msg, session_id=state["sessionId"])
        
        state["should_continue"] = False 
        state["next_action"] = "terminate_error"
        state["recommended_action"] = f"ERROR: Data ingestion failed. {str(e)}"
        add_timeline_event(state, error_msg, "failed")
        
    return state