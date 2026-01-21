# 完整软件 Spec（可交给 Gemini-cli + Codex 直接实现）

下面是一份**实现级**规格说明：定义组件、接口、数据结构、LLM 协议、MCP 工具、流程、性能、安全、测试。

---

## 1. 目标与非目标

### 1.1 目标（MVP 必须达成）

1. 可运行的“8章×5关”互动剧情游戏主循环
2. 每回合：用户输入 → LLM 生成（叙事+选项+结构化动作）→ 执行 MCP（导航/自动驾驶/可选生图）→ 返回 UI
3. 每回合采集偏好并更新 user preference profile（可解释、可导出）
4. 具备回滚（撤回一步）与澄清（解析不确定时的剧情式澄清）机制
5. 具备埋点/日志，能统计：每回合 token、耗时、选择分布、偏好收敛

### 1.2 非目标（MVP 不做或只做 stub）

* 真实车机 UI 的完整 HMI（可先用 Web/CLI）
* 真正接入量产自动驾驶栈（MVP 可用模拟器或 stub MCP server）
* 大规模内容运营后台（先做最小 admin 脚本）

---

## 2. 术语表（Glossary）

* **Turn / 回合**：一次用户输入（选择或补充）+ 系统响应
* **Level / 关卡**：一个主题挑战，可能包含 1–3 个回合
* **Chapter / 章节**：5 个关卡组成一章
* **Preference Profile**：用户偏好画像（可导出成规则+权重）
* **MCP Tools**：导航、自动驾驶、文生图等以工具方式被调用

---

## 3. 系统架构（组件划分）

### 3.1 推荐最小可行架构（服务端 1 个进程也能跑）

* **Game Orchestrator**（核心）

  * 管理 session、state、回合流程、调用 LLM、执行工具、落库与埋点
* **LLM Provider Adapter**

  * 支持 Gemini-cli（shell 调用）与未来可换 API
* **MCP Bridge / Tool Layer**

  * 提供统一工具接口：navigation / autodrive / image / telemetry
  * MVP 可先内置 stub（假导航、假自动驾驶）
* **Content Loader**

  * 读取 `index.md` + `chapter*.md`，解析成关卡卡片与事件池
* **UI Gateway**

  * MVP：HTTP + Web 前端 或 CLI
  * 后续：车机 HMI

### 3.2 目录结构（建议）

（语言无关；Codex 可按 TS 或 Python 实现）

```
/game
  /content
    index.md
    chapter1.md
    ...
    chapter8.md
  /schemas
    llm_output.schema.json
    preference.schema.json
    mcp_tools.schema.json
  /src
    /orchestrator
      session.ts|py
      turn_runner.ts|py
      state_store.ts|py
      content_loader.ts|py
    /providers
      gemini_cli.ts|py
      mock_llm.ts|py
      image_provider.ts|py
    /tools
      navigation_tool.ts|py
      autodrive_tool.ts|py
      image_tool.ts|py
    /telemetry
      logger.ts|py
      metrics.ts|py
    /api
      server.ts|py
      routes.ts|py
  /tests
    unit/
    integration/
```

---

## 4. 内容格式规范（chapter*.md 如何“可被程序消费”）

### 4.1 强烈建议：每章 MD 顶部加 YAML Front Matter（机器可读）

例：

```md
---
chapter_id: 1
title: 雾城早高峰：第一次同乘契约
theme_tags: [commute, city, efficiency_vs_comfort]
levels:
  - level_id: 1
    title: 迟到警报
    goal: 在“准点/舒适/停靠”之间做第一次权衡
    preference_targets:
      primary: punctuality_vs_comfort
      secondary: [stop_coffee, explain_level]
    scene_pool_ids: [fog_cbd_morning]
    event_pool_ids: [late_alarm, elevator_queue, coffee_shop]
  - level_id: 2
    title: 立交的三扇门
    ...
---
# 叙事素材（给人看的正文，可选）
...
```

> 程序只依赖 front matter 里的“卡片”。正文可作为作者可读素材，不必塞进上下文。

### 4.2 index.md 的作用

* 仅用于 human-readable 总览
* 程序入口以 `chapter*.md front matter` 为准（避免重复维护）

---

## 5. 核心数据模型（Data Models）

### 5.1 Session（一次游戏进程）

```json
{
  "session_id": "uuid",
  "user_id": "uuid_or_anon",
  "created_at": 1737420000,
  "current": {
    "chapter_id": 1,
    "level_id": 1,
    "turn_index": 0
  },
  "mode": {
    "narration_mode": "short",
    "image_policy": "per_scene_change",
    "safety_mode": "simulator|real_vehicle"
  },
  "state": {
    "world_seed": { "setting": "...", "props": [], "characters": [] },
    "inventory": [],
    "flags": {},
    "last_scene_id": "fog_cbd_morning"
  },
  "preference_profile": {
    "weights": { "efficiency": 0.2, "comfort": 0.6, "scenery": 0.1, "privacy": 0.8 },
    "hard_constraints": ["avoid_toll"],
    "dislikes": ["avoid_tunnel"],
    "explain_level": "minimal|normal|detailed"
  }
}
```

### 5.2 Turn Log（埋点与可回放）

```json
{
  "session_id": "uuid",
  "turn_id": "uuid",
  "timestamp": 1737420001,
  "input": {
    "user_text": "走海边吧，但别太绕",
    "choice_id": "C2"
  },
  "llm_usage": {
    "model": "gemini",
    "input_tokens": 1320,
    "output_tokens": 520,
    "latency_ms": 5200
  },
  "actions": [
    { "tool": "navigation.plan", "latency_ms": 220, "ok": true },
    { "tool": "autodrive.set_profile", "latency_ms": 80, "ok": true },
    { "tool": "image.generate", "latency_ms": 7000, "ok": true }
  ],
  "preference_delta": [
    { "key": "scenery", "delta": 0.15 },
    { "key": "efficiency", "delta": -0.05 }
  ],
  "output": {
    "scene_id": "coastal_road",
    "choices": ["C1", "C2", "C3"]
  }
}
```

---

## 6. LLM 交互协议（最关键：让 Codex 能直接照做）

### 6.1 设计原则

* 每回合 **single_call**：一次 LLM 输出同时包含

  1. 给用户看的叙事与选项
  2. 给系统用的结构化指令（偏好更新、工具调用草案、是否需要澄清）
* 如果 Gemini-cli 不支持工具调用：**用 JSON 自描述 tool_calls**，由 Orchestrator 执行

### 6.2 LLM 输出 JSON Schema（摘要版）

LLM 必须输出一个 JSON（或“JSON + 少量 markdown”，但建议纯 JSON）：

```json
{
  "ui": {
    "narration_markdown": "string",
    "scene_title": "string",
    "choices": [
      {
        "id": "C1",
        "label": "string",
        "hint": "string",
        "risk_note": "optional string"
      }
    ],
    "should_generate_image": true,
    "image_prompt": "optional string"
  },
  "state_update": {
    "next_scene_id": "string",
    "inventory_add": ["optional"],
    "flags_set": { "k": "v" },
    "chapter_progress": { "chapter_id": 1, "level_id": 2, "advance": true }
  },
  "preference_update": {
    "deltas": [
      { "key": "efficiency", "delta": 0.1, "evidence": "short reason" }
    ],
    "hard_constraints_add": ["avoid_toll"],
    "dislikes_add": ["avoid_tunnel"]
  },
  "mcp_actions": [
    {
      "tool": "navigation.plan",
      "args": {
        "destination": { "name": "string", "lat": 0, "lng": 0 },
        "via": [{ "type": "coffee|charge|pickup|scenic_stop", "name": "string" }],
        "constraints": ["avoid_toll", "prefer_scenic"],
        "time_window": { "arrive_by": "optional iso8601" },
        "alternatives": 2
      }
    },
    {
      "tool": "autodrive.set_profile",
      "args": {
        "profile": "smooth|balanced|brisk",
        "comfort": { "reduce_motion_sickness": true },
        "explain_level": "minimal|normal|detailed"
      }
    }
  ],
  "clarify": {
    "needed": false,
    "question": "optional",
    "choices": []
  },
  "debug": {
    "intent_parse": { "summary": "string", "confidence": 0.0 }
  }
}
```

### 6.3 LLM Prompt 输入结构（建议）

每回合拼接一个“短上下文包”：

* `system`: 游戏规则 + 输出 JSON schema
* `developer`: 本关卡 Level Card（200 tok 内）+ 当前 state_summary（300 tok 内）
* `user`: 用户输入 + choice_id（如果有）

---

## 7. MCP 工具定义（导航 / 自动驾驶 / 生图 / 校验）

> 这里是“实现时的工具接口规范”。MVP 可先 mock；接真实系统时保持接口不变。

### 7.1 navigation.plan

* 输入：目的地、途经点、约束、备选数
* 输出：2–3 条路线候选（ETA、距离、收费、复杂度、风景分）

```json
{
  "route_plans": [
    {
      "plan_id": "rp_001",
      "summary": "沿海观景，预计+12分钟",
      "eta_minutes": 52,
      "distance_km": 38.4,
      "toll_est": 12.0,
      "complexity": "low|mid|high",
      "tags": ["scenic", "less_highway"]
    }
  ]
}
```

### 7.2 navigation.commit（可选，真实车上强烈建议做二段式提交）

* 把 plan_id 真正设置为车机导航
* safety：如果车辆在行驶中，要求 driver_confirm 或延迟提交

### 7.3 autodrive.set_profile

* 输入：`smooth|balanced|brisk` + 舒适策略 + 解释粒度
* 输出：应用结果与可用边界

### 7.4 image.generate

* 输入：prompt、尺寸、seed（可选）
* 输出：asset_id + url/path

### 7.5 safety.check（推荐）

* 输入：拟执行动作（改路线、改风格、途经点）
* 输出：`allow/deny` + 原因 + 是否需要用户确认

> 这一步用于避免“游戏叙事驱动”做出不合时宜的真实控制变更。

---

## 8. 回合执行流程（Turn Runner：Codex 按这个写就能跑）

### 8.1 单回合流程（推荐实现顺序）

1. 读取 session state（DB/内存）
2. 载入本关卡 Level Card
3. 构建 `prompt_bundle`（system+developer+user）
4. 调用 LLM（Gemini-cli adapter）
5. 校验 LLM 输出 JSON（schema validate）
6. 若 `clarify.needed=true`：返回澄清 UI（不执行工具）
7. 执行 `safety.check`（如果是真车模式）
8. 并行执行 `mcp_actions`（navigation.plan / autodrive.set_profile）
9. 立即返回 UI（narration + choices + route candidates 的摘要）
10. 若 `should_generate_image=true`：

    * **异步**触发 image.generate
    * 图片完成后推送/下次回合带上
11. 更新 session state（state_update + preference_update）
12. 记录 turn log（tokens、latency、actions、delta）

### 8.2 关键：两阶段提交（真实车模式）

* LLM 只能“建议计划”（plan）
* 必须经过 `safety.check` +（可选）用户确认，才 `navigation.commit`

---

## 9. 偏好引擎（Preference Engine）

### 9.1 表示方式（简单可控）

* `weights`：连续权重（-1~+1 或 0~1）
* `hard_constraints`：强约束（避收费、避高速…）
* `dislikes`：明确厌恶项（强烈避免）
* `explain_level`：解释偏好（minimal/normal/detailed）

### 9.2 更新规则（MVP 先用启发式，后续可学习）

* 每个 choice_id 绑定一个 feature delta 模板（在 chapter md front matter 或单独 yaml 里）
* LLM 给的 `preference_update` 作为“建议”，系统用规则做“裁决”：

  * 防止 LLM 胡更权重
  * 避免一次选择把画像推到极端（加上 `delta_cap`）

推荐参数：

* `delta_cap_per_turn = 0.15`
* `weight_decay = 0.98`（防止历史锁死）
* `hard_constraint_confirm = true`（强约束最好二次确认，仍可做成剧情式确认）

---

## 10. API 设计（MVP 可 HTTP；车机也方便接）

### 10.1 创建会话

`POST /v1/sessions`

```json
{
  "user_id": "optional",
  "mode": { "narration_mode": "short", "image_policy": "per_scene_change", "safety_mode": "simulator" }
}
```

### 10.2 提交回合

`POST /v1/sessions/{session_id}/turns`

```json
{
  "choice_id": "C2",
  "user_text": "别太绕，想顺便买咖啡"
}
```

返回：

```json
{
  "ui": { "narration_markdown": "...", "choices": [...], "scene_title": "..."},
  "route_candidates": [...],
  "image": { "status": "pending|ready", "asset_id": "optional" },
  "progress": { "chapter_id": 2, "level_id": 3 }
}
```

### 10.3 获取画像

`GET /v1/sessions/{session_id}/profile`

* 返回可解释偏好卡（终章“你的路书”也用这个）

---

## 11. 性能与成本预算（写进 NFR，方便工程对齐）

### 11.1 token 预算（默认标准）

* 主回合：`<= 2,400 tok/round`（hard）
* 目标：`p50 ~ 1,800 tok/round`
* 总通关（标准 80 回合）：`<= 180k tok`

### 11.2 时延预算（强建议按感知指标）

* TTFT `< 1s p50`
* TTO `< 4s p50 / < 7s p95`
* 图片 TTI `< 8s p50 / < 15s p95`，且**不阻塞**

### 11.3 生图次数预算（默认 per_scene_change）

* 通关目标：`<= 25 次`
* 上限保护：超过上限自动切换为 lazy-on-demand

---

## 12. 安全要求（必须写进 spec）

### 12.1 真车模式的硬规则

* 工具执行必须经过 `safety.check`
* 导航改线必须支持 `navigation.plan` → 用户确认（或安全条件满足）→ `navigation.commit`
* 自动驾驶风格只允许在厂商认证范围内调节（smooth/balanced/brisk 只是“档位映射”）
* 游戏叙事不得诱导危险行为（如超速、违规变道等）；输出中避免“鼓励冒险”的措辞（可以有戏剧冲突，但执行策略必须保守）

### 12.2 隐私

* Turn log 默认脱敏（地点可 hash / 网格化）
* 用户可导出/删除画像与日志

---

## 13. 测试与验收（Codex 实现时必须有）

### 13.1 单元测试

* content loader：front matter 解析正确
* llm output validator：schema 校验、字段缺失回退
* preference engine：delta cap、decay、hard constraint confirm

### 13.2 集成测试（关键）

* 录制 20 条“模糊+复合需求”脚本（通勤、海边、午夜快递、暴雨、补能）
* 断言：

  * 每回合必出 choices（2–4）
  * 每回合 preference_delta 非空（至少主/辅/否定之一）
  * navigation.plan args 完整且可执行（目的地/约束/备选数）
  * 失败/澄清路径可走通

### 13.3 观测指标

* 平均 token/round、p95 token/round
* TTFT/TTO/TTI
* 澄清率（过高说明解析不稳）
* 回滚率（过高说明选项引导不清）
* 画像收敛：同一用户 10 回合后偏好方差下降（可选）

---

## 14. Gemini-cli Adapter 规范（不绑定具体命令，但给实现约束）

### 14.1 适配器接口

```ts
interface LLMProvider {
  generateJSON(params: {
    system: string;
    developer: string;
    user: string;
    maxOutputTokens: number;
    temperature: number;
    timeoutMs: number;
  }): Promise<{
    json: any;
    usage?: { inputTokens?: number; outputTokens?: number };
    rawText: string;
    latencyMs: number;
  }>;
}
```

### 14.2 Gemini-cli 调用要求

* stdin 或临时文件输入 prompt
* stdout 返回纯 JSON（强约束；失败则重试一次“只输出 JSON”）
* 超时与重试策略：

  * 超时 20s
  * 重试 1 次（temperature 降低、输出更短）

---

# 三、建议的“默认配置”（一上来就能跑、成本可控）

* `STEPS_PER_LEVEL_AVG = 2`
* `NARRATION_MODE = short`（默认 120–180 tok 叙事）
* `IMAGE_POLICY = per_scene_change`（目标 17–25 张/通关）
* `LLM_CALL_STRATEGY = single_call`
* `state_summary_every = 3 turns`
* `hard_constraint_confirm = true`
* 真车模式：强制 plan/commit 二段式

---

# 四、你可以直接让 Codex 开工的任务拆解（MVP 交付清单）

1. 建 repo 与目录结构（content/schemas/src/tests）
2. 实现 content loader（front matter → Level Card）
3. 实现 session store（内存版 + 可选 sqlite/postgres）
4. 实现 LLM provider：Gemini-cli adapter（+ mock provider）
5. 定义并实现 JSON schema validator（失败回退与重试）
6. 实现 tools：navigation/autodrive/image（先 mock，返回结构固定）
7. 实现 turn runner（按第 8 章流程）
8. 实现 HTTP API（create session / post turn / get profile）
9. 写 20 条集成脚本测试 + 基础指标输出（token、耗时、生图次数）
10. 加入配置与限额（token/round 上限、生图次数上限、降级策略）
