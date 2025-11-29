from fastapi import APIRouter, HTTPException
from fastapi.encoders import jsonable_encoder 
from backend.app.models.schemas import AnalysisRequest
from backend.app.agents.coordinator import groundtruth_app
from backend.app.utils.logger import logger
from uuid import uuid4
from datetime import datetime
from typing import Dict, Any

router = APIRouter()

async def run_groundtruth_workflow(initial_state: Dict[str, Any]) -> Dict[str, Any]:
    # Use ainvoke which is the standard async invocation
    return await groundtruth_app.ainvoke(initial_state)

@router.post("/analyze", summary="Start Analysis", response_model=Dict[str, Any])
async def start_analysis(request: AnalysisRequest) -> Dict[str, Any]:
    session_id = str(uuid4())
    
    # Basic State Init
    initial_state = {
        "sessionId": session_id, "input_type": request.input_type, "input_value": request.input_value,
        "normalized_data": None, "channel_baseline": None, "current_agent": "initialization", 
        "findings": {}, "signals": {}, "memory_context": {}, "intermediate_scores": {}, 
        "final_score": 0, "tier": "initializing", "confidence": 0.0, "reasoning_bullets": [], 
        "recommended_action": "Initializing...", "network_graph": None, "should_continue": True, 
        "needs_human_review": False, "scoring_weights": {},
        "process_timeline": [{"step": 0, "agent": "API", "action": "Start", "timestamp": datetime.now().isoformat(), "status": "completed"}],
    }
    
    logger.info("Request received", session_id=session_id)
    
    try:
        final_result = await run_groundtruth_workflow(initial_state)
    except Exception as e:
        logger.error("Workflow Crash", error=str(e))
        raise HTTPException(status_code=500, detail=f"Workflow Crash: {str(e)}")

    # Extract report
    final_report = final_result.get("final_report")
    
    if not final_report:
        # If report is missing, send the timeline so we see WHERE it failed
        return jsonable_encoder({
            "analysisResults": {
                "amplificationScore": 0,
                "tier": "ERROR",
                "reasoningBullets": ["Report Generation Failed - See Timeline"],
                "signals": {},
                "processTimeline": final_result.get("process_timeline", []),
                "recommendedAction": str(final_result.get("recommended_action", "Unknown Error"))
            },
            "channelContext": {"isAnomalousGiant": False, "baseline": {}}
        })
    
    return jsonable_encoder(final_report)