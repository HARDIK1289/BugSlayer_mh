from pydantic import BaseModel
from typing import Optional, Dict, Any

class VerifyRequest(BaseModel):
    user_context: Optional[str] = None
    source_url: Optional[str] = None
    platform: Optional[str] = None

class VerifyResponse(BaseModel):
    status: str
    claim: Optional[str]
    report: Optional[Dict[str, Any]] # The JSON report
    score: Optional[int]
    verdict: Optional[str]