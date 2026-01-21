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

2.  **配置 API Key (重要)**:
    你需要 Hugging Face Token 才能使用真实模型。
    ```bash
    export HF_TOKEN="your_huggingface_token_here"
    ```
    或者将其写入 `~/.huggingface/token`。

3.  **启动 Web 服务**:
    ```bash
    python -m game.src.api.server
    ```

4.  **开始游玩**:
    打开浏览器访问: `http://localhost:8000/static/index.html`

    *如果 API Token 无效，系统可能会报错或无法生成图片。*

## 功能特性 (MVP)

*   **Web 互动界面**: 赛博朋克风格 UI，支持实时生图。
*   **真实 LLM 驱动**: 接入 Qwen/Qwen2.5-72B-Instruct 生成动态剧情。
*   **AI 生图**: 接入 Tongyi-MAI/Z-Image-Turbo 生成场景配图。
*   **8章×5关** 互动剧情框架
*   **用户偏好系统**: 记录并根据用户选择更新偏好画像

## 规格文档

详细设计请参考 [CLAUDE.md](./CLAUDE.md)。
