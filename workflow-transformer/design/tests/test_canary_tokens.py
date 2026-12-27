"""P-7b 域侧 canary 串派生（AC-R9-1 / AC-R9-2）：纯函数、资格规则、写集按来源排除。"""
import inspect
import json
import pathlib
import sys
import unittest

DESIGN = pathlib.Path(__file__).resolve().parents[1]
REPO = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(DESIGN))

import prompt_projection as pp  # noqa: E402


def _read_json(rel):
    return json.loads((REPO / rel).read_text(encoding="utf-8"))


SAMPLE_GRAPH = _read_json("workflow-transformer/design/sample/graph.json")
READ_SCOPES = _read_json("compiler/domains/design/role_read_allowlist.json")["read_scopes"]
WRITE_ALLOWLIST = _read_json("compiler/domains/design/role_write_allowlist.json")
SCHEMA_DIR = REPO / "workflow-transformer" / "design" / "schema"


def _collect_enums():
    enums = set()

    def walk(obj):
        if isinstance(obj, dict):
            values = obj.get("enum")
            if isinstance(values, list):
                enums.update(v for v in values if isinstance(v, str))
            for v in obj.values():
                walk(v)
        elif isinstance(obj, list):
            for v in obj:
                walk(v)

    for path in sorted(SCHEMA_DIR.glob("*.schema.json")):
        walk(json.loads(path.read_text(encoding="utf-8")))
    return frozenset(enums)


SCHEMA_ENUMS = _collect_enums()


def _derive(role, graph, *, allowlist=None, write=None, enums=SCHEMA_ENUMS, corpus="",
            **kw):
    return pp.derive_canary_tokens(
        role, graph,
        READ_SCOPES[role] if allowlist is None else allowlist,
        WRITE_ALLOWLIST if write is None else write,
        schema_enums=enums, corpus=corpus, **kw)


class DerivationSubsetTests(unittest.TestCase):
    def test_six_roles_derived_is_subset_of_hidden_markers_and_deterministic(self):
        for role in sorted(READ_SCOPES):
            with self.subTest(role=role):
                scope = pp.project_role_scope(role, SAMPLE_GRAPH, READ_SCOPES[role])
                first = _derive(role, SAMPLE_GRAPH)
                second = _derive(role, SAMPLE_GRAPH)
                self.assertEqual(first, second, "同输入两次必须相等")
                self.assertIsInstance(first, tuple)
                self.assertEqual(list(first), sorted(first))
                self.assertTrue(set(first) <= set(scope["hidden_markers"]),
                                f"{role}: derived 必须是 hidden_markers 的子集")

    def test_project_role_scope_return_shape_is_unchanged(self):
        """AC-R9-4：`project_role_scope` 返回值形状与键集不变（不加来源字段）。"""
        scope = pp.project_role_scope("specifier", SAMPLE_GRAPH, READ_SCOPES["specifier"])
        self.assertEqual({"k2", "visible_targets", "hidden_markers"}, set(scope))

    def test_specifier_sample_graph_derived_is_nonempty(self):
        tokens = _derive("specifier", SAMPLE_GRAPH)
        self.assertTrue(tokens)
        for banned in ("stated", "support", "N-001"):
            self.assertNotIn(banned, tokens)

    def test_same_text_value_excluded_by_source_not_globally(self):
        """同名文本对：可写来源与不可写隐藏来源共用同一文本 ⇒ 仍入选（不按值全局排除）。"""
        shared = "SHARED_TOKEN_TEXT_LONG"
        graph = {"nodes": [
            # specifier 写 NEED（节点类型可写）⇒ 这一来源排除
            {"id": "N-001", "type": "NEED", "statement": shared},
            {"id": "N-002", "type": "NEED", "statement": "ONLY_WRITABLE_SOURCE_TOKEN"},
            # DRIVER 非 specifier 可写 ⇒ 同文本仍入选
            {"id": "D-001", "type": "DRIVER", "statement": shared},
        ]}
        tokens = _derive("specifier", graph, allowlist=[])
        self.assertIn(shared, tokens)
        self.assertNotIn("ONLY_WRITABLE_SOURCE_TOKEN", tokens)

    def test_write_set_excludes_field_source_with_list_index_wildcard(self):
        """写集字段来源排除：`CHOICE.options[].consequence`（driver）按路径前缀匹配。"""
        graph = {"nodes": [
            {"id": "C-001", "type": "CHOICE", "status": "pending", "options": [
                {"option_id": "a",
                 "label": "LABEL_KEPT_FOR_DRIVER_LONG",
                 "difference": "DIFFERENCE_KEPT_FOR_DRIVER_LONG",
                 "consequence": "CONSEQUENCE_EXCLUDED_BY_DRIVER_LONG"},
            ]},
        ]}
        tokens = _derive("driver", graph)
        self.assertNotIn("CONSEQUENCE_EXCLUDED_BY_DRIVER_LONG", tokens)
        self.assertIn("DIFFERENCE_KEPT_FOR_DRIVER_LONG", tokens)

    def test_write_set_wildcard_matches_nested_list_field(self):
        """字段规格 `CHOICE.options[].impact[]`：嵌套列表下的叶子同属该来源。"""
        graph = {"nodes": [
            {"id": "C-001", "type": "CHOICE", "status": "pending", "options": [
                {"option_id": "a",
                 "label": "LABEL_KEPT_BY_CUSTOM_WRITE_LONG",
                 "consequence": "CONSEQUENCE_KEPT_BY_CUSTOM_WRITE_LONG",
                 "impact": [{"req_id": "R-001", "effect": "support",
                             "why": "IMPACT_WHY_EXCLUDED_BY_WILDCARD_LONG"}]},
            ]},
        ]}
        custom = {"roles": {"driver": {
            "node_types": [],
            "fields": ["CHOICE.options[].impact[]"],
        }}}
        tokens = _derive("driver", graph, write=custom)
        self.assertNotIn("IMPACT_WHY_EXCLUDED_BY_WILDCARD_LONG", tokens)
        self.assertIn("CONSEQUENCE_KEPT_BY_CUSTOM_WRITE_LONG", tokens)
        self.assertIn("LABEL_KEPT_BY_CUSTOM_WRITE_LONG", tokens)
        # `[]` 只匹配 int 列表下标（键名不是 int）
        _, pattern = pp._parse_field_spec("CHOICE.options[].impact[]")
        self.assertTrue(pp._path_matches(
            ("options", 0, "impact", 1, "why"), pattern))
        self.assertFalse(pp._path_matches(
            ("options", "x", "impact", 1, "why"), pattern))

    def test_conditional_grant_with_writer_role_counts_kernel_grant_does_not(self):
        node_types, specs = pp._write_specs_for_role(WRITE_ALLOWLIST, "evaluator")
        self.assertTrue(pp._source_writable("CHOICE", ("beneficiary",), node_types, specs))

        arch_types, arch_specs = pp._write_specs_for_role(WRITE_ALLOWLIST, "architect")
        # `default_if_silent` 只在 writer=kernel 的条件授权里 ⇒ 不计入 architect 写集
        self.assertFalse(
            pp._source_writable("CHOICE", ("default_if_silent",), arch_types, arch_specs))

    def test_kernel_only_fields_are_not_excluded(self):
        """`kernel_only_fields` 不排除：内核可写 ≠ 角色可写（角色复述仍属越权）。"""
        graph = {"nodes": [
            {"id": "C-001", "type": "CHOICE", "status": "pending", "chosen": "x",
             "info_snapshot_hash": "KERNEL_ONLY_HASH_VALUE_LONG"},
        ]}
        tokens = _derive("driver", graph)
        self.assertIn("KERNEL_ONLY_HASH_VALUE_LONG", tokens)


class EligibilityRuleTests(unittest.TestCase):
    def test_id_pattern_matches_schema_truth(self):
        common = json.loads((SCHEMA_DIR / "common.schema.json").read_text(encoding="utf-8"))
        self.assertEqual(pp._CANARY_ID_PATTERN, common["$defs"]["id"]["pattern"])

    def test_public_id_pattern_and_nonstandard_ids(self):
        for public in ("ADR-001", "DSN-999", "EXT-001", "N-001", "V-004", "F-001"):
            self.assertIsNotNone(pp._CANARY_ID_RE.match(public), public)
        for nonstandard in ("N-1000", "OPTION-9", "N-001-x", "n-001"):
            self.assertIsNone(pp._CANARY_ID_RE.match(nonstandard), nonstandard)

        long_nonstandard_id = "N-1000-EXTENDED-ID"
        graph = {"nodes": [
            {"id": "N-001", "type": "NEED", "statement": "short"},
            {"id": "N-1000", "type": "NEED", "statement": "short"},
            {"id": long_nonstandard_id, "type": "NEED", "statement": "short"},
        ]}
        # auditor：空读集、无写集 ⇒ 全部隐藏
        tokens = _derive("auditor", graph)
        self.assertIn(long_nonstandard_id, tokens)
        self.assertNotIn("N-001", tokens)      # 公开 id 模式
        self.assertNotIn("N-1000", tokens)     # 长度 6 < 12

    def test_schema_enum_values_are_excluded(self):
        self.assertIn("stated", SCHEMA_ENUMS)
        self.assertIn("constraint_break", SCHEMA_ENUMS)   # len 16 >= 12
        self.assertIn("proxy_stated", SCHEMA_ENUMS)       # len 12 == 门槛
        graph = {"nodes": [
            {"id": "REQ-001", "type": "REQ",
             "text": "constraint_break proxy_stated"},
        ]}
        tokens = _derive("auditor", graph)
        self.assertIn("constraint_break proxy_stated", tokens)
        # 单独作为隐藏值出现时，枚举取值被排除（即使长度 ≥ 12）
        single = {"nodes": [
            {"id": "REQ-001", "type": "REQ", "text": "constraint_break"},
        ]}
        self.assertNotIn("constraint_break", _derive("auditor", single))
        single12 = {"nodes": [
            {"id": "REQ-001", "type": "REQ", "text": "proxy_stated"},
        ]}
        self.assertNotIn("proxy_stated", _derive("auditor", single12))
        # 入参的 schema_enums 是唯一判据来源（不依赖硬编码枚举）
        self.assertNotIn("CUSTOM_ENUM_VALUE_LONG", _derive(
            "auditor", {"nodes": [{"id": "REQ-001", "type": "REQ",
                                   "text": "CUSTOM_ENUM_VALUE_LONG"}]},
            enums=frozenset({"CUSTOM_ENUM_VALUE_LONG"})))

    def test_length_boundary_11_12_and_min_len_lock(self):
        graph = {"nodes": [
            {"id": "REQ-001", "type": "REQ", "text": "A" * 11},
            {"id": "REQ-002", "type": "REQ", "text": "B" * 12},
        ]}
        tokens = _derive("auditor", graph)
        self.assertNotIn("A" * 11, tokens)
        self.assertIn("B" * 12, tokens)
        # 门槛为模块常量，只许上调、不得下调（锁定）
        self.assertGreaterEqual(pp._CANARY_MIN_LEN, 12)
        params = inspect.signature(pp.derive_canary_tokens).parameters
        self.assertEqual(params["min_len"].default, pp._CANARY_MIN_LEN)
        with self.assertRaises(ValueError):
            _derive("auditor", graph, min_len=11)
        # 上调合法（只许上调）
        raised = _derive("auditor", graph, min_len=pp._CANARY_MIN_LEN + 1)
        self.assertEqual((), raised)

    def test_corpus_collision_is_substring_case_sensitive_one_direction(self):
        token = "COLLISION_TOKEN_ABC"
        graph = {"nodes": [{"id": "REQ-001", "type": "REQ", "text": token}]}
        self.assertIn(token, _derive("auditor", graph))
        self.assertNotIn(token, _derive("auditor", graph, corpus="x " + token + " y"))
        self.assertNotIn(token, _derive("auditor", graph, corpus=token))
        # 大小写敏感（与 detect_forbidden 一致）
        self.assertIn(token, _derive("auditor", graph, corpus=token.lower()))
        # 判定方向固定 `token in corpus`：corpus 是 token 的前缀子串 ⇒ 不剔除
        self.assertIn(token, _derive("auditor", graph, corpus="COLLISION_TOKEN"))


if __name__ == "__main__":
    unittest.main()
