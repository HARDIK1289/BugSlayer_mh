from backend.app.models.state import AnalysisState
from backend.app.agents.data_orchestrator import add_timeline_event
from backend.app.utils.logger import logger
from datetime import datetime, timezone
from typing import Dict, Any, List

# --- Configuration Constants ---
# Threshold for considering an account "new" or "low-quality"
NEW_ACCOUNT_THRESHOLD_DAYS = 30
LOW_REPUTATION_SCORE_THRESHOLD = 0.1

# --- Helper Functions ---

def analyze_user_metrics(state: AnalysisState) -> Dict[str, float]:
    """
    Analyzes all users in the state and calculates key ratios for abuse detection.
    """
    users = state["normalized_data"].users
    engagements = state["normalized_data"].engagements
    
    if not users:
        return {"newAccountRatio": 0.0, "lowReputationRatio": 0.0, "totalUsers": 0}

    total_users = len(users)
    new_account_count = 0
    low_reputation_count = 0
    
    # In this phase, we rely on the default/placeholder values in UserMetadata
    # as we currently don't fetch specific age/reputation for every commenter.
    # We primarily look for bot patterns (e.g., username convention) but rely on defaults here.
    
    for user_id, user_data in users.items():
        # Check for placeholder age (0 in our current fetcher) or actual low age
        if user_data.accountAgeDays <= NEW_ACCOUNT_THRESHOLD_DAYS:
            new_account_count += 1
            
        if user_data.reputationScore < LOW_REPUTATION_SCORE_THRESHOLD:
            low_reputation_count += 1
            
        # Add checks for basic bot patterns in username (if possible)
        # if "user" in user_data.username.lower() and re.search(r'\d{3,}', user_data.username):
        #   state["findings"]["bot_patterns"] += 1 

    # Key Ratios
    new_account_ratio = new_account_count / total_users
    low_reputation_ratio = low_reputation_count / total_users

    # Since all collected users currently default to age=0 and score=0 (as fetched from the simple comment API),
    # these ratios will often be 1.0, which means we must rely on Network Analysis next.
    
    return {
        "newAccountRatio": round(new_account_ratio, 4),
        "lowReputationRatio": round(low_reputation_ratio, 4),
        "totalUsers": total_users,
        "highQualityEarlyEngagers": 0.0 # Requires more complex logic later
    }

# --- AGENT FUNCTION ---

async def user_profiler_agent(state: AnalysisState) -> AnalysisState:
    """
    Profiles engaging users, calculates bot/new account ratios, and checks quality.
    """
    state["current_agent"] = "user_profiler"

    # 1. Calculate Ratios
    analysis_results = analyze_user_metrics(state)
    
    new_account_ratio = analysis_results["newAccountRatio"]
    
    # 2. Update State and Signals
    state["findings"]["user_profiling"] = analysis_results
    state["signals"]["newAccountRatio"] = new_account_ratio

    # 3. Agentic Decision Logic: Route based on suspicious ratio
    if new_account_ratio > 0.4:
        # High percentage of new or low-rep users found -> Trigger network analysis
        state["next_action"] = "network_mapper" 
        action = f"High percentage of low-quality/new users ({new_account_ratio:.2f}). Triggering Network Mapper."
    else:
        # User base seems diverse or existing -> Proceed to memory check
        state["next_action"] = "memory_matcher"
        action = f"User quality satisfactory (New Acc: {new_account_ratio:.2f}). Proceeding to Memory Matcher."
        
    add_timeline_event(state, action, "completed")
    
    return state