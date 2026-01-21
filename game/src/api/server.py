import os
import uvicorn
from fastapi import FastAPI, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, Dict, Any
from game.src.orchestrator.orchestrator import GameOrchestrator

app = FastAPI(title="ChoicePilot Game Engine")

# CORS for development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize Orchestrator
base_path = os.getcwd()
content_path = os.path.join(base_path, "game", "content")
orchestrator = GameOrchestrator(content_path, use_mock=False)

class CreateSessionRequest(BaseModel):
    user_id: Optional[str] = None

class TurnRequest(BaseModel):
    choice_id: str
    user_text: Optional[str] = None

class SwitchNodeRequest(BaseModel):
    node_id: str

# Mount Static Files
app.mount("/static", StaticFiles(directory="game/src/api/static"), name="static")

@app.get("/")
def read_root():
    return {"message": "ChoicePilot Engine Ready. Go to /static/index.html to play.", "status": "ok"}

@app.post("/v1/sessions")
def create_session(request: CreateSessionRequest):
    try:
        initial_turn = orchestrator.start_new_session()
        return {
            "session_id": "session_001",
            "initial_turn": initial_turn
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/v1/sessions/{session_id}/tree")
def get_tree(session_id: str):
    return orchestrator.get_tree_data()

@app.get("/v1/sessions/{session_id}/export")
def export_session(session_id: str):
    try:
        return orchestrator.export_session_json()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/v1/sessions/{session_id}/switch")
def switch_node(session_id: str, request: SwitchNodeRequest):
    try:
        response = orchestrator.switch_to_node(request.node_id)
        return response
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/v1/sessions/{session_id}/turns")
def post_turn(session_id: str, request: TurnRequest):
    try:
        response = orchestrator.submit_turn(request.choice_id, request.user_text or "")
        return response
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    uvicorn.run("game.src.api.server:app", host="0.0.0.0", port=8000, reload=True)
