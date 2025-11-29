from backend.app.models.state import AnalysisState
from backend.app.agents.data_orchestrator import add_timeline_event
from backend.app.utils.logger import logger
from typing import Dict, Any, Literal,List

# --- Configuration Constants ---
# Healthy ratio threshold (average view count / subscriber count)
# 0.05 (5%) is generally considered low, 0.4 (40%) is high. Anomalous Giants are < 0.01 (1%)
HEALTHY_RATIO_LOWER_BOUND = 0.05 
ANOMALOUS_GIANT_THRESHOLD = 0.01 

# --- AGENT FUNCTION ---

async def metric_coherence_agent(state: AnalysisState) -> AnalysisState:
    """
    Checks if channel metrics (subs vs. views) are coherent.
    Flags channels as 'ANOMALOUS_GIANT' if metrics are inconsistent.
    """
    state["current_agent"] = "metric_coherence_analyzer"
    
    if not state.get("channel_baseline") or not state.get("normalized_data"):
        add_timeline_event(state, "Skipped coherence check due to missing baseline data.", "completed")
        state["next_action"] = "standard_analysis" # Default route
        return state

    baseline = state["channel_baseline"]
    channel_name = state["normalized_data"].channel.channelName
    subscribers = state["normalized_data"].channel.subscribers
    
    # Check if the channel classification already exists
    if "isAnomalousGiant" not in state["findings"]:
        state["findings"]["isAnomalousGiant"] = False
        state["findings"]["coherenceRedFlags"] = []
        state["findings"]["coherenceScore"] = 1.0

    # --- 1. Metric Coherence Check (T-Series case) ---
    
    # Ratio is based on historical average views from the baseline
    sub_to_view_ratio = baseline.get("subscriberToViewRatio", 0)
    
    is_anomalous_giant = False
    coherence_score = 1.0
    red_flags: List[str] = []

    if sub_to_view_ratio < ANOMALOUS_GIANT_THRESHOLD:
        is_anomalous_giant = True
        coherence_score = 0.1  # Very low score (10% coherent)
        red_flags.append("DEAD_SUBSCRIBER_RATIO")
        logger.warning("Flagged as Anomalous Giant", channel=channel_name, ratio=sub_to_view_ratio)

    elif sub_to_view_ratio < HEALTHY_RATIO_LOWER_BOUND:
        # If below lower bound but above the extreme threshold
        coherence_score = 0.5 
        red_flags.append("LOW_ENGAGEMENT_RATE")
        logger.warning("Low Engagement Ratio Detected", channel=channel_name, ratio=sub_to_view_ratio)

    # Calculate coherence score (1.0 = perfect, 0.0 = terrible)
    # Simple linear decay based on deviation from a healthy (0.10) median
    coherence_score = min(1.0, max(0.1, sub_to_view_ratio / 0.10))

    # --- 2. Update State and Decide Routing Weights ---

    state["findings"]["isAnomalousGiant"] = is_anomalous_giant
    state["findings"]["coherenceRedFlags"] = red_flags
    state["findings"]["coherenceScore"] = coherence_score
    
    # Implement Agentic Decision Logic: Adjust Scoring Weights
    if is_anomalous_giant:
        # De-emphasize velocity (absolute numbers are meaningless) -> Focus on user quality
        state["scoring_weights"] = {
            "velocity_signals": 0.10,      # Low emphasis
            "user_quality": 0.35,          # High emphasis
            "network_patterns": 0.25,
            "engagement_quality": 0.20,
            "historical_patterns": 0.10
        }
        state["next_action"] = "deep_analysis"
        action = f"Channel (Subs: {subscribers}) flagged as ANOMALOUS_GIANT (Ratio: {sub_to_view_ratio:.4f}). Switched to Deep Analysis weights."
    else:
        # Standard weights for normal creators
        state["scoring_weights"] = {
            "velocity_signals": 0.25,      
            "user_quality": 0.20,
            "network_patterns": 0.20,
            "engagement_quality": 0.15,
            "historical_patterns": 0.20
        }
        state["next_action"] = "standard_analysis"
        action = f"Channel metrics coherent (Ratio: {sub_to_view_ratio:.4f}). Assigned Standard Analysis weights."

    add_timeline_event(state, action, "completed")
    
    # The LangGraph router will now use state["next_action"]
    return state