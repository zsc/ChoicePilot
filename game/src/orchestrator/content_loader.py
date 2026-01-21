import yaml
import os
from typing import Dict, Any, List

class ContentLoader:
    def __init__(self, content_dir: str):
        self.content_dir = content_dir
        self.chapters: Dict[int, Any] = {}

    def load_chapter(self, chapter_id: int) -> Dict[str, Any]:
        if chapter_id in self.chapters:
            return self.chapters[chapter_id]

        file_path = os.path.join(self.content_dir, f"chapter{chapter_id}.md")
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"Chapter file not found: {file_path}")

        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # Parse Front Matter (assumes --- at start and end of yaml block)
        parts = content.split('---')
        if len(parts) < 3:
            raise ValueError(f"Invalid chapter format in {file_path}")

        yaml_content = parts[1]
        data = yaml.safe_load(yaml_content)
        
        # Add narrative text if needed (parts[2])
        data['narrative_source'] = parts[2].strip()
        
        self.chapters[chapter_id] = data
        return data

    def get_level(self, chapter_id: int, level_id: int) -> Dict[str, Any]:
        chapter = self.load_chapter(chapter_id)
        for level in chapter.get('levels', []):
            if level['level_id'] == level_id:
                return level
        raise ValueError(f"Level {level_id} not found in chapter {chapter_id}")
