from typing import TypedDict, List, Dict, Optional, Literal, Any
from .schemas import NormalizedInputData, AnalysisRequest

class AnalysisState(TypedDict):
    """
    The core state object for the GroundTruth LangGraph workflow.
    All agents read from and write to this state.
    """
    # 1. Input & ID (Copied from AnalysisRequest)
    sessionId: str
    input_type: Literal["youtube_url", "reddit_url", "json_file"]
    input_value: str
    
    # 2. Data & Profiling
    normalized_data: Optional[NormalizedInputData]
    channel_baseline: Optional[Dict[str, Any]]  # Channel profiling results
    
    # 3. Progress Tracking
    current_agent: str
    process_timeline: List[Dict[str, Any]]
    
    # 4. Findings (Accumulated across agents)
    findings: Dict[str, Any] 
    signals: Dict[str, float] 
    memory_context: Dict[str, Any]
    
    # 5. Scores
    intermediate_scores: Dict[str, float]
    final_score: Optional[int]
    tier: Optional[str]
    confidence: Optional[float]
    
    # 6. Control Flow & Configuration
    next_action: str
    should_continue: bool
    needs_human_review: bool
    scoring_weights: Dict[str, float] 
    
    # 7. Output Preparation
    reasoning_bullets: List[str]
    recommended_action: Optional[str]
    network_graph: Optional[Dict]