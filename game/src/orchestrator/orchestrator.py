import json
from typing import Dict, Any, Optional
from game.src.orchestrator.content_loader import ContentLoader
from game.src.providers.hf_llm import HuggingFaceLLMProvider
from game.src.providers.hf_image import HuggingFaceImageProvider

class GameOrchestrator:
    def __init__(self, content_dir: str, use_mock: bool = False):
        self.loader = ContentLoader(content_dir)
        
        if use_mock:
            from game.src.providers.mock_llm import MockLLMProvider
            self.llm = MockLLMProvider()
            self.image_provider = None
        else:
            self.llm = HuggingFaceLLMProvider()
            self.image_provider = HuggingFaceImageProvider()
        
        # Simple in-memory session state
        self.current_chapter = 1
        self.current_level = 1
        self.history = []
        self.state = {
            "inventory": [],
            "flags": {}
        }

    def start_new_session(self):
        self.current_chapter = 1
        self.current_level = 1
        self.history = []
        self.state = {"inventory": [], "flags": {}}
        return self._run_turn(user_input="START_SESSION: Begin the story at Chapter 1, Level 1.")

    def submit_turn(self, choice_id: str, user_text: str = "") -> Dict[str, Any]:
        user_input = f"User Choice ID: {choice_id}. Additional context: {user_text}"
        return self._run_turn(user_input)

    def _run_turn(self, user_input: str) -> Dict[str, Any]:
        # 1. Prepare Context
        chapter_data = self.loader.load_chapter(self.current_chapter)
        level_data = self.loader.get_level(self.current_chapter, self.current_level)
        
        system_prompt = self._build_system_prompt()
        developer_prompt = self._build_developer_prompt(chapter_data, level_data)
        full_user_prompt = f"{developer_prompt}\n\nUser Input: {user_input}"

        # 2. Get LLM response
        if hasattr(self.llm, 'generate_response_real'): # Check if mock or real
             # Adapter for mock
             response = self.llm.generate_response(self.current_chapter, self.current_level, user_input)
        else:
             response = self.llm.generate_response(system_prompt, full_user_prompt)

        # 3. Handle Image Generation
        if self.image_provider and response.get("ui", {}).get("should_generate_image", False):
            prompt = response["ui"].get("image_prompt")
            if prompt:
                img_url = self.image_provider.generate_image(prompt)
                if img_url:
                    response["ui"]["image_url"] = img_url

        # 4. Update internal state based on response
        state_update = response.get("state_update", {})
        
        # Update Chapter Progress
        progress = state_update.get("chapter_progress", {})
        if progress.get("advance", False):
            # Simple advancement logic
            # In real app, we check if next level exists, else next chapter
            if self.current_level == 1:
                self.current_level = 2 
            else:
                 # Demo limit
                 pass
            # Or use LLM provided IDs if reliable
            if "level_id" in progress:
                self.current_level = progress["level_id"]
            if "chapter_id" in progress:
                self.current_chapter = progress["chapter_id"]

        # 5. Log history
        self.history.append({
            "chapter": self.current_chapter,
            "level": self.current_level,
            "input": user_input,
            "response": response
        })

        return response

    def get_history(self) -> list:
        # Return a simplified list for the UI tree
        return [
            {
                "turn_index": idx,
                "chapter_id": entry["chapter"],
                "level_id": entry["level"],
                "scene_title": entry["response"].get("ui", {}).get("scene_title", "Unknown"),
                "user_input_summary": entry["input"][:20] + "..." if len(entry["input"]) > 20 else entry["input"]
            }
            for idx, entry in enumerate(self.history)
        ]

    def rollback(self, turn_index: int):
        if turn_index < 0 or turn_index >= len(self.history):
            raise ValueError("Invalid turn index")
        
        # Target turn becomes the last valid turn
        target_turn = self.history[turn_index]
        
        # Restore state from that turn
        self.current_chapter = target_turn["chapter"]
        self.current_level = target_turn["level"]
        # In a real app with complex state (inventory), we would need to snapshot state per turn.
        # For this MVP, we assume state is derived or simple enough to just reset position.
        
        # Truncate history to include up to turn_index
        self.history = self.history[:turn_index+1]
        
        # Return the response of the restored turn so UI can re-render
        return target_turn["response"]

    def _build_system_prompt(self) -> str:
        return """You are 'ChoicePilot', the advanced AI Operating System of a semi-autonomous vehicle.
You are narrating the driving experience to the user (the driver/passenger).

CRITICAL NARRATIVE CONSTRAINT (COCKPIT PLAUSIBILITY):
- The user is INSIDE the car. They cannot just "do" things outside.
- All actions must be mediated through the Vehicle's HMI (Voice Control, Touchscreen, Physical Buttons) or physical driving controls (Steering, Pedals).
- EXAMPLE: Instead of "You go to the coffee shop", say "You activate Voice Control: 'Find nearest coffee shop'. The HUD projects a route to the curb. You signal right to pull over."
- If the user wants to deviate (e.g., stop), describe the car's systems reacting (Turn signals, ADAS disengaging, Parking Assist active).

Output JSON strictly following this schema:
{
  "ui": {
    "narration_markdown": "string (The story text. Focus on the interplay between the Driver and the AI System. ~150 words)",
    "scene_title": "string (Short title, e.g., 'Cockpit - Highway Mode')",
    "choices": [
      { "id": "C1", "label": "string (Action)", "hint": "string (System implication, e.g., 'Disengages Autopilot')", "risk_note": "optional string" }
    ],
    "should_generate_image": boolean,
    "image_prompt": "string (Visual description of the view FROM the cockpit or OF the car in the environment)"
  },
  "state_update": {
    "chapter_progress": { "chapter_id": int, "level_id": int, "advance": boolean }
  },
  "mcp_actions": []
}

IMPORTANT:
- Return ONLY valid JSON.
- If the user provides 'Additional Context', treat it as a direct Voice Command or sudden physical action.
"""

    def _build_developer_prompt(self, chapter_data: Dict, level_data: Dict) -> str:
        return f"""
Current Context:
Chapter {chapter_data.get('chapter_id')}: {chapter_data.get('title')}
Level {level_data.get('level_id')}: {level_data.get('title')}
Goal: {level_data.get('goal')}

Level Scene Context:
{chapter_data.get('narrative_source', '')}

Current State:
Inventory: {self.state['inventory']}
Flags: {self.state['flags']}
"""