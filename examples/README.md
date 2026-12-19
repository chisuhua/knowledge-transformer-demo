# examples/

可独立运行的示例目录。

| 示例 | 说明 |
|---|---|
| [`design-e2e/`](design-e2e/README.md) | design 域端到端示例：原始需求 → 真实 LLM（`llm-api`）→ 域侧校验 + 重试 → artifact（2 方案 → 10 份）+ 2 份台账 + `DesignHandoff` + 可审计证据 |
| [`knowledge-e2e/`](knowledge-e2e/README.md) | knowledge 域端到端示例：确定性摄取/检索/校验/投影 + 模型只产 ANSWER 与引用（KG0–KG5 谓词） |
| [`live_common.py`](live_common.py) | 真实 LLM 端到端共享基础设施：`E2E_LLM_*` 配置、内核 `llm-api` 调用、模型 JSON 解析、prompt 制品装载、哈希、证据提升 |
