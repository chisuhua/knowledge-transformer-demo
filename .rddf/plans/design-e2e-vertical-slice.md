# design-e2e-vertical-slice · 实施计划（TDD 5 步）

> 配套：`openspec/changes/design-e2e-vertical-slice/{proposal,design,tasks}.md`
> 范围纪律：只改 `examples/design-e2e/evidence/vertical-slice-<date>/**`（一次性 `git add -f`）、`compiler/tests/live_e2e_test.py`、`compiler/tests/test_prompt_retry_gate.py` / `compiler/tests/test_prompt_render.py`（若 V9 需要）、`.rddf/roadmap.md`、`examples/design-e2e/README.md`、`compiler/README.md`、`openspec/changes/design-e2e-vertical-slice/**`、`.rddf/reviews/**`。
> **不得**改动：`compiler/kernel/**`、`compiler/domains/**` 判定逻辑、`workflow-transformer/design/` 实现、`compiler/fixtures/**`、五份 `graph.json` 与 `graph.schema.json`、`docs/adr/**`、`.gitignore`；**不得**新建 `compiler/live/`。

### Task 1: live 验收 3 例与证据一次性入库（V1 / V3 / V4 / V5）

- **1a** 跑 `examples/design-e2e/run_live.py --all --run-id vertical-slice-20261220 --promote-evidence`（真实凭据经环境变量注入；可用 `.rddf/state/live-llm/live-run.sh` 从 `~/.config/opencode` 配置注入），确认 3 例结果：
  - `notes-offline` → `outcome=converged`、`failure_classification=null`；
  - `budget-multi-option` → `outcome=converged`；
  - `conflicting-constraints` → 若 `unconverged` 必须有非空 `failure_classification`（`accept_unconverged=true` 合法）。
- **1b** 验证 `run.json.phases[].attempts[]` 的 `prompt_hash` / `context_hash` / `prompt_file_sha256` 与 raw prompt 复算一致；`environment.provider` / `model` 非空非 fake/unknown；`raw/` 内 `<role>-a<n>.prompt.txt` / `.txt` 非空。
- **1c** 建固定证据目录 `examples/design-e2e/evidence/vertical-slice-20261220/<case_id>/`，从 `evidence/vertical-slice-20261220-<case_id>/` 复制内容；改写 `run.json.run_dir` 为相对/脱敏值（不含 `/workspace/...` 绝对路径）；断言 `api_key` 不出现在证据任何文件；`raw_manifest.json` schema=`raw-manifest-v1` 且 sha256/size 与磁盘一致。
- **1d** `git add -f examples/design-e2e/evidence/vertical-slice-20261220`（**单独一次调用**）→ `git commit`（**单独一次调用**）；记录 commit 号。
- **1e** 验证 `--promote-evidence` 目标已存在 ⇒ exit 2（`run_live.py` 重复 run_id/重复 promote 探测）。

### Task 2: V9 遗留闭合（`_structure_failures`）

- **2a** 跑 `grep -rn "_structure_failures\|field=\"\"" compiler/tests/live_e2e_test.py compiler/tests/test_prompt_retry_gate.py compiler/tests/test_prompt_render.py` 记录现状。
- **2b** 改写 `compiler/tests/live_e2e_test.py::_structure_failures`：改用域侧 `workflow-transformer/design/failure_items.py` 生产器（或删除该路径），**不再产 `field=""`**。
- **2c** 同步处置 `compiler/tests/test_prompt_retry_gate.py::test_legacy_test_only_harness_is_declared`（断言 `"legacy test-only"` 在源码中）与 `test_prompt_render.py::test_live_e2e_has_no_inline_prompt_fstring`（若受影响）。
- **2d** 验收：生产代码点 grep 无 `field=""`（排除 docstring/注释）；`compiler/tests` 全绿；在 `openspec/changes/design-e2e-vertical-slice/design.md` 注明 `compiler-prompt-retry-e2e` R8 该项已闭合（不改已归档 ADR 决策）。

### Task 3: 文档同步（V10）

- **3a** `.rddf/roadmap.md`：**BL-19** 按 V10 措辞更新（llm-api 主干已通，证据路径 = `examples/design-e2e/evidence/vertical-slice-20261220/`；host-session / AC-B2 未闭合归另立 change）；已归档的 `live-e2e-runtime-guards` / `live-e2e-evidence-hardening` 不再标「待开工」。
- **3b** `compiler/README.md:32` 与 `examples/design-e2e/README.md:8-10`：删/改正 `compiler/live/` 陈旧指向（落点已撤回，改 `examples/design-e2e/`）。
- **3c** 验证：`grep -rn "compiler/live" compiler/README.md examples/design-e2e/README.md .rddf/roadmap.md` 无陈旧“待开工/未立项 change 指向”表述。

### Task 4: V2 阶段契约 mutation 反例（离线可跑证据）

- **4a** 在 `/tmp/opencode/` 的临时副本中移除 `examples/design-e2e/harness.py` 的阶段契约/终态全量校验接线（`_phase_contract_items` 返回空或跳过 `validate_structure`），跑离线用例断言 ⇒ 期望 RED（证明不是只测过滤函数）。
- **4b** 记录 mutation 命令、补丁与输出摘要到 `.rddf/reviews/design-e2e-vertical-slice-verify.md`（临时副本不入库；主仓实现未被修改）。
- **4c** 确认主仓 `git diff --name-only` 不含 `workflow-transformer/design/validate.py`（D6：不改域实现）。

### Task 5: 全量回归、验收记录与收尾

- **5a** 跑：`python3 -m unittest discover -s compiler/tests`（期望 399 OK，skips=0）、`workflow-transformer/design/tests`（164）、`plan/tests`（21）、`exec/tests`（16）、`knowledge/tests`（61）、`sha256sum -c compiler/fixtures/SHA256SUMS`（7/7 OK）。
- **5b** 核对 V7：`compiler/live/` 不存在；`git diff --name-only <base>...HEAD -- compiler/kernel` 为空；`compiler/domains/**` 无 `.py`；五份 `graph.json` 与 `graph.schema.json` 字节不变。
- **5c** 写验收记录 `.rddf/reviews/design-e2e-vertical-slice-verify.md`（逐条 V1–V10 + 命令证据 + 遗留清扫 + 已用轮次），回填 `openspec/changes/design-e2e-vertical-slice/tasks.md` checkbox；提交（`git add` / `git commit` 分开调用）。
