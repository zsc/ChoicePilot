import json
import uuid
import copy
from typing import Dict, Any, Optional, List
from game.src.orchestrator.content_loader import ContentLoader
from game.src.providers.hf_llm import HuggingFaceLLMProvider
from game.src.providers.hf_image import HuggingFaceImageProvider

class GameNode:
    def __init__(self, node_id: str, parent_id: Optional[str], 
                 chapter_id: int, level_id: int, 
                 state_snapshot: Dict[str, Any],
                 user_input: str, response: Dict[str, Any]):
        self.node_id = node_id
        self.parent_id = parent_id
        self.chapter_id = chapter_id
        self.level_id = level_id
        self.state_snapshot = state_snapshot
        self.user_input = user_input
        self.response = response
        self.children_ids: List[str] = []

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
        
        # Tree-based session state
        self.nodes: Dict[str, GameNode] = {}
        self.current_node_id: Optional[str] = None
        self.root_node_id: Optional[str] = None

    def start_new_session(self):
        self.nodes = {}
        self.current_node_id = None
        
        initial_state = {"inventory": [], "flags": {}}
        chapter_id = 1
        level_id = 1
        
        user_input = "START_SESSION: Begin the story at Chapter 1, Level 1."
        
        # Run generation
        response = self._generate_turn(chapter_id, level_id, initial_state, user_input)
        
        # Create Root Node
        node_id = str(uuid.uuid4())
        new_node = GameNode(
            node_id=node_id,
            parent_id=None,
            chapter_id=chapter_id,
            level_id=level_id,
            state_snapshot=initial_state,
            user_input=user_input,
            response=response
        )
        self.nodes[node_id] = new_node
        self.root_node_id = node_id
        self.current_node_id = node_id
        
        return response

    def submit_turn(self, choice_id: str, user_text: str = "") -> Dict[str, Any]:
        if not self.current_node_id:
            raise ValueError("Session not started")
            
        current_node = self.nodes[self.current_node_id]
        
        # Calculate Next State (based on current node's response + progression logic)
        # Note: In a real engine, we'd apply the specific deltas from the *previous* turn's output here
        # But for LLM-driven flow, we pass the current state snapshot and let LLM hallucinate next or assume continuity.
        # Ideally, we should update the snapshot based on the `state_update` of the current_node.response
        
        # 1. Update State from Previous Turn's Output
        prev_update = current_node.response.get("state_update", {})
        next_state = copy.deepcopy(current_node.state_snapshot)
        
        # Apply flags/inventory from previous turn (if any)
        # (Simplified logic: we just pass the snapshot. The LLM sees "Current State" in prompt)

        # 2. Determine Next Chapter/Level
        next_chapter = current_node.chapter_id
        next_level = current_node.level_id
        
        progress = prev_update.get("chapter_progress", {})
        if progress.get("advance", False):
            if next_level == 1: next_level = 2
            # Use specific IDs if provided
            if "level_id" in progress: next_level = progress["level_id"]
            if "chapter_id" in progress: next_chapter = progress["chapter_id"]

        user_input = f"User Choice ID: {choice_id}. Additional context: {user_text}"
        
        # 3. Generate New Response
        response = self._generate_turn(next_chapter, next_level, next_state, user_input)
        
        # 4. Create New Node
        new_node_id = str(uuid.uuid4())
        new_node = GameNode(
            node_id=new_node_id,
            parent_id=self.current_node_id,
            chapter_id=next_chapter,
            level_id=next_level,
            state_snapshot=next_state, # Logic: State at START of this turn
            user_input=user_input,
            response=response
        )
        
        # Link to parent
        self.nodes[new_node_id] = new_node
        current_node.children_ids.append(new_node_id)
        
        # Move Head
        self.current_node_id = new_node_id
        
        return response

    def get_linear_history(self) -> List[GameNode]:
        """
        Traverses back from current_node_id to root to build the linear history 
        of the current timeline.
        """
        history = []
        curr = self.current_node_id
        while curr:
            node = self.nodes.get(curr)
            if not node:
                break
            history.append(node)
            curr = node.parent_id
        return list(reversed(history))

    def export_session_json(self) -> Dict[str, Any]:
        """
        Exports the current linear timeline as a JSON-friendly structure.
        """
        history_nodes = self.get_linear_history()
        export_data = {
            "session_id": "current",
            "timeline": []
        }
        
        # Helper to find choice label
        def resolve_choice(node, raw_input):
            if not node.parent_id or node.parent_id not in self.nodes:
                return raw_input
            parent = self.nodes[node.parent_id]
            if "User Choice ID:" in raw_input:
                try:
                    cid = raw_input.split("User Choice ID:")[1].split(".")[0].strip()
                    for c in parent.response.get("ui", {}).get("choices", []):
                        if c["id"] == cid:
                            return f"Selected '{c['label']}' ({cid})"
                except:
                    pass
            return raw_input

        for node in history_nodes:
            resolved_input = resolve_choice(node, node.user_input)
            
            export_data["timeline"].append({
                "node_id": node.node_id,
                "chapter_id": node.chapter_id,
                "level_id": node.level_id,
                "user_input_raw": node.user_input,
                "user_action_resolved": resolved_input,
                "scene_title": node.response.get("ui", {}).get("scene_title", "Unknown"),
                "narration": node.response.get("ui", {}).get("narration_markdown", ""),
                "choices_offered": [c["label"] for c in node.response.get("ui", {}).get("choices", [])]
            })
            
        return export_data

    def _generate_turn(self, chapter_id: int, level_id: int, state: Dict, user_input: str) -> Dict[str, Any]:
        # Load Context
        chapter_data = self.loader.load_chapter(chapter_id)
        level_data = self.loader.get_level(chapter_id, level_id)
        
        # Build History Context (Last 5 turns)
        history_nodes = self.get_linear_history()
        recent_history = history_nodes[-5:] if history_nodes else []
        
        history_text = "STORY SO FAR (Most recent first):\n"
        
        # We need to resolve the *current* user_input's choice ID if possible for the prompt?
        # No, user_input is what comes IN. But for the *history logs* (previous turns), we need to resolve them.
        
        for i, node in enumerate(reversed(recent_history)):
            scene_title = node.response.get("ui", {}).get("scene_title", "Unknown")
            raw_input = node.user_input
            
            # Resolve Choice ID to Label if possible
            # We need to look at the *parent's* choices to find what this choice ID meant.
            action_desc = raw_input
            if node.parent_id and node.parent_id in self.nodes:
                parent_node = self.nodes[node.parent_id]
                parent_choices = parent_node.response.get("ui", {}).get("choices", [])
                
                # Extract Choice ID from "User Choice ID: C1..."
                if "User Choice ID:" in raw_input:
                    try:
                        # minimal parsing
                        extracted_id = raw_input.split("User Choice ID:")[1].split(".")[0].strip()
                        # find label
                        for c in parent_choices:
                            if c["id"] == extracted_id:
                                action_desc = f"User chose: '{c['label']}'"
                                break
                    except:
                        pass
            
            history_text += f"Turn -{i}: [{scene_title}] {action_desc}\n"
        
        system_prompt = self._build_system_prompt()
        developer_prompt = self._build_developer_prompt(chapter_data, level_data, state, history_text)
        
        # Enhance User Input with resolved label for the *current* turn if possible
        # (The user just clicked something. We want the LLM to know what that text was, not just C1)
        final_user_input = user_input
        if self.current_node_id and "User Choice ID:" in user_input:
             # The current head is the parent of the *to be generated* node
             curr_node = self.nodes[self.current_node_id]
             prev_choices = curr_node.response.get("ui", {}).get("choices", [])
             try:
                extracted_id = user_input.split("User Choice ID:")[1].split(".")[0].strip()
                for c in prev_choices:
                    if c["id"] == extracted_id:
                        final_user_input += f"\n(ACTION MEANING: The user selected '{c['label']}'. Continue the story based on this action.)"
                        break
             except:
                pass

        full_user_prompt = f"{developer_prompt}\n\nUser Input: {final_user_input}"

        # Call LLM
        if hasattr(self.llm, 'generate_response_real'):
             response = self.llm.generate_response(chapter_id, level_id, user_input)
        else:
             response = self.llm.generate_response(system_prompt, full_user_prompt)

        # Image Generation
        if self.image_provider and response.get("ui", {}).get("should_generate_image", False):
            prompt = response["ui"].get("image_prompt")
            if prompt:
                img_url = self.image_provider.generate_image(prompt)
                if img_url:
                    response["ui"]["image_url"] = img_url

        return response

    def switch_to_node(self, node_id: str) -> Dict[str, Any]:
        """
        Switches the current head to an existing node (Time Travel).
        Does NOT delete history.
        """
        if node_id not in self.nodes:
            raise ValueError(f"Node {node_id} not found")
            
        self.current_node_id = node_id
        return self.nodes[node_id].response

    def get_tree_data(self) -> Dict[str, Any]:
        """
        Returns the full tree structure and the current active node ID.
        """
        # We return a flat list of nodes for easier parsing on frontend, 
        # or a nested structure. Flat list with parent_id is often easier for UI to reconstruct.
        serialized_nodes = {}
        for nid, node in self.nodes.items():
            serialized_nodes[nid] = {
                "id": node.node_id,
                "parent_id": node.parent_id,
                "children_ids": node.children_ids,
                "scene_title": node.response.get("ui", {}).get("scene_title", "Unknown"),
                "summary": node.user_input[:30] + "..." if len(node.user_input) > 30 else node.user_input,
                "active": (nid == self.current_node_id)
            }
            
        return {
            "root_id": self.root_node_id,
            "current_id": self.current_node_id,
            "nodes": serialized_nodes
        }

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
    "chapter_progress": { "chapter_id": int, "level_id": int, "advance": boolean, "level_id_override": \"optional int\" }
  },
  "mcp_actions": []
}

IMPORTANT:
- Return ONLY valid JSON.
- If the user provides 'Additional Context', treat it as a direct Voice Command or sudden physical action.
"""

    def _build_developer_prompt(self, chapter_data: Dict, level_data: Dict, state: Dict, history_text: str = "") -> str:
        return f"""
=== STATIC BACKGROUND SETTING (DO NOT REPEAT IF STORY HAS MOVED ON) ===
Chapter {chapter_data.get('chapter_id')}: {chapter_data.get('title')}
Level {level_data.get('level_id')}: {level_data.get('title')}
Initial Goal: {level_data.get('goal')}
Initial Scene Description: {chapter_data.get('narrative_source', '')}

=== CURRENT STORY STATUS ===
{history_text}

=== CURRENT STATE ===
Inventory: {state.get('inventory')}
Flags: {state.get('flags')}

INSTRUCTION: 
Based on the 'CURRENT STORY STATUS' and the 'User Input', generate the NEXT turn. 
If the user's action deviates from the 'Initial Scene Description', FOLLOW THE USER'S ACTION, not the static description.
"""
