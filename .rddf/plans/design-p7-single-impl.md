# design-p7-single-impl · 实施计划（TDD 5 步）

> 配套：`openspec/changes/design-p7-single-impl/{proposal,design,tasks}.md`
> 范围纪律：**只改 3 个文件** —— `workflow-transformer/design/materialize.py`、`workflow-transformer/design/tests/test_materialize.py`、`compiler/tests/test_predicate_source.py`。
> ⚠️ **不得**触碰 `compiler/tests/test_landing_order.py` 的 `PROJ_FILES`（`project.py` / `validate.py` / `check_artifacts.py`）—— 见 design.md §3。

## 步 1 · 写失败的测试（红）

- **1a** `design/tests/test_materialize.py`：加 3 条合成图用例（`len=1` 命中 ⇒ 不认 / `len=2` 一中一不中 ⇒ 不认 / `len=2` 全命中 ⇒ 认）+ 两侧（`materialize.find_arch_choice` vs `project.find_arch_choice`）一致性断言。
- **1b** `compiler/tests/test_predicate_source.py`：加 AST 级 `find_p7_decision_sites_in_code()` + 3 条断言（唯一性且在 `project.py` / 用 `all` / `any` 形态为零）+ `len ≥ 2` 半边判 + 反例自检。
- **1c** 跑：`python3 -m unittest discover -s workflow-transformer/design/tests -p "test_materialize.py" -v` ⇒ **期望 case 1/2 红**；`python3 -m unittest compiler.tests.test_predicate_source -v` ⇒ **期望 G-k 红**。
- **1d** 记下红的确切断言行（归因用）。

## 步 2 · 写最小实现（绿）

- **2a** `design/materialize.py`：删本地 `is_arch_choice`；`import project as project_mod`；`find_arch_choice` 转调 `project_mod.find_arch_choice(graph)` 取 `hits[0] if hits else None`；docstring 写明「唯一实现 + 真源出处 + 旧实现为何错」。
- **2b** 跑 1c 的两条命令 ⇒ **期望全绿**。
- **2c** 若 G-k 仍红 ⇒ 只调守卫判据（站点定位 / `len ≥ 2` 半边的定位），**不得**改判据口径去迁就实现。

## 步 3 · 回归

- **3a** `python3 -m unittest discover -s compiler/tests` ⇒ 期望 130 OK
- **3b** `python3 -m unittest discover -s workflow-transformer/design/tests` ⇒ 期望 108 OK
- **3c** `python3 -m unittest discover -s workflow-transformer/plan/tests` ⇒ 期望 21 OK
- **3d** `python3 -m unittest discover -s workflow-transformer/exec/tests` ⇒ 期望 16 OK
- **3e** `sha256sum -c compiler/fixtures/SHA256SUMS` ⇒ 期望 6/6 OK
- **3f** `python3 -m unittest compiler.tests.test_landing_order -v` ⇒ 期望全绿且 `DeliveryFreshnessTest` **不 skip**

## 步 4 · 提交

- **4a** `git status` ⇒ 确认只有 3 个文件变更（无夹具 / 产物 / schema）
- **4b** `git add` 三个文件（**一次调用只放一条命令**）
- **4c** `git commit`（**单独一次调用**；提交消息不带 emoji）

## 步 5 · 验收

- **5a** 逐条写 `.rddf/reviews/design-p7-single-impl-verify.md`：AC-P0-1…AC-P0-7 + 证据命令输出摘要 + 遗留清扫 + 已用轮次。
- **5b** 回填 `tasks.md` 的 checkbox。
- **5c** 遗留登记三条（R2 取用策略 / R4 `identify_steps` 脆弱性 / R5 P-4·P-6 硬编码）写进验收报告，**交用户 / planner 裁决**，不静默留尾巴。
