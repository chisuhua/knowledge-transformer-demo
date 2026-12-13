# design-projection-hardening Implementation Plan

> **For agentic workers:** Implement this plan task-by-task, following the TDD 5-step structure below. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 修掉 `workflow-transformer/design/project.py` 的 5 处默认值兜底（P1–P5），把投影器从「结构绿灯」改成「决策正确」：缺失即失败、时钟可注入、阶段可单独跑、产物检查与源图独立对账。

**Architecture:** 域实现**留在** `workflow-transformer/design/`（ADR-011 §1：投影与不变量全局只有一份）；`compiler/` 只承载 E2E 运行时，**不得**另写投影或判定实现。投影器新增**结构化错误**（`{code, affected}`）与**一次性时钟解析**；校验器拆成**可按不变量选取**的单元，阶段视图走独立入口 `project_stage` / `project_diagnose`，**不与终态产物共用发布资格**。

**Tech Stack:** Python 3（`jsonschema` + `referencing`）、`unittest`、JSON Schema Draft 2020-12。

**真源（判据的出处，不是判据本身）**：`docs/adr/ADR-design-003-projector.md`（AC1–AC9）、`docs/adr/ADR-design-011-project-layout.md`（§1 边界 / AC2 / AC4 / AC8）、`docs/architecture/design-e2e-predicates.md`（**P7** = 架构选型题识别）、`openspec/changes/design-projection-hardening/proposal.md`（AC-A1…AC-A10）。

---

## File Structure

### Production Code

| File | Responsibility |
|---|---|
| `workflow-transformer/design/project.py`（改） | 结构化错误 `ProjectionError`；一次性时钟解析；P1/P2/P3/P5 的 fail-closed；新增 `project_stage` / `project_diagnose`；**产物写出点唯一**（失败时零写出） |
| `workflow-transformer/design/validate.py`（改） | 不变量拆成**可选取的单元** + 阶段激活表；新增 `validate_stage(stage, path)`；保留 `validate(path)` 全量入口（既有 34 项测试依赖它） |
| `workflow-transformer/design/check_artifacts.py`（改） | 两条判定**分开**且**各自从源图独立计算**（矩阵覆盖 / 候选归属）；候选归属**不引用** `dm.recommendation.option` |
| `workflow-transformer/design/stage_capability.py`（新） | 阶段能力矩阵的**声明式数据**（哪个阶段允许缺什么、允许产出什么）——**不含判定逻辑**（判定仍在域实现） |

### Tests

| File | Responsibility |
|---|---|
| `workflow-transformer/design/tests/test_projection.py`（新） | change A 的**新**断言：时钟契约、P1/P2/P3/P5 的负向用例、阶段视图边界、产物检查解耦（**每条负向用例都自带反例自检**） |
| `workflow-transformer/design/tests/test_regression.py`（改） | `Positive.test_all_cases_pipeline` 的**断言体**改为「唯一失败原因是 `MISSING_ARCH_RECOMMENDATION`」；**34 个方法名一个不改**（AC-A1） |
| `compiler/tests/test_landing_order.py`（改） | 补 ADR-011 AC8 的三项可执行判据：存在性断言 / 内容（逐字节）判据 / 路径集判据（**自建含 `handoff.json` 的路径集**） |

---

## Task 1: 时钟注入（P4）

**Files:**
- Modify: `workflow-transformer/design/project.py:17`（`datetime` 导入）、`:32-49`（`env`）、`:60-66`（`project` 入口）、`:303-304`（CLI）
- Test: `workflow-transformer/design/tests/test_projection.py`（新建）

- [ ] **Step 1: Write the failing test**

```python
class ClockContractTest(unittest.TestCase):
    """ADR-003 AC4 / ADR-011 AC4(a)。"""

    def test_same_injected_clock_is_byte_identical(self):
        a = build_with_clock(SAMPLE_GRAPH, CLOCK)
        b = build_with_clock(SAMPLE_GRAPH, CLOCK)
        self.assertEqual(canon(a), canon(b), "同一注入串 ⇒ 逐字节一致")

    def test_all_artifacts_share_one_timestamp(self):
        arts = build_with_clock(SAMPLE_GRAPH, CLOCK)
        stamps = {a["created_at"] for a in arts}
        self.assertEqual(1, len(stamps), f"同次投影出现多个时间值：{stamps}")

    def test_missing_clock_fails_with_structured_error(self):
        err = run_project_without_clock(SAMPLE_GRAPH)
        self.assertEqual("MISSING_CLOCK", err["code"])
        self.assertTrue(err["affected"], "结构化错误必须带 affected")

    def test_injected_value_is_written_verbatim(self):
        arts = build_with_clock(SAMPLE_GRAPH, "2030-01-02T03:04:05+00:00")
        self.assertTrue(all(a["created_at"] == "2030-01-02T03:04:05+00:00" for a in arts))
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m unittest discover -s workflow-transformer/design/tests -v`
Expected: FAIL —— `build_with_clock` 不存在 / `created_at` 每次不同（当前 `env()` 直接调 `datetime.now()`）。

- [ ] **Step 3: Write minimal implementation**

`project.py`：

```python
class ProjectionError(Exception):
    """结构化投影错误（ADR-003 §2：不是 SystemExit 文本）。"""
    def __init__(self, code, affected=None):
        super().__init__(code)
        self.code = code
        self.affected = list(affected or [])
    def to_dict(self):
        return {"code": self.code, "affected": self.affected}


def resolve_clock(clock=None):
    """解析投影时钟：显式参数 > 环境变量 `PROJECT_CLOCK` > 失败。

    ADR-003 AC4：注入值原样写入；未注入且无 `run_clock` 记录 ⇒ 失败。
    ADR-003 §2：投影入口只消费**一次**解析好的标量时钟 ⇒ 本函数在一次投影内
    只解析一次（调用方在 `project()` 里解析一次并透传）。
    """
    if clock:
        return clock
    injected = os.environ.get("PROJECT_CLOCK")
    if injected:
        return injected
    raise ProjectionError("MISSING_CLOCK", [{"hint": "注入 PROJECT_CLOCK 或显式传 clock="}])
```

`env()` 的 `created_at` 改为**接收已解析的时钟**（`env(..., clock)`），不再自己取挂钟；`project(graph_path, clock=None)` 在开头 `clock = resolve_clock(clock)` 并透传。

- [ ] **Step 4: Run test to verify it passes**

Run: `python3 -m unittest discover -s workflow-transformer/design/tests -v`
Expected: PASS（本 Task 的 4 条）。

- [ ] **Step 5: Defer commit**

不单独 commit（与 Task 2 同批提交，见「提交纪律」）。

---

## Task 2: P3 fail-closed —— 投影器不得自己选推荐

**Files:**
- Modify: `workflow-transformer/design/project.py:183-204`（推荐来源）、`:291-300`（写出点）
- Test: `workflow-transformer/design/tests/test_projection.py`

- [ ] **Step 1: Write the failing test**

```python
class RecommendationSourceTest(unittest.TestCase):
    """ADR-003 AC3 / §2；载体识别 = P7（定义 D）。"""

    def test_missing_carrier_aborts_with_zero_artifacts(self):
        err, written = run_project_on(SAMPLE_GRAPH)      # 夹具当前**没有**架构选型题
        self.assertEqual("MISSING_ARCH_RECOMMENDATION", err["code"])
        self.assertEqual([], written, "失败时不得写出任何 artifact")

    def test_recommendation_is_not_invented(self):
        """当前实现回退到 `alive[0]`；修复后必须失败而不是发明推荐。"""
        src = inspect.getsource(project_module)
        self.assertNotIn("alive[0]", src, "不得回退到首个存活候选")

    def test_carrier_must_satisfy_p7(self):
        """需求题（options[].option_id 是 a/b/c）**不是**载体。"""
        self.assertFalse(any(is_arch_choice(c) for c in choices_of(SAMPLE_GRAPH)))
```

- [ ] **Step 2: Run test to verify it fails**

Expected: FAIL —— 当前 `project.py` 用 `alive[0]` 兜底并**成功**写出 11 份 artifact。

- [ ] **Step 3: Write minimal implementation**

```python
def find_arch_choice(g):
    """按 **P7**（定义 D）取架构选型题：len(options) ≥ 2 且 ∀o: o.option_id ∈ OPTION.id。

    ⚠️ 禁止按「带 recommendation」或「deadline_stage=GATE2」识别（会误取需求题）。
    ⚠️ D19 落地前 `options[].option_id` 与 `OPTION.id` 不相交 ⇒ 本函数恒返回 None
       ⇒ 投影必然 fail-closed（**这是当前五份夹具的期望状态**，不是 bug）。
    """
    opt_ids = {n["id"] for n in g["nodes"] if n.get("type") == "OPTION"}
    hits = [c for c in by_type(g, "CHOICE")
            if len(c.get("options") or []) >= 2
            and all(o.get("option_id") in opt_ids for o in c["options"])]
    return hits
```

在 `project()` 里：`hits = find_arch_choice(g)`；`len(hits) == 0` ⇒ `raise ProjectionError("MISSING_ARCH_RECOMMENDATION", [{"stage": "P3", "reason": "no_arch_choice"}])`；`len(hits) > 1` ⇒ 同码 + `affected` 记各候选 id（**多个候选源按 ADR-003 AC3 同样失败**；本 change 只用一个错误码，具体分支进 `affected`，不新增错误码）。

- [ ] **Step 4: Run test to verify it passes**

Expected: PASS（本 Task 的 3 条）。

- [ ] **Step 5: Defer commit**

同 Task 1 一起提交。

---

## Task 3: P1 / P2 —— 缺失即失败，不填套话

**Files:**
- Modify: `workflow-transformer/design/project.py:155-157`（`serves.how`）、`:168-170`（`assesses`）
- Test: `workflow-transformer/design/tests/test_projection.py`

- [ ] **Step 1: Write the failing test**

```python
class ServesAndAssessesTest(unittest.TestCase):
    def test_how_is_read_from_how_not_note(self):
        """ADR-003 AC2：读 how、无 note 兜底。"""
        g = load(SAMPLE_GRAPH)
        edge = next(e for e in g["edges"] if e.get("type") == "serves")
        edge.pop("how", None); edge["note"] = "只留 note"
        with self.assertRaises(ProjectionError):
            project_obj(g)

    def test_missing_assesses_fails_instead_of_neutral(self):
        """ADR-003 §1：0 条 assesses ⇒ 失败（不再填 neutral）。"""
        g = load(SAMPLE_GRAPH); drop_one_assesses(g)
        with self.assertRaises(ProjectionError):
            project_obj(g)

    def test_conflicting_assesses_fails_instead_of_hit0(self):
        """≥2 条且 impact 冲突 ⇒ 失败（不再 hit[0]）。"""
        g = load(SAMPLE_GRAPH); duplicate_assesses_with_conflict(g)
        with self.assertRaises(ProjectionError):
            project_obj(g)
```

- [ ] **Step 2: Run test to verify it fails** —— Expected: FAIL（当前会填套话 / 取 `hit[0]`）。

- [ ] **Step 3: Write minimal implementation** —— 逐处改为**缺失即 `ProjectionError`**（`code` 用 `MISSING_SERVES_HOW` / `MISSING_ASSESSES` / `CONFLICTING_ASSESSES`，`affected` 记 `(driver, option)` 对）。

- [ ] **Step 4: Run test to verify it passes** —— Expected: PASS。

- [ ] **Step 5: Defer commit** —— 同 Task 1/2 一起提交。

---

## Task 4: P5 —— `top3_regrets` 取被推荐候选的 `costs`

**Files:**
- Modify: `workflow-transformer/design/project.py:189,201`
- Test: `workflow-transformer/design/tests/test_projection.py`

- [ ] **Step 1: Write the failing test**

```python
class Top3RegretsTest(unittest.TestCase):
    def test_regrets_are_the_recommended_options_costs(self):
        """ADR-003 AC5：逐字等于被推荐 OPTION 的 costs 前 3 项。"""
        dm = build_decision_matrix_with_carrier(SAMPLE_GRAPH)
        self.assertEqual(costs_of(recommended_option(SAMPLE_GRAPH))[:3], dm["recommendation"]["top3_regrets"])

    def test_no_boilerplate_filler(self):
        """不足 3 条取全部，**不补套话**。"""
        self.assertNotIn("长期规模增长后需要重新评估", json.dumps(dm, ensure_ascii=False))

    def test_empty_costs_fails(self):
        """ADR-003 §3：投影期被推荐候选 costs 为空 ⇒ 整次中止。"""
        with self.assertRaises(ProjectionError):
            project_obj(graph_with_empty_recommended_costs())
```

- [ ] **Step 2: Run test to verify it fails** —— Expected: FAIL（当前读首个 ADR 的 `consequences.negative`）。

- [ ] **Step 3: Write minimal implementation** —— `top3_regrets = costs[:3]`；`costs` 空 ⇒ `ProjectionError`（投影期错误码按 ADR-003 §3 的表 = `MISSING_ARCH_RECOMMENDATION`）。

- [ ] **Step 4: Run test to verify it passes** —— Expected: PASS。

- [ ] **Step 5: Defer commit** —— 同批。

---

## Task 5: `check_artifacts.py` 两条判定解耦

**Files:**
- Modify: `workflow-transformer/design/check_artifacts.py:100-102`（候选归属）
- Test: `workflow-transformer/design/tests/test_projection.py`

- [ ] **Step 1: Write the failing test**

```python
class CheckArtifactsDecouplingTest(unittest.TestCase):
    def test_candidate_attribution_does_not_use_recommendation(self):
        """ADR-003 AC9：推荐 A、用户选 B、ADR 只 rejected_in C ⇒ 不误报 FAIL。"""
        g = load(SAMPLE_GRAPH); build_recommendation_a_but_select_b(g)
        fails = run_check_artifacts(g)
        self.assertNotIn("所有候选均被归属", fails)

    def test_matrix_coverage_is_computed_from_the_graph(self):
        """矩阵覆盖以源图 assesses 边集合为准，不以投影器写出的矩阵自证。"""
        self.assertNotIn("矩阵", src_of_check_artifacts_after_fix)   # 或等价断言
```

- [ ] **Step 2: Run test to verify it fails** —— Expected: FAIL（当前 `selected = {dm["recommendation"]["option"]}`）。

- [ ] **Step 3: Write minimal implementation** —— 候选归属改为读源图的 `selected_as` / `rejected_in` 边集合；矩阵覆盖改为读源图的 `assesses` 边集合。

- [ ] **Step 4: Run test to verify it passes** —— Expected: PASS。

- [ ] **Step 5: Defer commit** —— 单独提交（逻辑改动与时钟/失败语义分开 ⇒ 小步归因）。

---

## Task 6: `validate` 拆分 + `validate_stage`

**Files:**
- Modify: `workflow-transformer/design/validate.py:127-417`
- Test: `workflow-transformer/design/tests/test_projection.py`

- [ ] **Step 1: Write the failing test**

```python
class ValidateStageTest(unittest.TestCase):
    def test_g2_stage_runs_only_activated_subset(self):
        """AC-A9：validate_stage('G2') 只跑 ADR-009 激活子集（I2 / I7 关闭）。"""
        rep = validate_stage("G2", SAMPLE_GRAPH)
        self.assertEqual([], [m for lvl, sec, m in rep.items if lvl == "FAIL" and sec.startswith("I2")])

    def test_full_validate_still_runs_everything(self):
        rep = validate(SAMPLE_GRAPH)
        self.assertTrue(any(sec.startswith("I2") for _, sec, _ in rep.items), "全量入口必须仍跑 I2")
```

- [ ] **Step 2: Run test to verify it fails** —— Expected: FAIL（`validate_stage` 不存在）。

- [ ] **Step 3: Write minimal implementation** —— 把 `validate()` 的各不变量段落抽成**独立函数**（`check_i2(g, rep)`…），全量入口顺序调用；新增 `validate_stage(stage, path)` 按**阶段激活表**（真源 = `docs/architecture/design-e2e-predicates.md` **P5**）挑选子集。

- [ ] **Step 4: Run test to verify it passes** —— Expected: PASS，且既有 34 项仍全绿。

- [ ] **Step 5: Defer commit** —— 单独提交。

---

## Task 7: `project_stage` / `project_diagnose` 与阶段能力矩阵

**Files:**
- Modify: `workflow-transformer/design/project.py`（新增两个入口）
- Create: `workflow-transformer/design/stage_capability.py`
- Test: `workflow-transformer/design/tests/test_projection.py`

- [ ] **Step 1: Write the failing test**

```python
class StageViewTest(unittest.TestCase):
    def test_stage_projection_succeeds_without_adr(self):
        """AC-A6：S4 无 ADR 可成功，且必带 stage_view。"""
        view = project_stage("S4", graph_without_adr())
        self.assertIn("stage_view", view)

    def test_diagnose_output_is_not_an_artifact(self):
        """AC-A6：诊断输出不落在 artifacts/、通不过 decision-matrix.schema.json。"""
        out = project_diagnose("S3", SAMPLE_GRAPH)
        self.assertFalse(out.get("stage_view"), "诊断输出不得带 stage_view")
        self.assertFalse(diagnose_passes_decision_matrix_schema(out))

    def test_terminal_artifact_with_stage_view_is_rejected(self):
        """AC-A6：终态产物出现 stage_view ⇒ 发布检查拒绝。"""
        self.assertTrue(publish_check_rejects(artifact_with_stage_view()))
```

- [ ] **Step 2: Run test to verify it fails** —— Expected: FAIL（两个入口不存在）。

- [ ] **Step 3: Write minimal implementation** —— `stage_capability.py` 只放**声明式数据**（阶段 → 允许缺失的节点类型 / 是否允许产出 artifact）；判定逻辑留在 `project.py` / `validate.py`。

- [ ] **Step 4: Run test to verify it passes** —— Expected: PASS。

- [ ] **Step 5: Defer commit** —— 单独提交。

---

## Task 8: 回归同步 + 提交纪律 + AC-A8

**Files:**
- Modify: `workflow-transformer/design/tests/test_regression.py`（`Positive.test_all_cases_pipeline` 的**断言体**）
- Modify: `workflow-transformer/design/run_all.sh` / `run_regression.sh`（投影预期失败 ⇒ 断言结构化错误码）
- Test: `compiler/tests/test_landing_order.py`（已存在，断言 change A 的 diff 不含夹具）

- [ ] **Step 1: Write the failing test**

```python
class PipelineExpectationTest(unittest.TestCase):
    def test_pipeline_fails_only_with_missing_arch_recommendation(self):
        """AC-A2：5 个 subTest 的**唯一**失败原因是 MISSING_ARCH_RECOMMENDATION；
        断言对象是错误对象字段，**不看 returncode**。"""
        for c in CASES:
            err = run_project(c)
            self.assertEqual(["MISSING_ARCH_RECOMMENDATION"], err_codes(err))
```

- [ ] **Step 2: Run test to verify it fails** —— Expected: FAIL（当前投影成功）。

- [ ] **Step 3: Write minimal implementation** —— 改 `Positive.test_all_cases_pipeline` 的断言体（**方法名不动**）；改运行脚本，使「投影失败且错误码 == MISSING_ARCH_RECOMMENDATION」成为**预期**。

- [ ] **Step 4: Run test to verify it passes**

Run: `python3 -m unittest discover -s workflow-transformer/design/tests -v` + 沙箱全系统回归 + `python3 -m unittest discover -s compiler/tests`
Expected: 全绿；既有 34 个方法名**一个不缺**（`compiler/tests/test_data_ownership.py::DataOwnershipRegressionBaselineTest` 会替你查）。

- [ ] **Step 5: Defer commit** —— 提交纪律见下。

---

## 提交纪律（不可协商）

1. **每个 Task 一次提交**，不混提（AC-A1 / 提案的 Impact 段）。
2. **零夹具改动**：change A 的 diff **不得**含任何 `graph.json` / `graph.schema.json` ⇒ 由 `compiler/tests/test_landing_order.py` 断言（改夹具 ⇒ 该守卫判红）。
3. **本 change 不产出 artifact 重投影**：执行时夹具里没有载体 ⇒ 投影按 ADR-003 AC3 **整次中止、零写出** ⇒ 「时钟改造导致 11 份 artifact 全部 diff」这个前提**不成立** ⇒ 重投影归**载体落地之后**的独立提交（`.rddf/roadmap.md` 落地顺序第 5 步）。
4. **逻辑改动与时钟改造分提交**（小步归因）。
5. 提交前必跑：`compiler/tests` 全绿 + 沙箱全系统回归 + `sha256sum -c compiler/fixtures/SHA256SUMS`。

## 范围检查（plan 自检）

- 本 plan **不含**「fixture 改造」「载体物化」「G2 条件 1 三维判定」——它们属 change 0 / `design-gate-machine`。
- 本 plan **不含** ADR-010 的载体**表示**设计——本 change 只**消费** P7 的识别式，不设计载体。
- 本 plan **不含** `compiler/` 里的投影或判定实现（ADR-011 AC2 / AC6）。
- 每个 Task 的 Step 1 都带**可运行**的测试代码；Step 3 带实现骨架；Step 2 / Step 4 带**期望输出**。
