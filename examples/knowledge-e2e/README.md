# knowledge-e2e

knowledge 域最小端到端示例（确定性摄取/检索/校验/投影 + 模型只产 ANSWER+引用）。

## 运行

```bash
python3 examples/knowledge-e2e/run_live.py --list
python3 examples/knowledge-e2e/run_live.py --case doc-single
python3 examples/knowledge-e2e/run_live.py --all --promote-evidence
python3 examples/knowledge-e2e/run_live.py --case doc-single --timeout 120 --max-sessions 9
```

选项：`--timeout`（单次模型调用超时秒数，默认 `E2E_LLM_TIMEOUT` 或 120）、
`--max-sessions`（单用例 session 上限，默认 `E2E_MAX_SESSIONS` 或 9，CLI 优先于 env）；
`--list` 不需要凭据。未指定 `--run-id` 时自动生成唯一 run_id；重复指定已存在的
run_id 会被拒绝（exit 2）。退出码：`0` 全部用例满足期望；`1` 有用例未满足；
`2` 配置/参数错误（含非法 `--timeout`/`--max-sessions`/run_id、run 目录已存在）。

## 失败分类

| 值 | 含义 |
|---|---|
| `patch_invalid` | 模型输出不是合法 JSON / ops 无法应用 |
| `phase_contract_missing` | 阶段契约不符（答案节点/归属边不符合要求） |
| `validation_failure` | KG 校验失败且重试耗尽 |
| `budget_exceeded` | session 预算耗尽（发起即计，达到上限即停止） |
| `backend_error` | 真实后端/调用失败（非模型输出格式问题；终止整个 run） |
| `config_error` / `internal_error` | 配置/输入错误或示例自身异常 |

## 凭据（live）

需要环境变量（缺任一 **fail**，不得 skip）：

- `E2E_LLM_ENDPOINT`
- `E2E_LLM_API_KEY`
- `E2E_LLM_PROVIDER`
- `E2E_LLM_MODEL`

本目录离线测试使用 fake answerer；live 调用不作为 CI 依赖。
凭据加载、`llm-api` 调用、模型 JSON 解析与证据提升由共享基础设施 `examples/live_common.py` 提供。

## 三类重放边界（V9）

- 录像重放：依赖 `events.jsonl` + `raw/` + 输入快照；逐字节一致（不含 `created_at`）。
- 投影重放：同一 `graph.json` 重投影；不承诺逐字节一致（`created_at`/格式化噪声）。
- live 重跑：仅比较 KG0–KG5 谓词判定结果一致；**不**承诺“答案正确”。

## 证据

`runs/<run_id>/` 含 `graph.json`、`events.jsonl`、`raw/`、`input_snapshot.json`、`run.json`、`artifacts/`、`台账-问答.md`、`qa-index.json`。
证据提升为显式动作；证据必须包含输入快照。
