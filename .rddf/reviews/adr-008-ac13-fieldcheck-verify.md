# ADR-design-008 AC13 值层题判据 + AC1 字段强校验 · 实现验收报告（builder）

> 关联决策：`docs/adr/ADR-design-008-gate-disclosure.md`（2026-12-23 已 `Accepted`；未落实现清单见 `.rddf/reviews/ADR-design-008-acceptance-review.md`）
> 范围：§4.1 / AC13（BL-14，C 类「形态 + 主体准入」扩至**全部 CHOICE**）；§1 / AC1（`gate_decision` 必含字段 + `render_ref`⇒`render_hash`）。
> 执行人：builder（主会话）

## 一、判据来源

ADR-008 §4.1 / AC13（BL-14 已闭合的决定级条款：值层题同口径，`proxy_note` id 引用子句仍限 P7）；§1 / AC1（gate_decision 必含 `snapshot_hash`/`covers[]`/`disclosed[]`/`unselectable[]`/`expected_hash`/`rev`；有 `render_ref` ⇒ `render_hash` 必填；缺任一 ⇒ 闸门不得判通过）。

## 二、实现改动

| 文件 | 改动 |
|---|---|
| `workflow-transformer/design/gate_predicates.py` `evaluate_i12` | 新增**全 CHOICE 遍历**（独立于 `project.find_arch_choice`，不以架构题 hits 作总开关）：`question` / `recommendation.reason` / `recommendation.flip_condition` 非空；文本字段无未解析占位符 `\{[^}]*\}`（取三字段文本，不再把整个 recommendation dict 当字符串）；`O-/SH-/V-/N-` 字面量存在性；`decider`/`beneficiary` ∈ SH.id 且 `decider.can_express`；`decider != beneficiary` ⇒ `proxy_note` 非空。架构题 `proxy_note` 的 id 引用子句仍限 P7（原样保留在 arch 分支）。原有 arch 专属检查（`recommendation.option` / `default_if_silent` 等式 / chosen / V_cur / selected_as）不改 |
| `workflow-transformer/design/gate_predicates.py` `evaluate_i14` + `_gate_decision_field_violations` | 新增 AC1 字段强校验：`gate_decision` 必含六字段 + `render_ref` 存在时 `render_hash` 必填 ⇒ FAIL `I14_EVENT_FIELDS` |
| `workflow-transformer/design/tests/test_gate_predicates.py` | 新增 `AC13ValueLevelShapeTest`（7 条：值层题正例 + question 空 / 占位符 / 引用不存在 id / decider 非 SH / can_express=false / proxy_note 非空要求 + 不要求 id 引用负控）；I14Test 增 AC1 字段反例 2 条（缺 `rev`、`render_ref` 缺 `render_hash`） |

## 三、逐条判定 + 证据

| 判据 | 判定 | 证据 |
|---|---|---|
| AC13 值层题 `question` / `reason` / `flip_condition` 非空 | pass | `AC13ValueLevelShapeTest.test_value_level_valid_choice_passes_shape_and_subject` / `..._question_empty_fails_shape` |
| AC13 占位符 `\{[^}]*\}` 无残留 | pass | `test_value_level_placeholder_fails_shape` |
| AC13 引用的 O-/SH-/V-/N- id 存在 | pass | `test_value_level_missing_referenced_id_fails_shape` |
| AC13 `decider`/`beneficiary` ∈ SH.id 且 can_express | pass | `test_value_level_decider_not_in_sh_fails_subject` / `..._cannot_express_fails_subject` |
| AC13 `decider != beneficiary` ⇒ proxy_note 非空；**id 引用子句不推广** | pass | `test_value_level_proxy_note_nonempty_required_but_no_id_clause`（无 id 的 `proxy_note` 也通过） |
| AC13 不以架构题 hits 作总开关（值层图无架构题也可判） | pass | `_value_level_graph()` 无 OPTION 节点（`find_arch_choice` 空）下各反例仍命中 `I12_SHAPE` / `I12_SUBJECT` |
| 既有 5 份主夹具 + 既有测试不回归 | pass | design tests 403 passed（含 `test_release_gate` / `test_s7_activation` / `test_gate_e2e`）；5 图 CHOICE 字段实测满足新判据 |
| AC1 `gate_decision` 必含六字段 | pass | `test_i14_gate_decision_missing_required_field_fails`（缺 `rev` ⇒ `I14_EVENT_FIELDS`） |
| AC1 `render_ref` ⇒ `render_hash` 必填 | pass | `test_i14_render_ref_requires_render_hash`（缺 hash 红、补 hash 绿） |

## 四、回归实测

- `workflow-transformer/design/tests`：**403 passed, 30 subtests passed**（改前 394）
- `compiler/tests` 未重新跑全量（无 compiler test 引用 `gate_predicates`）；本批未改 harness / kernel / schema / 主夹具；设计域全量通过已覆盖 `test_release_gate` / `test_s7_activation` / `test_gate_e2e`。
- 证据新鲜度文件（`EVIDENCE_SOURCES`）本批未改，无需重生成。

## 五、遗留（ADR-008 转正清单中仍项）

- AC10 的 JSON→Markdown 披露渲染器（未实现）
- AC11 `verdict` 在 I14 内的消费（目前仅间接；`verdict()` 已直测）
- AC12 合成反例矩阵（已有 4 条定向 I14 反例，未成矩阵）
- AC3/AC4/AC6 夹具（五份主夹具无已选软/EXT-REQ 削弱正例）
- §1 B2-重指 / `snapshot_reanchored` 生产接线；`raw_dir` 路径接通
- 条件 6(b) 正式口径放宽

## 六、遗留清扫（本次范围）

- 无 TODO / 临时日志 / 被 skip 的测试 / 未替换的 mock / 注释掉的代码。
- 未改 schema / 五份主夹具 / `compiler/kernel/**` / `validate.py`（判定只动 `gate_predicates.py` + 其测试）。
