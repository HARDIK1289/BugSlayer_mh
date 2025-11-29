from langchain_core.messages import HumanMessage
from backend.agents.state import VerificationState
from backend.utils.gemini_client import get_gemini_model

def claim_synthesizer(state: VerificationState):
    """
    Synthesizes a clear, verifiable claim from the extracted text and user context.
    """
    print("--- 🧠 NODE: Claim Synthesis ---")
    
    llm = get_gemini_model()
    
    # Gather inputs
    user_context = state.get("user_context", "No context provided.")
    ocr_text = state.get("ocr_text", "")
    visual_desc = state.get("visual_description", "")
    
    # Prompt Gemini to be a Fact-Checking Analyst
    prompt = f"""
    You are a Crisis Verification Analyst. Analyze these inputs and formulate a core claim to verify.
    
    INPUTS:
    - User Context: {user_context}
    - Image Text (OCR): {ocr_text}
    - Visual Description: {visual_desc}
    
    TASK:
    1. Identify the PRIMARY CLAIM (1 sentence).
    2. Extract key components (Location, Date, Event, Entities).
    
    OUTPUT FORMAT:
    CLAIM: [The clear, verifiable statement]
    COMPONENTS: [Key entities like 'Mumbai', 'Flood', '2024']
    """
    
    response = llm.invoke(prompt)
    content = response.content
    
    # Simple parsing
    primary_claim = "Could not synthesize claim."
    components = {}
    
    lines = content.split('\n')
    for line in lines:
        if line.startswith("CLAIM:"):
            primary_claim = line.replace("CLAIM:", "").strip()
        elif line.startswith("COMPONENTS:"):
            # Just keeping it as a string for hackathon simplicity
            components = {"extracted": line.replace("COMPONENTS:", "").strip()}
            
    return {
        "primary_claim": primary_claim,
        "claim_components": components,
        "reasoning_steps": [f"🧠 Synthesized claim: {primary_claim}"]
    }