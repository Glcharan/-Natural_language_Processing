"""
api/routes/assistant.py  –  AI Security Assistant chat endpoint
"""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from typing import Optional
from backend.auth.dependencies import require_viewer
from backend.services.ai_assistant import chat, generate_incident_report

router = APIRouter(prefix="/api/assistant", tags=["AI Assistant"])


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)
    context: Optional[dict] = None


class ReportRequest(BaseModel):
    alert: dict


@router.post("/chat")
async def assistant_chat(req: ChatRequest, _=Depends(require_viewer)):
    """Chat with the AI security assistant."""
    try:
        response = await chat(req.message, req.context)
        return {"response": response}
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail="AI assistant is currently unavailable. Check OPENAI_API_KEY configuration.",
        )


@router.post("/incident-report")
async def incident_report(req: ReportRequest, _=Depends(require_viewer)):
    """Generate a structured incident report for an alert."""
    try:
        report = await generate_incident_report(req.alert)
        return {"report": report}
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail="Report generation failed. AI assistant may be unavailable.",
        )
