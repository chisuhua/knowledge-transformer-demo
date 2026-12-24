# unified-layer-stack-poc Implementation Plan

> **For agentic workers:** Implement this plan task-by-task, following the TDD 5-step structure below. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 在 `poc/unified-layer-stack/` 内实现一个自包含、可证伪、可重放的 Unified Layer Stack PoC——同一 L0–L6 骨架下用受治理知识（KB claim / world 外部前提）约束 design 编译，并由分级门禁决定能否产出与 `examples/design-e2e` 同级终态的 `handoff.json`。

**Architecture:** 共享 Block 骨架 + 双类型对象流（`knowledge_objects` / `design_objects`），跨域只经 sidecar `Bundle`/`Report` 单向哈希链；纯函数 `assess()` 出确定性证书，`GatePolicy` 按预注册义务全集出发布判定，状态物化 + `official → staging → release` 原子链落地发布。契约真源在 `docs/adr/ADR-knowledge-00{2,3,4,5}-*.md` 与 `docs/architecture/unified-layer-poc-predicates.md`；**实施级歧义定案见 `openspec/changes/unified-layer-stack-poc/design.md` 的 D1–D13**（本计划引用 D 编号，不复制其内容）。

**Tech Stack:** Python 3.12（stdlib only：json / hashlib / fcntl / subprocess / unittest / ast），无第三方依赖；调用既有域实现走子进程 JSON stdin/stdout；证据以完整 SHA-256 落盘。

---

## File Structure

### Production Code

| File | Responsibility |
|---|---|
| `poc/unified-layer-stack/run_poc.py` | 唯一入口：`verify --matrix <NAME> --out <dir>`（rc 0/1）与 `run --scenario <ID> [--live] --out <dir>`（rc 0/3/2/1，D5 退出码契约）；路由到编排器 |
| `poc/unified-layer-stack/unified_layer_poc/canonical.py` | canonical JSON（D5）、完整 SHA-256、`assessment_input_hash`/`H(A_p)`/`result_hash`（D5） |
| `poc/unified-layer-stack/unified_layer_poc/orchestrator.py` | L0–L6 编排、occurrence 槽位（D6/D9）、冲突登记器（D8）、envelope 构造 |
| `poc/unified-layer-stack/unified_layer_poc/layers.py` | 层执行模板、`effective_gate`（D1）、Gate 不足早退（D2）、`LayerNorm`（D3）、残差哈希链（D4） |
| `poc/unified-layer-stack/unified_layer_poc/store.py` | 最小 Store：7 目录合同、原子写、`put_if_absent`、视图投影（含 `governance/`） |
| `poc/unified-layer-stack/unified_layer_poc/assess.py` | 纯函数证书：双叶、四分支聚合、证人选择、封闭 DTO（10 键）、`trace` 策略指纹与 `uncomputed_fields` |
| `poc/unified-layer-stack/unified_layer_poc/rules.py` | `RuleBinding` 12 键封闭求值器、算子白名单、`unknown`/`error` 语义（D13） |
| `poc/unified-layer-stack/unified_layer_poc/gate.py` | `UnifiedRunEnvelope`、`GatePolicy`、适用性前置、单命题可锁谓词、四元组、唯一 P7 前置检查 |
| `poc/unified-layer-stack/unified_layer_poc/bridge.py` | `Bundle`/`BundleView`/`Report` 单向哈希链（D7）、可见性过滤 |
| `poc/unified-layer-stack/unified_layer_poc/adapters/base.py` | 子进程适配基类：超时/上限/退出码分类（D12）、`PYTHONDONTWRITEBYTECODE=1`、隔离 cwd/`PYTHONPATH` |
| `poc/unified-layer-stack/unified_layer_poc/adapters/design.py` | design 域 CLI 包装（`validate` / `project` / `check_artifacts` / `ledger` / `check_ledgers` / `handoff` / `check_handoff`） |
| `poc/unified-layer-stack/unified_layer_poc/adapters/knowledge.py` | knowledge 域 CLI 包装（`kg` 相关命令） |
| `poc/unified-layer-stack/unified_layer_poc/ul.py` | `UL1–UL6` 唯一实现（判定式**只读**真源，不复制） |
| `poc/unified-layer-stack/unified_layer_poc/recompile.py` | 路线 C：失败分类、重入层级（D10）、attempt 台账、反馈包、三终态证据 |
| `poc/unified-layer-stack/schema/{store,bundle,bundle_view,design_grounding_report,rule_binding,assess_result}.schema.json` | 封闭 schema（`additionalProperties:false`）；字段清单唯一真源（D7/D13） |

### Tests

| File | Responsibility |
|---|---|
| `poc/unified-layer-stack/tests/test_guards.py` | 9 条结构守卫 + 每条「关掉它测试必须红」自检（AC-1） |
| `poc/unified-layer-stack/tests/test_store.py` | 目录精确集合、原子写、视图投影双夹具（AC-9） |
| `poc/unified-layer-stack/tests/test_assess.py` | 双叶/OR/AND/环/四分支/冲突索引/策略指纹（AC-6/7/8） |
| `poc/unified-layer-stack/tests/test_rules.py` | 12 键封闭、未知键硬拒 vs 业务 `unknown`、算子白名单（AC-9） |
| `poc/unified-layer-stack/tests/test_gate.py` | 义务全集、适用性前置、可锁谓词、四元组、唯一 P7 前置拒绝（AC-11/13） |
| `poc/unified-layer-stack/tests/test_bridge.py` | Bundle/View/Report 哈希链与绑定（D7）、可见性过滤（AC-6） |
| `poc/unified-layer-stack/tests/test_adapters.py` | 6 类错误码、超时、`PYTHONPATH` 隔离、域目录无 `.pyc`（AC-10） |
| `poc/unified-layer-stack/tests/test_layers.py` | D1/D2/D3/D4 的层契约产物形态（AC-2） |
| `poc/unified-layer-stack/tests/test_recompile.py` | attempt 粒度、重入层级、指纹停机、三终态证据（AC-5） |
| `poc/unified-layer-stack/tests/test_matrices.py` | 固定响应注入矩阵（G1–G8 + M0/M1/M2/M8）、因果差分与阴性对照（AC-12） |
| `poc/unified-layer-stack/tests/test_replay.py` | 确定性重放、幂等 usage 键、模式隔离（AC-10） |
| `poc/unified-layer-stack/tests/test_ul.py` | UL 编号集合三方相等 + 每条谓词正例/变异反例（AC-11） |
| `poc/unified-layer-stack/tests/fixtures/` | 离线夹具：需求快照、KB 视图、world 视图、候选图、固定模型响应 |
| `compiler/tests/test_single_impl.py`（**纯增量**） | 扫描面扩到 `poc/**/*.py`（不改既有断言行） |

---

### Task 1: PoC 骨架与 CLI 契约

**Files:**
- Create: `poc/unified-layer-stack/run_poc.py`
- Create: `poc/unified-layer-stack/unified_layer_poc/canonical.py`
- Create: `poc/unified-layer-stack/unified_layer_poc/__init__.py`
- Test: `poc/unified-layer-stack/tests/test_cli_contract.py`

- [ ] **Step 1: Write the failing test** — 断言 D5 的退出码契约与 canonical JSON 口径：

```python
class CliContractTest(unittest.TestCase):
    def setUp(self):
        self.out = pathlib.Path(tempfile.mkdtemp(prefix="uls-cli-"))
        self.addCleanup(shutil.rmtree, self.out, ignore_errors=True)

    def _registry(self, **outcomes):
        # 显式依赖注入：Task 1 无真实 pipeline，registry 由测试提供（Task 11 注册真实矩阵）
        return {name: (lambda o=outcome: o) for name, outcome in outcomes.items()}

    def test_verify_exit_codes(self):
        # verify: 0=全部期望匹配 / 1=有不匹配（映射由 exit_code_for 单点定义，CLI 不设测试专用开关）
        self.assertEqual(run_cli(["verify", "--matrix", "M", "--out", str(self.out)],
                                  registry=self._registry(M=Outcome.MATCHED)), 0)
        self.assertEqual(run_cli(["verify", "--matrix", "M", "--out", str(self.out)],
                                  registry=self._registry(M=Outcome.MISMATCHED)), 1)

    def test_run_exit_codes(self):
        # run: 0=成功发布 / 3=门禁合法阻断 / 2=输入配置非法 / 1=内部异常
        for scenario, outcome, expected in (("publishable", Outcome.PUBLISHED, 0),
                                            ("gate-blocked", Outcome.GATE_BLOCKED, 3),
                                            ("bad-config", Outcome.BAD_INPUT, 2),
                                            ("boom", Outcome.INTERNAL_ERROR, 1)):
            with self.subTest(scenario=scenario):
                self.assertEqual(run_cli(["run", "--scenario", scenario, "--out", str(self.out)],
                                         registry=self._registry(**{scenario: outcome})), expected)

    def test_bad_input(self):
        self.assertEqual(run_cli([]), 2)                                        # 无子命令
        self.assertEqual(run_cli(["verify", "--matrix", "M"]), 2)                # 缺 --out
        self.assertEqual(run_cli(["verify", "--matrix", "NOPE", "--out", str(self.out)]), 2)  # 未注册

    def test_canonical_json_is_sorted_compact_utf8(self):
        self.assertEqual(canonical_json({"b": 1, "a": "中"}), '{"a":"中","b":1}'.encode("utf-8"))
```

- [ ] **Step 2: Run test to verify it fails** — Run: `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s poc/unified-layer-stack/tests -p "test_cli_contract.py" -v` ⇒ Expected: FAIL with `ModuleNotFoundError: No module named 'run_poc'`
- [ ] **Step 3: Write minimal implementation** — `canonical.py` 提供 `canonical_json(obj) -> bytes`（`sort_keys=True, separators=(",",":"), ensure_ascii=False` → UTF-8）与 `sha256_hex(b)`；`exit_codes.py` 提供 `Outcome` 枚举（`MATCHED`/`MISMATCHED`/`PUBLISHED`/`GATE_BLOCKED`/`BAD_INPUT`/`INTERNAL_ERROR`）与**单点**映射 `exit_code_for(outcome)`（`MATCHED`/`PUBLISHED`→0、`MISMATCHED`/`INTERNAL_ERROR`→1、`BAD_INPUT`→2、`GATE_BLOCKED`→3）；`run_poc.py` 提供 `main(argv, registry=None) -> int`：`verify` 走 `verify` 子命令、`run` 走 `run` 子命令，从 `registry` 取 handler 并**按 outcome 映射退出码**（不设测试专用开关）；未子命令 / 缺 `--out` / 未注册的 `--matrix`/`--scenario` ⇒ `BAD_INPUT`（rc=2）；handler 抛异常 ⇒ `INTERNAL_ERROR`（rc=1）且不吞栈。Task 1 的默认 registry 为**空**（真实矩阵由 Task 11 注册）。
> **实现说明**：Task 1 交付时 `run_poc.main()` 的默认 registry 为空；Task 11 起
> `registry=None` 时改为加载 `MATRIX_REGISTRY`（见 `unified_layer_poc/matrices.py`）。
> Task 1 的退出码契约测试始终**显式注入** registry，不依赖默认 registry 的内容。
- [ ] **Step 4: Run test to verify it passes** — Run: `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s poc/unified-layer-stack/tests -p "test_cli_contract.py" -v` ⇒ Expected: PASS（3 tests）
- [ ] **Step 5: Defer commit** — 不在本任务 commit；回填 `openspec/changes/unified-layer-stack-poc/tasks.md` 的本任务 checkbox。

### Task 2: 最小 Store（7 目录合同 + 原子写 + 视图投影）

**Files:**
- Create: `poc/unified-layer-stack/unified_layer_poc/store.py`
- Create: `poc/unified-layer-stack/schema/store.schema.json`
- Test: `poc/unified-layer-stack/tests/test_store.py`

- [ ] **Step 1: Write the failing test** — 断言目录集合精确（**无** `edges/concepts/norms/inferred/current_view/documents/arguments`）、原子写、治理投影双夹具：

```python
class StoreTest(unittest.TestCase):
    def test_store_dirs_exactly_seven(self):
        self.assertEqual(sorted(p.name for p in self.store.root.iterdir()),
                         ["claims", "governance", "proposals", "sources", "turns", "world", "world_usage_log"])

    def test_governance_projection_advances_and_replay_stable(self):
        v1 = self.store.commit_turn(claims=[self.claim_a], governance=[verified_event])
        self.assertEqual(self.store.project_effective_status(v1)["claim_a"], "verified")
        v2 = self.store.commit_turn(claims=[self.claim_a], governance=[withdrawn_event])
        self.assertEqual(self.store.project_effective_status(v2)["claim_a"], "withdrawn")
        self.assertEqual(self.store.project_effective_status(v1)["claim_a"], "verified")  # 旧视图重放不变
        self.assertNotEqual(v2, v1)

        kwargs = dict(occurrence="occ-1", world_ref="world:x@1",
                      uses=[{"purpose": "answer", "result": "cited"}],
                      assessment_input_hash="sha256:ai", result_hash="sha256:rr")
        first = self.store.put_if_absent("world_usage_log", **kwargs)
        second = self.store.put_if_absent("world_usage_log", **kwargs)
        self.assertTrue(first["created"]); self.assertFalse(second["created"])
        self.assertEqual(first["usage_id"], second["usage_id"])
        self.assertEqual(len(self.store.usage_records()), 1)
```

- [ ] **Step 2: Run test to verify it fails** — Run: `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s poc/unified-layer-stack/tests -p "test_store.py" -v` ⇒ Expected: FAIL with `AttributeError: module 'store' has no attribute 'Store'`
- [ ] **Step 3: Write minimal implementation** — `store.py::Store(store_root, clock)`：`store_root` 由调用方注入；**时钟必须注入**（`clock=None` ⇒ `StoreError`；ADR-design-004 禁静默默认）；目录缺失时创建（**只**这 7 个）；记录字段的唯一真源 = `schema/store.schema.json`（closed schema，`Draft202012Validator` 校验 —— 与 `design/validate.py` 同一做法）；`commit_turn()` 写 `turns/{turn_id}.json`（`turn_id`/`view_version`/`parent_view_version`/`claimset_hash`/`source_snapshot_hash`/`written_at`/**`claim_ids`**）并**原子**落盘（临时文件 + `os.replace`）；`claim_ids` 是 PoC 最小扩展：视图投影需要 claim↔view 关联，`claimset_hash` 单靠哈希无法还原成员；`project_effective_status(view_version)` 按 `turns/` + `governance/` 投影 `effective_status`（`governance` 事件绑定 `base_view_version`/`turn_id`；只取 `base_view_version <= view_version` 的事件 ⇒ 固定视图不读未来事件）；`put_if_absent()` 用 `fcntl.flock` 排他 + `os.link` 原子「不存在才建」，receipt 为 dict（`created`/`usage_id`/`path`），`usage_id` = `sha256:` + H(occurrence, world_ref, assessment_input_hash, result_hash)（ADR-003 §五）；`world/` 追加时 `registry_version` 单调递增且与 `view_version` 正交；`proposals/` 是唯一 append-only 提议日志，`review_queue` 仅为 `status=proposed` 的查询投影。
- [ ] **Step 4: Run test to verify it passes** — Run: `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s poc/unified-layer-stack/tests -p "test_store.py" -v` ⇒ Expected: PASS（3 tests）
- [ ] **Step 5: Defer commit** — 回填 tasks.md checkbox。

### Task 3: 快照冻结与纯函数 `assess` 骨架（双叶 + 策略输入）

**Files:**
- Create: `poc/unified-layer-stack/unified_layer_poc/assess.py`
- Create: `poc/unified-layer-stack/schema/assess_result.schema.json`
- Test: `poc/unified-layer-stack/tests/test_assess.py`

- [ ] **Step 1: Write the failing test** — 断言纯度、双叶、OR/AND 隔离、`context.certificate_policy` 同源、**顺序无关**、策略过滤、cap gap、环、封闭 schema：

```python
class AssessSkeletonTest(unittest.TestCase):
    def test_pure_function_no_io(self):
        before = canonical_json(self.snapshot)
        a = assess(target_id="c1", frozen_snapshot=self.snapshot, context=self.ctx)
        b = assess(target_id="c1", frozen_snapshot=self.snapshot, context=self.ctx)
        self.assertEqual(canonical_json(a), canonical_json(b))
        self.assertEqual(canonical_json(self.snapshot), before)   # 不写 Store / 不读墙钟

    def test_certificate_policy_is_input_not_global(self):
        ctx2 = dict(self.ctx, certificate_policy={"allow_external": False},
                    proposition_policy_ref="prop:c1")
        a = assess(target_id="c1", frozen_snapshot=self.snapshot, context=self.ctx)
        b = assess(target_id="c1", frozen_snapshot=self.snapshot, context=ctx2)
        self.assertNotEqual(a["trace"]["assessment_input_hash"], b["trace"]["assessment_input_hash"])

    def test_and_premise_expired_not_removed(self):
        # required_premises 住在 trace 内（DTO 顶层键恰好 10 个，不含该字段）
        r = assess(target_id="c1", frozen_snapshot=self.snapshot_with_expired_w1, context=self.ctx)
        self.assertIn("w1@1", [p["node_id"] for p in r["trace"]["required_premises"]])
        self.assertTrue(any(g["type"] == "invalid_premise" for g in r["gaps"]))


class CertificateSelectionTest(unittest.TestCase):
    """ADR-003 §二.3 步骤 6：策略过滤 + 全序键唯一选择；cap gap；AC-6 确定性。"""

    def test_order_independence_byte_identical(self):
        # 打乱节点/边声明顺序 ⇒ grade / 证书 / gaps / **trace** 字节一致（AC-6 / ADR AC-MAP-3）
        a = assess(target_id="c1", frozen_snapshot=self.two_paths(("d1", "d2")), context=self.ctx)
        b = assess(target_id="c1", frozen_snapshot=self.two_paths(("d2", "d1")), context=self.ctx)
        self.assertEqual(canonical_json(a), canonical_json(b))

    def test_snapshot_hash_is_order_insensitive_but_content_sensitive(self):
        # 规范化边界：改顺序 = 同一逻辑图 ⇒ 同一哈希；改内容 ⇒ 哈希必须变
        self.assertEqual(snapshot_content_hash(self.two_paths(("d1", "d2"))),
                         snapshot_content_hash(self.two_paths(("d2", "d1"))))

    def test_certificate_policy_filters_ineligible_path(self):
        # require_all_document_leaves_verified ⇒ asserted-only 路径不合格
        ctx = dict(self.ctx, certificate_policy=dict(
            self.ctx["certificate_policy"], require_all_document_leaves_verified=True))
        r = assess(target_id="c1", frozen_snapshot=self.asserted_only(), context=ctx)
        self.assertIsNone(r["selected_base_certificate"])
        self.assertTrue(any(g["type"] == "no_policy_eligible_certificate" for g in r["gaps"]))

    def test_cap_gaps_are_produced(self):
        # asserted 文档叶 ⇒ evidence_asserted；外部前提 ⇒ external_premise_cap（同一 AND 路径）
        r = assess(target_id="c1", frozen_snapshot=self.and_with_w3(), context=self.ctx)
        types = {g["type"] for g in r["gaps"]}
        self.assertIn("evidence_asserted", types)
        self.assertIn("external_premise_cap", types)

    def test_cycle_is_reported_and_not_self_boosting(self):
        r = assess(target_id="c1", frozen_snapshot=self.self_supporting_cycle(), context=self.ctx)
        self.assertEqual(r["grade"], "open")
        self.assertTrue(any(g["type"] == "circular_support" for g in r["gaps"]))
        self.assertIsNone(r["selected_base_certificate"])

    def test_result_validates_against_closed_schema(self):
        r = assess(target_id="c1", frozen_snapshot=self.two_paths(), context=self.ctx)
        errors = list(Draft202012Validator(assess_result_schema()).iter_errors(r))
        self.assertEqual([e.message for e in errors], [])
```

- [ ] **Step 2: Run test to verify it fails** — Run: `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s poc/unified-layer-stack/tests -p "test_assess.py" -v` ⇒ Expected: FAIL with `ModuleNotFoundError: No module named 'unified_layer_poc.assess'`
- [ ] **Step 3: Write minimal implementation** — `assess.py::assess(target_id, frozen_snapshot, context) -> dict`：纯函数（无 I/O、无 `time`、无 `os.environ`）；**论证图模型**：`nodes[id].premises` = AND 集，指向同一 `to` 的多条 `support_edges` = OR 备选，无 `premises` 且无入边者为叶（证据取 `claims_projection`/`world_registry_projection`），被评估目标自身的记录不是支持叶；`frozen_snapshot` 必含 `compiled_target_ids` / `arguments_graph` / `claims_projection` / `world_registry_projection` / `rules_projection` / `unresolved_world_conflicts[]`（D8 索引）/ `evaluator_version` / `scope` / `visible_namespaces`；`context` 必含 `view_version`/`registry_version`/`evaluation_time`/`timezone`/`visible_context_hash`/`certificate_policy`/`proposition_policy_ref`；**快照规范化** `canonicalize_snapshot()`：把语义为集合的数组（`compiled_target_ids`/`visible_namespaces` 升序、`support_edges` 与 `unresolved_world_conflicts` 按规范 JSON 字节排序、`nodes[*].premises` 升序）排成规范序后再算 `frozen_snapshot_hash` ⇒ 同一逻辑图只差声明顺序 ⇒ 同一哈希、**trace 字节一致**（AC-6）；调用方用 `snapshot_content_hash()` 同口径生成快照；**聚合六步**（ADR-003 §二.3）：① 未编译 ⇒ `not_compiled` ② 叶/前提校验（失效前提**保留**在 `trace.required_premises`）③ 最小不动点枚举完整路径（AND 全成立 / OR 备选 / 环 ⇒ `circular_support` 不自举）④ 逐路径局部 cap（asserted 文档叶封顶 `supported` ⇒ gap `evidence_asserted`；外部前提按 `world_tier` 封顶 ⇒ gap `external_premise_cap`）⑤ `base_support = max(path_base)` 并冻结 `top_base_paths` ⑥ **策略过滤 + 全序键** `（path_base 降序, 不同 pinned world_ref 数升序, canonical_certificate_hash 升序）` 取唯一 `selected_base_certificate`（`certificate_policy` 的 `allow_external`/`allow_world_only`/`min_document_leaf_count`/`require_all_document_leaves_verified` 参与过滤；`allowed_grades` 属门禁层 Task 7/9），无合格路径 ⇒ `null` + gap `no_policy_eligible_certificate`；输出键**恰好 10 个**、`trace` 必含 9 键（design.md §5.1/§5.3），**唯一真源 = `schema/assess_result.schema.json`**，每次产出后用 `Draft202012Validator` 自校验，违例 ⇒ `result_schema_violation`；缺字段 ⇒ 结构化输入错误（**不**伪造 `open`）。
- [ ] **Step 4: Run test to verify it passes** — Run: `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s poc/unified-layer-stack/tests -p "test_assess.py" -v` ⇒ Expected: PASS（23 tests，含 Task 4 追加的 6 条）
- [ ] **Step 5: Defer commit** — 回填 `openspec/changes/unified-layer-stack-poc/tasks.md` 的本任务 checkbox。

### Task 4: 四分支攻击聚合 + 冲突索引门禁输入

**Files:**
- Modify: `poc/unified-layer-stack/unified_layer_poc/assess.py`
- Test: `poc/unified-layer-stack/tests/test_assess.py`

- [ ] **Step 1: Write the failing test** — 四分支各一断言 + 冲突双反例 + `uncomputed_fields` 标记：

```python
class AttackAggregationTest(unittest.TestCase):
    # 真实签名：assess(target_id=, frozen_snapshot=, context=) —— 与 Task 3 一致
    def test_branch_no_attack_keeps_base(self):
        self.assertEqual(self._grade(self._snap())["grade"], "closed")          # 分支②

    def test_branch_weak_attack_downgrades_one(self):
        r = self._grade(self._snap(attacker_base="asserted"))
        self.assertEqual(r["grade"], "supported")                                # 分支④
        self.assertEqual(r["unresolved_rebuttal_count"], 1)

    def test_branch_strong_attack_is_conflicted(self):
        r = self._grade(self._snap(attacker_base="verified"))
        self.assertEqual(r["grade"], "conflicted")                               # 分支③
        self.assertEqual(r["unresolved_rebuttal_count"], 1)
        self.assertTrue(r["conflict_witnesses"])

    def test_branch_open_base_skips_comparison(self):
        r = self._grade(self._snap_open_base())
        self.assertEqual(r["grade"], "open")                                     # 分支①（不得 conflicted）
        self.assertEqual(r["unresolved_rebuttal_count"], 1)
        self.assertEqual(r["unresolved_world_conflict_count"], 0)
        self.assertIn("unresolved_world_conflict_count", r["trace"]["uncomputed_fields"])

    def test_conflict_index_hit_raises_structured_error(self):
        with self.assertRaises(StructuredInputError) as cm:
            self._grade(self._snap(conflict_index=[{"conflict_id": "cf-1", "world_ref": "world:x@1",
                                                   "target_proposition_ids": ["c1"], "registry_version": 3,
                                                   "detected_by": "l5", "review_status": "pending_review"}]))
        self.assertEqual(cm.exception.code, "unsupported_conflict_type")
        self.assertEqual(cm.exception.payload["conflict_id"], "cf-1")

    def test_conflict_index_for_other_target_is_ignored(self):
        # 冲突索引只命中「登记时展开的 target_proposition_ids」（design.md D8）
        self.assertEqual(self._grade(self._snap(conflict_index=[{"conflict_id": "cf-2", "world_ref": "world:x@1",
                                                                "target_proposition_ids": ["cOther"],
                                                                "registry_version": 3, "detected_by": "l5",
                                                                "review_status": "pending_review"}]))["grade"], "closed")

    def test_attack_on_intermediate_node_is_rejected(self):
        with self.assertRaises(StructuredInputError) as cm:
            self._grade(self._snap_attack_on_intermediate())
        self.assertEqual(cm.exception.code, "unsupported_attack_target")
```

- [ ] **Step 2: Run test to verify it fails** — Run: `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s poc/unified-layer-stack/tests -p "test_assess.py" -v` ⇒ Expected: FAIL（`test_four_branches` 断言 `closed` 实际得 `supported`）
- [ ] **Step 3: Write minimal implementation** — 攻击源**去重**后计入 `unresolved_rebuttal_count`；挂在目标闭包**中间节点**上的攻击 ⇒ `unsupported_attack_target`（不静默忽略）；「无完整支持路径」时 base_support=open，**仍**跑攻击聚合（计数/证人照常产出）再走分支①；`conflicted` 时 `citations`/`world_citations` 并入证人双方引用（ADR-003 §三）；冲突索引命中 ⇒ `unsupported_conflict_type`（payload 带 `conflict_id`）且**不**产出 DTO。攻击强度取攻击源在同一闭包中的 **pre-attack base**（**不**递归调用攻击源的 `assess()`）；`conflict_witnesses[]` 每项 5 键（design.md §5.2）；`unresolved_world_conflict_count` 首版恒 0 且 `trace.uncomputed_fields` 显式标注（**未求值**，非「已求值为 0」）。
- [ ] **Step 4: Run test to verify it passes** — Run: `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s poc/unified-layer-stack/tests -p "test_assess.py" -v` ⇒ Expected: PASS（6 tests）
- [ ] **Step 5: Defer commit** — 回填 tasks.md checkbox。

### Task 5: `RuleBinding` 12 键封闭求值器

**Files:**
- Create: `poc/unified-layer-stack/unified_layer_poc/rules.py`
- Create: `poc/unified-layer-stack/schema/rule_binding.schema.json`
- Test: `poc/unified-layer-stack/tests/test_rules.py`

- [ ] **Step 1: Write the failing test** — 键集封闭 + 未知键硬拒 vs 业务 `unknown` + 算子白名单：

```python
class RuleBindingSchemaTest(unittest.TestCase):
    def test_exactly_twelve_top_level_keys(self):
        schema = rule_binding_schema()
        self.assertEqual(len(list(schema["properties"])), 12)
        self.assertFalse(schema["additionalProperties"])

    def test_unknown_top_level_key_is_structural_error(self):
        bad = binding(); bad["rogue_field"] = 1
        with self.assertRaises(SchemaError):
            validate_rule_binding(bad)
        with self.assertRaises(SchemaError):        # 结构非法 **不是** 业务 unknown
            evaluate(bad, subject())

    def test_required_support_must_be_null(self):
        with self.assertRaises(SchemaError):
            validate_rule_binding(binding(required_support="verified"))

class RuleEvaluationTest(unittest.TestCase):
    def test_missing_target_yields_unknown_not_error(self):
        r = evaluate(binding(target_path="opt.claim_ids"), subject())   # 白名单内但缺失
        self.assertEqual(r.result, "unknown")
        self.assertEqual(r.reason_code, "target_not_found")

    def test_unregistered_operator_is_unknown(self):
        r = evaluate(binding(operator="fuzzy_match"), subject())
        self.assertEqual(r.result, "unknown")
        self.assertEqual(r.reason_code, "operator_not_registered")

    def test_checker_exception_is_error_not_unknown(self):
        r = evaluate(binding(target_path="ref", operator="reference_valid", expected=None),
                     subject(ref="REF-1"), reference_checker=lambda ref: 1 / 0)
        self.assertEqual(r.result, "error")

    def test_candidate_binding_cannot_veto(self):
        self.assertFalse(can_veto(binding(binding_status="candidate")))
```

- [ ] **Step 2: Run test to verify it fails** — Run: `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s poc/unified-layer-stack/tests -p "test_rules.py" -v` ⇒ Expected: FAIL with `ModuleNotFoundError: No module named 'rules'`
- [ ] **Step 3: Write minimal implementation** — `rules.py`：`rule_binding_schema()` 读 `schema/rule_binding.schema.json`（唯一真源）；`validate_rule_binding()` 用 `Draft202012Validator` 校验（未知顶层键 ⇒ **结构错误 `SchemaError`**，**不是**业务 unknown）；`evaluate()` 返回 `RuleResult{binding_id, rule_version, params_hash, result, reason_code, source_anchor_hash}`；**unknown / error 分流**：目标路径不存在 / 不在白名单 / 类型不符 / 来源哈希或锚点失效 / operator 或 selector 未登记 / 必需评估未编译 ⇒ `unknown`；工具执行异常 ⇒ `error`；**operator / selector 的取值域由求值器判定**（不在 schema 层硬拒，否则「算子未登记 ⇒ unknown」这条 ADR 规则不可达）；5 个精确算子 + 3 个 selector；`can_veto()` 判硬门禁资格（`candidate` 只进提示/诊断通道）；`mandatory` 的阻断判定与 scope 适用性**归门禁层**（UL3，Task 9）。
- [ ] **Step 4: Run test to verify it passes** — Run: `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s poc/unified-layer-stack/tests -p "test_rules.py" -v` ⇒ Expected: PASS（4 tests）
- [ ] **Step 5: Defer commit** — 回填 tasks.md checkbox。

### Task 6: sidecar 桥接与子进程适配器

**Files:**
- Create: `poc/unified-layer-stack/unified_layer_poc/bridge.py`
- Create: `poc/unified-layer-stack/unified_layer_poc/adapters/{__init__,base,design,knowledge}.py`
- Create: `poc/unified-layer-stack/schema/{bundle,bundle_view,design_grounding_report}.schema.json`
- Test: `poc/unified-layer-stack/tests/test_bridge.py`, `poc/unified-layer-stack/tests/test_adapters.py`

- [ ] **Step 1: Write the failing test** — 哈希绑定（D7）+ 6 类错误码（D12）+ 环境隔离：

```python
class BridgeTest(unittest.TestCase):
    def test_report_binds_bundle_and_assessment_hashes(self):
        rep = build_report(bundle=self.bundle, graph_hash="sha256:g", assessment_input_hashes=["sha256:h1"])
        self.assertEqual(rep["bundle_hash"], self.bundle["bundle_hash"])
        self.assertEqual(rep["assessment_input_hash"], ["sha256:h1"])
        self.assertNotIn("visible_context_hash", rep)     # 不绑定（D7）
        self.assertNotIn("telemetry", rep)

class AdapterFailureTest(unittest.TestCase):
    def test_six_failure_codes(self):
        self.assertEqual(classify(adapter.run(["sh", "-c", "exit 7"])), "nonzero_exit")
        self.assertEqual(classify(adapter.run(["sh", "-c", "echo not-json"])), "bad_json")
        self.assertEqual(classify(adapter.run(["sh", "-c", "sleep 5"], timeout=0.1)), "timeout")
        self.assertEqual(classify(adapter.run(["sh", "-c", "echo x >&2; echo {}"])), "stdout_polluted")
        self.assertEqual(classify(adapter.run(["sh", "-c", "head -c 99999 /dev/zero"], limit=1024)), "output_too_large")
        self.assertEqual(classify(adapter.run(["/nonexistent/binary"])), "spawn_failed")

    def test_isolated_env(self):
        adapter.run(["sh", "-c", "echo $PYTHONPATH; echo $PYTHONDONTWRITEBYTECODE"])
        # 断言：PYTHONPATH 为空、PYTHONDONTWRITEBYTECODE=1
```

- [ ] **Step 2: Run test to verify it fails** — Run: `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s poc/unified-layer-stack/tests -p "test_bridge.py" -v` ⇒ Expected: FAIL with `ModuleNotFoundError: No module named 'bridge'`
- [ ] **Step 3: Write minimal implementation** — `bridge.py::build_bundle()/build_bundle_view()/build_report()`：三者按 D7 绑定哈希、schema `additionalProperties:false`、字段清单真源在 `schema/`；`adapters/base.py::run()`：`subprocess.run` + `PYTHONDONTWRITEBYTECODE=1` + 空 `PYTHONPATH` + 隔离 `cwd` + `timeout` + 输出上限 + 纯 JSON stdout 解析；`classify()` 产出 D12 的 6 类码；`adapters/design.py` 包装 7 个原生命令；`adapters/knowledge.py` 包装 knowledge 域命令。
- [ ] **Step 4: Run test to verify it passes** — Run: `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s poc/unified-layer-stack/tests -p "test_bridge.py" -p "test_adapters.py" -v` ⇒ Expected: PASS（8 tests）
- [ ] **Step 5: Defer commit** — 回填 tasks.md checkbox。

### Task 7: `GatePolicy`、状态物化与 staging 原子链

**Files:**
- Create: `poc/unified-layer-stack/unified_layer_poc/gate.py`
- Test: `poc/unified-layer-stack/tests/test_gate.py`

- [ ] **Step 1: Write the failing test** — 义务全集、适用性、可锁谓词、唯一 P7 前置拒绝、四元组：

```python
class GatePolicyTest(unittest.TestCase):
    def test_missing_duplicate_unknown_error_block(self):
        for mutate in (drop_one, duplicate_one, set_unknown, set_error):
            self.assertFalse(self.gate.allowed(option="O-1", mutations=mutate))

    def test_fake_not_applicable_blocks(self):
        self.assertFalse(self.gate.allowed(option="O-1", fake_na_on_applicable=True))

    def test_weak_rebuttal_blocks_even_if_supported(self):
        r = self.gate.assess_result(unresolved_rebuttal_count=1, grade="supported")
        self.assertFalse(self.gate.proposition_lockable(r))

    def test_unique_p7_precheck_rejects_extra_choice(self):
        with self.assertRaises(StructuredInputError) as cm:
            self.materializer.materialize(graph=self.graph_with_extra_choice)
        self.assertEqual(cm.exception.code, "unsupported_choice_set")
        self.assertFalse(self.staging_entered)
```

- [ ] **Step 2: Run test to verify it fails** — Run: `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s poc/unified-layer-stack/tests -p "test_gate.py" -v` ⇒ Expected: FAIL with `ModuleNotFoundError: No module named 'gate'`
- [ ] **Step 3: Write minimal implementation** — `gate.py::GatePolicy()`：冻结 `expected_mandatory_binding_ids` / `required_propositions[]` / `expected_choice_ids`；`applicability_pass()` 产出独立 `applicability_results[]`（D11，绝不写 `constraint_results`）；`proposition_lockable(r)` 判 `availability=="compiled"` ∧ `grade ∈ allowed_grades` ∧ `selected_base_certificate != null` ∧ 两个未消解计数 == 0 ∧ L5 策略；`allowed(option)` 汇总；`materialize()` 实现唯一 P7 前置检查（D2 的 staging 前置）——**在写任何状态之前**断言 `type=="CHOICE"` 节点集合恰等于 `expected_choice_ids`（基数 1），否则 `StructuredInputError(code="unsupported_choice_set")`；四元组 `proposed_option == recommendation.option == chosen == selected_as 源 OPTION`。
- [ ] **Step 4: Run test to verify it passes** — Run: `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s poc/unified-layer-stack/tests -p "test_gate.py" -v` ⇒ Expected: PASS（4 tests）
- [ ] **Step 5: Defer commit** — 回填 tasks.md checkbox。

### Task 8: 层执行骨架（`effective_gate` / `LayerNorm` / 残差链）

> **实现说明**：本任务的步骤同时覆盖编排器三件事（occurrence 槽位 / 冲突登记 / 污染判定），
> 见下方 Files（`orchestrator.py` + `test_orchestrator.py`）。

**Files:**
- Create: `poc/unified-layer-stack/unified_layer_poc/orchestrator.py`
- Create: `poc/unified-layer-stack/unified_layer_poc/layers.py`
- Test: `poc/unified-layer-stack/tests/test_layers.py`
- Test: `poc/unified-layer-stack/tests/test_orchestrator.py`

- [ ] **Step 1: Write the failing test** — 层契约（D1–D4）+ 编排器三件事（D6/D9 occurrence 槽位、D8 冲突登记、`T=∅` 污染判定）：

```python
class LayerContractTest(unittest.TestCase):
    def test_low_gate_keeps_layer_run_entry(self):
        entry = self.runner.run_layer(layer="L3", effective_gate=0.3)
        self.assertEqual(entry["status"], "skipped_low_gate")
        self.assertEqual(entry["objects_added"], [])
        self.assertFalse(entry["capability_bitmap_bit"])

    def test_layer_norm_four_generic_checks(self):
        report = self.runner.layer_norm_report(layer="L3", delta=self.bad_delta)
        for check in ("type_contract", "references_resolvable",
                      "hash_chain_recomputable", "append_only"):
            self.assertIn(check, report["checks"])

    def test_residual_chain_hash_is_full_sha256_and_recomputable(self):
        entry = self.runner.run_layer(layer="L1", effective_gate=1.0)
        self.assertEqual(len(entry["residual_chain_hash"]), 64)
        self.assertEqual(recompute_chain(entry), entry["residual_chain_hash"])


class OrchestratorTest(unittest.TestCase):
    """D6/D9 occurrence 槽位、D8 冲突登记、AC-4 的 T=∅ 污染判定。"""

    def test_occurrence_id_is_deterministic_and_input_sensitive(self):
        base = dict(run_id="r1", attempt_index=0, stage="pre_gate", target_id="c1",
                    proposition_id="p1", bundle_hash="sha256:" + "a" * 64,
                    certificate_policy_hash="sha256:" + "b" * 64)
        a = next_occurrence_slot(**base)
        self.assertEqual(a, next_occurrence_slot(**dict(base)))          # 同输入同槽位
        self.assertNotEqual(a, next_occurrence_slot(**dict(base, stage="post_materialization")))
        self.assertNotEqual(a, next_occurrence_slot(**dict(base, certificate_policy_hash="sha256:" + "c" * 64)))

    def test_conflict_registry_expands_targets_at_registration_time(self):
        reg = ConflictRegistry()
        reg.register(conflict_id="wc-1", world_ref="W-x", target_claim_ids=["c9"])
        self.assertEqual(reg.targets("wc-1"), ["c9"])
        self.assertTrue(reg.hits("c9"))
        self.assertFalse(reg.hits("c1"))

    def test_pollution_empty_branch(self):
        v = pollution_verdict(generated=set(), written=set(), read=set(), injected=set())
        self.assertEqual(v["T"], set())
        self.assertEqual(v["branch_kind"], "clean")
        self.assertFalse(v["contains_unreviewed_proposal"])

    def test_pollution_generated_but_never_read_is_still_dirty(self):
        # 反例①：写了 proposal 但零读取零注入 ⇒ 仍 T≠∅
        v = pollution_verdict(generated={"sha256:" + "1" * 64}, written={"sha256:" + "1" * 64},
                              read=set(), injected=set())
        self.assertNotEqual(v["T"], set())
        self.assertEqual(v["branch_kind"], "hypothesis_draft")
        self.assertTrue(v["contains_unreviewed_proposal"])

    def test_pollution_injection_only_is_dirty(self):
        # 反例②：零生成/零写/零读但 prompt 注入 ⇒ 仍 T≠∅（漏 injected 维度会误判干净）
        v = pollution_verdict(generated=set(), written=set(), read=set(),
                              injected={"sha256:" + "2" * 64})
        self.assertNotEqual(v["T"], set())
        self.assertEqual(v["branch_kind"], "hypothesis_draft")
```

- [ ] **Step 2: Run test to verify it fails** — Run: `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s poc/unified-layer-stack/tests -p "test_layers.py" -v` 与 `-p "test_orchestrator.py" -v` ⇒ Expected: FAIL with `ModuleNotFoundError: No module named 'layers'` / `'orchestrator'`
- [ ] **Step 3: Write minimal implementation** — `layers.py::compute_effective_gate()`（D1）、`run_layer()`（D2 早退分支**保留** `layer_runs` 条目）、`layer_norm_report()`（D3 的 4 通用 + 层特有）、`append_to_residual()`（D4 的完整 SHA-256 链，起点 = `input_manifest_hash`）。`orchestrator.py`：① `next_occurrence_slot(run_id, attempt_index, stage, target_id, proposition_id, bundle_hash, certificate_policy_hash)`（D6 + D9 修正：`stage ∈ {pre_gate, post_materialization}`；**必须含 `certificate_policy_hash`** —— 策略不同 ⇒ occurrence 不同 ⇒ `usage_id` 不同，AC-8③）；② `ConflictRegistry`（D8：**登记时**沿支持前提闭包把冲突涉及的目标展开成 `target_proposition_ids[]` 并冻结，运行期**不做**闭包展开；命中判定 = `target_id ∈ target_proposition_ids`，由 `assess` 侧消费）；③ `pollution_verdict(generated, written, read, injected)`：`T = generated ∪ written ∪ read ∪ injected`，`T=∅ ⇒ branch_kind="clean"` 且 `contains_unreviewed_proposal=false`；`T≠∅ ⇒ branch_kind="hypothesis_draft"` 且 `contains_unreviewed_proposal=true`（**即使提议从未被读取或回注**）；`injected` 维度**不可省**（零生成/零写/零读但注入 ⇒ 仍污染）。返回值为**可 JSON 序列化的 dict**（`T` 以排序后的哈希列表给出，供 `POLLUTION` matrix 落盘）。
- [ ] **Step 4: Run test to verify it passes** — Run: 同 Step 2 两条命令 ⇒ Expected: PASS（`test_layers.py` 3 tests + `test_orchestrator.py` 5 tests）
- [ ] **Step 5: Defer commit** — 回填 tasks.md checkbox。


### Task 9: `UL1–UL6` 唯一实现 + 9 条结构守卫

**Files:**
- Create: `poc/unified-layer-stack/unified_layer_poc/ul.py`
- Create: `poc/unified-layer-stack/tests/test_guards.py`
- Modify: `compiler/tests/test_single_impl.py`（**纯增量**：扫描面加 `poc/**/*.py`，不改既有断言行）
- Test: `poc/unified-layer-stack/tests/test_ul.py`

- [ ] **Step 1: Write the failing test** — 9 条守卫各带「关掉它必须红」自检：

```python
class GuardSelfTest(unittest.TestCase):
    def test_each_guard_has_mutant(self):
        for guard in ALL_GUARDS:                       # 9 条：gate_no_envelope_input / assess_pure_io_time /
            with self.subTest(guard=guard["id"]):    # poc_no_native_predicate_copy / native_adapter_really_called /
                self.assertTrue(guard["mutant_detected"])  # uncomputed_not_default_zero / no_gate_from_file_existence /
                self.assertTrue(guard["mutant_error_code"]) # boundary_diff_zero / deterministic_replay_hashseed /
                                                        # live_not_in_default_verify
    def test_ul_id_sets_equal_in_doc_impl_test(self):
        self.assertEqual(ul_ids_in_doc(), ul_ids_in_impl())
        self.assertEqual(ul_ids_in_doc(), ul_ids_in_tests())
```

- [ ] **Step 2: Run test to verify it fails** — Run: `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s poc/unified-layer-stack/tests -p "test_guards.py" -v` ⇒ Expected: FAIL with `ModuleNotFoundError: No module named 'ul'`
- [ ] **Step 3: Write minimal implementation** — `ul.py` 实现 `UL1–UL6`（判定式**只读** `docs/architecture/unified-layer-poc-predicates.md`，**不复制**）；`test_guards.py` 实现 9 条守卫：AST 扫描（禁 `time`/网络/Store/`os.environ`、禁 `workflow-transformer/` 裸 import、禁与 I/KG/UL 同名判定函数）+ 运行时探针（改时钟/`TZ`/`PYTHONPATH` 后字节一致、临时替换脚本返回非零证明真消费退出码、篡改 envelope 自报字段必被拒、手工建 `release/` 必判红、`telemetry` 篡改不改确定性主体哈希、`git diff` 零改动面、默认 `verify` 不触网）；每条守卫的变异样本写在 `tests/fixtures/mutants/`。
- [ ] **Step 4: Run test to verify it passes** — Run: `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s poc/unified-layer-stack/tests -p "test_guards.py" -p "test_ul.py" -v` ⇒ Expected: PASS（9 guards × 2 asserts + UL 编号集合断言）
- [ ] **Step 5: Defer commit** — 回填 tasks.md checkbox；`compiler/tests/test_single_impl.py` 的改动须为**纯增量**（`git diff` 只含新增扫描路径行）。

### Task 10: 路线 C 有界重编译主环 + 知识定向变异环

**Files:**
- Create: `poc/unified-layer-stack/unified_layer_poc/recompile.py`
- Test: `poc/unified-layer-stack/tests/test_recompile.py`

- [ ] **Step 1: Write the failing test** — attempt 粒度、重入层级、指纹停机、三终态证据：

```python
class RecompileTest(unittest.TestCase):
    def test_prompt_retry_does_not_create_new_attempt(self):
        chain = self.loop.run(failures=[L5Failure()], role_retry=True)
        self.assertEqual(len(chain.attempts), 1)
        self.assertEqual(chain.attempts[0].role_retry_count, 1)

    def test_mixed_failure_reenters_l3(self):
        chain = self.loop.run(failures=[L4Failure(), L5Failure()])
        self.assertEqual(chain.reentry_layer, "L3")

    def test_l5_only_reentry_reruns_l4_precheck(self):
        chain = self.loop.run(failures=[L5Failure()])
        self.assertEqual(chain.reentry_layer, "L5")
        self.assertTrue(chain.reran_l4_precheck)

    def test_three_terminal_evidence_are_mutually_exclusive(self):
        for outcome, expected in (("draft", "draft/diagnostics.json"),
                                  ("release", "release/release-manifest.json"),
                                  ("quarantine", "quarantine/failed-staging-*/QUARANTINE.json")):
            chain = self.loop.run(failures=self.failures_for(outcome))
            self.assertEqual(chain.terminal_evidence, expected)
            self.assertEqual(len(chain.terminal_evidence_paths), 1)
```

- [ ] **Step 2: Run test to verify it fails** — Run: `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s poc/unified-layer-stack/tests -p "test_recompile.py" -v` ⇒ Expected: FAIL with `ModuleNotFoundError: No module named 'recompile'`
- [ ] **Step 3: Write minimal implementation** — `recompile.py::classify_failures()` / `next_reentry_layer()`（D10 全部口径：attempt = 新候选图、prompt 重试不建 attempt、混合失败取最早失败层、仅 L5 重入必重跑 L4 预检、初始候选计入「连续两个」、诊断 author 调用独立预算默认 1 且不写回 `official/`）/ `attempt_chain()`（`candidate_attempt_chain_hash` 前向链接）/ `feedback_packet()`（`ConstraintFeedback` 5 键白名单，`authorized_source_refs` 必须是 `BundleView` 子集）。
- [ ] **Step 4: Run test to verify it passes** — Run: `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s poc/unified-layer-stack/tests -p "test_recompile.py" -v` ⇒ Expected: PASS（4 tests）
- [ ] **Step 5: Defer commit** — 回填 tasks.md checkbox。

### Task 11: 第一层固定响应矩阵 + 因果可证伪

**Files:**
- Create: `poc/unified-layer-stack/tests/test_matrices.py`
- Create: `poc/unified-layer-stack/tests/fixtures/`（需求快照 / KB 视图 / world 视图 / 候选图 / 固定响应）
- Modify: `poc/unified-layer-stack/run_poc.py`（`verify --matrix` 注册表）

- [ ] **Step 1: Write the failing test** — G1–G8 + M0/M1/M2/M8 + **同候选差分** + 阴性对照：

```python
class MatrixTest(unittest.TestCase):
    def test_m0_and_m2_share_same_candidate_graph(self):
        m0 = self.run_matrix_case("M0"); m2 = self.run_matrix_case("M2")
        self.assertEqual(m0["candidate_graph_hash"], m2["candidate_graph_hash"])   # 同一候选
        self.assertTrue(m0["release_present"])
        self.assertFalse(m2["release_present"])
        self.assertNotEqual(m0["assess_results_hash"], m2["assess_results_hash"])

    def test_irrelevant_knowledge_mutation_keeps_decision(self):
        base = self.run_matrix_case("M1")
        mutated = self.run_matrix_case("M1", inject_unrelated_knowledge=True)
        self.assertEqual(base["gate_decision_hash"], mutated["gate_decision_hash"])
```

- [ ] **Step 2: Run test to verify it fails** — Run: `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s poc/unified-layer-stack/tests -p "test_matrices.py" -v` ⇒ Expected: FAIL（matrix 未注册 → `KeyError: 'M0'`）
- [ ] **Step 3: Write minimal implementation** — 在 `run_poc.py` 注册 `--matrix` 表（`STRUCT`/`LAYER`/`CAND`/`POLLUTION`/`ROUTEC`/`CERT`/`ATTACK`/`WCONFLICT`/`POLICY`/`STORE`/`FAILURE`/`REPLAY`/`UL`/`CAUSAL`/`P7`/`MUTATE`）；每个 matrix 产出 `reports/<name>/<name>-results.json`，字段按 improvement 的 AC 清单（`case_id`/`candidate_graph_hash`/`gate_decision_hash`/`assess_results_hash`/`release_present`/`handoff_publishable`/`release_manifest_sha256`/`native_handoff_sha256`/`mutant_kind`）；`M0`/`M2` 用**同一**候选图 fixture，只换受治理知识输入。
- [ ] **Step 4: Run test to verify it passes** — Run: `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s poc/unified-layer-stack/tests -p "test_matrices.py" -v` ⇒ Expected: PASS（≥ 2 tests，M0/M2 差分 + 阴性对照）
- [ ] **Step 5: Defer commit** — 回填 tasks.md checkbox。

### Task 12: 确定性重放 + 幂等审计键 + 模式隔离

**Files:**
- Create: `poc/unified-layer-stack/tests/test_replay.py`
- Modify: `poc/unified-layer-stack/unified_layer_poc/orchestrator.py`（occurrence 槽位 D6/D9）

- [ ] **Step 1: Write the failing test** — 跨进程/环境重放字节一致 + usage 幂等 + 模式隔离：

```python
class ReplayTest(unittest.TestCase):
    def test_replay_identical_across_process_and_env(self):
        a = self.run_in_subprocess(env={"PYTHONHASHSEED": "0", "TZ": "UTC", "LANG": "C"})
        b = self.run_in_subprocess(env={"PYTHONHASHSEED": "12345", "TZ": "Asia/Tokyo", "LANG": "C.UTF-8"})
        self.assertEqual(a["envelope_without_telemetry_hash"], b["envelope_without_telemetry_hash"])
        self.assertEqual(a["gate_decision_hash"], b["gate_decision_hash"])
        self.assertEqual(a["usage_id_set_hash"], b["usage_id_set_hash"])

    def test_usage_idempotent_same_occurrence_same_world_ref(self):
        self.assertEqual(len(self.usage_records()), 1)   # 重放不增记录
```

- [ ] **Step 2: Run test to verify it fails** — Run: `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s poc/unified-layer-stack/tests -p "test_replay.py" -v` ⇒ Expected: FAIL（occurrence 槽位未实现 → 两次运行产生 2 条 usage 记录）
- [ ] **Step 3: Write minimal implementation** — `orchestrator.py::next_occurrence_slot()` 按 D6/D9 生成 `assessment_occurrence_id`（输入含 `run_id`/`attempt_index`/`stage`/`target_id`/`proposition_id`/`bundle_hash`/`certificate_policy_hash`）；`telemetry` 不进任何哈希域；`envelope_without_telemetry_hash` 为排除 `telemetry` 后的 envelope 规范化哈希；模式隔离由 `UL1` + 访问适配器的前置过滤保证（`baseline` 不读 KB/world；`kb_constrained` 不读 `world/`；`world_assisted` 不读 KB）。
- [ ] **Step 4: Run test to verify it passes** — Run: `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s poc/unified-layer-stack/tests -p "test_replay.py" -v` ⇒ Expected: PASS（2 tests）
- [ ] **Step 5: Defer commit** — 回填 tasks.md checkbox。

### Task 13: 非 live 回归总门禁 + 零改动面 + 第二层对照（非阻塞）

**Files:**
- Create: `poc/unified-layer-stack/tests/test_legacy_regression.py`
- Create: `poc/unified-layer-stack/tests/test_live_report.py`
- Modify: `poc/unified-layer-stack/run_poc.py`（`run --live` 路径与 `replay_mode` 字段）

- [ ] **Step 1: Write the failing test** — 回归总门禁（单命令可触发）+ 零改动面 + 非阻塞对照字段：

```python
class LegacyRegressionTest(unittest.TestCase):
    def test_zero_diff_outside_poc(self):
        out = subprocess.run(["git", "diff", "--exit-code", "--", "compiler", "workflow-transformer",
                              "examples", "docs/adr", "docs/architecture", "docs/research"],
                             capture_output=True, text=True)
        # 例外语义：唯一允许 `compiler/tests/test_single_impl.py` 的**纯增量**（新增行、无删除行）；
        # 该命令可因此返回非零 —— 差异必须且只允许该路径的新增行。
        if out.returncode != 0:
            self.assertTrue(boundary_diff_is_pure_increment_exception(out.stdout),
                            out.stdout)

    def test_live_report_fields(self):
        rep = self.live_report(enabled=False)
        self.assertEqual(rep["replay_mode"], "non_deterministic_model")
        self.assertIn("denominators", rep)
        self.assertIn("cpc", rep)               # 0 正确时必须为 "undefined"
        self.assertIn("semantic_blind_spots", rep)
```

- [ ] **Step 2: Run test to verify it fails** — Run: `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s poc/unified-layer-stack/tests -p "test_legacy_regression.py" -v` ⇒ Expected: FAIL（`run --live` 未实现 ⇒ `KeyError: 'replay_mode'`）
- [ ] **Step 3: Write minimal implementation** — `run_poc.py` 增加 `--live` 分支：缺凭据/未开启 ⇒ 写 `reports/live/live-e2e-report.json` 并标 `skipped` + 原因，**不**使 rc 变非 0；报告字段固定为 `replay_mode`/`denominators`/`failed_samples`/`cpc`/`semantic_blind_spots`/`s7_release`；`test_legacy_regression.py` 串起三域 unittest + `sha256sum -c compiler/fixtures/SHA256SUMS` + `git diff --exit-code`，输出 `reports/legacy-regression.log` 并记录每条命令的 rc。
- [ ] **Step 4: Run test to verify it passes** — Run: `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s poc/unified-layer-stack/tests -p "test_legacy_regression.py" -p "test_live_report.py" -v` ⇒ Expected: PASS（2 tests；注意：三域全量回归在**本任务收尾**由 `rddf`/verifier 独立跑一次，不在单测内跑全量）
- [ ] **Step 5: Defer commit** — 回填 tasks.md checkbox；**不**执行 `git push`（须用户确认）。

---

## 自检（Self-Review）

1. **Spec 覆盖**：improvement 的 15 条 AC 逐条映射到 Task——AC-1→T9、AC-2→T8、AC-3→T1/T8、AC-4→**T8**（`orchestrator.pollution_verdict` 判 `T=∅`；`POLLUTION` matrix 的注册与落盘在 T11）、AC-5→T10、AC-6→T3（步骤 6 全序键 + 顺序无关）、AC-7→T4、AC-8→**T3**（步骤 6 策略过滤选证人 + `assess_result.schema.json` 封闭 DTO）/T4/T12、AC-9→T2/T5、AC-10→T6/T7/T12、AC-11→T7/T9、AC-12→T11、AC-13→T7、AC-14→T13、AC-15→T13。**无空缺**。
2. **占位符扫描**：全文无未决标记、无「稍后实现/补细节」类措辞、无「与 Task N 同」式引用、无「自行加上适当的错误处理」式空指令；每个 Step 都给出**具体**文件、**具体**命令与**期望**结果。
3. **类型一致性**：`assess()` 返回 10 键 DTO（design.md §5.1）、`conflict_witnesses` 5 键（§5.2）、`trace` 必含键（§5.3）、`RuleBinding` 12 键（§5.4）——Task 3/4/5 的测试与实现均引用同一组键名；`StructuredInputError.code` 取值 `unsupported_conflict_type` / `unsupported_choice_set` 在 T4/T7 一致。
4. **超出本 change 的不做**：原生 S7/G1/G2/I12–I14、多架构 CHOICE、`preselection_policy` 偏离分支、`world_conflict` 冲突派生档位 —— 均不在任何 Task 内（design.md §9 已登记为残留）。
5. **未决歧义**：D1–D13 已全部定案（design.md §4）；本计划只引用编号，不复制判定式。
