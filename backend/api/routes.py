import shutil
import os
import json
from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from backend.agents.graph import app as agent_app
from backend.api.schemas import VerifyResponse

router = APIRouter()

UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

@router.post("/verify", response_model=VerifyResponse)
async def verify_content(
    file: UploadFile = File(None),
    user_context: str = Form(None),
    source_url: str = Form(None)
):
    print(f"📥 API Received Request. File: {file.filename if file else 'None'}")
    
    # 1. Save Uploaded File (if any)
    media_path = None
    if file:
        file_location = f"{UPLOAD_DIR}/{file.filename}"
        with open(file_location, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        media_path = file_location

    # 2. Prepare Agent Input
    # Note: We initialize empty lists for the agent's memory
    inputs = {
        "media_file": media_path,
        "user_context": user_context,
        "source_url": source_url,
        "reasoning_steps": [],
        "tools_executed": [],
        "web_search_results": []
    }
    
    # 3. Run the Agent (Sync for hackathon simplicity)
    try:
        final_state = agent_app.invoke(inputs)
        
        # 4. Parse the output
        # The report is a JSON string, we try to parse it to object
        raw_report = final_state.get("final_report", "{}")
        
        # Clean up markdown code blocks if Gemini added them
        if "```json" in raw_report:
            raw_report = raw_report.replace("```json", "").replace("```", "")
            
        try:
            report_json = json.loads(raw_report)
        except:
            report_json = {"raw_text": raw_report}
            
        return {
            "status": "success",
            "claim": final_state.get("primary_claim"),
            "report": report_json,
            "score": report_json.get("score", 0),
            "verdict": report_json.get("verdict", "Unknown")
        }
        
    except Exception as e:
        print(f"❌ API Error: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))