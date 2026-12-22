"""change `design-projection-hardening` 的投影器断言（change A）。

依据：`docs/adr/ADR-design-003-projector.md`（AC2–AC5 / AC9）、
      `docs/adr/ADR-design-011-project-layout.md`（AC4(a)）、
      `openspec/changes/design-projection-hardening/proposal.md`（AC-A1…AC-A10）。

⚠️ 每条判据都必须**能红**：正向用例之外，凡「缺失即失败」类的判据都配一条
负向用例（构造违规输入 ⇒ 必须抛 `ProjectionError` 且错误码正确）。
⚠️ 投影器会**就地写盘**（`<graph>/../artifacts/`）⇒ 所有测试都在**临时副本**上跑，
不碰工作树。

用法：``python3 -m unittest discover -s workflow-transformer/design/tests``
"""
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest
import unittest.mock

DESIGN = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(DESIGN))

import project as project_module                       # noqa: E402
import validate as validate_module                     # noqa: E402
from project import ProjectionError, project, resolve_clock   # noqa: E402

CLOCK = "1970-01-01T00:00:00Z"
CASES = ("sample", "case", "case2", "case3", "case4")


# ---------------------------------------------------------------- 夹具
def tree_copy(case, tmp):
    """把 `design/<case>/graph.json` 复制到临时目录，返回副本路径。

    只复制图本身：schema 由 `validate.py` 按**模块相对路径**装载，不需要一起复制。
    """
    dst = pathlib.Path(tmp) / case
    dst.mkdir(parents=True)
    shutil.copy(DESIGN / case / "graph.json", dst / "graph.json")
    return dst / "graph.json"


def tree_copy_without_carrier(case, tmp):
    """把 `design/<case>/graph.json` 复制到临时目录，并把**架构选型题的候选标识换成自由串**
    ⇒ 复制品**不再有载体**（定义 D 失效），其余内容与真夹具一致。

    ⚠️ 用途：真夹具已由 change `design-adr010-carrier` 物化载体（ADR-010），
    「无载体 ⇒ P3 中止且零写出」这条判据改由**合成图**承载（语义不变，载体来源不同）。
    """
    dst = pathlib.Path(tmp) / case
    dst.mkdir(parents=True)
    g = json.loads((DESIGN / case / "graph.json").read_text(encoding="utf-8"))
    hits = project_module.find_arch_choice(g)
    assert len(hits) == 1, f"{case}: 真夹具应恰有一道架构选型题（实际 {len(hits)}）"
    for i, o in enumerate(hits[0]["options"]):
        o["option_id"] = chr(ord("a") + i)
    p = dst / "graph.json"
    p.write_text(json.dumps(g, ensure_ascii=False), encoding="utf-8")
    return p


def artifact_objs(graph_path):
    d = pathlib.Path(graph_path).parent / "artifacts"
    return [json.loads(p.read_text(encoding="utf-8")) for p in sorted(d.glob("*.json"))]


CARRIER_ID = "C-004"


def carrier_graph(case="sample"):
    """在 `case` 的图上**在内存里**换一道满足 P7 的架构选型题，返回图 dict。

    ⚠️ 这是**测试替身**：真正的载体由 change `design-adr010-carrier`（ADR-010 的内核
    物化）写入夹具。本替身把夹具自带的那道载体**换掉**（一道图里有两道载体 ⇒
    P7 判「多于一个」⇒ 阻断），用于验证「推荐取自载体」与时钟契约的**端到端**行为，
    **不得**当作载体规格引用（规格在 `ADR-010 §2`）。
    """
    g = json.loads((DESIGN / case / "graph.json").read_text(encoding="utf-8"))
    replaced = {c["id"] for c in project_module.find_arch_choice(g)}
    g["nodes"] = [n for n in g["nodes"] if n["id"] not in replaced]
    g["nodes"].append({
        "id": CARRIER_ID, "type": "CHOICE",
        "question": "架构选型：数据放在哪里？",
        "options": [
            {"option_id": "O-001", "label": "O-001 · 单文件 · 纯文本",
             "difference": "基准项(推荐)", "consequence": "代价: 无索引"},
            {"option_id": "O-002", "label": "O-002 · 单文件 · 嵌入式库",
             "difference": "Δdecomposition: +[] -[]; Δmechanisms: +[嵌入式库] -[]", "consequence": "代价: 启动慢"},
            {"option_id": "O-003", "label": "O-003 · 常驻服务",
             "difference": "Δdecomposition: +[服务进程] -[]; Δmechanisms: +[] -[]", "consequence": "代价: 运维"},
        ],
        "deadline_stage": "GATE2", "default_if_silent": "O-001",
        "status": "user_chosen", "chosen": "O-001",
        "decider": "user", "beneficiary": "user",
        "recommendation": {"option": "O-001", "reason": "唯一不违反硬约束",
                           "flip_condition": "若需多设备同步"},
    })
    return g


def write_graph(g, tmp, name="graph.json"):
    d = pathlib.Path(tmp) / "case"
    d.mkdir(parents=True, exist_ok=True)
    p = d / name
    p.write_text(json.dumps(g, ensure_ascii=False), encoding="utf-8")
    return p


def artifact_bytes(graph_path):
    d = pathlib.Path(graph_path).parent / "artifacts"
    return {p.name: p.read_bytes() for p in sorted(d.glob("*.json"))}


def without_clock_env():
    """上下文管理器：临时移除 `PROJECT_CLOCK`。"""
    return unittest.mock.patch.dict(os.environ)


# ---------------------------------------------------------------- Task 1：时钟契约
class ClockContractTest(unittest.TestCase):
    """ADR-003 AC4 / ADR-011 AC4(a)。"""

    def test_same_injected_clock_is_byte_identical(self):
        with tempfile.TemporaryDirectory() as t1, tempfile.TemporaryDirectory() as t2:
            g1, g2 = write_graph(carrier_graph(), t1), write_graph(carrier_graph(), t2)
            project(g1, clock=CLOCK)
            project(g2, clock=CLOCK)
            self.assertEqual(artifact_bytes(g1), artifact_bytes(g2),
                             "同一注入串 ⇒ 两次投影必须逐字节一致")
            self.assertEqual(11, len(artifact_bytes(g1)),
                             "投影应产出 11 份 artifact（否则判据可能恒真）")

    def test_all_artifacts_share_one_timestamp(self):
        with tempfile.TemporaryDirectory() as t:
            g = write_graph(carrier_graph(), t)
            project(g, clock=CLOCK)
            stamps = {o["created_at"] for o in artifact_objs(g)}
            self.assertEqual({CLOCK}, stamps,
                             f"同次投影的所有 artifact 必须共用同一时间值，实际 {stamps}")

    def test_injected_value_is_normalized_to_canonical(self):
        """ADR-design-004：注入值经 resolve_clock 归一为规范串后写入。"""
        odd = "2030-01-02T03:04:05+00:00"
        with tempfile.TemporaryDirectory() as t:
            g = write_graph(carrier_graph(), t)
            project(g, clock=odd)
            stamps = {o["created_at"] for o in artifact_objs(g)}
            self.assertEqual({"2030-01-02T03:04:05Z"}, stamps)

    def test_missing_clock_fails_with_structured_error(self):
        with without_clock_env():
            os.environ.pop("PROJECT_CLOCK", None)
            with tempfile.TemporaryDirectory() as t:
                g = tree_copy("sample", t)
                with self.assertRaises(ProjectionError) as cm:
                    project(g)
                self.assertEqual("MISSING_CLOCK", cm.exception.code)
                self.assertTrue(cm.exception.affected, "结构化错误必须带 affected")
                self.assertEqual({"code": "MISSING_CLOCK",
                                  "affected": cm.exception.affected},
                                 cm.exception.to_dict())

    def test_env_var_is_used_when_no_explicit_clock(self):
        with unittest.mock.patch.dict(os.environ, {"PROJECT_CLOCK": "1999-12-31T23:59:59Z"}):
            self.assertEqual("1999-12-31T23:59:59Z", resolve_clock())

    def test_explicit_clock_wins_over_env_var(self):
        with unittest.mock.patch.dict(os.environ, {"PROJECT_CLOCK": "1999-12-31T23:59:59Z"}):
            self.assertEqual(CLOCK, resolve_clock(CLOCK))

    def test_no_wall_clock_fallback(self):
        """反例自检：注入缺失时**不得**回退到挂钟（那正是 P4 的缺陷）。"""
        with without_clock_env():
            os.environ.pop("PROJECT_CLOCK", None)
            with self.assertRaises(ProjectionError):
                resolve_clock()
        import ast
        src = pathlib.Path(project_module.__file__).read_text(encoding="utf-8")
        hits = [n.func.attr for n in ast.walk(ast.parse(src))
                if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
                and n.func.attr in {"now", "utcnow", "today"}]
        self.assertEqual([], hits,
                         "project.py 不得有挂钟调用点（datetime.now/utcnow/today）")


# ---------------------------------------------------------------- Task 2：P3 fail-closed
def _choice(cid, option_ids, recommendation=None):
    node = {"id": cid, "type": "CHOICE",
            "options": [{"option_id": x} for x in option_ids]}
    if recommendation is not None:
        node["recommendation"] = {"option": recommendation}
    return node


def _graph(*choices, opt_ids=("O-001", "O-002", "O-003")):
    nodes = [{"id": x, "type": "OPTION"} for x in opt_ids] + list(choices)
    return {"nodes": nodes, "edges": []}


class ArchChoiceRecognitionTest(unittest.TestCase):
    """P7（定义 D）：架构选型题的识别式，**纯函数级**反例自检。"""

    def test_accepts_choice_whose_option_ids_are_option_nodes(self):
        g = _graph(_choice("C-001", ["O-001", "O-002"], recommendation="O-001"))
        self.assertEqual(["C-001"], [c["id"] for c in project_module.find_arch_choice(g)])

    def test_rejects_value_choice_with_free_option_ids(self):
        """需求题（options 是 `a`/`b`/`c`）**不是**载体 —— 即便它带 recommendation。"""
        g = _graph(_choice("C-001", ["a", "b"], recommendation="a"))
        self.assertEqual([], project_module.find_arch_choice(g))

    def test_rejects_single_option(self):
        """`len(options) ≥ 2` 是定义 D 的一部分。"""
        g = _graph(_choice("C-001", ["O-001"], recommendation="O-001"))
        self.assertEqual([], project_module.find_arch_choice(g))

    def test_rejects_partial_overlap(self):
        """只要有一个 `option_id` 不在 `OPTION.id` 集合内就整体不成立。"""
        g = _graph(_choice("C-001", ["O-001", "a"], recommendation="O-001"))
        self.assertEqual([], project_module.find_arch_choice(g))


class RecommendationSourceTest(unittest.TestCase):
    """ADR-003 §2 / AC3：投影器不得自己发明推荐。"""

    def test_synthetic_graph_without_carrier_aborts_with_zero_artifacts(self):
        """**合成图**（真夹具的架构题候选标识被换成自由串）没有载体 ⇒ 必须在 P3 中止，
        且零 artifact 写出。

        ⚠️ 真夹具已由 change `design-adr010-carrier` 物化载体 ⇒ 本条不再拿真夹具
        当「无载体」的样本（那会恒绿/恒红），改用**合成图**保留原判据语义。
        """
        for c in CASES:
            with self.subTest(case=c), tempfile.TemporaryDirectory() as tmp:
                g = tree_copy_without_carrier(c, tmp)
                with self.assertRaises(ProjectionError) as cm:
                    project(g, clock=CLOCK)
                self.assertEqual("MISSING_ARCH_RECOMMENDATION", cm.exception.code)
                self.assertFalse((pathlib.Path(g).parent / "artifacts").exists(),
                                 "失败时不得写出任何 artifact（零写出）")

    def test_no_carrier_reason_is_reported(self):
        err = None
        with tempfile.TemporaryDirectory() as tmp:
            g = tree_copy_without_carrier("sample", tmp)
            with self.assertRaises(ProjectionError) as cm:
                project(g, clock=CLOCK)
            err = cm.exception
        self.assertEqual("no_arch_choice", err.affected[0]["reason"])

    def test_multiple_carriers_abort(self):
        g = _graph(_choice("C-001", ["O-001", "O-002"], recommendation="O-001"),
                   _choice("C-002", ["O-001", "O-002"], recommendation="O-002"))
        with self.assertRaises(ProjectionError) as cm:
            project_module.resolve_arch_recommendation(g)
        self.assertEqual("multiple_arch_choices", cm.exception.affected[0]["reason"])
        self.assertEqual(["C-001", "C-002"], cm.exception.affected[0]["choices"])

    def test_recommendation_outside_option_ids_aborts(self):
        g = _graph(_choice("C-001", ["O-001", "O-002"], recommendation="O-999"))
        with self.assertRaises(ProjectionError) as cm:
            project_module.resolve_arch_recommendation(g)
        self.assertEqual("recommendation_not_an_option_id", cm.exception.affected[0]["reason"])

    def test_missing_recommendation_key_aborts(self):
        g = _graph(_choice("C-001", ["O-001", "O-002"]))
        with self.assertRaises(ProjectionError):
            project_module.resolve_arch_recommendation(g)

    def test_valid_carrier_is_accepted(self):
        """正向对照：满足 P7 且推荐值合法 ⇒ 返回该 OPTION.id（否则上面的负例可能恒真）。"""
        g = _graph(_choice("C-001", ["O-001", "O-002"], recommendation="O-002"))
        self.assertEqual("O-002", project_module.resolve_arch_recommendation(g))

    def test_recommendation_is_taken_from_the_carrier(self):
        """端到端：DM 的推荐值取自载体的 `recommendation.option`（不是 `alive[0]`）。"""
        with tempfile.TemporaryDirectory() as t:
            g = write_graph(carrier_graph(), t)
            project(g, clock=CLOCK)
            dm = json.loads((pathlib.Path(g).parent / "artifacts" / "decision-matrix.json")
                            .read_text(encoding="utf-8"))
            self.assertEqual("O-001", dm["recommendation"]["option"])

    def test_no_alive_fallback_remains(self):
        """反例自检：`alive[0]` 兜底必须已被删除（P3 的缺陷本体）。"""
        src = pathlib.Path(project_module.__file__).read_text(encoding="utf-8")
        self.assertNotIn("alive[0]", src)


# ---------------------------------------------------------------- Task 3：P1 / P2
class ServesHowTest(unittest.TestCase):
    """ADR-003 AC2：`serves[].how` 读**边字段 `how`**，不读 `note`、不填套话。"""

    def test_how_comes_from_the_how_field_not_note(self):
        """哨兵：`how` 与 `note` 不同 ⇒ 产物必须携带 `how` 的值。"""
        g = carrier_graph()
        edge = next(e for e in g["edges"] if e["type"] == "serves")
        edge["how"] = "哨兵-来自-how"
        edge["note"] = "哨兵-来自-note"
        with tempfile.TemporaryDirectory() as t:
            p = write_graph(g, t)
            project(p, clock=CLOCK)
            # 只查**该边所属**的那个 OPTION（多条 serves 可指向同一 NEED）
            opt = next(o for o in artifact_objs(p)
                       if o["type"] == "Option" and o["id"] == edge["from"])
            served = [s for s in opt["serves"] if s["need_id"] == edge["to"]]
            self.assertEqual(1, len(served), f"{edge['from']} 应恰有一条 serves 指向 {edge['to']}")
            self.assertEqual("哨兵-来自-how", served[0]["how"])

    def test_no_note_fallback_in_source(self):
        """反例自检：源码里不得再出现「note 兜底 how」的写法。"""
        src = pathlib.Path(project_module.__file__).read_text(encoding="utf-8")
        self.assertNotIn('e.get("note", "由方案机制直接支撑")', src)

    def test_missing_how_is_stopped_by_the_schema(self):
        """`serves` 缺 `how` 由 **graph schema** 拦截（不是投影错误码）—— 把这条写在测试里，
        免得有人把它读成「投影器会静默补」。
        """
        g = carrier_graph()
        se = next(e for e in g["edges"] if e["type"] == "serves")
        se.pop("how")
        with tempfile.TemporaryDirectory() as t:
            rep = project_module.graph_validate(str(write_graph(g, t)))
        msgs = [m for lvl, _, m in rep.items if lvl == "FAIL"]
        self.assertTrue(any("'how' is a required property" in m for m in msgs),
                        f"应报 schema 缺 how，实际 {msgs[:2]}")


class AssessesCompletenessTest(unittest.TestCase):
    """ADR-003 §1：每个 `(DRIVER, OPTION)` 恰好一条 `assesses`。"""

    def _drop_first_assesses(self, g):
        ae = next(e for e in g["edges"] if e["type"] == "assesses")
        g["edges"] = [e for e in g["edges"]
                      if not (e["type"] == "assesses" and e["from"] == ae["from"]
                              and e["to"] == ae["to"])]
        return ae

    def test_missing_assesses_fails_instead_of_neutral(self):
        g = carrier_graph()
        ae = self._drop_first_assesses(g)
        with tempfile.TemporaryDirectory() as t:
            p = write_graph(g, t)
            with self.assertRaises(ProjectionError) as cm:
                project(p, clock=CLOCK)
            self.assertEqual("MISSING_ASSESSES", cm.exception.code)
            self.assertEqual({"option": ae["to"], "driver": ae["from"]},
                             {k: cm.exception.affected[0][k] for k in ("option", "driver")})

    def test_conflicting_assesses_fails_instead_of_hit0(self):
        g = carrier_graph()
        ae = next(e for e in g["edges"] if e["type"] == "assesses")
        clash = dict(ae)
        clash["impact"] = "violated" if ae["impact"] != "violated" else "support"
        g["edges"].append(clash)
        with tempfile.TemporaryDirectory() as t:
            p = write_graph(g, t)
            with self.assertRaises(ProjectionError) as cm:
                project(p, clock=CLOCK)
            self.assertEqual("CONFLICTING_ASSESSES", cm.exception.code)
            self.assertEqual(2, len(cm.exception.affected[0]["impacts"]))

    def test_duplicate_assesses_with_same_impact_is_allowed(self):
        """同 impact 的重复边**不**算冲突（判据只禁「冲突」，不禁止重复）。"""
        g = carrier_graph()
        ae = next(e for e in g["edges"] if e["type"] == "assesses")
        g["edges"].append(dict(ae))
        with tempfile.TemporaryDirectory() as t:
            p = write_graph(g, t)
            project(p, clock=CLOCK)          # 不应抛异常
            dm = json.loads((pathlib.Path(p).parent / "artifacts" / "decision-matrix.json")
                            .read_text(encoding="utf-8"))
            self.assertEqual(ae["impact"], dm["matrix"][ae["to"]][ae["from"]])

    def test_no_neutral_filler_in_source(self):
        """反例自检：源码里不得再有 `hit[0] if hit else "neutral"` 式兜底。"""
        src = pathlib.Path(project_module.__file__).read_text(encoding="utf-8")
        self.assertNotIn('else "neutral"', src)


# ---------------------------------------------------------------- Task 4：P5
class Top3RegretsTest(unittest.TestCase):
    """ADR-003 AC5：`top3_regrets` 逐字等于被推荐 OPTION 的 `costs` 前 3 项。"""

    def _dm(self, g, tmp):
        p = write_graph(g, tmp)
        project(p, clock=CLOCK)
        return json.loads((pathlib.Path(p).parent / "artifacts" / "decision-matrix.json")
                          .read_text(encoding="utf-8"))

    def test_regrets_are_the_recommended_options_costs(self):
        g = carrier_graph()
        opts = {n["id"]: n for n in g["nodes"] if n.get("type") == "OPTION"}
        recommended = "O-002"                       # 换一个非首项，避免与 alive[0] 巧合
        for c in g["nodes"]:
            if c.get("type") == "CHOICE" and c["id"] == CARRIER_ID:
                c["recommendation"]["option"] = recommended
                c["recommendation"]["reason"] = "载体给出的理由"
        with tempfile.TemporaryDirectory() as t:
            dm = self._dm(g, t)
        self.assertEqual(recommended, dm["recommendation"]["option"])
        self.assertEqual(opts[recommended]["costs"][:3], dm["recommendation"]["top3_regrets"])

    def test_reason_also_comes_from_the_carrier(self):
        with tempfile.TemporaryDirectory() as t:
            dm = self._dm(carrier_graph(), t)
        self.assertEqual("唯一不违反硬约束", dm["recommendation"]["reason"],
                         "理由必须取自载体，不得凭空生成")

    def test_fewer_than_three_costs_are_not_padded(self):
        """不足 3 条取全部，**不补位**（旧实现会追加一句套话）。"""
        g = carrier_graph()
        for n in g["nodes"]:
            if n.get("type") == "OPTION" and n["id"] == "O-001":
                n["costs"] = ["代价甲"]
        with tempfile.TemporaryDirectory() as t:
            dm = self._dm(g, t)
        self.assertEqual(["代价甲"], dm["recommendation"]["top3_regrets"])

    def test_no_boilerplate_filler(self):
        with tempfile.TemporaryDirectory() as t:
            dm = self._dm(carrier_graph(), t)
        self.assertNotIn("长期规模增长后需要重新评估",
                         json.dumps(dm, ensure_ascii=False))

    def test_empty_costs_abort_the_whole_projection(self):
        """ADR-003 §3：投影期被推荐候选 `costs` 为空 ⇒ 整次中止、零写出。"""
        g = carrier_graph()
        for n in g["nodes"]:
            if n.get("type") == "OPTION" and n["id"] == "O-001":
                n["costs"] = []
        with tempfile.TemporaryDirectory() as t:
            p = write_graph(g, t)
            with self.assertRaises(ProjectionError) as cm:
                project(p, clock=CLOCK)
            self.assertEqual("recommended_option_has_no_costs",
                             cm.exception.affected[0]["reason"])
            self.assertFalse((pathlib.Path(p).parent / "artifacts").exists(),
                             "失败时不得写出任何 artifact")

    def test_no_adr_side_effects_in_source(self):
        """反例自检：不得再读 ADR 的负面后果充当 regrets。"""
        src = pathlib.Path(project_module.__file__).read_text(encoding="utf-8")
        self.assertNotIn('["consequences"]["negative"]', src)
        self.assertNotIn("长期规模增长后需要重新评估", src)


# ---------------------------------------------------------------- Task 5：check_artifacts 解耦
def run_check_artifacts(graph_path):
    """在工作树外运行 `check_artifacts.py`（它按图路径推断 artifacts 目录）。"""
    r = subprocess.run([sys.executable, str(DESIGN / "check_artifacts.py"), str(graph_path)],
                       capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


class CheckArtifactsDecouplingTest(unittest.TestCase):
    """ADR-003 §1 / AC9：两条判定各从**源图**独立计算。"""

    def test_candidate_attribution_uses_edges_not_the_recommendation(self):
        """推荐 A、用户选 B、A 与 C 被否 ⇒ **不得**误报「未归属」。

        旧实现用 `dm.recommendation.option` 当「被选中」⇒ 把 B 判成未归属。
        """
        g = carrier_graph()                      # 推荐 O-001
        # 改成：用户选 O-002；O-001 与 O-003 被否
        g["edges"] = [e for e in g["edges"]
                      if not (e["type"] in ("selected_as", "rejected_in") and e["to"] == "ADR-001")]
        g["edges"].append({"from": "O-002", "to": "ADR-001", "type": "selected_as"})
        g["edges"].append({"from": "O-001", "to": "ADR-001", "type": "rejected_in",
                           "note": "用户改选了 O-002"})
        g["edges"].append({"from": "O-003", "to": "ADR-001", "type": "rejected_in",
                           "note": "违反零出站"})
        with tempfile.TemporaryDirectory() as t:
            p = write_graph(g, t)
            project(p, clock=CLOCK)
            rc, out = run_check_artifacts(p)
        self.assertEqual(0, rc, f"check_artifacts 不应误报：\n{out[-800:]}")
        self.assertNotIn("[FAIL] 所有候选均被归属", out)

    def test_matrix_coverage_compares_pairs_not_counts(self):
        """矩阵覆盖以**源图边集合**为准：单元格数相同但**配对错位** ⇒ 必须判红。"""
        with tempfile.TemporaryDirectory() as t:
            p = write_graph(carrier_graph(), t)
            project(p, clock=CLOCK)
            dm_path = pathlib.Path(p).parent / "artifacts" / "decision-matrix.json"
            dm = json.loads(dm_path.read_text(encoding="utf-8"))
            # 保持单元格**数量**不变，只把一格挪到另一个 (option, driver) 上
            opt = next(iter(dm["matrix"]))
            drv = next(iter(dm["matrix"][opt]))
            val = dm["matrix"][opt].pop(drv)
            other_opt = next(o for o in dm["matrix"] if o != opt)
            dm["matrix"][other_opt]["伪造-D-999"] = val        # 源图没有这条 assesses
            dm_path.write_text(json.dumps(dm, ensure_ascii=False, indent=2), encoding="utf-8")
            rc, out = run_check_artifacts(p)
        self.assertNotEqual(0, rc, f"配对错位未被发现：\n{out[-600:]}")
        self.assertIn("决策矩阵单元格集合与源图 assesses 一致", out)

    def test_clean_carrier_graph_passes(self):
        """正向对照：不改产物时两条判定都通过（否则上面的红可能是恒红）。"""
        with tempfile.TemporaryDirectory() as t:
            p = write_graph(carrier_graph(), t)
            project(p, clock=CLOCK)
            rc, out = run_check_artifacts(p)
        self.assertEqual(0, rc, f"干净图应通过：\n{out[-800:]}")

    def test_no_recommendation_based_attribution_in_source(self):
        """反例自检：源码里不得再用推荐值充当「被选中」。"""
        src = (DESIGN / "check_artifacts.py").read_text(encoding="utf-8")
        self.assertNotIn('selected = {dm["recommendation"]["option"]}', src)


# ---------------------------------------------------------------- Task 6：validate 拆分
def validate_file(g, tmp, name="graph.json"):
    p = pathlib.Path(tmp) / name
    p.write_text(json.dumps(g, ensure_ascii=False), encoding="utf-8")
    return p


def fail_sections(rep):
    return sorted({sec for lvl, sec, _ in rep.items if lvl == "FAIL"})


class ValidateStageTest(unittest.TestCase):
    """ADR-009 P5.1：G2 只跑激活子集；全量入口行为不变。"""

    def test_full_validate_still_runs_i2(self):
        """基线：全量入口在「ADR 缺 selected_as」时必须报 I2（否则下面的差分无意义）。"""
        g = carrier_graph()
        g["edges"] = [e for e in g["edges"]
                      if not (e["type"] == "selected_as" and e["to"] == "ADR-001")]
        with tempfile.TemporaryDirectory() as t:
            rep = project_module.graph_validate(str(validate_file(g, t)))
        self.assertTrue(any(s.startswith("I2") for s in fail_sections(rep)),
                        f"全量入口应报 I2，实际 {fail_sections(rep)}")

    def test_g2_closes_i2(self):
        """同一张图：全量报 I2，`validate_stage('G2')` **不**报 I2（I2 整条关闭）。"""
        g = carrier_graph()
        g["edges"] = [e for e in g["edges"]
                      if not (e["type"] == "selected_as" and e["to"] == "ADR-001")]
        with tempfile.TemporaryDirectory() as t:
            p = str(validate_file(g, t))
            full = project_module.graph_validate(p)
            g2 = validate_module.validate_stage("G2", p)
        self.assertTrue(any(s.startswith("I2") for s in fail_sections(full)))
        self.assertFalse(any(s.startswith("I2") for s in fail_sections(g2)),
                         "G2 下 I2 必须整条关闭")
        self.assertEqual([], fail_sections(g2), f"G2 下不应有其它失败：{fail_sections(g2)}")

    def test_g2_does_not_report_closed_invariants_as_ok(self):
        """关闭的不变量**不得**留下 OK 行（否则「未跑」被伪装成「通过」）。"""
        with tempfile.TemporaryDirectory() as t:
            g2 = validate_module.validate_stage("G2", str(validate_file(carrier_graph(), t)))
        sections = {sec for _, sec, _ in g2.items}
        for closed in ("I2 依据性", "I3 闭合性", "I7 约束一致性", "I11 资产来源"):
            self.assertNotIn(closed, sections, f"{closed} 在 G2 下必须完全不出现")

    def test_g2_still_runs_activated_invariants(self):
        """G2 仍跑 I0/I5/I6/I9/I10 —— 删掉某个 NEED 的**全部** serves 边，G2 下必须报 I6。"""
        g = carrier_graph()
        target = next(e["to"] for e in g["edges"] if e["type"] == "serves")
        g["edges"] = [e for e in g["edges"]
                      if not (e["type"] == "serves" and e["to"] == target)]
        with tempfile.TemporaryDirectory() as t:
            p = str(validate_file(g, t))
            g2 = validate_module.validate_stage("G2", p)
        self.assertTrue(any(lvl == "FAIL" and s.startswith("I6")
                            for lvl, s, _ in g2.items),
                        f"G2 下 I6 应报失败（{target} 已无候选承接），实际 {fail_sections(g2)}")

    def test_unknown_stage_is_rejected_not_silently_full(self):
        """未实现的阶段必须**显式报错**：静默退化成全量会让「只跑子集」的调用方误判。"""
        with self.assertRaises(ValueError):
            validate_module.validate_stage("S4", "whatever.json")


# ---------------------------------------------------------------- Task 7：阶段视图 / 诊断
class StageViewTest(unittest.TestCase):
    """ADR-003 AC6：阶段视图与诊断通道**永不发布**，且与终态产物边界可分。"""

    def test_stage_projection_succeeds_without_adr(self):
        """S4 无 ADR 可成功，且必带 `stage_view`。"""
        g = carrier_graph()
        g["nodes"] = [n for n in g["nodes"] if n["type"] != "ADR"]
        g["edges"] = [e for e in g["edges"]
                      if e["type"] not in ("selected_as", "rejected_in", "specifies")]
        with tempfile.TemporaryDirectory() as t:
            p = str(write_graph(g, t))
            view = project_module.project_stage("S4", p, clock=CLOCK)
        self.assertIn("stage_view", view)
        self.assertFalse(view["stage_view"]["publishable"])
        self.assertEqual("S4", view["stage_view"]["stage"])

    def test_stage_view_is_never_publishable(self):
        self.assertFalse(project_module.is_publishable({"stage_view": {"stage": "S4"}}))
        self.assertFalse(project_module.is_publishable({"diagnostic": True}))
        self.assertTrue(project_module.is_publishable({"id": "DM-001"}))

    def test_terminal_projection_writes_no_stage_view(self):
        """终态产物**不得**带 `stage_view`（否则发布检查会拒绝，等于自伤）。"""
        with tempfile.TemporaryDirectory() as t:
            p = write_graph(carrier_graph(), t)
            project(p, clock=CLOCK)
            for obj in artifact_objs(p):
                self.assertNotIn("stage_view", obj)
                self.assertTrue(project_module.is_publishable(obj))

    def test_diagnose_output_is_not_an_artifact(self):
        """诊断输出：不带 stage_view、**通不过** decision-matrix schema、不落盘。"""
        with tempfile.TemporaryDirectory() as t:
            p = write_graph(carrier_graph(), t)
            out = project_module.project_diagnose("S3", str(p), clock=CLOCK)
            self.assertTrue(out["diagnostic"])
            self.assertNotIn("stage_view", out)
            self.assertFalse((pathlib.Path(p).parent / "artifacts").exists(),
                             "诊断通道不得写盘（更不得写进 artifacts/）")
        # 通不过 schema：recommendation 为 null
        from jsonschema import Draft202012Validator
        from referencing import Registry, Resource
        from referencing.jsonschema import DRAFT202012
        res = []
        for f in sorted((DESIGN / "schema").glob("*.schema.json")):
            c = json.loads(f.read_text(encoding="utf-8"))
            res.append((c["$id"], Resource.from_contents(c, default_specification=DRAFT202012)))
        schema = json.loads((DESIGN / "schema" / "decision-matrix.schema.json")
                            .read_text(encoding="utf-8"))
        errs = list(Draft202012Validator(schema, registry=Registry().with_resources(res))
                    .iter_errors(out["decision_matrix"]))
        self.assertTrue(errs, "诊断输出必须通不过 decision-matrix.schema.json")

    def test_diagnose_fails_without_clock(self):
        """AC-A6：时钟缺失时诊断通道同样失败（不得悄悄用挂钟）。"""
        with tempfile.TemporaryDirectory() as t:
            p = str(write_graph(carrier_graph(), t))
            with without_clock_env():
                os.environ.pop("PROJECT_CLOCK", None)
                with self.assertRaises(ProjectionError) as cm:
                    project_module.project_diagnose("S3", p)
            self.assertEqual("MISSING_CLOCK", cm.exception.code)

    def test_stage_capability_is_declarative_and_ordered(self):
        """阶段能力矩阵：S1 可缺最多、S6/S7 不能缺；未知阶段不臆造。"""
        c = project_module.stage_capability
        self.assertGreater(len(c.capability_of("S1")["may_omit"]),
                           len(c.capability_of("S5")["may_omit"]))
        self.assertEqual([], c.capability_of("S6")["may_omit"])
        self.assertEqual([], c.capability_of("S7")["may_omit"])
        self.assertFalse(c.capability_of("S1")["publishable"])
        self.assertFalse(c.capability_of("S4")["known"] is False)
        self.assertFalse(c.capability_of("X9")["known"])

    def test_capability_values_are_subset_of_known_types(self):
        """反例自检：`may_omit` 里不得出现拼错的类型名（否则「允许缺」形同虚设）。"""
        c = project_module.stage_capability
        for stage, may in c.MAY_OMIT.items():
            unknown = set(may) - set(c.ALL_NODE_TYPES)
            self.assertEqual(set(), unknown, f"{stage} 的 may_omit 含未知类型 {unknown}")


# ---------------------------------------------------------------- design-created-at-normalization
GOLDEN_HASH_OBJ = {"id": "X-1", "created_at": "2030-01-02T03:04:05Z",
                   "v": 1, "nested": {"created_at": "other"}}


class ClockNormalizationTest(unittest.TestCase):
    def test_normalizes_rfc3339_subset_to_canonical_utc(self):
        from project import is_canonical_clock
        cases = [
            ("2030-01-02T03:04:05+00:00", "2030-01-02T03:04:05Z"),
            ("2030-01-02T03:04:05.999Z", "2030-01-02T03:04:05Z"),
            ("2024-02-29T23:59:59-01:00", "2024-03-01T00:59:59Z"),
            ("2030-01-02T03:04:05.123456789Z", "2030-01-02T03:04:05Z"),
        ]
        for raw, want in cases:
            self.assertEqual(want, resolve_clock(raw))
        self.assertTrue(is_canonical_clock("2030-01-02T03:04:05Z"))
        self.assertFalse(is_canonical_clock("2030-01-02T03:04:05+00:00"))
        self.assertFalse(is_canonical_clock("2030-01-02T03:04:05.1Z"))

    def test_invalid_clock_inputs_are_rejected(self):
        bad = ["", "2030-01-02T03:04:05", "2030-01-02t03:04:05Z",
               "2030-01-02T03:04:05z", "2024-02-30T00:00:00Z",
               "2030-01-02T03:04:60Z", "2030-01-02T03:04:05-00:00",
               "0001-01-01T00:00:00+01:00", "2030-01-02T03:04:05+24:00", 24]
        for raw in bad:
            with self.assertRaises(ProjectionError) as cm:
                resolve_clock(raw)
            self.assertEqual("INVALID_CLOCK", cm.exception.code, raw)

    def test_env_empty_string_and_illegal_explicit_do_not_fallback(self):
        with unittest.mock.patch.dict(os.environ, {"PROJECT_CLOCK": "2030-01-02T03:04:05Z"}):
            with self.assertRaises(ProjectionError) as cm:
                resolve_clock("not-a-clock")
            self.assertEqual("INVALID_CLOCK", cm.exception.code)
        with unittest.mock.patch.dict(os.environ, {"PROJECT_CLOCK": ""}):
            with self.assertRaises(ProjectionError) as cm:
                resolve_clock()
            self.assertEqual("INVALID_CLOCK", cm.exception.code)


class ClockRestoreTest(unittest.TestCase):
    def test_restored_alone_is_accepted(self):
        self.assertEqual("2030-01-02T03:04:05Z",
                         resolve_clock(restored="2030-01-02T03:04:05Z"))

    def test_restored_is_strictly_canonical(self):
        with self.assertRaises(ProjectionError) as cm:
            resolve_clock(restored="2030-01-02T03:04:05+00:00")
        self.assertEqual("INVALID_CLOCK", cm.exception.code)

    def test_explicit_is_normalized_before_comparison(self):
        self.assertEqual("2030-01-02T03:04:05Z",
                         resolve_clock("2030-01-02T03:04:05+00:00",
                                       restored="2030-01-02T03:04:05Z"))
        with self.assertRaises(ProjectionError) as cm:
            resolve_clock("2030-01-02T03:04:05Z", restored="2031-01-02T03:04:05Z")
        self.assertEqual("INVALID_CLOCK", cm.exception.code)

    def test_restored_conflicts_with_env(self):
        with unittest.mock.patch.dict(os.environ, {"PROJECT_CLOCK": "2031-01-02T03:04:05Z"}):
            with self.assertRaises(ProjectionError) as cm:
                resolve_clock(restored="2030-01-02T03:04:05Z")
            self.assertEqual("INVALID_CLOCK", cm.exception.code)
        with unittest.mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("PROJECT_CLOCK", None)
            self.assertEqual("2030-01-02T03:04:05Z",
                             resolve_clock(restored="2030-01-02T03:04:05Z"))

    def test_project_passes_restored_through(self):
        with tempfile.TemporaryDirectory() as t:
            p = write_graph(carrier_graph(), t)
            project(p, restored="2030-01-02T03:04:05Z")
            self.assertEqual({"2030-01-02T03:04:05Z"},
                             {o["created_at"] for o in artifact_objs(p)})


class HashDomainTest(unittest.TestCase):
    def test_golden_vector_drops_top_level_created_at_only(self):
        h = project_module.h
        self.assertEqual("sha256:d3b0af9fbb6653b8", h(GOLDEN_HASH_OBJ))
        self.assertEqual(h(GOLDEN_HASH_OBJ),
                         h(dict(GOLDEN_HASH_OBJ, created_at="2031-12-31T23:59:59Z")))
        # 嵌套 created_at 仍参与哈希：改嵌套字段必须改变摘要
        nested = dict(GOLDEN_HASH_OBJ, nested={"created_at": "changed"})
        self.assertNotEqual(h(GOLDEN_HASH_OBJ), h(nested))

    def test_h_does_not_mutate_input(self):
        obj = dict(GOLDEN_HASH_OBJ)
        before = json.dumps(obj, sort_keys=True)
        project_module.h(obj)
        self.assertEqual(before, json.dumps(obj, sort_keys=True))


class CheckArtifactsFreshnessTest(unittest.TestCase):
    def _proj(self, t):
        p = write_graph(carrier_graph(), t)
        project(p, clock=CLOCK)
        return p, pathlib.Path(p).parent / "artifacts"

    def test_clean_projection_passes(self):
        with tempfile.TemporaryDirectory() as t:
            p, _ = self._proj(t)
            rc, out = run_check_artifacts(p)
        self.assertEqual(0, rc, out[-800:])

    def test_non_canonical_created_at_fails(self):
        with tempfile.TemporaryDirectory() as t:
            p, d = self._proj(t)
            f = d / "spec.json"
            obj = json.loads(f.read_text(encoding="utf-8"))
            obj["created_at"] = "2030-01-02T03:04:05+00:00"
            f.write_text(json.dumps(obj, ensure_ascii=False), encoding="utf-8")
            rc, out = run_check_artifacts(p)
        self.assertNotEqual(0, rc)
        self.assertIn("created_at 非规范串", out)

    def test_cross_artifact_created_at_mismatch_fails(self):
        with tempfile.TemporaryDirectory() as t:
            p, d = self._proj(t)
            f = d / "spec.json"
            obj = json.loads(f.read_text(encoding="utf-8"))
            obj["created_at"] = "2031-01-02T03:04:05Z"
            f.write_text(json.dumps(obj, ensure_ascii=False), encoding="utf-8")
            rc, out = run_check_artifacts(p)
        self.assertNotEqual(0, rc)
        self.assertIn("created_at 跨 artifact 不一致", out)

    def test_ledger_run_clock_mismatch_and_duplicate(self):
        with tempfile.TemporaryDirectory() as t:
            p, _ = self._proj(t)
            ev = pathlib.Path(p).parent / "events.jsonl"
            ev.write_text(json.dumps({"run_id": "r1", "event": "run_clock",
                                      "payload": {"clock": "2000-01-01T00:00:00Z"}}) + "\n",
                          encoding="utf-8")
            rc, out = run_check_artifacts(p)
            self.assertNotEqual(0, rc)
            self.assertIn("created_at 与 run_clock 不一致", out)
            ev.write_text(json.dumps({"run_id": "r1", "event": "run_clock",
                                      "payload": {"clock": CLOCK}}) + "\n" +
                          json.dumps({"run_id": "r1", "event": "run_clock",
                                      "payload": {"clock": CLOCK}}) + "\n",
                          encoding="utf-8")
            rc, out = run_check_artifacts(p)
            self.assertNotEqual(0, rc)
            self.assertIn("run_clock 重复", out)

    def test_inputs_tamper_and_empty_inputs_fail(self):
        with tempfile.TemporaryDirectory() as t:
            p, d = self._proj(t)
            f = d / "driver-set.json"
            obj = json.loads(f.read_text(encoding="utf-8"))
            obj["inputs"] = []
            f.write_text(json.dumps(obj, ensure_ascii=False), encoding="utf-8")
            rc, out = run_check_artifacts(p)
        self.assertNotEqual(0, rc)
        self.assertIn("inputs 边集合不一致", out)

    def test_empty_artifacts_dir_fails_without_crash(self):
        with tempfile.TemporaryDirectory() as t:
            p = write_graph(carrier_graph(), t)
            pathlib.Path(p).parent.joinpath("artifacts").mkdir()
            rc, out = run_check_artifacts(p)
        self.assertNotEqual(0, rc)
        self.assertNotIn("Traceback", out)


if __name__ == "__main__":
    unittest.main()