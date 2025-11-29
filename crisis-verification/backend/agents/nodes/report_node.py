from backend.agents.state import VerificationState
from backend.utils.gemini_client import get_gemini_model

def report_node(state: VerificationState):
    """
    Generates the final verification report.
    """
    print("--- 📝 NODE: Report Generation ---")
    
    llm = get_gemini_model()
    
    # Compile all evidence for the prompt
    claim = state.get("primary_claim")
    web_evidence = state.get("web_search_results", [])
    img_evidence = state.get("reverse_image_results", {})
    
    prompt = f"""
    You are a Crisis Verification Expert. Write a final report based on this evidence.
    
    CLAIM: {claim}
    
    EVIDENCE:
    - Web Search: {web_evidence}
    - Image Search: {img_evidence}
    
    TASK:
    1. Assign a Credibility Score (0-100).
    2. Verdict: (Verified True, Likely False, Misleading, Uncertain).
    3. Explanation: 2-3 sentences summarizing why.
    
    OUTPUT JSON format:
    {{
        "score": 85,
        "verdict": "Likely True",
        "explanation": "..."
    }}
    """
    
    response = llm.invoke(prompt)
    content = response.content
    
    # In a real app, we would parse JSON strictly. 
    # For now, we save the raw string.
    return {
        "final_report": content,
        "reasoning_steps": ["📝 Generated final verification report."]
    }