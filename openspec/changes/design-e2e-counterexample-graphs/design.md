# design-e2e-counterexample-graphs · design

> 配套提案：`proposal.md`（AC-BL5-1 … AC-BL5-6）。判据来源：`ADR-design-012` §「指定缺陷码清单（BL-5 闭合，2026-12-22）」（commit `222cb9b`；`.rddf/reviews/bl3-bl5-bl18-closure.md`）。

## 1. 现状（重建前基线，2026-12-26 实测）

三份反例图都是 schema 演进前的化石副本，缺 `attributed_to` 等必需字段：

| 图 | `validate.py` 现状 |
|---|---|
| `sample/graph-pregate.json` | 22 行输出，全为 `[FAIL] Schema: nodes/N: ... is not valid under any of the given schemas`，**无一条不变量 FAIL** |
| `sample/graph-broken.json` | 21 行，同上 |
| `case/graph-nodegate.json` | 26 行，同上 |

⇒ `run_regression.sh` 第三节只判退出码 ⇒ 判别力为零。

## 2. 重建方式：从**当前主夹具**载入 → 单点变异 → 写出

- **不**对旧副本打补丁；以当前主夹具（含 `data_ownership` 等现 schema 字段）为基线。
- 序列化形态与主夹具一致：`json.dumps(ensure_ascii=False, indent=2)`，文件末尾无换行（与 `sample/graph.json` 逐字节风格相同）。

| 图 | 基线 | 变异（单点） |
|---|---|---|
| `sample/graph-pregate.json` | `sample/graph.json` | 节点 `C-002`：`status` → `pending`，删除 `chosen` |
| `case/graph-nodegate.json` | `case/graph.json` | 删除边 `{type: relaxes, from: ADR-001, to: R-002}` |
| `sample/graph-broken.json` | `sample/graph.json` | 节点 `D-001` 的 `measurement`：`verifiable=false`、`proxy=""` |

**变异实测（重建后的 `validate.py` 输出）**：

- `sample/graph-pregate.json` → rc=1，`[ OK ] Schema` + 唯一 `[FAIL] I5 归属性: CHOICE C-002 仍为 pending，关键选择未归属`
- `case/graph-nodegate.json` → rc=1，`[ OK ] Schema` + 唯一 `[FAIL] I7 约束一致性: CHOICE C-002 选定 b 会削弱硬需求 R-002（…），但没有任何 ADR 记录放宽它`
- `sample/graph-broken.json` → rc=1，`[ OK ] Schema` + 唯一 `[FAIL] I10 可测性: DRIVER D-001 不可客观验证，必须给出代理指标（proxy）`

三图各恰好 1 条指定 FAIL、无附带 FAIL、schema 通过 ⇒ 判别力成立。

## 3. 断言载体

### 3.1 `workflow-transformer/design/run_regression.sh` 第三节

由「只看退出码」改为 `assert_counterexample <图> <指定 FAIL 前缀>`，四条同时成立才通过：

1. 退出码 ≠ 0；
2. 输出含 `[ OK ] Schema`（且再非 schema 提前拦）；
3. `[FAIL]` 行**恰 1 条**；
4. 该行以指定不变量前缀开头（`I5 归属性: CHOICE C-002 …` / `I7 约束一致性: CHOICE C-002 …` / `I10 可测性: DRIVER D-001 …`）。

任一不成立 ⇒ 打印诊断并 `exit 1`（脚本 `set -euo pipefail`）。

### 3.2 新增 `compiler/tests/test_counterexample_graphs.py`

- `test_counterexample_schema_passes`：三图 `[ OK ] Schema` 且 `[FAIL] Schema` 为零。
- `test_counterexample_exactly_one_designated_fail`：`[FAIL]` 恰 1 条，不变量名 == 清单指定，消息含指定 target（`C-002` / `D-001`）。
- `test_counterexample_matches_single_point_mutation`：把主夹具按 §2 表变异后与文件逐项相等（证明「单点」且基线来自当前主夹具）。
- `test_main_fixtures_are_clean`（**对照/反例自检**）：主夹具 rc=0 且 `[FAIL]` 计数 0 ⇒ 「指定 FAIL」判据不是恒真；`parse_fails` 对合成 FAIL 串能命中、对无 FAIL 串返回空。

### 3.3 不改

- `graph.schema.json` / `validate.py`；5 份主夹具与 `compiler/fixtures/SHA256SUMS`；`artifacts/**`、`handoff.json`。
- 历史设计文档 `workflow-transformer/设计编译器架构方案.md` 的「注入 8 处缺陷」陈述**不在本 change**（该文档整体为历史方案快照，已被现行 `design/README.md` + ADR 取代）。

## 4. 对既有守卫的影响评估

- `compiler/tests/test_landing_order.py::FROZEN_012` 含这三条路径 → 判据只检查**历史 012 提交**的路径集，不限制后续提交改这几份文件（本轮只改反例图，不动主夹具 ⇒ 不改 `change 0 / A` 识别点）。
- `compiler/tests/test_data_ownership.py` 的 `COUNTEREXAMPLE_GRAPHS` 断言（`rc != 0` 且有 FAIL、24 个 OPTION 节点覆盖）仍成立：重建后三图各 3 个 OPTION、`data_ownership` 继承自主夹具。
- `poc/unified-layer-stack/tests/test_adapters.py` 用 `sample/graph-broken.json` 断言 `validate` 返回非零 → 仍成立。
