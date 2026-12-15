# design-e2e-runtime · 验收报告

> 角色：verifier（只验不改）。执行者：build agent 会话，2026-12-15。
> 判据来源：`openspec/changes/design-e2e-runtime/proposal.md` 的 `## Acceptance` 段
> （= `.rddf/improvements/design-e2e-runtime.md` 的 `## Acceptance` 段，**逐字节相同**），
> 共 10 条（R1–R10）。
> 判决缓存：`.rddf/state/verifier/.ac-verdict-design-e2e-runtime.json`
> （`codebase_commit` = 实现分支 tip `5a58585`）。
> 审计日志：`.rddf/state/verifier/.ac-verification.jsonl`。

## 一、结论

| 判定 | 条数 | AC |
|---|---|---|
| pass | 8 | R1、R3、R4、R5、R6、R8、R9、R10 |
| fail | 2 | **R2**（事件溯源重建）、**R7**（真实宿主 run） |

`verification_state = failed`；路由 = **rdd-builder**（`implementation_gap`，第 1/3 轮）。

## 二、逐条判定

### R1（45 个黄金值逐字节）— pass（0.95）

- 证据：`python3 -m unittest discover -s workflow-transformer/design/tests -p "test_derive.py" -v`
  ⇒ `test_45_golden_values ... ok`（`Ran 6 tests, OK`）；断言 `counted == 45`。
- 证据：域侧全套 `Ran 100 tests, OK`。
- 推理：派生规则在域侧单实现（`workflow-transformer/design/derive.py`），逐字节复现五份夹具的
  **15 difference + 15 label + 15 consequence**；哨兵占位串 `"待派生"` 在物化第三步被消掉
  （`test_backfill_replaces_sentinel`）。

### R2（仅凭 events.jsonl + raw/ 重建该 CHOICE）— **fail**（0.85）

- 证据（负向）：`grep -rn "raw" compiler/kernel/ workflow-transformer/design/derive.py workflow-transformer/design/materialize.py`
  ⇒ **0 命中**；`ls compiler/kernel/` ⇒ 无重建模块。
- 推理：重建侧 **missing**。台账确实记录了事件（`compiler/kernel/ledger.py`），但仓库里
  **没有 `raw/` 通道，也没有从事件重建该节点的实现与断言** ⇒ 该判据 **not implement**。
  ⚠️ 物化侧（写）已实现，但那不是本条的主语 —— 本条讲的是**读回**（ADR-010 AC9 / AC11）。

### R3（探测行为化 + 反例自检）— pass（0.9）

- 证据：`test_kernel_probe.py` ⇒ `test_negative_control_must_be_refused_by_policy`、
  `test_missing_capability_is_not_a_refusal`、`test_fatal_set_is_p1_p2_p5` 均 ok。
- 推理：探测逐项由**真实调用**产生；「宿主没有这个能力」不再被当成「宿主拒绝了这次调用」
  （否则就是自证式探测）。

### R4（哨兵幂等）— pass（0.9）

- 证据：`test_detector_is_idempotent` / `test_detector_is_not_vacuous` / `test_scan_covers_body_and_trace`。
- 推理：检测器幂等（同一输入两次结果相同）且能报出阳性 ⇒ 判据落在检测器而非宿主结论。

### R5（backend run 级不可变 + 负控两条记录）— pass（0.9）

- 证据：`test_backend_is_immutable_per_run`、`test_probe_failure_is_recorded_before_start`、
  `test_default_backend_degradation_is_visible`；`runner.py` 的探测事件**不写行级后端标识**
  （被探测后端进 payload）⇒ 降级路径不会产生第二个后端取值。
- 推理：负控注入时台账同时出现 `capability_probe{result:fail}` 与 `run_started{backend:llm-api}`。

### R6（重放三形态）— pass（0.9）

- 证据：`test_replay_ignores_backend_value` / `test_replay_accepts_illegal_backend_value` /
  `test_replay_source_does_not_read_backend`。
- 推理：三条形态都有机器断言；事件行把后端标识放在行级、payload 单独一层 ⇒ 重放不读它。

### R7（真实宿主环境的 A 后端 run）— **fail**（0.9）

- 证据（负向）：`ls compiler/runs/` ⇒ 目录不存在；`grep -rn "host-session" compiler/runs/` ⇒ 0 命中。
- 推理：真实宿主 run **absent / not obtained**。本机宿主构建（`opencode` v2.4.1）**没有**
  「按会话禁工具」的入口 ⇒ P-2 不可判定 ⇒ 默认后端被**如实**判为不可用（适配器报
  `host-exposes-no-tool-call-api`，探测判「不是策略拒绝」）⇒ 没有产出 run 记录。
  该判据明写「CI 无宿主 ⇒ **不得以跳过算绿**」⇒ 判 fail，不判 partial。

### R8（宿主无关性可判）— pass（0.9）

- 证据：`test_host_calls_only_inside_backends` + `test_selfcheck_host_call_outside_backends_is_detected`。
- 推理：宿主调用只出现在 `compiler/kernel/backends/**`；守卫带反例自检可判红。
  ⚠️ 守卫作用域**收窄到运行时代码**（不含 `compiler/tests/**`）—— 既有测试夹具本来就在用
  `subprocess`，把测试算进来会让这条守卫在本次改动之前就是红的 ⇒ 判据失真。

### R9（遗留清扫全绿）— pass（0.85）

- 证据：`compiler/tests/test_predicate_source.py` 的 G-j 守卫与两条自检在位（真源自身与守卫自身
  被排除，否则守卫会先在自己身上红）；两条测试替身串已改为两维度段恒定输出形态；
  `openspec/changes/design-adr010-carrier/tasks.md` 与 `.rddf/handoffs/2026-12-14-change0-implementation.md`
  两处 BL-12 均标闭合。

### R10（既有守卫不回退）— pass（0.95）

- 证据：compiler **130** / design **100** / plan **21** / exec **16** 全绿；`sha256sum -c` **6/6 OK**。
- 推理：条数高于基线（87 / 88）是因为本 change 新增了判据，**原有断言全绿**；五份主夹具与 schema
  的字节基线未变（change `design-adr010-carrier` 的 AC1(b) 冻结路径集仍成立）。

## 三、失败项与路由建议

| AC | 分类 | 缺口性质 | 建议动作 |
|---|---|---|---|
| **R2** | `implementation_gap` | **可补**：仓库内没有 `raw/` 通道与「从事件重建该节点」的重建器与断言 | 回 rdd-builder P2：域侧加「重建器」（输入 = 事件里的 op 记录 + 角色输出，输出 = 该 CHOICE），并加一条「物化 → 记事件 → 重建 ⇒ 与夹具逐字节相等」的断言 |
| **R7** | `implementation_gap`（**实际是环境缺口**） | 本机宿主构建**没有**按会话禁工具的入口 ⇒ P-2 不可判定 ⇒ 默认后端如实判为不可用 | **无法在本机补**。要么换一个提供「按会话禁工具」的宿主环境再跑一次（ADR-002 AC-B2 / 签批判据 S4 的硬前置），要么把 R7 的取证义务明确归到 ADR-002 的转 `Accepted` 流程里；**不得**用「跳过」或替身冒充真实 run |

⚠️ R7 的分类标签（`implementation_gap`）是保守默认（无 drift 关键词），**真实性质是环境缺口** ——
回 rdd-builder 也补不上，需要宿主能力。

## 四、遗留清扫复核

| 项 | 结果 |
|---|---|
| TODO / 半截实现 | 无（新增模块均有实现与测试；`derive.py` / `materialize.py` / kernel 六个模块） |
| 注释掉的代码 | 无 |
| 临时调试日志 | 无（新增代码无 print；探测失败走台账与结构化错误码） |
| 被 skip 的测试 | 无（10 条 AC 对应的判据全部有可执行断言；R2 / R7 是**判据未满足**，不是被 skip） |
| 未替换的 mock | 探测器与 runner 测试用的是**显式测试替身**（`FakeBackend` / `StubBackend`），不是被遗忘的 mock；真实宿主适配器**没有**替身顶替（它如实报不可判定） |
| 临时 fallback | 降级路径（默认后端探测不过 ⇒ 降级到备用实现）是**ADR-002 §5 的裁决行为**，不是临时代码；降级在返回值与台账里可见 |

## 五、已用轮次

- verifier：**1 轮**（loop 1/3；分类 `implementation_gap`，路由 rdd-builder）。
- 剩余额度：2 轮（`RDDF_VERIFIER_MAX_LOOPS=3`）。
- 未触发 halt。

## 六、附：与归档门的关系

P3 归档门读本判决缓存 ⇒ `verification_state = failed` ⇒ **归档被拒**（这是设计意图：未通过验收的
change 不许归档）。合并已发生（`1afc1e9`），分支 `openspec/design-e2e-runtime` 保留在位以便
下一轮补测。
