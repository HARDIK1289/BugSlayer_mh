from backend.app.models.state import AnalysisState
from backend.app.agents.data_orchestrator import add_timeline_event
from backend.app.utils.logger import logger
from backend.app.config.settings import settings
from google import genai 
from google.genai import types 
import json
import os 
# VITAL FIX: Use the main Client for simplicity if Async causes path issues, 
# but here we use the correct import path you discovered:
from google.genai import Client

# --- Mock Generator ---
def generate_mock_reasoning(state: AnalysisState) -> list:
    is_giant = state["findings"].get("isAnomalousGiant", False)
    burst = state["signals"].get("burstinessScore", 0)
    reasons = []
    if is_giant: reasons.append(f"Channel classified as ANOMALOUS GIANT.")
    if burst > 0.7: reasons.append(f"Extreme burstiness detected ({burst:.2f}).")
    reasons.append(f"Final Score: {state.get('final_score')}/100.")
    return reasons

# --- Client Setup ---
GEMINI_CLIENT = None
if settings.GEMINI_API_KEY:
    os.environ['GEMINI_API_KEY'] = settings.GEMINI_API_KEY
    try:
        # Using standard Client to avoid import errors, wrapping in async function works fine
        GEMINI_CLIENT = Client(api_key=settings.GEMINI_API_KEY)
    except Exception as e:
        logger.error("Gemini Client Init Failed", error=str(e))

# --- AGENT FUNCTION ---
async def explanation_generator_agent(state: AnalysisState) -> AnalysisState:
    state["current_agent"] = "explanation_generator"
    
    # Prepare Input (Simplified)
    llm_input = {
        "score": state.get("final_score"),
        "signals": state.get("signals", {}),
        "context": state["normalized_data"].channel.channelName
    }
    
    user_prompt = f"Explain this integrity score: {json.dumps(llm_input)}. Return JSON with key 'reasoning_bullets' (list of strings)."

    if GEMINI_CLIENT:
        try:
            # Using the standard client in async loop
            response = GEMINI_CLIENT.models.generate_content(
                model=settings.GEMINI_MODEL,
                contents=user_prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json"
                )
            )
            data = json.loads(response.text)
            state["reasoning_bullets"] = data.get("reasoning_bullets", [])
            add_timeline_event(state, "LLM analysis complete.", "completed")
        except Exception as e:
            logger.error("LLM Call Failed", error=str(e))
            state["reasoning_bullets"] = generate_mock_reasoning(state)
            add_timeline_event(state, "LLM failed, using fallback.", "completed")
    else:
        state["reasoning_bullets"] = generate_mock_reasoning(state)
        add_timeline_event(state, "LLM skipped (no client).", "completed")
        
    state["next_action"] = "report_builder"
    return state