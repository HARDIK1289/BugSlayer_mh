from backend.app.models.state import AnalysisState
from backend.app.agents.data_orchestrator import add_timeline_event
from backend.app.utils.logger import logger
from datetime import datetime, timezone
import json
from typing import Dict, Any

# --- Helper to force data into clean JSON-compatible dicts ---
def robust_serialize(obj: Any) -> Any:
    """Forces deep conversion to primitives using JSON stringify."""
    try:
        if hasattr(obj, "model_dump"): return obj.model_dump()
        if hasattr(obj, "dict"): return obj.dict()
        # The nuclear option: serialize to string and back to strip complex types
        return json.loads(json.dumps(obj, default=str))
    except:
        return str(obj)

# --- AGENT FUNCTION ---

async def report_builder_agent(state: AnalysisState) -> AnalysisState:
    state["current_agent"] = "report_builder"
    
    # Initialize a default "Error" report in case the main logic crashes
    final_output = {
        "sessionId": state.get("sessionId", "unknown"),
        "analyzedAt": datetime.now(timezone.utc).isoformat(),
        "channelContext": {},
        "analysisResults": {
            "amplificationScore": 0,
            "tier": "error",
            "verdict": "System Error",
            "confidence": 0.0,
            "signals": {},
            "reasoningBullets": ["Report generation started but failed."],
            "recommendedAction": "Check System Logs",
            "processTimeline": [],
            "networkGraph": {}
        }
    }

    try:
        # 1. Extract Metrics
        score = state.get("final_score") or 0
        if score > 70: verdict = "Suspicious"
        elif score > 30: verdict = "Mixed"
        else: verdict = "Organic"

        # 2. Deep Clean Data Extraction
        # We wrap everything in robust_serialize to prevent Pydantic crashes
        raw_norm = state.get("normalized_data")
        norm_data = robust_serialize(raw_norm) if raw_norm else {}
        
        post_data = norm_data.get("post", {})
        channel_data = norm_data.get("channel", {})
        
        baseline = robust_serialize(state.get("channel_baseline", {}))
        signals = robust_serialize(state.get("signals", {}))
        timeline = robust_serialize(state.get("process_timeline", []))
        network = robust_serialize(state["findings"].get("network_mapping") or {})

        # 3. Construct Real Report
        final_output = {
            "sessionId": state.get("sessionId"),
            "postId": post_data.get("postId", "unknown"),
            "platform": post_data.get("platform", "unknown"),
            "analyzedAt": datetime.now(timezone.utc).isoformat(),
            
            "channelContext": {
                "channelId": channel_data.get("channelId"),
                "channelName": channel_data.get("channelName"),
                "subscribers": channel_data.get("subscribers", 0),
                "isAnomalousGiant": state["findings"].get("isAnomalousGiant", False),
                "coherenceScore": state["findings"].get("coherenceScore", 1.0),
                "redFlags": state["findings"].get("coherenceRedFlags", []),
                "baseline": baseline,
            },
            
            "analysisResults": {
                "amplificationScore": score,
                "tier": state.get("tier", "unknown"),
                "verdict": verdict,
                "confidence": state.get("confidence", 0.0),
                "signals": signals,
                "reasoningBullets": state.get("reasoning_bullets", ["No reasoning generated."]),
                "recommendedAction": state.get("recommended_action", "Monitor"),
                "processTimeline": timeline,
                "memoryFindings": state.get("memory_context", {}),
                "networkGraph": network
            }
        }
        
        state["final_report"] = final_output
        add_timeline_event(state, "Report built successfully.", "completed")

    except Exception as e:
        logger.error("REPORT BUILDER CRITICAL FAILURE", error=str(e))
        # Update the default error report with the actual exception message
        final_output["analysisResults"]["reasoningBullets"] = [
            "CRITICAL FAILURE IN REPORT BUILDER",
            f"Error Details: {str(e)}",
            "Please show this to the developer."
        ]
        state["final_report"] = final_output # Ensure we return SOMETHING
        
    state["next_action"] = "done"
    return state