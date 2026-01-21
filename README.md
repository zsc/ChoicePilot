# ChoicePilot (互动剧情车载游戏)

这是一个基于 LLM 的互动剧情游戏引擎，专为车载环境设计。根据 `CLAUDE.md` 规格说明实现。

## 项目结构

遵循 MVP 最小可行架构：

```
game/
  content/       # 剧情内容 (Markdown + YAML Front Matter)
  schemas/       # JSON Schemas (LLM 输出验证)
  src/           # 源代码
    orchestrator/ # 游戏流程控制
    providers/    # LLM 适配器
    tools/        # MCP 工具 (导航, 自动驾驶, 生图)
    telemetry/    # 埋点与日志
    api/          # HTTP 服务接口
  tests/         # 测试用例
```

## 快速开始

1.  **安装依赖**:
    ```bash
    pip install -r requirements.txt
    ```

2.  **启动服务**:
    ```bash
    python -m game.src.api.server
    ```
    服务默认运行在 `http://localhost:8000`。

3.  **开始游玩 (CLI 演示版)**:
    直接运行根目录下的 `play.py` 脚本，体验第一章剧情：
    ```bash
    python play.py
    ```

## 功能特性 (MVP)

*   **8章×5关** 互动剧情框架
*   **LLM 驱动**: 生成叙事、选项及结构化动作
*   **模拟 MCP 工具**: 模拟导航、车辆控制、文生图能力
*   **用户偏好系统**: 记录并根据用户选择更新偏好画像

## 规格文档

详细设计请参考 [CLAUDE.md](./CLAUDE.md)。
