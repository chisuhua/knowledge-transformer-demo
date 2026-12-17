# compiler-prompt-layer · 验收报告

- 角色：verifier（`source: user`）
- 验收对象：change `compiler-prompt-layer`，worktree `.rddf/wt/compiler-prompt-layer`（分支 `openspec/compiler-prompt-layer`，tip `d01036807f968b0d0dc431609c2e189f87a69ec1`，基线 `96773b0`）
- 验收方式：`rdd-verifier` skill（canonical preconditions 全部成立：`openspec/changes/compiler-prompt-layer/` 存在且 proposal 有 `## Acceptance` 段；P3 archive gate 已触发 —— `rddf rdd-verify --dry-run` 识别 1 个 eligible change；`rdd-skills.sh --json` 的 `available[]` 含 `rdd-verifier` 且 skill 可加载）
- 判据来源：`openspec/changes/compiler-prompt-layer/proposal.md` 的 `## Acceptance`（AC1–AC11，11 条）
- 记账落点：`.rddf/state/verifier/.ac-verdict-compiler-prompt-layer.json`（`verification_state: passed`，`failed_acs: []`）+ `.ac-verification.jsonl` 已追加
- 已用轮次：1（上限 3）

## 逐条判定（全部 pass）

| AC | 判定 | 关键证据 |
|---|---|---|
| AC1 | pass | 234 tests OK（含 `test_vi_kernel_has_no_design_vocabulary`、`test_prompt_vocabulary_scan_is_clean`、`test_iii_no_py_under_domains`）；`PROMPT_SEMANTIC_TOKENS` 自检注入 `CHOICE`/`architect` ⇒ 红，路径样本 ⇒ 绿；`compiler/domains/design/prompts/` 仅 `.json`+`.md` |
| AC2 | pass | `ManifestSchemaTest` 8 条非法形态拒绝用例通过；golden hash + 独立进程重算一致；`test_iii_domains_extension_whitelist_selfcheck`、`test_selfcheck_data_driven_judge_is_caught` 通过 |
| AC3 | pass | `test_golden_prompt_bytes`、`test_unknown_var_and_missing_var_fail`、`test_unclosed_and_bad_syntax_fail`（`{%`/`{#`/`${`）、`test_cross_process_deterministic`（`PYTHONHASHSEED=1/2`）、`test_k2_not_substituted` 均通过 |
| AC4 | pass | `test_layer_order_and_substitution`、`test_k3_sorted_truncated_absent_when_empty`、`test_k2_delimiter_collision_fails`、`test_context_hash_covers_k2`；K1 资产仅 3 个协议 op 动词；`ALLOWED_SCENARIO_KEYS` 闭集拒越界键；K2 原样嵌入 |
| AC5 | pass | `test_bad_meta_var_rejected`；`test_unknown_var_and_missing_var_fail`；`test_k3_bytes_in_prompt_hash_not_context_hash`、`test_context_hash_covers_k2` |
| AC6 | pass | `test_prompt_runner.py` 8 条通过（`prompt_ref`/`prompt_source`/`prompt_hash` 三方字节相等、legacy 不变、fail-closed 在 `start_session()` 前、多 fragments 拒、role/attempt 校验、绑定键一致、非 PromptCall 抛 PromptError）；`test_kernel_runner` 全绿；`git diff` 未触及 `docs/**`/README（信封真源未动） |
| AC7 | pass | lockfile 历史基线（域 `test_domain_lock_history_additive_only` + 合成红样本）、共享 D1 牵动红、内核块/renderer/canonical 改字节 ⇒ 红；生命周期迁移 4 态、默认/钉选/retired 只读；ledger 仅新增 `context_rendered` 且 `test_kernel_ledger` 绿 |
| AC8 | pass | `live_e2e_test.py` 无内联 prompt f-string；夹具模板在 `tests/fixtures/prompts/`；`test_runtime_rejects_fixture_path` 含「不在运行时 manifest 根」、`test_runtime_root_set_excludes_fixture`；夹具经同一 renderer；需求/图内容走 K2、失败走结构化 K3（注：`resolve_scenario*` 低层不做根检查，按 design.md 两层契约（`load_runtime_manifest` 为运行时入口），critic 已记录） |
| AC9 | pass | `DATA_DRIVEN_WHITELIST_PREFIXES`、`test_iii` 扩展白名单、新词表守卫 + 正反自检在位；`test_prompt_guards.py` 只读断言通过且 README/patch 协议未被修改 |
| AC10 | pass | 扩展名、语义词表、lockfile 历史基线、内核块与源码守卫均带常驻注入违规样本自检；阴性对照非空 |
| AC11 | pass | `compiler/tests` 234 OK（基线 174）；`design` 111 / `plan` 21 / `exec` 16 OK；无新增 skip；`sha256sum -c compiler/fixtures/SHA256SUMS` 6/6 OK；`DeliveryFreshnessTest` 4 tests OK 不 skip |

## 失败项与路由建议

- 无失败项；`failed_acs: []`，verification_state = `passed` ⇒ 路由 `archive-ready`，可进入 P3 归档。

## 遗留清扫复核

- 本次 diff 的 `.py` 文件内无 TODO / FIXME / XXX / breakpoint；新增测试无 skipTest / @unittest.skip；`runner.py` 的 `print` 均为既有 CLI 输出（非临时调试日志）。
- critic 第 2 轮结转到 backlog、不阻断验收的项已在 `.rddf/reviews/compiler-prompt-layer-arch-review.md` 登记（`design.md` §1.1/§8 对 `canonical_source_sha256` 的描述缺漏、历史基线守卫在未跟踪/浅克隆下退化为空判定、主仓 `.rddf/plans/compiler-prompt-layer.md` 与实现签名漂移、`context_rendered` 的 `allowlist` 与 patch 协议 §4 示例差异归 rollout）。

## 复现命令（worktree 内）

```bash
cd .rddf/wt/compiler-prompt-layer/compiler && python3 -m unittest discover -s tests   # 234 OK
cd .rddf/wt/compiler-prompt-layer && python3 -m unittest discover -s workflow-transformer/design/tests  # 111 OK
python3 -m unittest discover -s workflow-transformer/plan/tests   # 21 OK
python3 -m unittest discover -s workflow-transformer/exec/tests   # 16 OK
sha256sum -c compiler/fixtures/SHA256SUMS   # 6/6 OK
```
