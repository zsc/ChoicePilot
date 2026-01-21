import uvicorn
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, List, Dict, Any

app = FastAPI(title="ChoicePilot Game Engine")

class CreateSessionRequest(BaseModel):
    user_id: Optional[str] = None
    mode: Optional[Dict[str, Any]] = None

class TurnRequest(BaseModel):
    choice_id: str
    user_text: Optional[str] = None

@app.get("/")
def read_root():
    return {"message": "ChoicePilot Engine Ready", "status": "ok"}

@app.post("/v1/sessions")
def create_session(request: CreateSessionRequest):
    # Stub implementation
    return {
        "session_id": "stub_session_123",
        "status": "created",
        "current": {"chapter_id": 1, "level_id": 1}
    }

@app.post("/v1/sessions/{session_id}/turns")
def post_turn(session_id: str, request: TurnRequest):
    # Stub implementation
    return {
        "ui": {
            "narration_markdown": "This is a stub response. The engine is running.",
            "choices": [{"id": "C1", "label": "Continue"}],
            "scene_title": "Stub Scene"
        },
        "route_candidates": [],
        "image": {"status": "pending"},
        "progress": {"chapter_id": 1, "level_id": 1}
    }

@app.get("/v1/sessions/{session_id}/profile")
def get_profile(session_id: str):
    return {"weights": {"efficiency": 0.5, "comfort": 0.5}}

if __name__ == "__main__":
    uvicorn.run("game.src.api.server:app", host="0.0.0.0", port=8000, reload=True)
