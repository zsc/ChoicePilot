from game.src.orchestrator.content_loader import ContentLoader
from game.src.providers.mock_llm import MockLLMProvider
from typing import Dict, Any

class GameOrchestrator:
    def __init__(self, content_dir: str):
        self.loader = ContentLoader(content_dir)
        self.llm = MockLLMProvider()
        
        # Simple in-memory session state
        self.current_chapter = 1
        self.current_level = 1
        self.history = []

    def start_new_session(self):
        self.current_chapter = 1
        self.current_level = 1
        self.history = []
        # Load initial context
        self.loader.load_chapter(self.current_chapter)
        return self._run_turn(user_input="START_SESSION")

    def submit_turn(self, choice_id: str, user_text: str = "") -> Dict[str, Any]:
        user_input = f"{choice_id}: {user_text}"
        return self._run_turn(user_input)

    def _run_turn(self, user_input: str) -> Dict[str, Any]:
        # 1. Get LLM response
        response = self.llm.generate_response(
            self.current_chapter, 
            self.current_level, 
            user_input
        )

        # 2. Update internal state based on response (Simplified logic for demo)
        # In a real app, we would parse state_update from LLM
        if user_input != "START_SESSION":
            # Simple logic to advance level for demo purposes
            if self.current_level == 1:
                self.current_level = 2
            else:
                # End of demo loop or just stay on level 2
                pass

        # 3. Log history
        self.history.append({
            "chapter": self.current_chapter,
            "level": self.current_level,
            "input": user_input,
            "response": response
        })

        return response
