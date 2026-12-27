# design-e2e-acr3-fixture-negative · 验收报告（AC-R3 夹具层派生负例）

| 项 | 值 |
|---|---|
| 对象 | commit `4889cfb`（`test(prompt-retry): add AC-R3 fixture-layer derived canary negative case`）；改动面 = `compiler/tests/test_prompt_retry_canary.py`（+52 行） |
| 批次性质 | test-only 小批次（无 openspec change、无实现改动、无公开 API / schema / 事件变更） |
| 判据来源 | ① 用户选定建议第 1 项：为 ADR-013 `AC-R3` 补「夹具层植入哨兵**经派生**」的持久负例；② `docs/adr/ADR-design-013-read-isolation.md` `## Verification` 的 **AC-R3** 现行文本（含 `7f89f49` 加严限定）；③ commit `4889cfb` message 承诺的行为 |
| 验收路径 | **本地验收**（`rddf rdd-verify --dry-run` ⇒ `No eligible changes to verify (empty queue)`；`.rddf/state/iteration.json` 不存在 ⇒ rdd-verifier skill 前置不成立，走「verifier 产出契约」1–5 步） |
| 已用轮次 | 1（本轮 PASS，无返工） |
| 结论 | **PASS**（逐条判据有工具证据；无失败项） |

## 1. 验证顺序与总体结果

| 步 | 项 | 命令 | 结果 |
|---|---|---|---|
| 1 | 静态检查 | diff 审阅（`git show 4889cfb`）；pytest 收集 | 仅新增 1 个测试类 / 2 个测试方法；无语法错误 |
| 2 | 单元测试（新增载体） | `env PYTHONDONTWRITEBYTECODE=1 python3 -m pytest compiler/tests/test_prompt_retry_canary.py -q -k FixtureLayerCanaryNegativeTests -v` | **2 passed** |
| 2 | 单元测试（该文件） | `env PYTHONDONTWRITEBYTECODE=1 python3 -m pytest compiler/tests/test_prompt_retry_canary.py -q` | **17 passed** |
| 2 | 回归（compiler 全量，不含 live） | `env PYTHONDONTWRITEBYTECODE=1 python3 -m pytest compiler/tests --ignore=compiler/tests/live_e2e_test.py -q` | **533 passed, 6 subtests passed** |
| 2 | 回归（design 域） | `env PYTHONDONTWRITEBYTECODE=1 python3 -m pytest workflow-transformer/design/tests -q` | **449 passed, 52 subtests passed** |
| 3 | 集成/端到端 | 新增测试 `test_fixture_layer_negative_case_has_four_faces_not_leaked`（真实 CLI `prompt_retry.main` + 本地 stub HTTP，非 mock 断言面） | 退出码 0；1 次请求；4 行 `isolation_canary` 齐备且全部 `leaked=false` |
| 4 | 边界与错误路径 | 复核测试：夹具图无 `DRIVER` 节点时 `self.fail(...)`（显式失败而非静默跳过）；临时图仅写入 `tempfile.TemporaryDirectory()`；权威图未改 | 通过 |
| 5 | 遗留清扫 | `git show 4889cfb` 无 TODO/FIXME/skip/xfail；无 `__pycache__` 残留；`git status --short` 干净（报告落盘前）；无临时文件 | 通过 |
| — | 夹具完整性 | `sha256sum -c compiler/fixtures/SHA256SUMS` | **7/7 OK**（全部 OK） |
| — | 权威图写入禁区 | `grep -c CANARY workflow-transformer/design/{sample,case}/graph.json` | 均 **0**（权威图无注入哨兵） |

## 2. 逐条判据判定与证据

| 判据（AC-R3 夹具层限定 / 用户要求） | 判定 | 工具证据 |
|---|---|---|
| **C1 夹具层负例存在且哨兵在非 allowlist 来源**：临时夹具图在 `specifier` 读集外（`read_scopes.specifier = SH/REQ/ASSUME/VOICE`，`DRIVER` 不在其中）且写集外（`role_write_allowlist.json` 的 `specifier.node_types` 无 `DRIVER`）植入 `CANARY_*` 哨兵 | PASS | `test_prompt_retry_canary.py` diff：`_fixture_graph` 把 `CASE_GRAPH` 的 `DRIVER.metric` 替换为 `CANARY-FIXTURE-ACR3-9f3b2d1c`；`git show 4889cfb` |
| **C2 「经派生」**：植入哨兵进入 `derive_canary_tokens` 派生集合，且其性随 `hidden_markers` 语义不变（派生 ⊆ `hidden_markers`） | PASS | 新增测试 `test_fixture_sentinel_is_derived_into_canary_tokens`（`assertIn(sentinel, tokens)` + `assertIn(sentinel, scope["hidden_markers"])`）；verifier 独立复核（真实 CLI 语料口径）：对同一临时夹具图按 `_corpus_for_cli` 构造渲染语料再派生 ⇒ `sentinel in tokens == True`、`sentinel in corpus == False`、token 数 56 |
| **C3 「四处不出现」**：真实 `prompt_retry` CLI 接线（`llm-api` + stub HTTP 返回 `S1_PATCH`）下四个观察面 `context_projection / request_body / tool_trace / final_output` 均 `leaked=false`，`isolation_canary` 行 4 条 | PASS | 新增测试 `test_fixture_layer_negative_case_has_four_faces_not_leaked`：`rc == 0`、`handler.requests == 1`、`len(rows) == 4`、`{canary_id} == {non_allowlist:<face>}`、逐面 `assertFalse(leaked)`；实测 2 passed |
| **C4 与检测器判红自检分别存在、且不以内核自检冒充夹具层负例** | PASS | 新测试类 docstring 明确「不依赖 `test_kernel_runner.py` 内核自检」，未 import/调用 `P7bCanaryTest`；检测器判红自检仍分别由 `test_kernel_runner.py::P7bCanaryTest::test_detector_red_self_check_per_observation_face` 与 `test_prompt_retry_canary.py::WiringE2ETests::test_leak_mutation_in_final_output_fails_l4_and_cli_nonzero` 承担（随 17 passed / 533 passed 一并复跑） |
| **C5 不触碰实现 / 权威图 / 已归档 change，不改公开 API / schema / 事件** | PASS | `git show --stat 4889cfb` 仅 1 文件（测试）；`sha256sum -c compiler/fixtures/SHA256SUMS` 7/7 OK；`grep -c CANARY` 权威图均 0 |
| **C6 回归与守卫** | PASS | `compiler/tests` 533 passed / 6 subtests；`workflow-transformer/design/tests` 449 passed / 52 subtests；`test_prompt_retry_canary.py` 17 passed |

## 3. 遗留清扫复核

- 本批**无** TODO / 半截实现 / 注释掉的代码 / 临时调试日志 / 被 skip 的测试 / 未替换 mock / 临时 fallback（diff 仅新增 2 个测试方法与 1 个 helper）。
- 无 `__pycache__` 残留（本次验证全程 `PYTHONDONTWRITEBYTECODE=1`，并核对 `find . -name __pycache__` 为空）。
- 权威图与交付包零改动（`SHA256SUMS` 7/7 OK）。
- 本批不涉及 openspec change 归档（无 change）。

## 4. 移交（非本角色写集，不代改）

- **architect**：按 ADR-013 Verification 勾选口径，把 `AC-R3` 复选框从 `[ ]` 同步为 `[x]`，并同步 `.rddf/reviews/ADR-design-013-acceptance-review.md`「Verification AC ↔ change AC 证据边界」矩阵的 AC-R3 行（缺口 ② 已闭合；缺口 ① 的「归档 change AC-R3 判据文本」本身不改，属 change 冻结文本）。
- **planner**：如需在 roadmap 记一行 test-only 批次，按需登记。
- `git push`：待用户确认（本轮验收报告提交后本地将领先 2 个提交）。
