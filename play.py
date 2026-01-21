#!/usr/bin/env python3
import sys
import os

# Add the current directory to sys.path to ensure imports work
sys.path.append(os.getcwd())

from game.src.orchestrator.orchestrator import GameOrchestrator

def print_separator():
    print("-" * 60)

def main():
    print_separator()
    print(" 🚗  Welcome to ChoicePilot - Interactive Drive Demo  🚗")
    print_separator()

    # Initialize
    base_path = os.path.dirname(os.path.abspath(__file__))
    content_path = os.path.join(base_path, "game", "content")
    
    try:
        engine = GameOrchestrator(content_path)
    except FileNotFoundError as e:
        print(f"Error: {e}")
        print("Please ensure you are running this from the project root.")
        return

    # Start Game
    response = engine.start_new_session()
    
    while True:
        ui = response.get("ui", {})
        
        # Display Scene
        print(f"\n📍 {ui.get('scene_title', 'Unknown Scene')}")
        print_separator()
        print(ui.get("narration_markdown", ""))
        print_separator()

        # Display Choices
        choices = ui.get("choices", [])
        if not choices:
            print("To be continued... (Demo End)")
            break

        print("Options:")
        for idx, choice in enumerate(choices):
            print(f"  [{idx + 1}] {choice['label']} ({choice.get('hint', '')})")
        
        # Get Input
        while True:
            try:
                user_in = input("\nYour Choice (1-3) > ").strip()
                if user_in.lower() in ['q', 'quit', 'exit']:
                    print("Goodbye!")
                    return
                
                sel_idx = int(user_in) - 1
                if 0 <= sel_idx < len(choices):
                    selected_choice = choices[sel_idx]
                    break
                else:
                    print("Invalid selection.")
            except ValueError:
                print("Please enter a number.")

        # Process Turn
        print(f"\n... Executing choice: {selected_choice['label']} ...")
        response = engine.submit_turn(selected_choice['id'])

if __name__ == "__main__":
    main()
