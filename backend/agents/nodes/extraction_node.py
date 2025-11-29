import base64
import os
from langchain_core.messages import HumanMessage
from backend.agents.state import VerificationState
from backend.utils.gemini_client import get_gemini_model

def encode_image(image_path):
    """Helper to read image as base64 string"""
    with open(image_path, "rb") as image_file:
        return base64.b64encode(image_file.read()).decode('utf-8')

def extraction_node(state: VerificationState):
    """
    Analyzes the input (Image/Text) to produce visual description and OCR.
    """
    print("--- 👁️ NODE: Extraction ---")
    
    llm = get_gemini_model()
    media_path = state.get("media_file")
    user_context = state.get("user_context", "")
    
    # 1. CASE: Image Input
    if media_path and os.path.exists(media_path):
        print(f"📸 Analyzing Image: {media_path}")
        
        # Prepare the prompt for Vision + OCR
        prompt = """
        Analyze this image for a crisis verification system.
        1. VISUAL_DESCRIPTION: Describe exactly what is happening in the image. Key objects, scenery, crowd behavior, disaster signs.
        2. EXTRACTED_TEXT: Transcription of any text visible in the image (signs, chyrons, screenshots).
        
        Output format:
        VISUAL_DESCRIPTION: [Description here]
        EXTRACTED_TEXT: [Text here]
        """
        
        # Send to Gemini (Image + Text)
        image_data = encode_image(media_path)
        message = HumanMessage(
            content=[
                {"type": "text", "text": prompt},
                {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{image_data}"}}
            ]
        )
        
        response = llm.invoke([message])
        content = response.content
        
        # Simple parsing (Hackathon style)
        # We split by the keywords we asked for
        if "EXTRACTED_TEXT:" in content:
            parts = content.split("EXTRACTED_TEXT:")
            visual_desc = parts[0].replace("VISUAL_DESCRIPTION:", "").strip()
            ocr_text = parts[1].strip()
        else:
            visual_desc = content
            ocr_text = ""
            
        return {
            "visual_description": visual_desc,
            "ocr_text": ocr_text,
            "reasoning_steps": ["📸 Analyzed image content and extracted text."]
        }

    # 2. CASE: Text Only
    else:
        print("📝 Analyzing Text Input Only")
        return {
            "visual_description": "No image provided.",
            "ocr_text": "No image provided.",
            "reasoning_steps": ["📝 Processed text-only input."]
        }