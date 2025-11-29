from backend.app.models.state import AnalysisState
from backend.app.agents.data_orchestrator import add_timeline_event
from backend.app.utils.logger import logger
from typing import Dict, Any, List

# --- Default Scoring Weights (Used if Metric Coherence fails) ---
DEFAULT_SCORING_WEIGHTS = {
    "burstinessScore": 0.25,
    "newAccountRatio": 0.20,
    "repeatBoostersRatio": 0.25,
    "suspiciousClusterPresence": 0.20,
    "channelDeviationScore": 0.05,
}
CONFIDENCE_THRESHOLD = 0.85 # Confidence level required to finalize report

# --- Helper Functions ---

def calculate_final_score(state: AnalysisState) -> Dict[str, Any]:
    """
    Aggregates all signals using weighted scoring model (dynamic weights).
    """
    
    signals = state.get("signals", {})
    
    # 1. Get Dynamic Weights
    # If Metric Coherence ran, it set specific weights in state["scoring_weights"]
    weights = state.get("scoring_weights", DEFAULT_SCORING_WEIGHTS)
    
    base_score = 0.0
    total_weight = 0.0

    # 2. Calculate Weighted Sum
    # Note: We map weights from the conceptual names in the plan (e.g., 'velocity_signals')
    # to the specific signals in the state (e.g., 'burstinessScore').
    
    score_components = {
        "burstinessScore": weights.get("velocity_signals", DEFAULT_SCORING_WEIGHTS["burstinessScore"]),
        "newAccountRatio": weights.get("user_quality", DEFAULT_SCORING_WEIGHTS["newAccountRatio"]),
        "repeatBoostersRatio": weights.get("historical_patterns", DEFAULT_SCORING_WEIGHTS["repeatBoostersRatio"]),
        "suspiciousClusterPresence": weights.get("network_patterns", DEFAULT_SCORING_WEIGHTS["suspiciousClusterPresence"]),
        "channelDeviationScore": weights.get("velocity_signals", DEFAULT_SCORING_WEIGHTS["channelDeviationScore"]),
        # Assuming other scores (like engagement quality) default to 0 for now
    }
    
    for signal_name, weight in score_components.items():
        signal_value = signals.get(signal_name, 0.0) # Default signal value is 0.0
        base_score += signal_value * weight
        total_weight += weight
        
    # Normalize score (in case weights don't sum to 1.0) and convert to 0-100 range
    if total_weight == 0:
        amplification_score = 0
    else:
        normalized_base_score = base_score / total_weight
        amplification_score = int(min(100, normalized_base_score * 100))

    # 3. Determine Tier
    if amplification_score <= 30:
        tier = "mostly_organic"
        confidence = 0.95
    elif amplification_score <= 70:
        tier = "mixed_suspicious"
        confidence = 0.75
    else:
        tier = "likely_artificial"
        confidence = 0.85

    return {
        "amplificationScore": amplification_score,
        "tier": tier,
        "confidence": round(confidence, 2)
    }

# --- AGENT FUNCTION ---

async def anomaly_scorer_agent(state: AnalysisState) -> AnalysisState:
    """
    Aggregates all signals and determines the final amplification score and tier.
    """
    state["current_agent"] = "anomaly_scorer"

    # 1. Calculate Score
    score_results = calculate_final_score(state)
    
    # 2. Update State
    state["final_score"] = score_results["amplificationScore"]
    state["tier"] = score_results["tier"]
    state["confidence"] = score_results["confidence"]
    
    action = f"Final score calculated: {state['final_score']}/100 ({state['tier']})."
    
    # 3. Agentic Decision: Should we look for context?
    # If score is high/medium, context scanning is required to validate organic spread.
    if state["final_score"] > 30 and state["confidence"] < CONFIDENCE_THRESHOLD:
        state["next_action"] = "context_scanner"
        action += " Triggering context scan for external catalysts."
    else:
        # High confidence or mostly organic -> Skip context scan
        state["next_action"] = "explanation_generator"
        action += " Skipping context scan due to high confidence/low suspicion."

    add_timeline_event(state, action, "completed")
    
    return state