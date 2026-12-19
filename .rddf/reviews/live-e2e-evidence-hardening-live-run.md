# live-e2e-evidence-hardening · V6 live 验收记录（builder）

- 日期：2026-12-19/20（本地 UTC）
- provider / model：`commandcode` / `deepseek/deepseek-v4.1-flash`（取自 `~/.config/opencode/model-fallback.json` 的 `chains.build` 首选 + 内置 provider base URL；api key 经环境变量读取，未落盘）
- 说明：`kernel` 的 `llm-api` 适配器不发 User-Agent / `x-opencode-session`，而 commandcode / opencode-go 前置 Cloudflare 会以 403 error 1010 拒绝默认 Python-urllib UA ⇒ 经本地转发代理补头后调用；`run.json.environment.endpoint` 记录的是当次本地代理地址（上游为 `https://api.commandcode.ai/provider/v1/chat/completions`）。

## 执行命令（worktree 根）

```bash
# 凭据解析 + 转发代理由 .rddf/state/live-llm/live-run.sh 从 ~/.config/opencode 配置自动注入 E2E_LLM_*
.rddf/state/live-llm/live-run.sh python3 examples/knowledge-e2e/run_live.py \
  --all --run-id live-evidence-hardening-20261219 --promote-evidence
.rddf/state/live-llm/live-run.sh python3 examples/design-e2e/run_live.py \
  --case notes-offline --run-id live-evidence-hardening-20261219-notes-offline --promote-evidence
```

## 结果摘要

knowledge（`examples/knowledge-e2e/`）：

| run_id | classification | sessions | evidence `raw_manifest.json` |
|---|---|---|---|
| `live-evidence-hardening-20261219-doc-multi` | ok | 2 | `raw-manifest-v1`，8 files |
| `live-evidence-hardening-20261219-doc-single` | ok | 1 | `raw-manifest-v1`，4 files |
| `live-evidence-hardening-20261219-doc-unanswerable` | ok | 1 | `raw-manifest-v1`，4 files |

design（`examples/design-e2e/`）：

| run_id | outcome | classification | sessions | artifacts |
|---|---|---|---|---|
| `live-evidence-hardening-20261219-notes-offline` | converged | — | 3 | 10 |

关键字段核对（3 个 knowledge run + design run 均满足）：

- `run.json.environment` 固定 8 字段（`backend`/`backend_source`/`provider`/`model`/`endpoint`/`timeout_s`/`python`/`clock`），且 `api_key` 未出现在 run.json / events.jsonl / evidence 任何序列化结果；`started_at` / `finished_at` 已写。
- knowledge `s2_attempt` 均带 `prompt_hash`、`raw_hash`、`llm_duration_ms`、`prompt_ref`（`scenario_id=knowledge-answerer-draft` / `version=1` / `content_hash=sha256:0f626ba1…`）；`prompt_hash` / `raw_hash` 与 evidence `raw_manifest.json` 条目 sha256 一致；磁盘 raw 文件复算与 manifest 的 sha256/size 一致。
- `raw/` 同时存在 `llm-<qid>-a<n>.prompt.txt` / `llm-<qid>-a<n>.txt`，不覆盖 `<doc_id>.txt`；`llm-<qid>-a<n>.jsonl` 保留。
- design `run.json.raw_files`（`path` 键）与 evidence `raw_manifest.json`（`name` 键）sha256/size 同源；`llm_duration_ms` 与 attempt 级 `duration_ms` 分离存在。
- 离线回归：`compiler/tests` 399 OK；knowledge 61 / design 164 / plan 21 / exec 16 OK；`sha256sum -c compiler/fixtures/SHA256SUMS` 全 OK；缺 `E2E_LLM_*` 时 live CLI exit 2（fail-not-skip）。
