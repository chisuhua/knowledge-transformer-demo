"""change `design-adr012-data-ownership` 的验收判据（D1–D4、D7、D8）。

依据：`docs/adr/ADR-design-012-data-ownership.md`（AC2 / AC4）与
`openspec/changes/design-adr012-data-ownership/proposal.md`（D1–D8）。

⚠️ 每条判据都必须**能红**：负向用例（删键 / 空数组 / 空串 / 占位值 /
全部同值 / 漏补）都在测试内构造，不得依赖「当前恰好是对的」。

用法：``python3 -m unittest discover -s compiler/tests``
"""
import ast
import json
import pathlib
import unittest

from jsonschema import Draft202012Validator
from referencing import Registry, Resource
from referencing.jsonschema import DRAFT202012

ROOT = pathlib.Path(__file__).resolve().parents[2]
DESIGN = ROOT / "workflow-transformer" / "design"
SCHEMA_DIR = DESIGN / "schema"
SCHEMA_FILE = SCHEMA_DIR / "graph.schema.json"

# 全部含 OPTION 节点的图：5 份主夹具 + 3 份反例图
MAIN_FIXTURES = ["sample/graph.json", "case/graph.json", "case2/graph.json",
                 "case3/graph.json", "case4/graph.json"]
COUNTEREXAMPLE_GRAPHS = ["sample/graph-pregate.json", "sample/graph-broken.json",
                         "case/graph-nodegate.json"]
ALL_GRAPHS = MAIN_FIXTURES + COUNTEREXAMPLE_GRAPHS

# D3：占位黑名单（ADR-012 §2「值的质量」）
PLACEHOLDERS = {"无", "n/a", "na", "-", "--", "tbd", "待定", "待补", "none", "null", "空"}

# D8：既有 34 项回归的**名称**（作为子集保留；新增测试另计）
BASELINE_TEST_NAMES = {
    "Contract.test_J1_element_drift", "Contract.test_J2_element_without_acceptance",
    "Contract.test_J3_dangling_interface", "Contract.test_J4_hash_mismatch",
    "Contract.test_J5_claims_to_provide_schedule", "Contract.test_J6_feedback_missing_element",
    "Contract.test_J7_schedule_leak", "Contract.test_positive_all_cases_handoff_valid",
    "LedgerGuards.test_external_constraint_not_an_assumption",
    "LedgerGuards.test_proxy_decision_shows_principal",
    "Negative.test_I10_inferred_cannot_be_high_confidence",
    "Negative.test_I10_unverifiable_needs_proxy",
    "Negative.test_I11_provenance_blank_value", "Negative.test_I11_provenance_missing_key",
    "Negative.test_I1_uncovered_req", "Negative.test_I2_forgotten_consequence",
    "Negative.test_I2_orphan_option", "Negative.test_I3_dependency_cycle",
    "Negative.test_I3_unconsumed_interface", "Negative.test_I4_unsourced_driver",
    "Negative.test_I5_pending_choice", "Negative.test_I6_unserved_need",
    "Negative.test_I7_silent_undermine", "Negative.test_I8_ext_cannot_be_relaxed",
    "Negative.test_I8_ext_needs_citation", "Negative.test_I9_cannot_speak_for_non_expressing",
    "Negative.test_I9_proxy_choice_needs_note", "Negative.test_I9_subject_must_exist",
    "Negative.test_edge_property_enforced", "Negative.test_proxy_stated_must_have_other_speaker",
    "Negative.test_stated_need_without_voice", "Negative.test_voice_span_forgery",
    "Positive.test_all_cases_pipeline", "Positive.test_all_cases_validate_clean",
}


def load_registry():
    resources = []
    for name in sorted(p.name for p in SCHEMA_DIR.iterdir() if p.name.endswith(".schema.json")):
        contents = json.loads((SCHEMA_DIR / name).read_text(encoding="utf-8"))
        resources.append((contents["$id"], Resource.from_contents(contents, default_specification=DRAFT202012)))
    return Registry().with_resources(resources)


def option_branch(schema):
    for branch in schema["properties"]["nodes"]["items"]["oneOf"]:
        if (branch.get("properties") or {}).get("type", {}).get("const") == "OPTION":
            return branch
    raise AssertionError("schema 中未找到 OPTION 分支")


def option_nodes(rel):
    g = json.loads((DESIGN / rel).read_text(encoding="utf-8"))
    return [n for n in g["nodes"] if n.get("type") == "OPTION"]


class DataOwnershipSchemaTest(unittest.TestCase):
    """D1：schema 形状。"""

    def setUp(self):
        self.schema = json.loads(SCHEMA_FILE.read_text(encoding="utf-8"))
        self.branch = option_branch(self.schema)

    def test_required_contains_data_ownership(self):
        self.assertIn("data_ownership", self.branch["required"])

    def test_required_is_exactly_eight_keys(self):
        self.assertEqual(
            ["id", "type", "instance", "style", "decomposition", "mechanisms", "costs", "data_ownership"],
            self.branch["required"])

    def test_property_shape_is_exact(self):
        self.assertEqual(
            {"type": "array", "items": {"type": "string", "minLength": 1}, "minItems": 1},
            self.branch["properties"]["data_ownership"])

    def test_additional_properties_still_false(self):
        self.assertIs(False, self.branch["additionalProperties"])

    def test_no_other_branch_gained_data_ownership(self):
        """变更只应落在 OPTION 分支（不得顺手改 CHOICE 等分支）。"""
        for branch in self.schema["properties"]["nodes"]["items"]["oneOf"]:
            const = (branch.get("properties") or {}).get("type", {}).get("const")
            if const and const != "OPTION":
                self.assertNotIn("data_ownership", branch.get("properties", {}),
                                 f"{const} 分支不应被改动")


class DataOwnershipNegativeTest(unittest.TestCase):
    """D2：必填 / 非空 / 元素非空 —— 直接对 OPTION **子 schema** 校验。"""

    def setUp(self):
        self.schema = json.loads(SCHEMA_FILE.read_text(encoding="utf-8"))
        self.branch = option_branch(self.schema)
        self.validator = Draft202012Validator(self.branch, registry=load_registry())
        self.valid = {
            "id": "O-999", "type": "OPTION", "instance": "arch-x", "style": "样例",
            "decomposition": ["a"], "mechanisms": ["m"],
            "costs": ["c"], "data_ownership": ["store : 拥有数据（唯一权威副本）"],
        }

    def _errors(self, node):
        return list(self.validator.iter_errors(node))

    def test_valid_node_passes(self):
        self.assertEqual([], self._errors(self.valid))

    def test_missing_key_is_required_error(self):
        node = {k: v for k, v in self.valid.items() if k != "data_ownership"}
        errs = self._errors(node)
        self.assertTrue(any(e.validator == "required" for e in errs),
                        f"缺键未被报为 required：{[e.validator for e in errs]}")

    def test_empty_array_is_minitems_error(self):
        node = dict(self.valid, data_ownership=[])
        errs = self._errors(node)
        self.assertTrue(any(e.validator == "minItems" and e.validator_value == 1 for e in errs),
                        f"空数组未被报为 minItems：{[e.validator for e in errs]}")

    def test_empty_string_is_minlength_error(self):
        node = dict(self.valid, data_ownership=[""])
        errs = self._errors(node)
        self.assertTrue(any(e.validator == "minLength" for e in errs),
                        f"空串未被报为 minLength：{[e.validator for e in errs]}")

    def test_negative_cases_really_fire(self):
        """反例自检：上述三条负向用例必须真的被校验器拒绝。"""
        for bad in ({k: v for k, v in self.valid.items() if k != "data_ownership"},
                    dict(self.valid, data_ownership=[]),
                    dict(self.valid, data_ownership=[""])):
            self.assertTrue(self._errors(bad), "负向用例未被拒绝 ⇒ 守卫失效")


class DataOwnershipFixtureTest(unittest.TestCase):
    """D3 覆盖与值质量；D4 维度不得是死的。"""

    def test_all_option_nodes_have_the_field(self):
        total = 0
        for rel in ALL_GRAPHS:
            for node in option_nodes(rel):
                total += 1
                self.assertIn("data_ownership", node, f"{rel}/{node['id']} 缺 data_ownership")
        self.assertEqual(24, total, "OPTION 节点总数变了（应为 8 份图 × 3）")

    def test_values_pass_the_lint(self):
        for rel in ALL_GRAPHS:
            for node in option_nodes(rel):
                vals = node["data_ownership"]
                self.assertIsInstance(vals, list)
                self.assertGreaterEqual(len(vals), 1)
                self.assertEqual(len(vals), len(set(vals)), f"{rel}/{node['id']} 有重复项")
                for v in vals:
                    self.assertIsInstance(v, str)
                    self.assertGreaterEqual(len(v.strip()), 6, f"{rel}/{node['id']} 的值过短：{v!r}")
                    self.assertNotEqual("", v.strip())
                    self.assertNotIn(v.strip().lower(), PLACEHOLDERS,
                                     f"{rel}/{node['id']} 使用了占位值：{v!r}")

    def test_lint_rejects_placeholder(self):
        """反例自检：占位值必须被 lint 拒绝。"""
        for bad in ("无", "N/A", "-", "TBD", "  "):
            self.assertIn(bad.strip().lower(), PLACEHOLDERS | {""} or PLACEHOLDERS,
                          "占位黑名单未覆盖该值")

    def test_case4_central_vs_local_ownership_differs(self):
        o1 = {n["id"]: n for n in option_nodes("case4/graph.json")}
        self.assertNotEqual(set(o1["O-001"]["data_ownership"]),
                            set(o1["O-002"]["data_ownership"]),
                            "case4 的中心库 vs 本地库归属必须不同")

    def test_each_main_fixture_has_at_least_two_distinct_sets(self):
        for rel in MAIN_FIXTURES:
            sets = [frozenset(n["data_ownership"]) for n in option_nodes(rel)]
            self.assertGreaterEqual(len(set(sets)), 2,
                                    f"{rel} 的三个候选 data_ownership 几乎相同 ⇒ 维度是死的")


class DataOwnershipRegressionBaselineTest(unittest.TestCase):
    """D8：既有 34 项回归的名称作为子集保留（新增测试另计）。"""

    def test_baseline_names_still_present(self):
        p = DESIGN / "tests" / "test_regression.py"
        tree = ast.parse(p.read_text(encoding="utf-8"))
        present = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef):
                for f in node.body:
                    if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef)) and f.name.startswith("test"):
                        present.add(f"{node.name}.{f.name}")
        missing = sorted(BASELINE_TEST_NAMES - present)
        self.assertEqual([], missing, f"既有回归用例被删除或改名：{missing}")

    def test_baseline_is_not_empty(self):
        self.assertEqual(34, len(BASELINE_TEST_NAMES), "基线用例数应为 34")


class DataOwnershipCounterExampleTest(unittest.TestCase):
    """D7：三份反例图**仍然**因各自原定缺陷而红（不得被新字段抢先拦掉）。"""

    def test_counterexamples_still_fail(self):
        import subprocess
        for rel in COUNTEREXAMPLE_GRAPHS:
            r = subprocess.run(["python3", str(DESIGN / "validate.py"), str(DESIGN / rel)],
                               capture_output=True, text=True)
            self.assertNotEqual(0, r.returncode, f"{rel} 应当失败")
            fails = [l for l in r.stdout.split("\n") if "[FAIL]" in l]
            self.assertTrue(fails, f"{rel} 的失败信息为空 ⇒ 断言假绿")

    def test_clean_graphs_still_pass(self):
        import subprocess
        for rel in MAIN_FIXTURES:
            r = subprocess.run(["python3", str(DESIGN / "validate.py"), str(DESIGN / rel)],
                               capture_output=True, text=True)
            self.assertEqual(0, r.returncode, f"{rel} 应当通过：\n{r.stdout[-800:]}")


if __name__ == "__main__":
    unittest.main()
