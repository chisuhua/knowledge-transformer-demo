# 验收报告 · live-e2e-evidence-hardening（第 1 轮 · 通过）

> **判据来源**：`openspec/changes/live-e2e-evidence-hardening/proposal.md` § Acceptance（V1–V7）。
> **验收对象**：worktree `/workspace/main/knowledge-tranformer/.rddf/wt/live-e2e-evidence-hardening`，分支 `openspec/live-e2e-evidence-hardening`，**HEAD = `4a6bbfafe892c819f457f98f681a968a072b5c99`**（基线 `8ec8362`；实现提交 `5b6e6df` / 验收记录与 task 5 `bab056b` / change 元数据 `4a6bbfa`）。
> **分流判定**：走 `rdd-verifier` skill；`run_verification.sh` 已 stage context（7 条 AC）。
> **判定**：**通过（ac-pass）** —— 无阻塞项。
> **已用轮次**：**1 / 3**。

---

## 1. 逐条判定（AC-1 – AC-7）

| AC | 判定 | 证据摘要 |
|---|---|---|
| **AC-1（V1）** | ✅ **pass** | 3 个 knowledge live run + 1 个 design live run 的 `run.json.environment` 键集合**精确等于** 8 字段，`started_at`/`finished_at` 均非空；真实 `COMMAND_CODE_KEY` 字节在 runs/evidence 全目录检索 **0 命中**；`harness.py:519-527` 缺省 `environment=None` 仍写 `{"clock": clock}`；design `harness.py:873` 复用 `environment_fingerprint`；`test_fixed_eight_fields_and_no_api_key`（test_live_common.py:171）/ `test_environment_fingerprint_in_run_json_and_no_api_key`（test_design_example_harness.py:166）/ `test_run_case_explicit_environment_is_written`（test_knowledge_example_harness.py:648）与 line 564 缺省断言均 OK |
| **AC-2（V2）** | ✅ **pass** | `make_live_answerer`（knowledge harness.py:126-170）：先 `save_call_artifacts(prompt)` → 调用 → 落 raw → 再 `extract_json_object`；全部 s2_attempt 复算：`prompt_hash_ok=True raw_hash_ok=True in_manifest=True/True`；raw 目录含 `llm-q1-a1.prompt.txt`/`.txt`/`.jsonl` 与 `doc-a.txt` 并存；design attempt↔manifest 哈希对账 True；`test_live_patch_invalid_saves_prompt_and_raw_before_parse`、`test_live_backend_error_saves_prompt_only_and_manifest_skips_missing_raw`、`test_recording_replay_is_byte_identical_without_llm` 均 OK |
| **AC-3（V3）** | ✅ **pass** | knowledge s2_attempt 均带 `prompt_hash`/`raw_hash`/`llm_duration_ms`（int）/`prompt_ref`，`prompt_ref == {scenario_id: knowledge-answerer-draft, version: 1, content_hash: sha256:0f626ba1…}` 与 `compiler/domains/knowledge/prompts/manifest.json` 一致；prompt 文件复算哈希一致；design attempts 同时有 `duration_ms`（6677/12508）与 `llm_duration_ms`（6322/12211）且语义分离（`_run_phase` 的 duration_ms 表达式未变）；`test_llm_duration_ms_is_distinct_from_attempt_duration_ms` OK |
| **AC-4（V4）** | ✅ **pass** | 4 个 evidence `raw_manifest.json` 均 `schema=raw-manifest-v1`、条目键集合精确 `{name,sha256,size}`、按 name 排序、与磁盘 sha256/size 一致（knowledge 8/4/4，design 6）；design `run.json.raw_files` 与新 manifest **同源**（6 条 sha/size 相同，harness.py:896 由 `raw_manifest_entries` 生成）；旧 `knowledge-evidence-raw-manifest-v1` 证据可读；`test_promote_evidence_manifest_is_sorted_with_exact_entry_keys` OK |
| **AC-5（V5）** | ✅ **pass** | 三模块 20+35+10=**65 tests OK**（无 `E2E_LLM_*` 环境变量）；V1–V4 均有离线测试覆盖（见上）；`test_design_example_harness.py` 存在（267 行，本 change +148 行）并含 manifest/raw_files 断言（L191-220）；`test_live_common.py` 覆盖 api_key 负向（L171）与 manifest 结构（L109+）。备注：该文件由前一 change `live-e2e-runtime-guards` 首次创建，本 change 在其上扩充，落点存在且覆盖 V1–V4 |
| **AC-6（V6）** | ✅ **pass** | `.rddf/reviews/live-e2e-evidence-hardening-live-run.md`（分支内 tracked）记录 fixed 命令与字段摘要；4 个 run：3 个 knowledge `classification=ok`（sessions 2/1/1），design `outcome=converged`（sessions=3, artifacts=10），满足 V1–V4；缺 `E2E_LLM_*` 探针：knowledge exit 2、design exit 2，文案 `live example requires credentials; fail (not skip). missing: …`；凭据经 `~/.config/opencode` 配置的本地 wrapper 注入（记录已写明；`run.json.environment.endpoint` 为当次本地转发代理地址，上游 commandcode，记录已注明） |
| **AC-7（V7）** | ✅ **pass** | `compiler/tests` **Ran 399 tests OK**；knowledge 61 / design 164 / plan 21 / exec 16 全 OK；`sha256sum -c compiler/fixtures/SHA256SUMS` 7/7 OK；skips=0（全 `compiler/tests` + diff 新增）；diff 删除测试 0 个、新增 14 个；diff 无 `compiler/kernel|compiler/domains|workflow-transformer` 文件；旧 `run.json`/旧 `raw_manifest.json` 可读（旧 knowledge env 仍 `{clock}`，旧 design converged）；`openspec validate live-e2e-evidence-hardening` valid（skip_specs，commit `4a6bbfa`） |

---

## 2. 执行证据

- `git rev-parse --verify --quiet openspec/live-e2e-evidence-hardening`（主仓/ worktree 同）：`4a6bbfafe892c819f457f98f681a968a072b5c99`
- `compiler/tests`（worktree）：`Ran 399 tests in 35.822s — OK`
- `workflow-transformer/knowledge/tests`：61 OK；`design/tests`：164 OK；`plan/tests`：21 OK；`exec/tests`：16 OK
- `sha256sum -c compiler/fixtures/SHA256SUMS`：7 OK / 0 FAILED
- `rddf rdd-verify`（主仓）：`1 change(s) in queue` → `aggregate exit 0 (states: ['passed'])`（`iteration.json` 缺失 ⇒ 回写跳过，记账在 `.rddf/state/verifier/`）
- verdict cache：`.rddf/state/verifier/.ac-verdict-live-e2e-evidence-hardening.json`（`verification_state=passed`，`codebase_commit=4a6bbfa…`，`failed_acs=[]`，7 条 verdict）
- loop state：`.rddf/state/verifier/live-e2e-evidence-hardening.json`（`route=archive-ready`，`verification_state=passed`，`loop_count=0`）
- audit log：`.rddf/state/verifier/.ac-verification.jsonl` 已追加；`live-e2e-evidence-hardening.audit.jsonl` 已记录 `archive-ready`
- V6 live 证据副本：主仓 `examples/{knowledge-e2e,design-e2e}/{runs,evidence}/live-evidence-hardening-20261219*`（gitignored，防归档清 worktree 丢失；manifest 哈希复验 True）

---

## 3. 遗留清扫复核

| 项 | 结果 |
|---|---|
| 新增范围 TODO / FIXME / 临时日志 / 注释掉的代码 | 无（grep 空） |
| 被 skip 的测试 | 无（`unittest.skip`/`SkipTest`/skipIf/skipUnless 全 0；五套 unittest 输出无 skipped） |
| 未替换的 mock | 测试内 mock 仅离线断言；live 路径真实 `call_llm_api`（V6 真实跑） |
| 临时 / 探针文件 | 无（上一轮 `/tmp/opencode/cc_probe.json` 已删）；worktree `git status` 干净 |
| 文档遗留 | `docs/architecture/knowledge-e2e-projections.md` §7、`knowledge-e2e-stage-validation.md` §5 证据字段口径同步登记为 architect follow-up（`tasks.md` follow-up 行；arch_paths 不归 builder/verifier） |
| 归档前待办（非本 change 实现缺陷） | 主仓 3 个未跟踪副本与分支同名（`.rddf/plans/live-e2e-evidence-hardening.md`、`openspec/changes/live-e2e-evidence-hardening/{proposal.md,tasks.md}`）+ 空 `specs/` 目录 ⇒ P3 merge 预检前需移入备份（已备份至 `/tmp/opencode/kt-archive-backup/live-e2e-evidence-hardening/`） |

---

## 4. 结论与下一步

**第 1 轮验收：通过（ac-pass）**，`route=archive-ready`。下一步切回 builder 执行 P3 归档（`phase3_archive.sh live-e2e-evidence-hardening`；merge 前先按预检提示处理主仓 3 个未跟踪冲突副本）。
