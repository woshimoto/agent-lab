# Interview Guide

## 30 秒介绍

这是一个本地优先的多 Agent LLM 项目。用户输入目标后，系统会让 Planner 拆解任务，Researcher 通过 RAG 检索本地知识库，Writer 生成 Markdown 报告，Critic 进行质量评分，整个过程写入 SQLite trace，方便调试和复盘。项目默认用 mock LLM，面试现场可以稳定跑；也可以切换到 OpenAI-compatible 或 Ollama。

## Demo 脚本

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
PYTHONPATH=src python -m unittest discover -s tests
agent-lab run "Design an interview-ready LLM agent workflow with retrieval, tools, memory, and evaluation."
agent-lab show-trace <run_id> --db runs/demo/agent_memory.sqlite
```

## 可以强调的技术点

- Agent 编排不是一个 prompt，而是有角色、有中间状态、有工具边界的 workflow。
- RAG 检索是可替换模块，当前用 TF-IDF 是为了离线、确定性、便于测试。
- Tool Registry 让 Agent 和外部能力解耦。
- SQLite memory 让每一步行为可观察，便于 debug 和生产化排障。
- Critic Agent 体现 evaluation loop，而不是盲目相信生成结果。
- Mock LLM 让测试和 demo 可重复，真实 LLM 只是一种 provider。

## 常见追问

### 为什么不用 LangChain 或 LlamaIndex？

这个项目的目标是展示我理解 Agent 系统的核心机制，所以先用轻量实现把 planner、tools、memory、RAG、critic 串起来。生产项目可以接入 LangChain、LlamaIndex 或内部框架，但我希望这个作品能清楚展示底层设计能力。

### 如何接真实大模型？

`src/agent_lab/llm.py` 里有统一的 `LLMClient` 接口。现在支持 mock、OpenAI-compatible 和 Ollama。Agent 代码只依赖接口，不依赖某个厂商 SDK。

### 如何生产化？

我会优先补四件事：更严格的 tool permission、embedding/hybrid retrieval、eval dataset 和可视化 trace UI。之后再考虑并发 DAG 调度、任务恢复和 human approval checkpoint。

### 如何防 prompt injection？

第一层是工具权限边界，当前写文件工具只能写 workspace。第二层是把检索内容视为 untrusted data，不能让文档内容直接修改系统策略。第三层是对高风险工具加入审批和 allowlist。

### 如何评估 Agent 是否变好？

建立固定 eval set，包含正常任务、空知识库任务、对抗任务和历史失败样例。每次改动后比较 artifact 存在性、schema 正确性、evidence 数量、critic score 和人工抽检结果。
