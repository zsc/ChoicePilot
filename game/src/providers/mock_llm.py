import time
from typing import Dict, Any

class MockLLMProvider:
    """
    A simple mock provider that returns pre-scripted responses 
    based on the current state (chapter/level) for demonstration purposes.
    """
    def generate_response(self, chapter_id: int, level_id: int, user_input: str = "") -> Dict[str, Any]:
        # Simulate network latency
        time.sleep(0.5)

        if chapter_id == 1 and level_id == 1:
            return self._chapter1_level1_response(user_input)
        elif chapter_id == 1 and level_id == 2:
            return self._chapter1_level2_response(user_input)
        
        return self._default_response()

    def _chapter1_level1_response(self, user_input: str) -> Dict[str, Any]:
        # Logic to react to user input could be added here, 
        # but for a linear mock, we just return the initial state of the level
        # or a generic response to a choice.
        
        return {
            "ui": {
                "narration_markdown": "**[雾城早高峰]**\n\n窗外的雾气像是要吞没整个城市。车载闹钟不合时宜地响了第三遍。虽然自动驾驶已接管，但前方的红色刹车灯海洋让人绝望。\n\n系统提示：预计迟到概率 85%.",
                "scene_title": "迟到警报 - 驾驶舱",
                "choices": [
                    {
                        "id": "C1",
                        "label": "切换【激进模式】",
                        "hint": "抢每一个绿灯，可能引起不适",
                        "risk_note": "安全评分下降"
                    },
                    {
                        "id": "C2",
                        "label": "保持【平稳模式】",
                        "hint": "趁机处理邮件，接受迟到",
                        "risk_note": "准点率下降"
                    },
                    {
                        "id": "C3",
                        "label": "改道【海滨公路】",
                        "hint": "去买杯咖啡，风景好但更远",
                        "risk_note": "大幅偏航"
                    }
                ],
                "should_generate_image": False
            },
            "state_update": {
                "next_scene_id": "fog_cbd_traffic",
                "chapter_progress": {"chapter_id": 1, "level_id": 1, "advance": False}
            },
            "mcp_actions": []
        }

    def _chapter1_level2_response(self, user_input: str) -> Dict[str, Any]:
        return {
            "ui": {
                "narration_markdown": "**[立交桥的分岔口]**\n\n你做出了选择。车辆驶入复杂的立交桥系统。导航显示前方有三个匝道，分别通往不同的命运。\n\n你想怎么走？",
                "scene_title": "立交的三扇门",
                "choices": [{"id": "C1", "label": "走左侧快速路 (拥堵但直达)"},
                    {"id": "C2", "label": "走下层隧道 (信号弱)"}
                ],
                 "should_generate_image": True,
                 "image_prompt": "Futuristic highway interchange in heavy fog, cyberpunk style"
            },
            "state_update": {
                 "chapter_progress": {"chapter_id": 1, "level_id": 2, "advance": True}
            },
            "mcp_actions": [
                {
                    "tool": "navigation.plan",
                    "args": {"destination": "Office"}
                }
            ]
        }

    def _default_response(self) -> Dict[str, Any]:
        return {
            "ui": {
                "narration_markdown": "演示章节已结束。感谢试玩 ChoicePilot。",
                "scene_title": "End of Demo",
                "choices": [],
                "should_generate_image": False
            },
            "state_update": {},
             "mcp_actions": []
        }

