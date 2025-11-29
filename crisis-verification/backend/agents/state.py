import operator
from typing import Annotated, TypedDict, List, Dict, Optional, Any

class VerificationState(TypedDict):
    # --- 1. Inputs ---
    media_file: Optional[str]
    user_context: Optional[str]
    platform_name: Optional[str]
    source_url: Optional[str]
    
    # --- 2. Extracted Data ---
    ocr_text: Optional[str]
    visual_description: Optional[str]
    metadata: Dict[str, Any]
    
    # --- 3. Analysis ---
    primary_claim: Optional[str]
    claim_components: Dict[str, Any]
    
    # --- 4. Agent Logic Tracking ---
    # Annotated[..., operator.add] means "append to list", don't overwrite
    tools_executed: Annotated[List[str], operator.add] 
    loop_count: int
    current_plan: List[str]
    
    # --- 5. Findings (The Evidence) ---
    reverse_image_results: Optional[Dict[str, Any]]
    # We append web results because we might search multiple times
    web_search_results: Annotated[List[Dict[str, Any]], operator.add]
    official_source_results: Optional[Dict[str, Any]]
    
    # --- 6. Assessment ---
    confidence: int
    should_continue: bool
    verdict: Optional[str]
    credibility_score: int
    
    # --- 7. Output ---
    final_report: Optional[str]
    # We append reasoning steps to show the user the "Thinking..." log
    reasoning_steps: Annotated[List[str], operator.add]