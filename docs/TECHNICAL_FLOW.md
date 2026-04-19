# Agent Lab 技术流程细节

本文档用于面试讲解，重点说明这个项目的技术设计、执行链路、关键权衡和可扩展方向。

## 1. 项目目标

Agent Lab 是一个本地优先的多 Agent 工作流实验项目。它解决的问题是：

1. 用户输入一个自然语言目标。
2. 系统自动拆解任务。
3. 系统从本地知识库检索相关上下文。
4. 系统生成结构化 Markdown 交付物。
5. 系统用 Critic Agent 评估结果质量。
6. 系统把所有关键事件记录到 SQLite，便于调试和复盘。

默认运行不依赖外部 API，因此面试现场可以稳定演示；如果配置真实模型，也可以切换到 OpenAI-compatible 或 Ollama 后端。

## 2. 核心模块

### 2.1 Orchestrator

入口文件是 `src/agent_lab/orchestrator.py`。

Orchestrator 负责把多个 Agent 和基础设施串起来：

1. 创建 run id。
2. 初始化 SQLite run 记录。
3. 调用 Planner 生成任务计划。
4. 调用 Researcher 使用工具检索证据。
5. 调用 Writer 生成 Markdown 报告。
6. 调用 Critic 评分并给出风险建议。
7. 把每一步记录为结构化事件。

它不直接关心具体模型或工具实现，因此后续替换 LLM、RAG、工具系统时不需要重写编排逻辑。

### 2.2 Planner Agent

入口文件是 `src/agent_lab/agents.py`。

Planner Agent 负责把用户目标转换成任务图。每个任务包含：

- `task_id`
- `title`
- `goal`
- `owner`
- `depends_on`

当前实现会优先请求 LLM 返回 JSON。如果模型不可用或 JSON 解析失败，会回退到内置稳定计划，保证 demo 和测试可重复。

### 2.3 Researcher Agent

Researcher Agent 不直接读文件，而是通过 Tool Registry 调用 `search_knowledge`。

这个设计的好处是：

- Agent 和工具实现解耦。
- 本地 TF-IDF 检索可以替换为向量数据库。
- 外部搜索、数据库查询、浏览器工具都可以用相同接口注册。
- 工具调用可以统一做参数校验、日志记录和权限边界控制。

### 2.4 Writer Agent

Writer Agent 根据 objective、plan 和 evidence 生成 Markdown 报告，并通过 `write_artifact` 工具写入运行目录。

写文件工具会限制路径必须位于 workspace 内，避免 Agent 意外写到项目外部。这是 Agent 工具安全边界的一个简化示例。

### 2.5 Critic Agent

Critic Agent 负责质量评估。当前评分维度包括：

- 是否包含必要章节。
- 是否包含检索证据。
- 是否说明 memory / observability。
- 是否适合面试展示。
- 内容长度是否足够。

这里用了确定性规则，而不是另一个不稳定模型调用。生产系统可以把规则评估和 LLM-as-judge 混合使用。

## 3. RAG 检索流程

入口文件是 `src/agent_lab/retriever.py`。

流程如下：

1. 遍历知识库目录。
2. 读取 `.md`、`.txt`、`.py`、`.json`、`.yaml` 文件。
3. 按段落切分 chunk。
4. 使用正则 tokenizer 生成 token。
5. 计算文档频率和 TF-IDF 权重。
6. 对 query 和 chunk 计算 cosine similarity。
7. 返回分数最高的 evidence。

选择 TF-IDF 的原因：

- 不需要外部依赖。
- 结果确定，方便写测试。
- 面试讲解成本低。
- 对小型本地知识库足够有效。

可扩展方向：

- 使用 embedding 模型生成向量。
- 接入 FAISS、Milvus、pgvector、Elasticsearch。
- 加入 hybrid search 和 reranker。
- 为 evidence 添加引用页码、行号、文档元数据。

## 4. Memory 与可观测性

入口文件是 `src/agent_lab/memory.py`。

SQLite 中有三张表：

- `runs`: 记录 run id、目标和创建时间。
- `events`: 记录每个 Agent 的结构化事件。
- `artifacts`: 记录生成的报告或其他文件。

每个事件包含：

- `run_id`
- `agent`
- `event_type`
- `payload_json`
- `created_at`

这样可以在 demo 中展示：

```bash
agent-lab show-trace <run_id> --db runs/demo/agent_memory.sqlite
```

这比只展示最终答案更有说服力，因为它体现了 Agent 系统的可调试性。

## 5. LLM Provider 抽象

入口文件是 `src/agent_lab/llm.py`。

项目定义了统一接口：

```python
class LLMClient:
    def complete(self, messages, *, json_mode=False) -> str:
        raise NotImplementedError
```

当前支持：

- `MockLLM`: 默认模式，稳定、离线、适合测试。
- `OpenAICompatibleLLM`: 通过环境变量连接 OpenAI-compatible Chat Completions API。
- `OllamaLLM`: 连接本地 Ollama。

这个抽象体现了一个重要工程点：Agent 逻辑不应该绑定具体模型厂商。

## 6. CLI 执行流程

入口文件是 `src/agent_lab/cli.py`。

运行：

```bash
agent-lab run "Build an interview-ready LLM agent project with RAG, tools, memory, and evaluation."
```

内部流程：

```text
CLI
 -> build_llm()
 -> AgentLab(...)
 -> AgentLab.run()
 -> Planner.plan()
 -> Researcher.research()
 -> Writer.write()
 -> Critic.critique()
 -> print run summary JSON
```

查看轨迹：

```bash
agent-lab show-trace <run_id> --db runs/demo/agent_memory.sqlite
```

## 7. 测试策略

测试位于 `tests/`：

- `test_retriever.py`: 验证相关 chunk 能被排到前面。
- `test_memory.py`: 验证 SQLite event 能持久化并读取。
- `test_orchestrator.py`: 验证端到端运行能生成报告、数据库和评分。

这些测试覆盖了 Agent 项目中最容易出问题的基础设施：

- 检索是否可用。
- 状态是否可追踪。
- 编排是否能完整执行。

## 8. 面试讲解建议

建议用 5 到 8 分钟讲：

1. 我为什么做这个项目：展示 LLM Agent 的工程化能力，而不是只调一个 API。
2. 整体架构：Planner / Researcher / Writer / Critic。
3. RAG 和工具系统：Agent 不直接操作外部世界，而是通过受控工具。
4. Memory 和 trace：每一步可追踪，可复盘。
5. 评价机制：Critic 把输出质量量化。
6. 可扩展性：替换检索、替换模型、增加 UI、引入更严格 eval。

如果面试官追问生产化，可以讨论：

- 工具权限和 sandbox。
- prompt injection 防护。
- 长上下文管理。
- 多轮任务恢复。
- human-in-the-loop 审批。
- eval dataset 和回归测试。
- 成本、延迟和模型路由。

## 9. 当前限制

- TF-IDF 适合小规模知识库，不适合大规模语义搜索。
- Critic 是规则评分，不等于真实用户满意度。
- 多 Agent 当前是串行编排，不是并发 DAG 调度。
- 没有 Web UI，主要通过 CLI 展示。
- OpenAI-compatible 客户端是轻量 HTTP 实现，没有完整 SDK 功能。

## 10. 下一步路线图

1. 加入 Streamlit 或 React UI 展示实时 trace。
2. 增加 embedding 检索后端。
3. 增加函数调用 schema 和 tool-call replay。
4. 增加 eval dataset、baseline 和分数趋势。
5. 增加任务恢复机制，让中断的 run 可以继续执行。
6. 增加 human approval checkpoint，用于高风险工具。
