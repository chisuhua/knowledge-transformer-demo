# unified-layer-orchestration-driver Implementation Plan

> **For agentic workers:** Implement this plan task-by-task, following the TDD 5-step structure below. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 在 `poc/unified-layer-stack/` 内交付 change-A 的唯一可运行编排驱动：`run_one_arm`（需求 → 模型 patch → 候选图 → 层残差 → `assess` → `GatePolicy` → 原生发布 → §2.2 DTO）与唯一候选接纳器 `apply_candidate_patch`，并接通 `offline-arms` 离线 CLI 场景。

**Architecture:** `driver.py` 只做装配与状态机（按契约 §6 装配表调既有公开函数，不复制任何判定：`gate.py`/`assess.py`/`rules.py`/`ul.py` 相对 base `b50e22e` 零 diff）。候选 patch 强制过唯一接纳器（schema 封闭校验 + R-α 角色白名单 + id 槽位 + 补值 + 原图 schema/结构校验）。per-attempt 状态机用 `recompile` 纯函数（禁 `RecompileLoop.run()`）。发布链经 `native_chain.execute_release_flow` 的 P2 窄扩展（纯增可选参数，默认输出逐字节不变）。

**Tech Stack:** Python 3.12 stdlib only（json / hashlib / pathlib / subprocess / tempfile / os / re）+ 既有 `jsonschema`（已在 PoC 使用）；测试 `unittest` 风格，经 `pytest` 运行。

**契约真源（只读，不复制到代码/文档中）:** `docs/architecture/knowledge-e2e-orchestration-driver-contract.md`（§1–§10）、`docs/architecture/knowledge-e2e-live-contract.md` §2.2（DTO 字段 + §4.1 `calls[]` 元素）、`docs/adr/ADR-knowledge-007-unified-layer-orchestration-driver.md`、improvement 的 D1–D12。

**提交门禁（每次改动后必跑）:**
```bash
python3 -m pytest poc/unified-layer-stack/tests -q
python3 -m pytest compiler/tests/test_single_impl.py -q
```

---

## File Structure

### Production Code

| File | Responsibility |
|---|---|
| `poc/unified-layer-stack/unified_layer_poc/driver.py`（新） | 唯一入口 `run_one_arm` + 唯一接纳器 `apply_candidate_patch`；输入校验、subject 推导、assess 快照/context、Gate 聚合、per-attempt 状态机、§4.5 补边与前置校验、发布链调用、Store 审计、`ul2_evidence` |
| `poc/unified-layer-stack/unified_layer_poc/offline_scenarios.py`（新） | 预注册离线场景（`seed_input` / `bundle_view` / 场景端口）与 `OfflineReplayPort`（队列返回 patch 文本 + 写请求/响应回执） |
| `poc/unified-layer-stack/unified_layer_poc/native_chain.py`（纯增） | P2 窄扩展：`official_graph` / `probe_graph` / `draft_stop_reason` / `draft_gate_report_hash` / `post_gate_failure` 五个可选参数 |
| `poc/unified-layer-stack/unified_layer_poc/adapters/design.py`（纯增） | `DesignAdapter.validate_structure(graph, ...)` 子进程方法（临时 `graph.json` 写系统临时目录并在 `finally` 删除） |
| `poc/unified-layer-stack/run_poc.py`（接线） | 独立 `SCENARIO_REGISTRY` + `offline-arms` 分支（`--run-id` / `--case` / `--live` 前置拦截 / `--out` 默认值 / rc 映射）；`MATRIX_REGISTRY` 不动 |
| `poc/unified-layer-stack/schema/candidate_patch.schema.json`（新） | `candidate-patch/1` 封闭 object schema |

**不变（AC-A5 零 diff）：** `gate.py` / `assess.py` / `rules.py` / `ul.py`；`docs/adr/**`、`docs/architecture/**`；`test_guards.py` 的 9 条 `GUARD_IDS`。

### Tests

| File | Responsibility |
|---|---|
| `poc/unified-layer-stack/tests/_driver_fixtures.py` | 每用例现场构造 `seed_input` / `bundle_view` / 端口 stub / 断言 helper（不共享可变 fixture） |
| `poc/unified-layer-stack/tests/test_driver_inputs.py` | AC-A1 / T1 / T2：入口签名、DTO 键集、输入非法矩阵与 5 个 `StructuredInputError.code`、异常翻译 |
| `poc/unified-layer-stack/tests/test_candidate_patch.py` | AC-A3 / T3 / T4 / T5：接纳器正反例矩阵（含补值、顺序、幂等、id 槽位、`validate_structure`） |
| `poc/unified-layer-stack/tests/test_driver_loop.py` | AC-A7 / AC-A8 / T6 / T9 / T10 / T11：Route C 状态机、失败语义、§4.5 补边与 L5 后前置校验 |
| `poc/unified-layer-stack/tests/test_driver_release.py` | AC-A5 / AC-A6 / AC-A11 / T12 / T13：发布链、`post_materialization_conditions_ok`、`usage_log_receipts`、`ul2_evidence`、DTO 对账 |
| `poc/unified-layer-stack/tests/test_offline_arms.py` | AC-A4 / AC-A9 / T8 / T14：`offline-arms` CLI 契约、跨进程字节确定性、preflight 二次运行 |
| `poc/unified-layer-stack/tests/test_driver_guards.py` | AC-A10 / T7：新模块无网络 import、`test_single_impl` 语义兼容、`UL[0-9]+` 字面量约束 |

---

### Task 1: 递驱动夹具工厂（`tests/_driver_fixtures.py`）

**Files:**
- Create: `poc/unified-layer-stack/tests/_driver_fixtures.py`
- Test: `poc/unified-layer-stack/tests/test_driver_fixtures.py`

- [ ] **Step 1: Write the failing test** — 断言夹具工厂产出的 `seed_input` / `bundle_view` 满足契约 §2.1–§2.4 的形状（顶层键封闭、`id_slots` 与 `seed_graph` 一致、`bundle_hash` 一致）：

```python
import pathlib, sys, unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from tests._driver_fixtures import (
    make_bundle_and_view, make_seed_input, make_stub_port,
)
from unified_layer_poc.canonical import canonical_json, sha256_ref

class DriverFixturesTest(unittest.TestCase):
    def test_seed_input_shape(self):
        bundle, view = make_bundle_and_view()
        seed = make_seed_input(bundle=bundle, view=view, arm="baseline")
        self.assertEqual(set(seed), {
            "case_id", "requirement_path", "requirement_snapshot",
            "requirement_sha256", "seed_graph", "seed_graph_sha256", "protocol",
        })
        self.assertEqual(seed["seed_graph_sha256"],
                         sha256_ref(canonical_json(seed["seed_graph"])))
        self.assertEqual(seed["protocol"]["id_slots"]["adr"],
                         [seed["seed_graph"]["nodes"][seed["protocol"]["id_slots"]["adr"][0]]["id"]])

    def test_bundle_view_hash_matches_protocol_bundle(self):
        bundle, view = make_bundle_and_view()
        self.assertEqual(view["bundle_hash"], bundle["bundle_hash"])
        self.assertEqual(view["view_version"], 1)
        self.assertEqual(view["registry_version"], 1)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m pytest poc/unified-layer-stack/tests/test_driver_fixtures.py -q`
Expected: FAIL — `ModuleNotFoundError: tests._driver_fixtures`

- [ ] **Step 3: Write minimal implementation** — 工厂函数（都用 `bundle = bridge.build_bundle(...)` / `bridge.build_bundle_view(...)` 走既有真源，不自造哈希）：

```python
"""每用例现场构造的驱动夹具工厂（不共享可变状态）。"""
from __future__ import annotations

import copy
import pathlib

from unified_layer_poc import bridge
from unified_layer_poc.canonical import canonical_json, sha256_ref

def _claim(claim_id: str, **over) -> dict: ...
def _world_entry(world_ref: str, **over) -> dict: ...
def _rule_binding(rule_id: str, **over) -> dict: ...   # 过 rules.validate_rule_binding（§2.6 必填键）

def make_bundle_and_view(*, include_world: bool = True):
    """返回 (bundle, view)：bundle 过 bridge.validate_bundle；view 过 validate_bundle_view。"""
    ...
    return bundle, view

def make_seed_input(*, bundle, view, arm="baseline", case_id="case-a1",
                    requirement_snapshot=None, seed_graph=None, **protocol_over):
    """按契约 §2.1/§2.2/§2.4 装配 seed_input（含 id_slots / gate_policy / layer_gates / assess_inputs）。"""
    ...

def make_stub_port(responses: list[dict], *, work_dir: pathlib.Path):
    """构造 model_port stub：逐次返回 §3.3 封闭键 dict，写 request/response 回执文件到 work_dir。"""
    ...
```

夹具要点（实现时逐条对照契约）：
- `seed_graph` 满足 §2.4：`SH≥1`、`VOICE≥1`、`CHOICE` 恰 1（`status="pending"`、`options` ≥2）、`DESIGN` 恰 1（`adr_ref` 占位）、`ELEM≥1`、`MS≥1`；不含 `NEED/REQ/OPTION/DRIVER/ADR`；边只含 `decomposes`/`justifies`（+ 可选 `composes` 等），不含 `selected_as`/`relaxes` 等。
- `id_slots.req` = `ELEM.source_reqs ∪ MS.verifies_reqs` 去重升序；`id_slots.adr = [DESIGN.adr_ref]`；`id_slots.need` ≥1。
- `gate_policy.expected_choice_ids == [CHOICE.id]`。
- `protocol.arm` ∈ 三臂；`meta_vars` 白名单键且值不含臂名；`layer_gates` 含 `L1/L2/L3/L5`（数值，非 bool）。

- [ ] **Step 4: Run test to verify it passes**

Run: `python3 -m pytest poc/unified-layer-stack/tests/test_driver_fixtures.py -q`
Expected: PASS

- [ ] **Step 5: Defer commit**

按仓库约定，execute 阶段不逐任务 commit；变更在 archive 阶段统一提交。

---

### Task 2: `candidate_patch.schema.json` + 接纳器前 3 步（解析 / 形状 / role / base_graph_hash）

**Files:**
- Create: `poc/unified-layer-stack/schema/candidate_patch.schema.json`
- Create: `poc/unified-layer-stack/unified_layer_poc/driver.py`（本任务只落 `apply_candidate_patch` 的 1–3 步 + `_reject` helper）
- Test: `poc/unified-layer-stack/tests/test_candidate_patch.py`

- [ ] **Step 1: Write the failing test** — T3 / T4（契约 §4.4 第 1–3 步）：

```python
class CandidatePatchParseTest(unittest.TestCase):
    def _graph(self):  # 每用例现场构造
        bundle, view = make_bundle_and_view()
        return make_seed_input(bundle=bundle, view=view)["seed_graph"]

    def test_non_json_is_unparseable(self):
        out = apply_candidate_patch(graph=self._graph(), patch_text="{not json",
                                    role="D-SPEC")
        self.assertEqual(set(out), {"ok", "graph", "failure_class", "reject_reason"})
        self.assertFalse(out["ok"]); self.assertIsNone(out["graph"])
        self.assertEqual(out["failure_class"], "unparseable_response")

    def test_json_not_object_is_invalid_shape(self):
        out = apply_candidate_patch(graph=self._graph(), patch_text="[1,2]", role="D-SPEC")
        self.assertEqual(out["failure_class"], "invalid_response_shape")
        self.assertEqual(out["reject_reason"], "schema_invalid")

    def test_role_mismatch_and_base_hash_mismatch(self):
        graph = self._graph()
        base = {"patch_version": "candidate-patch/1", "role": "D-EVAL",
                "base_graph_hash": sha256_ref(canonical_json(graph)),
                "add_nodes": [], "update_nodes": [], "add_edges": []}
        import json
        out = apply_candidate_patch(graph=graph, patch_text=json.dumps(base), role="D-SPEC")
        self.assertEqual(out["reject_reason"], "role_mismatch")
        base["role"] = "D-SPEC"; base["base_graph_hash"] = "sha256:" + "0" * 64
        out = apply_candidate_patch(graph=graph, patch_text=json.dumps(base), role="D-SPEC")
        self.assertEqual(out["reject_reason"], "base_graph_hash_mismatch")
        # 入参 graph 深比较不变
        self.assertEqual(graph, self._graph())
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m pytest poc/unified-layer-stack/tests/test_candidate_patch.py -q`
Expected: FAIL — `ImportError: cannot import name 'apply_candidate_patch'`

- [ ] **Step 3: Write minimal implementation**

- `schema/candidate_patch.schema.json`：`{"type":"object","additionalProperties":false,"required":["patch_version","role","base_graph_hash","add_nodes","update_nodes","add_edges"], ...}`，`patch_version` `const: "candidate-patch/1"`，`add_nodes`/`update_nodes`/`add_edges` 为 array。
- `driver.py`：
  ```python
  def _reject(failure_class: str, reason: str) -> dict:
      return {"ok": False, "graph": None, "failure_class": failure_class, "reject_reason": reason}

  def apply_candidate_patch(*, graph: dict, patch_text: str, role: str) -> dict:
      # 1. json.loads → unparseable_response
      # 2. 非 dict → invalid_response_shape / schema_invalid
      # 3. candidate_patch schema 封闭校验（jsonschema Draft202012Validator + 读 schema 文件）
      #    role 不符 → role_mismatch；base_graph_hash != sha256_ref(canonical_json(graph))
      #    → base_graph_hash_mismatch
      ...
  ```
  注意：`driver.py` 落成后即进入 `test_guards.py::_runtime_files()` 扫描面 —— 本文件不得 import 网络模块，不得定义 `^ul\d+(?:_|$)` 函数名；含 `CHOICE`/`OPTION`/`REQ`/`NEED` 等 token 的函数 `return` 只能返回 dict **字面量**或裸 return（`test_single_impl.check_semantic_judge`）。

  schema 读取用 `pathlib.Path(__file__).resolve().parents[1] / "schema" / "candidate_patch.schema.json"`。

- [ ] **Step 4: Run test to verify it passes**

Run: `python3 -m pytest poc/unified-layer-stack/tests/test_candidate_patch.py -q`
Expected: PASS

- [ ] **Step 5: Defer commit** — 同上。

---

### Task 3: 接纳器第 4–5 步（禁写字段 / 角色白名单 / id 槽位 / 边白名单 / 补值）

**Files:**
- Modify: `poc/unified-layer-stack/unified_layer_poc/driver.py`
- Test: `poc/unified-layer-stack/tests/test_candidate_patch.py`

- [ ] **Step 1: Write the failing test** — `invalid_response_shape` 矩阵（并行 + 操作顺序 + 幂等）：

```python
class CandidatePatchShapeTest(unittest.TestCase):
    def _patch(self, **nodes): ...
    def test_role_allowlist_matrix(self):
        # D-SPEC 只许可 NEED/REQ 的指定字段；REQ.strength 仅 "hard"；
        # D-EVAL 只许可 OPTION(id ∈ CHOICE.options) / DRIVER / update CHOICE 的 recommendation（完整对象）
        # D-AUTH 只许可 ADR；边白名单 D-SPEC={expresses,refines,conflicts_with}、D-EVAL={derives,conditions,constrains,assesses,claims,serves,tensions}、D-AUTH=∅
        cases = {...}
        for name, (role, patch) in cases.items():
            out = apply_candidate_patch(graph=g, patch_text=json.dumps(patch), role=role)
            self.assertFalse(out["ok"], name)
            self.assertEqual(out["reject_reason"], "forbidden_field", name)
            self.assertEqual(out["failure_class"], "invalid_response_shape")
            self.assertEqual(g, original_g)   # 入参不变

    def test_forbidden_fields_and_structural_gates(self):
        # status/chosen/approved_by/...（§4.3 全表）、update_nodes.fields 含 id/type、
        # 重复 add id、update 目标缺失/重复、改 id/type、空 patch、悬空边、边缺条件必填
        # → 分别断言 reject_reason ∈ {forbidden_field, duplicate_id, update_target_missing,
        #   dangling_ref, edge_type_forbidden, empty_patch, id_slot_mismatch, schema_invalid}

    def test_add_update_add_edge_order_and_idempotent_duplicate_edge(self):
        # 先 add_nodes 后 update_nodes 同 id 不报 missing；数组「保留原序 + patch 顺序追加」；
        # 同 (from,to,type) 边幂等不重复；serves.how 保留原值

    def test_adr_defaults_posted(self):
        # D-AUTH add ADR → 补值 status="proposed" / approved_by="self"
        # CHOICE 保持 status="pending" 且 chosen 缺省
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m pytest poc/unified-layer-stack/tests/test_candidate_patch.py -q`
Expected: FAIL（当前实现未校验第 4–5 步）

- [ ] **Step 3: Write minimal implementation**

按契约 §4.2–§4.4 在 `driver.py` 内实现：

- 角色表常量（模块级，只数据）：`_ROLE_ADD_TYPES`、`_ROLE_FIELDS`（per type）、`_ROLE_UPDATE_FIELDS`、`_ROLE_EDGE_TYPES`、`_FORBIDDEN_FIELDS`。
- 校验顺序：先查禁写字段（`forbidden_field`）→ 越权节点类型（`unknown_node_type`）→ `id` 槽位绑定（`id_slot_mismatch`）→ 重复 add id（`duplicate_id`）→ update 目标缺失（`update_target_missing`）→ `fields` 含 `id`/`type`（`forbidden_field`）→ 边类型白名单（`edge_type_forbidden`）→ 端点存在（`dangling_ref`）→ 三类操作全空（`empty_patch`）。
- 节点 id 槽位绑定（§4.2 绑定行）：`D-SPEC` NEED ∈ `protocol`? —— **注意** `apply_candidate_patch` 签名只接 `graph` / `patch_text` / `role`，槽位绑定从 `graph` 可验证的直接核：`D-SPEC` 新建 REQ 的 id 必须被 `ELEM.source_reqs` / `MS.verifies_reqs` 的预声明槽位集合包含、`D-AUTH` ADR id 必须等于 `DESIGN.adr_ref`、`D-EVAL` OPTION id 必须 ∈ `CHOICE.options[].option_id`。`id_slots.need` 的白名单校验发生在 driver 的 seed_input 校验层（`apply_candidate_patch` 只接收 graph）。
- 应用顺序固定：`add_nodes` → `update_nodes` → `add_edges`；节点/边「保留原序 + patch 顺序追加」；同 `(from, to, type)` 幂等。
- 补值：新增 `ADR` 节点补 `status="proposed"`、`approved_by="self"`（模型自报则在第 4 步已整批拒收）。
- 返回前深拷贝 `graph`（`copy.deepcopy`），不改入参。

- [ ] **Step 4: Run test to verify it passes**

Run: `python3 -m pytest poc/unified-layer-stack/tests/test_candidate_patch.py -q`
Expected: PASS

- [ ] **Step 5: Defer commit** — 同上。

---

### Task 4: `adapters/design.py::validate_structure` + 接纳器第 6–7 步

**Files:**
- Modify: `poc/unified-layer-stack/unified_layer_poc/adapters/design.py`
- Modify: `poc/unified-layer-stack/unified_layer_poc/driver.py`
- Test: `poc/unified-layer-stack/tests/test_candidate_patch.py`

- [ ] **Step 1: Write the failing test**

```python
class ValidateStructureAdapterTest(unittest.TestCase):
    def test_validate_structure_ok_and_bad(self):
        adapter = DesignAdapter()
        # 合法图 → ok（返回码 0）
        # 坏边（端点不存在 / ETYPE 不合法）→ ok=False / 非零
        # 临时 graph.json 写在系统临时目录且在 finally 删除（断言 tempfile 目录无残留或通过 patch 探针）

class CandidatePatchStep6Test(unittest.TestCase):
    def test_schema_invalid_and_structure_invalid(self):
        # 补值后违反原图 graph.schema.json → reject_reason == "graph_schema_invalid"
        # 过 schema 但 validate_structure 失败 → reject_reason == "graph_structure_invalid"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m pytest poc/unified-layer-stack/tests/test_candidate_patch.py -q`
Expected: FAIL — `AttributeError: 'DesignAdapter' object has no attribute 'validate_structure'`

- [ ] **Step 3: Write minimal implementation**

- `DesignAdapter.validate_structure(self, graph: dict, *, timeout: float = base.DEFAULT_TIMEOUT) -> dict`：参照既有 7 命令的 `run()` 包装写法（`unified_layer_poc/adapters/design.py` 的 `command()`/`run()`），把 `graph` 写到 `tempfile.mkdtemp()` 下 `graph.json`，调 design 域 `validate.py` 的 `validate_structure` 子命令入口（先读 `workflow-transformer/design` 的 CLI 确认命令名与参数；既有 7 命令不变），`finally` 中 `shutil.rmtree`。
- `driver.py`：
  - 原图 schema 校验：`Draft202012Validator` + `referencing.Registry` 同时装载 `workflow-transformer/design/schema/graph.schema.json` 与 `common.schema.json`（**不 import 域模块**）。失败 ⇒ `reject_reason="graph_schema_invalid"`。
  - `DesignAdapter().validate_structure(new_graph)` 失败 ⇒ `reject_reason="graph_structure_invalid"`。
  - 通过 ⇒ `{"ok": True, "graph": new_graph, "failure_class": None, "reject_reason": None}`。

- [ ] **Step 4: Run test to verify it passes**

Run: `python3 -m pytest poc/unified-layer-stack/tests/test_candidate_patch.py -q`
Expected: PASS

- [ ] **Step 5: Defer commit** — 同上。

---

### Task 5: `native_chain.py` P2 窄扩展（5 个纯增可选参数）

**Files:**
- Modify: `poc/unified-layer-stack/unified_layer_poc/native_chain.py`
- Test: `poc/unified-layer-stack/tests/test_native_chain.py`（纯增测试函数）

- [ ] **Step 1: Write the failing test**

```python
class NativeChainP2Test(unittest.TestCase):
    def test_default_output_bytes_unchanged(self):
        # 用既有夹具跑默认参数：结果与既有断言逐字节一致（只在新增断言里比较旧快照字段）
    def test_official_graph_differs_from_staging_graph(self):
        # official_graph 传入 (pending/proposed) + graph=物化图
        # → official/graph.json == official_graph；staging/graph.json == graph；
        #   official_candidate_graph_hash 按 official_graph 算
    def test_post_gate_failure_writes_empty_native_chain(self):
        # post_gate_failure="post_gate_assess_mismatch" → evidence["native_chain"] ==
        #   {"commands": [], "ok": False, "failed_command": "post-gate", "failure_reason": ...}
        #   且 QUARANTINE.json 有 staging_failure_reason；handoff_publishable=false
    def test_draft_stop_reason_and_gate_report_hash_honored(self):
        # knowledge_blocked=True + draft_stop_reason="max_attempts_exhausted"
        #   → draft/diagnostics.json.loop_stop_reason == 该值；gate_report_hash == 入参
        # probe_graph 传入 → 沙箱探测用 probe_graph（synthetic_selection=true 名副其实）
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m pytest poc/unified-layer-stack/tests/test_native_chain.py -q`
Expected: FAIL — `TypeError: execute_release_flow() got an unexpected keyword argument 'official_graph'`

- [ ] **Step 3: Write minimal implementation**

在 `execute_release_flow` 签名上**纯增** 5 个可选参数（默认 `None`，默认行为逐字节不变）：
- `official_graph`：`(official/"graph.json")` 写 `official_graph or graph`；`official_candidate_graph_hash` 按 `official_graph or graph` 计算。
- `probe_graph`：`knowledge_blocked` 沙箱探测调 `run_native_chain(graph=probe_graph or graph, ...)`。
- `draft_stop_reason`：`knowledge_blocked` 时写进 diagnostics 的 `loop_stop_reason`（缺省保持既有 `"knowledge_gate_blocked"`）；非空且不在 `recompile.STOP_REASONS - {"publishable_candidate_found"}` ⇒ 抛 `ValueError`。
- `draft_gate_report_hash`：同上替换既有常量哈希。
- `post_gate_failure`：非 `None` ⇒ 写 `evidence["native_chain"] = {"commands": [], "ok": False, "failed_command": "post-gate", "failure_reason": post_gate_failure}` 并走既有 `quarantine_staging`（`failed_command="post-gate"`、`staging_failure_reason=post_gate_failure`、`loop_stop_reason="publishable_candidate_found"`、`handoff_publishable=False`）。

- [ ] **Step 4: Run test to verify it passes**

Run: `python3 -m pytest poc/unified-layer-stack/tests/test_native_chain.py -q`
Expected: PASS

- [ ] **Step 5: Defer commit** — 同上。

---

### Task 6: `driver.py` 输入校验 + preflight（AC-A1 / T1 / T2）

**Files:**
- Modify: `poc/unified-layer-stack/unified_layer_poc/driver.py`
- Test: `poc/unified-layer-stack/tests/test_driver_inputs.py`

- [ ] **Step 1: Write the failing test**

```python
class DriverInputValidationTest(unittest.TestCase):
    def test_signature_is_keyword_only_and_dto_keys_closed(self):
        sig = inspect.signature(run_one_arm)
        self.assertEqual(list(sig.parameters), ["seed_input", "bundle_view", "model_port", "work_dir"])
        self.assertTrue(all(p.kind is p.KEYWORD_ONLY for p in sig.parameters.values()))

    def test_five_input_error_codes(self):
        # T2：顶层键多余 → seed_input_invalid；requirement_sha256 不符 → seed_hash_mismatch
        # bundle_view 缺键 → bundle_view_invalid；work_dir 不可建 → work_dir_invalid
        # store_root 逃出 work_dir 且不在 <work_dir>.parent/store 下（含 symlink） → work_dir_escape

    def test_input_matrix_negative_cases(self):
        # max_candidate_attempts ∈ {True, 0, "3"}；layer_gates bool/越界；
        # meta_vars 非白名单键/值含臂名；preselection_policy 非法；id_slots 与 seed_graph 不一致；
        # seed_graph 含 NEED/REQ/OPTION/DRIVER/ADR / CHOICE 数 ≠1 / options<2 /
        # 含禁边(selected_as/relaxes/expresses/serves) / 不过 schema；
        # bundle_view.bundle_hash != protocol.bundle.bundle_hash；store_root 缺失
        # → 全为 StructuredInputError（code 见契约 §1.3 表）

    def test_exception_translation(self):
        # bridge.BridgeSchemaError / rules.SchemaError / GatePolicy ValueError / KeyError
        # 在校验阶段一律翻成 StructuredInputError（不得原样逃逸）

    def test_requirement_path_missing_still_ok(self):
        # requirement_path 指向不存在路径仍成功（不读文件）
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m pytest poc/unified-layer-stack/tests/test_driver_inputs.py -q`
Expected: FAIL — `ImportError: cannot import name 'run_one_arm'`

- [ ] **Step 3: Write minimal implementation**

`driver.py` 新增：
- `StructuredInputError` 从 `assess` 导入复用（**不要**重复定义同名类）。
- `_validate_seed_input(seed_input, bundle_view, work_dir)`：
  - 顶层键封闭（§2.1 七键）；`requirement_snapshot` 3 键；两个 sha256 校验（`seed_hash_mismatch`）。
  - `protocol` 封闭键（§2.2）；`max_candidate_attempts` 排除 bool 且 ≥1；`layer_gates` 键 ⊆ {L1,L2,L3,L5} 且值 ∈ [0,1] 非 bool；`meta_vars` 白名单键 + 正则 `(?i)(baseline|world_assisted|kb_constrained)` 与 `(?i)(?<![A-Za-z0-9_])(kb|world)(?![A-Za-z0-9_])`；`preselection_policy == {"author_input_binding": "recommendation.option"}`；`id_slots` 与 `seed_graph` 一致性；`native_inject_failure ∈ {None} ∪ INJECTABLE_FAILURES`；`store_root` 必填。
  - `seed_graph` §2.4 拓扑 + 原图 schema 校验（jsonschema，不 import 域模块）+ 禁边集合。
  - `bundle_view`：`bridge.validate_bundle_view(view)`，`view["bundle_hash"] == protocol["bundle"]["bundle_hash"]`，`view_version`/`registry_version` 一致；`bridge.validate_bundle(protocol["bundle"])` 重算 `bundle_hash` 一致。
  - `work_dir`：可建目录（`OSError` ⇒ `work_dir_invalid`）；`store_root` resolve 后须 `is_relative_to(work_dir)` 或 `is_relative_to(work_dir.parent / "store")`，否则 `work_dir_escape`。
  - 捕获 `BridgeSchemaError` / `SchemaError` / `ValueError` / `KeyError` ⇒ 翻成对应 `StructuredInputError`。
- `run_one_arm(*, seed_input, bundle_view, model_port, work_dir) -> dict` 骨架：输入校验 → preflight 冲突谓词（`work_dir/release` 或 `work_dir/derived/candidates/attempt-0` 存在 ⇒ 返回失败形态 DTO、`calls=[]`、不写盘、不抛异常）→ 初始化 Store → 调 `_run_loop(...)`。

失败形态 DTO helper（§5.3 全键，避免每个分支重复）：`_failure_dto(...)` 返回 §2.2 14 键完整 dict，所有可 JSON 序列化。

- [ ] **Step 4: Run test to verify it passes**

Run: `python3 -m pytest poc/unified-layer-stack/tests/test_driver_inputs.py -q`
Expected: PASS

- [ ] **Step 5: Defer commit** — 同上。

---

### Task 7: `subject` 推导 + `constraint_results` / `applicability_results`（§2.6）

**Files:**
- Modify: `poc/unified-layer-stack/unified_layer_poc/driver.py`
- Test: `poc/unified-layer-stack/tests/test_driver_inputs.py`

- [ ] **Step 1: Write the failing test** — 纯函数级断言：

```python
class SubjectDerivationTest(unittest.TestCase):
    def test_subject_formula(self):
        # ① hard/soft/none REQ 三态 → req.necessity / req.priority / req.constraints
        # ② recommendation 有/无 → opt.modality asserted|assumed、opt.hedge、ref
        # ③ sources 只来自 bundle_view 的 claims / world_entries 且须同时含
        #    source_hash/anchor/quote（缺一不写），不从 binding.source_ref 自抄

    def test_constraint_results_and_applicability(self):
        # rules.evaluate 经 reference_checker（候选图节点 id ∪ claims ∪ world_refs）
        # 结果 dict 封闭 7 键：binding_id / rule_version / params_hash /
        #   source_anchor_hash / result / recomputed_result / target_path
        # recomputed_result == result；RuleResult 不得直接进 JSON（json.dumps 可序列化）
        # 非权威 binding（非 registered/human_approved）不进 constraint_results
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m pytest poc/unified-layer-stack/tests/test_driver_inputs.py -q`
Expected: FAIL — `AttributeError: module ... has no attribute '_build_subject'`

- [ ] **Step 3: Write minimal implementation**

- `_build_subject(graph, bundle_view, choice_id)`：严格按 §2.6 表逐键推导；`opt.conditions=[]`、`opt.claim_ids=[]` 恒定；`sources` 只收同时含 `source_hash`/`anchor`/`quote` 的条目。
- `_evaluate_rules(bundle, gate_policy, subject, graph, bundle_view)`：
  - 权威绑定 = `protocol.bundle["rule_bindings"]` 中 `rule_id ∈ gate_policy.expected_mandatory_binding_ids` 且 `validate_rule_binding` 过 且 `can_veto` 为真。
  - `reference_checker(ref)` = `ref in 候选图节点 id ∪ claims claim_id ∪ world_refs`。
  - 每 binding → dict `{binding_id, rule_version, params_hash, source_anchor_hash, result, recomputed_result, target_path}`；`target_path` 取 `binding.reference_check.path` 若存在，否则 `""`。
  - `applicability_results = GatePolicy.applicability_pass(bindings, subject)`。
- 命名注意：函数名不得含 Gate-like 子串并同时调用 `.exists()`/`.is_file()`/`.is_dir()`（放非 Gate-like 命名的 IO helper）。

- [ ] **Step 4: Run test to verify it passes**

Run: `python3 -m pytest poc/unified-layer-stack/tests/test_driver_inputs.py -q`
Expected: PASS

- [ ] **Step 5: Defer commit** — 同上。

---

### Task 8: `frozen_snapshot` / `context` / `assess` + `gate_decision` 聚合（§2.7 / §5.7）

**Files:**
- Modify: `poc/unified-layer-stack/unified_layer_poc/driver.py`
- Test: `poc/unified-layer-stack/tests/test_driver_release.py`

- [ ] **Step 1: Write the failing test**

```python
class AssessAndGateTest(unittest.TestCase):
    def test_snapshot_and_context_fields(self):
        # frozen_snapshot 含 REQUIRED_SNAPSHOT_FIELDS 全在 + design_snapshot_hash；
        # compiled_target_ids：仅当 capability_bitmap["L3"] 为 true 才取全部
        # proposition_id 升序列表，否则 []；
        # context.visible_context_hash == sha256_ref(canonical_json(
        #   {"view_hash": view["view_hash"], "design_snapshot_hash": h}))；
        # certificate_policy 与 required_propositions[i] 同源；proposition_policy_ref == "prop:<p>"

    def test_assess_results_are_dto_entries(self):
        # assess_results[i] == gate.build_assess_result_entry(...) 输出；按 proposition_id 升序

    def test_gate_decision_aggregation(self):
        # spy：GatePolicy.evaluate_option 调用次数 == len(expected_choice_ids)
        # per_choice 调用参数名 option=...；assess_results 传 dict（非 DTO list）
        # handoff_publishable == bool(per_choice) and all(row["allowed"]) and choice 集合相等
        # reason_codes == 全部 per_choice[].reason_codes 去重升序；gate_reason_codes 同值
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m pytest poc/unified-layer-stack/tests/test_driver_release.py -q`
Expected: FAIL — `AttributeError: ... no attribute '_assess_propositions'`

- [ ] **Step 3: Write minimal implementation**

- `_build_snapshot(*, protocol, bundle_view, graph, capability_bitmap)`：按 §2.7 逐字段构造（`design_snapshot_hash = sha256_ref(canonical_json(graph))`；`frozen_snapshot_hash = assess.snapshot_content_hash(snap)` 最后算）。
- `_build_context(*, protocol, bundle_view, design_snapshot_hash, prop_policy)`：§2.7 context 字段；`certificate_policy` 直接从 `prop_policy` 同源取。
- `_assess_propositions(...)`：对每个 proposal 调 `assess.assess(target_id=p, frozen_snapshot=snap, context=ctx)`；`assess.assess` 的 `StructuredInputError`（`unsupported_conflict_type` / `unsupported_attack_target`）**捕获** ⇒ 转失败 DTO 信号（不逃逸）。
- `_gate_decision(*, gate_policy, constraint_results, assess_results_by_prop, applicability_results, bindings, subject, graph, expected_choice_ids)`：按 §5.7 实现（对 `sorted(expected_choice_ids)` 逐个 `evaluate_option`）。
- 注意 `test_single_impl`：含 `CHOICE`/`REQ` 等 token 的函数不得 `return <Name|Call>` —— 取 gate/assess 结果时拆到无域 token 的 helper 或内联 dict 字面量返回。

- [ ] **Step 4: Run test to verify it passes**

Run: `python3 -m pytest poc/unified-layer-stack/tests/test_driver_release.py -q`
Expected: PASS

- [ ] **Step 5: Defer commit** — 同上。

---

### Task 9: 模型端口调用、`calls[]` 台账与 `ul2_evidence` 逐次核对（§3 / §5.8）

**Files:**
- Modify: `poc/unified-layer-stack/unified_layer_poc/driver.py`
- Test: `poc/unified-layer-stack/tests/test_driver_inputs.py`

- [ ] **Step 1: Write the failing test**

```python
class ModelPortProtocolTest(unittest.TestCase):
    def test_call_meta_closed_11_keys_and_base_graph_deepcopy(self):
        # 端口收到 call_meta 恰 11 键；base_graph 是深拷贝（端口修改它不影响 driver）
        # L5 之外 author_context 为 null；尚未执行 L4 时 l4_precheck 为 null；
        # 首 attempt feedback_packet 为 null

    def test_port_breach_raises(self):
        # 端口违约矩阵（抛异常 / 键集多缺键 / 字段类型错 / usage 非全 int /
        # failure_class 不在 provider 9 类 / 路径越界 ../ 与 symlink）⇒ 全向上抛（rc=1），
        # 不记成 calls[] 失败样本

    def test_ul2_evidence_per_call_checks_no_union_masking(self):
        # 单次 actual_view_refs != rendered_context_refs / render_block_hashes != request_block_hashes /
        # content_hash_mismatches != [] / rendered ⊄ expected_view_refs
        # ⇒ 即使并集「看起来对」也抛（端口违约）；不并集抵消
        # rendered_context_refs == sorted(set(并集))；block hashes 按调用时序直接拼接

    def test_driver_does_not_write_raw_or_read_env(self):
        # driver 调用前后端口返回的文件字节不变；RDDF_LIVE=1 与凭据 env 置位后结果字节不变
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m pytest poc/unified-layer-stack/tests/test_driver_inputs.py -q`
Expected: FAIL — `AttributeError: ... no attribute '_call_model_port'`

- [ ] **Step 3: Write minimal implementation**

- `_call_model_port(port, *, role, layer, bundle_view, call_meta, work_dir)`：
  - 调 `port.call(role=..., layer=..., bundle_view=..., call_meta=...)`；**捕获端口异常 ⇒ 重新抛出（internal）**。
  - 校验返回键集恰等于 §3.3 封闭键表（20 键）；类型校验（`usage` 三键全 int、`latency_ms`/`cost_minor` ≥0、`cost_complete` bool、`failure_class ∈ provider 9 类`）。
  - 路径校验：`request_path` / `response_raw_path` / `error_record_path` 解析后须在 `work_dir` 内（`resolve()` 前缀比对，防 `../` 与 symlink）；`failure_class != null` 且 `error_record_path is None` ⇒ 违约；`response_raw_path is None` ⇒ `response_raw_sha256 is None`。
  - 逐次核对 `ul2_evidence`（§5.8）：`set(actual_view_refs)==set(rendered_context_refs)`、`render_block_hashes==request_block_hashes`、`content_hash_mismatches==[]`、`set(rendered_context_refs) ⊆ expected_view_refs`；任一违例 ⇒ 抛 `RuntimeError`（端口违约）。
  - 返回 `calls[]` 元素（按 `knowledge-e2e-live-contract.md` §4.1 `calls[]` 封闭键）+ 本次 ul2 记录。
- 在内存累计 `ul2_evidence`（不依赖 `calls[]` 回取）。
- `call_meta` 组装（§3.2 11 键）：`call_id = f"{run_id}:a{attempt}:{layer}:{seq}"`、`base_graph` = `copy.deepcopy(current_graph)`、`author_context` = L5 调用冻结对象（`author_input_option_id` / `recommendation_ref` / `selection_policy_hash` / `precheck_report_hash`）、`l4_precheck` 在执行 L4 后非 null。
- `meta_vars` 透传且不得进入臂名。
- 端口返回 `content` 交 `apply_candidate_patch`（driver 不解析 patch 为对象）。

- [ ] **Step 4: Run test to verify it passes**

Run: `python3 -m pytest poc/unified-layer-stack/tests/test_driver_inputs.py -q`
Expected: PASS

- [ ] **Step 5: Defer commit** — 同上。

---

### Task 10: per-attempt 状态机（Route C）与 attempt 台账（§5.2 / AC-A7 / T9 / T10 / T11）

**Files:**
- Modify: `poc/unified-layer-stack/unified_layer_poc/driver.py`
- Test: `poc/unified-layer-stack/tests/test_driver_loop.py`

- [ ] **Step 1: Write the failing test**

```python
class AttemptLoopTest(unittest.TestCase):
    def test_rule_failure_then_fix_publishes(self):
        # T11①：Turn 0 规则失败 → Turn 1 修复 → release_present=true
    def test_fix_a_break_b_still_blocked(self):
        # T11②：修好 A 但破坏原本通过的 B ⇒ 仍被拦
    def test_only_l5_failure_reenters_l5_reruns_l4_precheck(self):
        # T11③：仅 L5 失败 ⇒ 重入 L5、重跑 L4 precheck；本 attempt 仅第 6 步调一次 D-AUTH
    def test_repeated_fingerprint_stops_at_2(self):
        # T9：相同指纹连续两次 ⇒ loop_stop_reason="repeated_failure_fingerprint"；
        # len(records)==2；旧 attempt 快照不被覆盖；attempt_chain 与 recompile 同口径
    def test_max_attempts_exhausted_one_attempt(self):
        # T10 + AC-A7⑦：max_candidate_attempts=1 首 attempt 失败 ⇒ "max_attempts_exhausted"
        # （非 repeated）；逐 attempt 不同 rule_id ⇒ len(records)==max_candidate_attempts
    def test_model_failure_no_fail_open(self):
        # T6：failure_class empty_response/unexpected_tool_call/非法 JSON content
        # ⇒ calls[].failure_class 记之；无候选 ⇒ 失败形态 DTO；
        # spy assess.assess 与 rules.evaluate 调用次数 0
    def test_systemic_failures_stop_evaluation_input_error(self):
        # auth_failed / endpoint_unreachable / context_length_exceeded ⇒ 立即停机
    def test_with_candidate_then_failure_draft_stop_reason(self):
        # AC-A8：attempt 0 有候选 → attempt 1 系统性失败 ⇒ draft，
        # draft_stop_reason="evaluation_input_error"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m pytest poc/unified-layer-stack/tests/test_driver_loop.py -q`
Expected: FAIL — 状态机尚未实现

- [ ] **Step 3: Write minimal implementation**

`_run_loop(...)` 按 §5.2 十步实现：

1. 基图/入口判定：`k==0` ⇒ `seed_graph` 深拷贝；重入 L3 ⇒ 冻结的 L3 入口快照（不重调 `D-SPEC`）；重入 L5 ⇒ 冻结 L5 入口快照（本 attempt 只第 6 步调一次 `D-AUTH`）；无 L3 入口快照 ⇒ 回 `seed_graph` 重跑 L1+L3。
2. L0/L2 确定性层（`LayerRunner.run_layer` 记录七层 `layer_runs`，顺序 L0→L6 固定；每层 `parent_residual_chain_hash` 显式传）。
3. 模型调用按 `layers.model_role_activation(layer, effective_gate)["allowed"]`；每次调用经 `_call_model_port`；patch 经 `apply_candidate_patch`；接纳 `ok` 时才更新当前图并写候选快照。
4. 失败处理：系统性 3 类 ⇒ 立即 `evaluation_input_error`；其余 8 类 ⇒ 失败记录 `{layer:"L6", failure_code:"model_failure:<failure_class>", target_path:""}`。
5. L4 预检：`_evaluate_rules` + `applicability_pass` ⇒ 归一化失败 `{layer:"L4", rule_id, failure_code, target_path}`。
6. L5：`preselection_policy` 绑 `CHOICE.recommendation.option`（缺/不在 `options[].option_id` ⇒ `no_preselected_option` ⇒ 门禁不通过）；冻结 `AuthorContext`；`D-AUTH` 一次调用；`§4.5` 补边（Task 11）。
7. L6 全量重评 + L5 后前置校验。
8. 发布判定与终态：全 `expected choice` `allowed` 且 L5 后前置全过 ⇒ `publishable_candidate_found` ⇒ 发布链（Task 12）；否则 `recompile.next_reentry_layer` / `failure_fingerprint` / 预算耗尽判断。
9. attempt 台账：`AttemptRecord(...).to_dict()` + `parent_attempt_chain_hash` + `loop_stop_reason`；有合法候选写 `<work_dir>/derived/candidates/attempt-<k>/graph.json`（无候选不写）。
10. 失败 dict 归一化（四种固定形状）。

- [ ] **Step 4: Run test to verify it passes**

Run: `python3 -m pytest poc/unified-layer-stack/tests/test_driver_loop.py -q`
Expected: PASS

- [ ] **Step 5: Defer commit** — 同上。

---

### Task 11: §4.5 确定性补边与 L5 后前置校验

**Files:**
- Modify: `poc/unified-layer-stack/unified_layer_poc/driver.py`
- Test: `poc/unified-layer-stack/tests/test_driver_loop.py`

- [ ] **Step 1: Write the failing test**

```python
class DeterministicEdgesTest(unittest.TestCase):
    def test_edges_added_idempotently(self):
        # selected_as（OPTION→ADR 恰 1 条）、rejected_in（未选 OPTION→ADR，note 固定）、
        # specifies（ADR→DESIGN）、realizes（ELEM→其 source_reqs REQ）、
        # verifies（MS→其 verifies_reqs REQ）、drives（ADR→全部 MS）、
        # serves（获选 OPTION→全部 NEED，how="delegated_policy_serves_need"）
        # 同 (from,to,type) 已存在 ⇒ 不重复追加（serves.how 保留原值）
    def test_post_l5_topology_precheck_negative_matrix(self):
        # AC-A7⑨ 六个反例：缺 NEED refines 出边 / REQ 无 realizes 入边 /
        # ELEM.source_reqs != realizes 出边集合 / len(DESIGN.mitigations) <
        # len(ADR.consequences.negative) / DRIVER 无 derives|conditions|obligates 入边 /
        # NEED 无 serves 入边
        # → {layer:"L5", failure_code:"native_topology:<code>", target_path:""} 走 Route C，
        #   不进 quarantine；旧 attempt 快照不被覆盖
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m pytest poc/unified-layer-stack/tests/test_driver_loop.py -q`
Expected: FAIL — `AttributeError: ... no attribute '_add_deterministic_edges'`

- [ ] **Step 3: Write minimal implementation**

- `_add_deterministic_edges(graph, *, author_option_id, adr_id)`：按 §4.5 七类边逐条构造（`serves` 带 `how="delegated_policy_serves_need"`、`rejected_in` 带 `note="not_selected_by_delegated_policy"`），幂等去重（按 `(from,to,type)` key 集合）；补后重跑原图 schema + `DesignAdapter().validate_structure`。
- `_post_l5_precheck(graph)`：§4.5 八条判据逐条返回失败码列表（`native_topology:<code>`）；失败以 `{layer:"L5", failure_code:..., target_path:""}` 入失败集（走 Route C 重入，不进 quarantine）。

- [ ] **Step 4: Run test to verify it passes**

Run: `python3 -m pytest poc/unified-layer-stack/tests/test_driver_loop.py -q`
Expected: PASS

- [ ] **Step 5: Defer commit** — 同上。

---

### Task 12: 发布链：materialize + `post_materialization_conditions_ok` + `release_result`（§5.3–§5.5）

**Files:**
- Modify: `poc/unified-layer-stack/unified_layer_poc/driver.py`
- Test: `poc/unified-layer-stack/tests/test_driver_release.py`

- [ ] **Step 1: Write the failing test**

```python
class ReleaseChainTest(unittest.TestCase):
    def test_publishable_path(self):
        # T13：release_present=true、handoff_publishable=true、
        # len(native_chain_results)==7 且全 exit_code==0、
        # official/graph.json == pre-gate 候选图（CHOICE pending、ADR proposed/self）、
        # release/release-manifest.json 的 report_hash = post-materialization 重算值，
        # graph_hash 绑定物化图，official_candidate_graph_hash 按 official_graph 算
    def test_quarantine_case(self):
        # T12①：native_inject_failure="check_handoff" ⇒ quarantine：
        # release/ 不存在、release_result.release_present=false、
        # loop_stop_reason="publishable_candidate_found"、
        # QUARANTINE.json 含 staging_failure_reason
    def test_post_materialization_condition_failure(self):
        # T12②：固定反例（post Gate 不可发布 / grade 劣化 / report_hash 不一致）
        # ⇒ post_gate_failure 机读码进 quarantine（release/ 不存在）
    def test_draft_case(self):
        # 有合法候选但未发布（knowledge_blocked）⇒ draft/diagnostics.json，
        # probe_graph 临时物化副本（推荐 option 缺失回退 options[0]、status="defaulted"、
        # ADR accepted/self）且不写回 work_dir；native_chain_results=[]
    def test_no_candidate_case(self):
        # 无合法候选 ⇒ 不写 official/graph.json，不产 draft/diagnostics.json，
        # native_chain_results=[]，release_result 路径键 null，release/ 绝不出现
    def test_release_result_exactly_8_keys(self):
        # set(release_result) == 8 键（不含 staging_failure_reason）
        # native_chain_results 元素 == {"command", "exit_code", "report_sha256"}
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m pytest poc/unified-layer-stack/tests/test_driver_release.py -q`
Expected: FAIL — 发布链尚未实现

- [ ] **Step 3: Write minimal implementation**

- `_materialize_and_verify(...)`（§5.5）：`GatePolicy` + `gate.four_tuple_consistent` + `gate.Materializer(expected_choice_ids=...).materialize(candidate_graph)` ⇒ `M`；对 `M` 重建 `frozen_snapshot`（`design_snapshot_hash = sha256_ref(canonical_json(M))`）与 context，重跑 `assess` + `GatePolicy`；条件 = `post_decision.handoff_publishable is True` ∧ 每命题 `grade ∈ allowed_grades` 且不劣于 pre（`assess._grade_min` 同源）∧ `report_post.graph_hash == sha256_ref(canonical_json(M))` ∧ `report_post` 与重算 `bridge.build_report` 自洽。失败 ⇒ `post_materialization_conditions_ok=False` + 固定码（`post_gate_assess_mismatch` / `post_gate_report_mismatch` 等）。
- `_call_release_flow(...)`：两分支：
  - 可发布：`execute_release_flow(official_graph=<pre-gate 候选图>, graph=M, report_hash=<post 重算>, candidate_attempt_chain_hash=..., bundle_hash=..., envelope_hash=None, inject_failure=native_inject_failure, run_root=work_dir)`；
  - 停机不可发布（`knowledge_blocked=True`）：`official_graph=<最后一次合法 pre-gate 候选图>`、`probe_graph=<确定性临时物化副本>`、`draft_stop_reason=<final stop reason>`、`draft_gate_report_hash=<gate decision 哈希>`；
  - `post_materialization_conditions_ok=False` ⇒ `post_gate_failure=<码>`（经 P2 参数走 quarantine）。
- `_release_result(evidence, *, release_present_ctx)` 映射 8 键（§5.4）；`native_chain_results` 仅当 `evidence` 含非空 `native_chain.commands` 时映射 `{command, exit_code: returncode, report_sha256: stdout_sha256}`，否则 `[]`。
- 命名注意：上述函数名含 `publishable`/`allowed` 等 Gate-like token ⇒ 函数体内**不得**调用 `.exists()`/`.is_file()`/`.is_dir()`（IO 检查外移到 helper）。

- [ ] **Step 4: Run test to verify it passes**

Run: `python3 -m pytest poc/unified-layer-stack/tests/test_driver_release.py -q`
Expected: PASS

- [ ] **Step 5: Defer commit** — 同上。

---

### Task 13: Store 审计 `world_usage_log` 与 `usage_log_receipts` 实读（§5.6 / AC-A6）

**Files:**
- Modify: `poc/unified-layer-stack/unified_layer_poc/driver.py`
- Test: `poc/unified-layer-stack/tests/test_driver_release.py`

- [ ] **Step 1: Write the failing test**

```python
class UsageAuditTest(unittest.TestCase):
    def test_expected_receipt_count_and_isolation(self):
        # 预置他样本/前次 run 干扰记录后仍只返回本次 (occurrence, world_ref) 键集合；
        # len(usage_log_receipts) == 期望收据数（公式 §5.6，>0）；
        # attempt_index 入 occurrence 键 ⇒ 不同 attempt 同一 world_ref 各计一条；
        # 重复 put_if_absent 幂等；usage_records 按 usage_id 升序；
        # result_hash / assessment_input_hash 与 assess_raw 同源

    def test_store_root_scope(self):
        # 所有 Store 实例 root 解析在 work_dir 内或其 store/ 同父子树
        # work_dir 与声明 store_root 之外的持久目录字节哈希不变
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m pytest poc/unified-layer-stack/tests/test_driver_release.py -q`
Expected: FAIL — 审计面未写

- [ ] **Step 3: Write minimal implementation**

- 每次已执行 `assess` 的 attempt（`stage="pre_gate"`，`attempt_index=k`）及物化后重算（`stage="post_materialization"`），对每个 `assess_raw["world_citations"]` 的 `world_ref`：
  - occurrence = `orchestrator.next_occurrence_slot(run_id=..., attempt_index=..., stage=..., target_id=p, proposition_id=p, bundle_hash=view["bundle_hash"], certificate_policy_hash=corr 策略哈希)`；
  - `store.put_if_absent("world_usage_log", occurrence, world_ref, uses=[{"purpose": "assess_world_citation", "result": f"{stage}:{proposition_id}:{assess_raw['availability']}"}], assessment_input_hash=assess_raw["trace"]["assessment_input_hash"], result_hash=sha256_ref(canonical_json(assess_raw)))`。
- run 结束时用本次 run 的 `(occurrence, world_ref)` 键集合从 `Store.usage_records()` 过滤（按 `usage_id` 升序）⇒ `usage_log_receipts`。
- `Store(protocol["store_root"], clock=lambda: protocol["evaluation_time"])`。

- [ ] **Step 4: Run test to verify it passes**

Run: `python3 -m pytest poc/unified-layer-stack/tests/test_driver_release.py -q`
Expected: PASS

- [ ] **Step 5: Defer commit** — 同上。

---

### Task 14: `offline_scenarios.py` — 预注册离线场景与 `OfflineReplayPort`

**Files:**
- Create: `poc/unified-layer-stack/unified_layer_poc/offline_scenarios.py`
- Test: `poc/unified-layer-stack/tests/test_offline_arms.py`

- [ ] **Step 1: Write the failing test**

```python
class OfflineReplayPortTest(unittest.TestCase):
    def test_returns_patch_text_and_writes_receipts(self):
        # 队列返回结构化 patch **文本**（不是对象）；写请求/响应回执文件到 work_dir，
        # 返回相对 work_dir 的真实路径与哈希
    def test_queue_exhausted_is_port_breach(self):
        # 队列耗尽 ⇒ 端口违约（抛异常 ⇒ rc=1），不伪装成模型失败
    def test_failure_contract(self):
        # failure_class != null 且 error_record_path == null ⇒ 违约；
        # response_raw_path == null ⇒ response_raw_sha256 必须 null
    def test_predefined_scenarios(self):
        # 场景注册表含正例发布场景（默认）与 gate-blocked 等负例；
        # 每个场景的 seed_input / bundle_view 过 driver 输入校验
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m pytest poc/unified-layer-stack/tests/test_offline_arms.py -q`
Expected: FAIL — `ModuleNotFoundError: unified_layer_poc.offline_scenarios`

- [ ] **Step 3: Write minimal implementation**

- `OfflineReplayPort(responses: list[dict], *, work_dir)`：实现 §3.1/§3.3 `call(...)`（写 `work_dir` 下回执文件，填齐 20 键返回），队列耗尽抛 `RuntimeError`；`failure_class` 非空须有 `error_record_path`。
- `SCENARIOS`（模块级 dict）:`{"positive": {...}, "gate-blocked": {...}, ...}`，每个场景含 `seed_input`、`bundle_view`、`port_factory(work_dir)`、`case_id`。
- 正例夹具的 `D-SPEC` patch 必须含 `refines` 边（D11：`refines` 由 `D-SPEC` 模型 patch 提交，driver 不补）。
- `seed_input.protocol.store_root` 默认 `<work_dir>/store` 在 driver 侧由 `offline_scenarios` 构造时写入（driver 侧 `store_root` 必填校验仍生效）。
- `offline_scenarios.py` 同样在 `test_guards._runtime_files()` 扫描面内 ⇒ 无网络 import、无 `UL[0-9]+` 字面量（除既有 `UL2`）。

- [ ] **Step 4: Run test to verify it passes**

Run: `python3 -m pytest poc/unified-layer-stack/tests/test_offline_arms.py -q`
Expected: PASS

- [ ] **Step 5: Defer commit** — 同上。

---

### Task 15: `run_poc.py` — `SCENARIO_REGISTRY` 与 `offline-arms` CLI（AC-A9 / T14）

**Files:**
- Modify: `poc/unified-layer-stack/run_poc.py`
- Test: `poc/unified-layer-stack/tests/test_offline_arms.py`

- [ ] **Step 1: Write the failing test**

```python
class OfflineArmsCliTest(unittest.TestCase):
    def test_cli_contract(self):
        # 缺 --out ⇒ 默认值解析为 <repo_root>/compiler/runs/unified-layer-poc（断言解析结果绝对路径）
        # 未知 scenario=2、未知 --case=2、<out>/<run_id> 已存在=2（文件或目录均 2）、
        # --run-id 含路径穿越字符=2、offline-arms --live=2（任何写盘前）、
        # published=0、gate-blocked=3（产 draft 且 loop_stop_reason != publishable_candidate_found）
        # --out 已存在但无 <run_id> 子目录 ⇒ 允许复用且父目录自动创建；
        # --run-id 指定时目录名 = 该 id
    def test_registry_isolation(self):
        # SCENARIO_REGISTRY 不破坏 MATRIX_REGISTRY 断言与显式 registry= 注入语义
        # RDDF_LIVE 不被读取；不生成 live-e2e-report.json
    def test_preflight_second_run_refused(self):
        # T14：同 work_dir（release/ 已存在）二次运行 ⇒ preflight 拒：
        # 失败形态 DTO、calls 为空（spy 模型调用 0 次）、旧 release/ 字节不变
    def test_two_process_determinism(self):
        # T8 / AC-A4：两个独立子进程（不同 PYTHONHASHSEED/TZ/LANG）+ 两个全新 work_dir，
        # 同一输入 ⇒ {相对路径: 文件 sha256} 字典完全相等且非空；
        # 持久化产物不含绝对 work_dir/临时目录名/时间戳/随机值；
        # *.json 顶层键与 live-contract §8.6 禁键交集为空（若含 replay_mode 值 != non_deterministic_model）
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m pytest poc/unified-layer-stack/tests/test_offline_arms.py -q`
Expected: FAIL — `offline-arms` 未被识别为 scenario

- [ ] **Step 3: Write minimal implementation**

- `run_poc.py`：
  - 新增 `SCENARIO_REGISTRY`（来自 `offline_scenarios` 的构建 handler）；
  - `run` 子命令：`--run-id` / `--case` 参数加入 `_build_parser()`；
  - `--out` 校验前移：`offline-arms` 缺 `--out` ⇒ 默认 `repo_root/compiler/runs/unified-layer-poc`（`pathlib.Path(__file__).resolve().parents[2]` 为 repo root，断言解析后绝对路径）；其余 scenario 缺 `--out` 仍 `BAD_INPUT`（rc=2）；
  - `offline-arms` + `--live` ⇒ 在既有 `--live` 分支**之前**拦截返回 rc=2；`--live` 分支仍归 change-B；
  - `<out>/<run_id>` 已存在（文件或目录）⇒ 2；`--run-id` 含路径穿越字符 ⇒ 2；未知 `--case` ⇒ 2；
  - handler 调 `driver.run_one_arm(...)`，按 `release_present` 返回 `Outcome.PUBLISHED`(0) / `Outcome.GATE_BLOCKED`(3)；`StructuredInputError` ⇒ `BAD_INPUT`(2)；其它异常 ⇒ `INTERNAL_ERROR`(1)。
  - `registry` 显式注入优先语义不变（`main(argv, registry=...)`）。
  - 不写 `live-e2e-report.json`；不读 `RDDF_LIVE`。
- `offline_scenarios` 的 handler 产出落 `<out>/<run_id>/`；`run_id` 默认由 §2.5 派生（`"run-" + sha256_hex(canonical_json({...}))[:16]`）。

- [ ] **Step 4: Run test to verify it passes**

Run: `python3 -m pytest poc/unified-layer-stack/tests/test_offline_arms.py -q`
Expected: PASS

- [ ] **Step 5: Defer commit** — 同上。

---

### Task 16: 守卫兼容与收口（AC-A10 / T7）

**Files:**
- Create: `poc/unified-layer-stack/tests/test_driver_guards.py`
- Test: `poc/unified-layer-stack/tests/test_driver_guards.py`

- [ ] **Step 1: Write the failing test**

```python
class DriverGuardsTest(unittest.TestCase):
    def test_no_network_import_in_new_modules(self):
        # AST 扫 driver.py / offline_scenarios.py：无 socket/urllib/http/requests/httpx/
        # aiohttp/ftplib/smtplib/telnetlib/xmlrpc import
    def test_no_ul_numbering_literals(self):
        # 新测试源码不引入 UL1–UL6 之外的 UL[0-9]+ 字面量（含注释/docstring）
    def test_new_modules_in_runtime_files_scan(self):
        # test_guards._runtime_files() 含 driver.py / offline_scenarios.py；
        # 9 条 GUARD_IDS 不变且全绿
    def test_single_impl_scans_driver(self):
        # compiler/tests/test_single_impl.py 语义判定实际扫到 driver.py 并通过
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m pytest poc/unified-layer-stack/tests/test_driver_guards.py -q`
Expected: FAIL（在新模块落地前相关断言会先通过；若发现违反就按实际失败修实现）

- [ ] **Step 3: Write minimal implementation**

- 逐条对照契约 §8 修正 `driver.py` / `offline_scenarios.py` 中违反的命名 / 返回形态 / 导入（例如含域 token 的函数 `return` 必须返回 dict 字面量或裸 `return`；Gate-like 命名函数内不得调 `.exists()`）。
- 不改 `test_guards.py` 的 9 条 `GUARD_IDS`；不改 `gate.py`/`assess.py`/`rules.py`/`ul.py`。

- [ ] **Step 4: Run test to verify it passes**

Run: `python3 -m pytest poc/unified-layer-stack/tests -q`
Run: `python3 -m pytest compiler/tests/test_single_impl.py -q`
Run: `python3 -m pytest compiler/tests --ignore=compiler/tests/live_e2e_test.py -q`
Run: `pytest workflow-transformer/design/tests workflow-transformer/knowledge/tests workflow-transformer/plan/tests workflow-transformer/exec/tests poc/unified-layer-stack/tests -q`
Expected: ALL PASS

- [ ] **Step 5: Defer commit** — 按仓库约定，变更在 archive 阶段统一提交。

---

## Self-Review

**1. Spec 覆盖**：AC-A1→Task 6/7/9；AC-A2→Task 7/9；AC-A3→Task 2/3/4；AC-A4→Task 15；AC-A5→Task 4/5/16；AC-A6→Task 13；AC-A7→Task 10/11；AC-A8→Task 10/12；AC-A9→Task 15；AC-A10→Task 16；AC-A11→Task 8/12；AC-A12→Task 15（T1–T14 分布于各 task 测试）。契约 §9 T1–T14 逐条有测试落点。

**2. 占位符扫描**：无 "TBD"/"TODO"/"implement later"/"add appropriate error handling"；每个 Task 的测试代码为可执行骨架，`...` 仅出现在夹具工厂内部展开说明处，实施时须按同 task 步骤说明填实。

**3. 类型一致性**：`apply_candidate_patch` 返回封闭 4 键在 Task 2/3/4 一致；`run_one_arm` 关键字参数在 Task 6/9/15 一致；`_call_model_port` 返回 `(calls_entry, ul2_record)` 在 Task 9/10 一致；`release_result` 8 键在 Task 12 一致。

**遗留清扫**：实施完成后清点本 change 范围的 TODO / 半截实现 / 注释代码 / 临时日志 / 被 skip 的测试 / 未替换 mock，逐条处置并复跑验证。
