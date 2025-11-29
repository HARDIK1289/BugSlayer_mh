from backend.app.models.state import AnalysisState # VITAL FIX: State must be imported!
from backend.app.agents.data_orchestrator import add_timeline_event
from backend.app.utils.logger import logger
import pandas as pd
import numpy as np
from datetime import datetime, timezone
from typing import Dict, Any, Literal, Optional

# --- Configuration Constants ---
# Lookback window for burstiness calculation (e.g., 24 hours)
BURST_WINDOW_HOURS = 24

# --- Helper Functions ---

def calculate_burstiness(df: pd.DataFrame, post_publish_time: datetime, current_baseline: Dict[str, Any], state: AnalysisState) -> Dict[str, Any]:
    """
    Calculates metrics related to engagement velocity and burstiness.
    FIXED: Now accepts 'state' argument.
    """
    
    if df.empty:
        return {"burstinessScore": 0.0, "deviationScore": 0.0, "totalEvents": 0}

    # 1. Prepare Time-Series Data
    df['timestamp'] = pd.to_datetime(df['timestamp'], utc=True)
    df = df.set_index('timestamp')
    
    # Calculate the lifetime of the post for analysis
    # post_lifetime = (datetime.now(timezone.utc) - post_publish_time) # Not directly used
    
    # Resample events into hourly bins (counts per hour)
    hourly_counts = df.resample('1h').size()
    
    # 2. Burstiness Detection (Focusing on the first 24 hours or total lifespan)
    
    # Use the first 'BURST_WINDOW_HOURS' for analysis, or the post's actual lifetime.
    analysis_window = hourly_counts.head(BURST_WINDOW_HOURS)
    
    if analysis_window.empty:
        return {"burstinessScore": 0.0, "deviationScore": 0.0, "totalEvents": len(df)}

    # Calculate Z-score to find anomalous hourly spikes
    mean_hourly_rate = analysis_window.mean()
    std_hourly_rate = analysis_window.std()
    
    if std_hourly_rate == 0:
        burstiness_score = 0.0 
    else:
        # Find the highest spike (max deviation) and normalize it by the mean.
        max_spike = analysis_window.max()
        z_score_peak = (max_spike - mean_hourly_rate) / std_hourly_rate
        
        # Normalize Z-score to a 0-1 range (e.g., clamp at 3.0 standard deviations)
        burstiness_score = min(1.0, z_score_peak / 3.0) 

    # 3. Deviation from Channel Baseline (Velocity Check)
    # Access post views from the passed state object
    # FIX: Accesses normalized_data via state argument
    post_total_views = state["normalized_data"].post.viewCount 
    
    # Channel baseline view range (Q75 is the high-end normal)
    baseline_Q75 = current_baseline.get("typicalViewRange", {}).get("Q75", 0)
    
    deviation_score = 0.0
    if baseline_Q75 > 0:
        if post_total_views > baseline_Q75 * 1.5: # 50% above normal high end
            deviation_score = min(1.0, (post_total_views / baseline_Q75) - 1.5)
        
    return {
        "burstinessScore": round(burstiness_score, 4),
        "deviationScore": round(deviation_score, 4),
        "totalEventsAnalyzed": len(df),
        "meanHourlyRate": round(mean_hourly_rate, 2),
    }

# --- AGENT FUNCTION ---

async def timeline_analyzer_agent(state: AnalysisState) -> AnalysisState:
    """
    Analyzes engagement timestamps to detect burstiness and deviation from the channel baseline.
    """
    state["current_agent"] = "timeline_analyzer"

    normalized_data = state["normalized_data"]
    
    # 1. Create DataFrame from all engagements and calculate metrics
    raw_engagements = normalized_data.engagements
    df = pd.DataFrame([e.model_dump() for e in raw_engagements])
    
    post_publish_time = normalized_data.post.publishTime
    
    # 2. Calculate metrics
    # FIX: Pass the state object to the helper function
    analysis_results = calculate_burstiness(df, post_publish_time, state["channel_baseline"], state)
    
    burstiness_score = analysis_results["burstinessScore"]
    deviation_score = analysis_results["deviationScore"]
    
    # 3. Update State and Signals
    state["findings"]["timeline_analysis"] = analysis_results
    state["signals"]["burstinessScore"] = burstiness_score
    state["signals"]["channelDeviationScore"] = deviation_score
    
    # 4. Agentic Decision Logic: Route based on burstiness
    if burstiness_score > 0.7 or deviation_score > 0.5:
        state["next_action"] = "deep_dive_analysis" 
        action = f"High burstiness ({burstiness_score:.2f}) detected. Triggering deep network analysis."
    else:
        state["next_action"] = "user_profiler"
        action = f"Normal growth pattern observed (Burst: {burstiness_score:.2f}). Proceeding to user profiling."
        
    add_timeline_event(state, action, "completed")
    
    return state