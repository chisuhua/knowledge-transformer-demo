"""design-doc-projection：生成文档投影器 + 漂移检测的可执行判据。

依据：`openspec/changes/design-doc-projection/design.md`（D1–D7 落点）。

⚠️ **测试一律写临时根** —— 不得写仓库 `docs/generated/`（AC2/AC8）。
⚠️ **不复制既有判定**：哈希走 `project.h`、图校验走 `validate.validate`、
   events 解析走 `snapshot.parse_events_truncated`。

用法：``python3 -m unittest discover -s workflow-transformer/design/tests -p "test_doc_projection.py" -v``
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
ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(DESIGN))

import doc_projection as dp  # noqa: E402
import project as project_mod  # noqa: E402  （哈希真源 `project.h`）

SAMPLE_GRAPH = DESIGN / "sample" / "graph.json"
CLI = DESIGN / "doc_projection.py"


def sha8(text):
    """`project_key` 的哈希段真值（与 `project.h` 同源算法，独立复算）。"""
    import hashlib
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:8]


def load_sample_graph():
    return json.loads(SAMPLE_GRAPH.read_text(encoding="utf-8"))


def make_artifacts(graph, adrs=None, out_dir=None, *, graph_hash=None,
                   adr_inputs_hash=None, arch_inputs_hash=None, arch=None,
                   omit=()):
    """在临时根合成一份 artifacts 目录（内容寻址链自洽）。

    ⚠️ `adrs` 由测试给出（可含多个 / proposed / superseded / 非法 id）⇒
    交付集与编号场景**不依赖造图**（见 design.md §9 测试夹具策略）。
    ⚠️ 写入 `decision-matrix.json` / `design.json` ⇒ `inputs[]` 链可解析
    （真实 artifacts 的链形态，见 `sample/artifacts/`）。
    """
    out_dir = pathlib.Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    if adrs is None:
        adrs = [{"id": "ADR-001", "status": "accepted", "context": "背景",
                 "decision": "决策", "alternatives": [], "consequences": {}}]
    real_hash = project_mod.h(graph)
    gh = graph_hash if graph_hash is not None else real_hash
    dm = {"id": "DM-001", "type": "DecisionMatrix"}
    dsn = {"id": "DSN-001", "type": "Design"}
    if arch is None:
        arch = {
            "id": "ARCH-001", "type": "ArchDoc",
            "inputs": [{"artifact_id": "DSN-001",
                        "hash": arch_inputs_hash if arch_inputs_hash is not None
                        else project_mod.h(dsn)}],
            "validation": {"passed": True, "graph_hash": gh},
            "views": ["context"], "elements": [], "interfaces": [], "scenarios": [],
            "graph_hash": gh,
        }
    adr = {
        "id": "ADR-SET-001", "type": "ADR",
        "inputs": [{"artifact_id": "DM-001",
                    "hash": adr_inputs_hash if adr_inputs_hash is not None
                    else project_mod.h(dm)}],
        "validation": {"passed": True, "graph_hash": real_hash},
        "adrs": adrs,
    }
    payloads = {
        "arch-doc.json": arch,
        "adr.json": adr,
        "decision-matrix.json": dm,
        "design.json": dsn,
    }
    for name, obj in payloads.items():
        if name in omit:
            continue
        (out_dir / name).write_text(
            json.dumps(obj, ensure_ascii=False, sort_keys=True), encoding="utf-8")
    return out_dir


# ══════════════════════════════════════════════════════════════════════
# Task 1 · 落点解析与禁写路径预检
# ══════════════════════════════════════════════════════════════════════


class ProjectKeyTest(unittest.TestCase):
    """D2：`project_key = <slug>-<sha256(project)[:8]>`。"""

    def test_slug_keeps_lowercase_ascii_runs(self):
        self.assertEqual("my-note-app-" + sha8("My Note App"),
                         dp.project_key("My Note App"))

    def test_chinese_project_keeps_original_as_slug(self):
        p = "个人离线笔记工具"
        self.assertEqual(p + "-" + sha8(p), dp.project_key(p))

    def test_hash_is_raw_utf8_without_normalization(self):
        """哈希输入 = 原始 UTF-8 字节，**不做 Unicode 规范化**。"""
        import unicodedata
        p = "café"
        nfd = unicodedata.normalize("NFD", p)
        self.assertNotEqual(p, nfd)
        self.assertNotEqual(dp.project_key(p), dp.project_key(nfd))
        self.assertTrue(dp.project_key(p).endswith(sha8(p)))

    def test_empty_or_blank_project_is_missing(self):
        for bad in ("", "   ", "\t"):
            with self.assertRaises(project_mod.ProjectionError) as ctx:
                dp.project_key(bad)
            self.assertEqual("MISSING_PROJECT", ctx.exception.code)

    def test_control_characters_are_invalid(self):
        for bad in ("a\nb", "a\x00b", "a\tb\r\n"):
            with self.assertRaises(project_mod.ProjectionError) as ctx:
                dp.project_key(bad)
            self.assertEqual("INVALID_PROJECT", ctx.exception.code)

    def test_separator_is_not_a_path_separator(self):
        """`/` 是 slug **分段符** ⇒ 切段后以 `-` 连接（不进 slug 的路径语义）。"""
        self.assertEqual("a-b-" + sha8("a/b"), dp.project_key("a/b"))

    def test_fallback_slug_with_path_separator_is_invalid(self):
        """slug 回落原文时，原文含路径分隔符 ⇒ INVALID_PROJECT。"""
        for bad in ("/", "\\", "..", "..."):
            with self.assertRaises(project_mod.ProjectionError) as ctx:
                dp.project_key(bad)
            self.assertEqual("INVALID_PROJECT", ctx.exception.code)


class CategoryTest(unittest.TestCase):
    """D2：`category` 形态与保留名。"""

    def test_default_and_valid(self):
        self.assertEqual("design", dp.validate_category("design"))
        self.assertEqual("a_b-c1", dp.validate_category("a_b-c1"))

    def test_reserved_names_are_invalid(self):
        for bad in ("adr", "architecture"):
            with self.assertRaises(project_mod.ProjectionError) as ctx:
                dp.validate_category(bad)
            self.assertEqual("INVALID_CATEGORY", ctx.exception.code)

    def test_malformed_is_invalid(self):
        for bad in ("Design", "1design", "", "de sign", "design/x", "设计"):
            with self.assertRaises(project_mod.ProjectionError) as ctx:
                dp.validate_category(bad)
            self.assertEqual("INVALID_CATEGORY", ctx.exception.code)


class AdrNumberTest(unittest.TestCase):
    """D2：`<nnn>` 逐字等于 `ADR.id` 的 3 位。"""

    def test_valid(self):
        self.assertEqual("001", dp.adr_number("ADR-001"))
        self.assertEqual("000", dp.adr_number("ADR-000"))
        self.assertEqual("999", dp.adr_number("ADR-999"))

    def test_malformed_is_invalid(self):
        for bad in ("adr-001", "ADR-1", "ADR-1000", "ADR-01", "ADR-001x", "ADR_001", ""):
            with self.assertRaises(project_mod.ProjectionError) as ctx:
                dp.adr_number(bad)
            self.assertEqual("INVALID_ADR_ID", ctx.exception.code)


class ForbiddenPathTest(unittest.TestCase):
    """D2：最终解析目标路径的禁写预检。"""

    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp(prefix="dp-path-"))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.repo = self.tmp / "repo"
        for d in ("docs/adr", "docs/architecture", "docs/generated",
                  "workflow-transformer/design"):
            (self.repo / d).mkdir(parents=True, exist_ok=True)

    def _forbidden(self, target, out_dir):
        with self.assertRaises(project_mod.ProjectionError) as ctx:
            dp.assert_not_forbidden(pathlib.Path(target), self.repo,
                                    pathlib.Path(out_dir))
        return ctx.exception.code

    def test_governance_dirs_are_forbidden(self):
        out = self.repo / "docs" / "generated"
        for bad in (self.repo / "docs/adr",
                    self.repo / "docs/adr/ADR-design-001.md",
                    self.repo / "docs/architecture",
                    self.repo / "docs/architecture/x.md",
                    self.repo / "workflow-transformer",
                    self.repo / "workflow-transformer/design/x.py"):
            self.assertEqual("OUTPUT_PATH_FORBIDDEN",
                             self._forbidden(bad, out), bad)

    def test_dotdot_escape_is_forbidden(self):
        out = self.repo / "docs" / "generated"
        self.assertEqual("OUTPUT_PATH_FORBIDDEN",
                         self._forbidden(self.repo / "docs/../docs/adr", out))

    def test_symlink_into_governance_dir_is_forbidden(self):
        out = self.repo / "docs" / "generated"
        link = self.repo / "link-to-adr"
        os.symlink(self.repo / "docs/adr", link)
        self.assertEqual("OUTPUT_PATH_FORBIDDEN",
                         self._forbidden(link / "ADR-001.md", out))

    def test_generated_root_is_allowed(self):
        out = self.repo / "docs" / "generated"
        target = out / "key" / "design" / "architecture.md"
        dp.assert_not_forbidden(target, self.repo, out)  # 不抛 = 允许

    def test_outside_repo_temp_root_is_allowed(self):
        out = self.tmp / "outside"
        out.mkdir()
        dp.assert_not_forbidden(out / "k" / "design" / "architecture.md",
                                self.repo, out)  # 不抛 = 允许


# ══════════════════════════════════════════════════════════════════════
# Task 2 · 投影前校验（fail-closed）
# ══════════════════════════════════════════════════════════════════════


class PreflightValidationTest(unittest.TestCase):
    """D4：图校验 + artifacts 一致性，任一失败 ⇒ 对应错误码（零写出）。"""

    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp(prefix="dp-pre-"))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.graph = load_sample_graph()

    def _inputs(self, artifacts_dir):
        return [{"graph": self.graph, "artifacts_dir": artifacts_dir}]

    def _assert_code(self, code, inputs):
        with self.assertRaises(project_mod.ProjectionError) as ctx:
            dp.validate_inputs(inputs)
        self.assertEqual(code, ctx.exception.code)
        self.assertIsInstance(ctx.exception.to_dict()["affected"], list)

    def test_real_artifacts_pass(self):
        """正例：仓库真实 artifacts 目录一致 ⇒ 通过。"""
        real = DESIGN / "sample" / "artifacts"
        dp.validate_inputs(self._inputs(real))

    def test_synthetic_consistent_artifacts_pass(self):
        arts = make_artifacts(self.graph, out_dir=self.tmp / "a1")
        dp.validate_inputs(self._inputs(arts))

    def test_missing_artifacts_dir(self):
        self._assert_code("ARTIFACTS_MISSING", self._inputs(self.tmp / "nope"))

    def test_missing_arch_doc_file(self):
        arts = make_artifacts(self.graph, out_dir=self.tmp / "a2", omit=("arch-doc.json",))
        self._assert_code("ARTIFACTS_MISSING", self._inputs(arts))

    def test_missing_adr_file(self):
        arts = make_artifacts(self.graph, out_dir=self.tmp / "a3", omit=("adr.json",))
        self._assert_code("ARTIFACTS_MISSING", self._inputs(arts))

    def test_stale_graph_hash(self):
        arts = make_artifacts(self.graph, out_dir=self.tmp / "a4", graph_hash="sha256:deadbeefdeadbeef")
        self._assert_code("ARTIFACTS_STALE", self._inputs(arts))

    def test_stale_adr_input_chain(self):
        arts = make_artifacts(self.graph, out_dir=self.tmp / "a5", adr_inputs_hash="sha256:0000000000000000")
        self._assert_code("ARTIFACTS_STALE", self._inputs(arts))

    def test_stale_arch_input_chain(self):
        arts = make_artifacts(self.graph, out_dir=self.tmp / "a6", arch_inputs_hash="sha256:0000000000000000")
        self._assert_code("ARTIFACTS_STALE", self._inputs(arts))

    def test_broken_input_chain_target_missing(self):
        """链目标 artifact 不存在 ⇒ 陈旧（链断）。"""
        arts = make_artifacts(self.graph, out_dir=self.tmp / "a7", omit=("design.json",))
        self._assert_code("ARTIFACTS_STALE", self._inputs(arts))

    def test_invalid_graph(self):
        arts = make_artifacts(self.graph, out_dir=self.tmp / "a8")
        bad = {"nodes": [], "edges": []}  # 缺 schema 必填项
        self._assert_code("GRAPH_INVALID", [{"graph": bad, "artifacts_dir": arts}])


# ══════════════════════════════════════════════════════════════════════
# Task 3 · 交付集过滤（过 G2）
# ══════════════════════════════════════════════════════════════════════


def write_events(path, rows):
    path = pathlib.Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows),
                    encoding="utf-8")
    return path


G2_APPROVE = {"ts": "1970-01-01T00:00:05Z", "event": "gate_decision",
              "run_id": "run-1", "gate": "G2", "decision": "approve",
              "by": "user", "rev": 1, "g2_rev": 1}


class G2ScopeTest(unittest.TestCase):
    """D3：过 G2 证据由调用方显式给出；未给 ⇒ fail-closed。"""

    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp(prefix="dp-g2-"))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)

    def test_no_evidence_is_missing(self):
        with self.assertRaises(project_mod.ProjectionError) as ctx:
            dp.resolve_g2_scope()
        self.assertEqual("MISSING_G2_EVIDENCE", ctx.exception.code)

    def test_events_with_g2_approve_is_graph_level(self):
        path = write_events(self.tmp / "events.jsonl", [G2_APPROVE])
        self.assertEqual(("all", None), dp.resolve_g2_scope(events=path))

    def test_events_without_g2_decision_is_not_approved(self):
        path = write_events(self.tmp / "e2.jsonl", [
            {"event": "patch_applied", "run_id": "run-1"}])
        self.assertEqual(("none", None), dp.resolve_g2_scope(events=path))

    def test_events_with_rejected_decision_is_not_approved(self):
        path = write_events(self.tmp / "e3.jsonl", [
            dict(G2_APPROVE, decision="reject")])
        self.assertEqual(("none", None), dp.resolve_g2_scope(events=path))

    def test_corrupt_events_is_rejected(self):
        path = self.tmp / "bad.jsonl"
        path.write_text("{not json}\n{}\n", encoding="utf-8")
        with self.assertRaises(project_mod.ProjectionError) as ctx:
            dp.resolve_g2_scope(events=path)
        self.assertEqual("EVENTS_CORRUPT", ctx.exception.code)

    def test_explicit_g2_passed_ids(self):
        self.assertEqual(("ids", {"ADR-001", "ADR-002"}),
                         dp.resolve_g2_scope(g2_passed="ADR-001,ADR-002"))

    def test_events_and_g2_passed_are_exclusive(self):
        path = write_events(self.tmp / "e4.jsonl", [G2_APPROVE])
        with self.assertRaises(project_mod.ProjectionError) as ctx:
            dp.resolve_g2_scope(events=path, g2_passed="ADR-001")
        self.assertEqual("USAGE_ERROR", ctx.exception.code)


class DeliverySetTest(unittest.TestCase):
    """D3：交付集 = `status != proposed` ∩ 过 G2。"""

    def _adr(self, entries):
        return {"adrs": entries}

    def test_proposed_is_excluded(self):
        entries = [{"id": "ADR-001", "status": "proposed"},
                   {"id": "ADR-002", "status": "accepted"}]
        out = dp.delivery_set(self._adr(entries), ("all", None))
        self.assertEqual(["ADR-002"], [e["id"] for e in out])

    def test_superseded_is_included(self):
        entries = [{"id": "ADR-001", "status": "superseded"}]
        out = dp.delivery_set(self._adr(entries), ("all", None))
        self.assertEqual(["ADR-001"], [e["id"] for e in out])

    def test_ids_scope_filters(self):
        entries = [{"id": "ADR-001", "status": "accepted"},
                   {"id": "ADR-002", "status": "accepted"}]
        out = dp.delivery_set(self._adr(entries), ("ids", {"ADR-002"}))
        self.assertEqual(["ADR-002"], [e["id"] for e in out])

    def test_ids_scope_miss_yields_empty(self):
        entries = [{"id": "ADR-001", "status": "accepted"}]
        self.assertEqual([], dp.delivery_set(self._adr(entries), ("ids", {"ADR-999"})))

    def test_not_approved_scope_yields_empty(self):
        entries = [{"id": "ADR-001", "status": "accepted"}]
        self.assertEqual([], dp.delivery_set(self._adr(entries), ("none", None)))

    def test_empty_and_all_proposed_yield_empty(self):
        self.assertEqual([], dp.delivery_set(self._adr([]), ("all", None)))
        all_proposed = [{"id": "ADR-001", "status": "proposed"}]
        self.assertEqual([], dp.delivery_set(self._adr(all_proposed), ("all", None)))

    def test_sorted_by_id(self):
        entries = [{"id": "ADR-010", "status": "accepted"},
                   {"id": "ADR-002", "status": "accepted"}]
        out = dp.delivery_set(self._adr(entries), ("all", None))
        self.assertEqual(["ADR-002", "ADR-010"], [e["id"] for e in out])


# ══════════════════════════════════════════════════════════════════════
# Task 4 · 文档渲染（frontmatter + 正文最小段 + 确定性）
# ══════════════════════════════════════════════════════════════════════


def parse_frontmatter(text):
    """结构化解析 frontmatter（**不做**朴素 grep 断言）。"""
    lines = text.split("\n")
    if not lines or lines[0].strip() != "---":
        raise AssertionError("缺少 frontmatter 起始行 ---")
    end = None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            end = i
            break
    if end is None:
        raise AssertionError("frontmatter 未闭合")
    meta = {}
    order = []
    for line in lines[1:end]:
        if not line.strip():
            continue
        key, _, raw = line.partition(":")
        key = key.strip()
        meta[key] = json.loads(raw.strip())
        order.append(key)
    return meta, order, "\n".join(lines[end + 1:])


def sections(body):
    """正文二级标题列表。"""
    return [line[3:].strip() for line in body.split("\n") if line.startswith("## ")]


class RenderTest(unittest.TestCase):
    """D5：frontmatter + 正文最小段契约。"""

    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp(prefix="dp-render-"))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.repo = self.tmp / "repo"
        self.repo.mkdir()
        self.out = self.tmp / "out"
        self.graph = load_sample_graph()
        self.arch = {
            "id": "ARCH-001", "type": "ArchDoc",
            # 链哈希须与 helper 写入的 design.json 一致（见 `make_artifacts`）
            "inputs": [{"artifact_id": "DSN-001",
                        "hash": project_mod.h({"id": "DSN-001", "type": "Design"})}],
            "validation": {"passed": True, "graph_hash": project_mod.h(self.graph)},
            "views": ["context", "container"],
            "elements": [
                {"id": "E-002", "name": "b", "kind": "container",
                 "responsibility": "职责B", "source_reqs": ["R-002"], "justified_by": ["DSN-001"]},
                {"id": "E-001", "name": "a", "kind": "container",
                 "responsibility": "职责A", "source_reqs": ["R-001"], "justified_by": ["DSN-001"]},
            ],
            "interfaces": [{"id": "E-005", "provider": "E-003", "consumer": "E-006",
                            "contract": {"direction": "in-process", "payload_ref": "E-001",
                                         "errors": []}}],
            "scenarios": [{"id": "S-001", "trigger": "触发",
                           "steps": [{"from": "user", "to": "capture-ui", "action": "记录"}],
                           "drivers_covered": ["D-001"]}],
            "graph_hash": project_mod.h(self.graph),
        }
        self.adr_entries = [
            {"id": "ADR-001", "status": "accepted", "context": "背景文本",
             "decision": "决策文本", "approved_by": "human",
             "alternatives": [{"option_id": "O-002", "rejected_reason": "否决理由"}],
             "consequences": {"positive": ["正面"], "negative": ["负面"],
                              "tensions_resolved": ["T-001"]}},
        ]
        self.arts = make_artifacts(self.graph, adrs=self.adr_entries,
                                   out_dir=self.tmp / "arts", arch=self.arch)

    def _render(self, **kw):
        params = dict(output_root=self.out, category="design", g2_passed="ADR-001",
                      repo_root=self.repo)
        params.update(kw)
        return dp.render_documents([{"graph": self.graph, "artifacts_dir": self.arts}], **params)

    def _doc(self, result, kind="architecture"):
        for doc in result["documents"]:
            if doc["kind"] == kind:
                return doc
        raise AssertionError("未找到 kind=%s 的文档" % kind)

    def test_layout_matches_adr007(self):
        result = self._render()
        paths = sorted(d["abs_path"] for d in result["documents"])
        key = dp.project_key(self.graph["project"])
        base = (self.out / key / "design").resolve()
        self.assertEqual([
            str(base / "adr" / "ADR-design-001.md"),
            str(base / "architecture.md"),
        ], paths)

    def test_frontmatter_keys_order_and_values(self):
        result = self._render()
        meta, order, _ = parse_frontmatter(self._doc(result)["content"])
        self.assertEqual(["source", "project", "category", "graph_hash"], order)
        self.assertEqual("design-doc-projection", meta["source"])
        self.assertEqual(self.graph["project"], meta["project"])
        self.assertEqual("design", meta["category"])
        self.assertEqual(project_mod.h(self.graph), meta["graph_hash"])

    def test_adr_frontmatter_has_adr_id(self):
        result = self._render()
        meta, order, _ = parse_frontmatter(self._doc(result, "adr")["content"])
        self.assertEqual(["source", "project", "category", "graph_hash", "adr_id"], order)
        self.assertEqual("ADR-001", meta["adr_id"])

    def test_no_created_at_or_clock_fields(self):
        result = self._render()
        for doc in result["documents"]:
            self.assertNotIn("created_at", doc["content"])
            meta, _, body = parse_frontmatter(doc["content"])
            self.assertNotIn("created_at", meta)
            self.assertNotIn("PROJECT_CLOCK", body)

    def test_architecture_minimum_sections(self):
        result = self._render()
        body = parse_frontmatter(self._doc(result)["content"])[2]
        self.assertEqual(["视图", "元素", "接口", "场景"], sections(body))

    def test_adr_minimum_sections(self):
        result = self._render()
        body = parse_frontmatter(self._doc(result, "adr")["content"])[2]
        self.assertEqual(["背景", "决策", "后果", "替代方案"], sections(body))

    def test_empty_collections_keep_section_headers(self):
        empty_arch = dict(self.arch, views=[], elements=[], interfaces=[], scenarios=[])
        arts = make_artifacts(self.graph, adrs=self.adr_entries,
                              out_dir=self.tmp / "arts-empty", arch=empty_arch)
        result = dp.render_documents(
            [{"graph": self.graph, "artifacts_dir": arts}],
            output_root=self.out, category="design", g2_passed="ADR-001", repo_root=self.repo)
        body = parse_frontmatter(self._doc(result)["content"])[2]
        self.assertEqual(["视图", "元素", "接口", "场景"], sections(body))
        self.assertIn("（无）", body)

    def test_content_comes_from_artifacts(self):
        """内容保真：元素 / 接口集合 == `arch-doc` artifact（结构断言）。"""
        result = self._render()
        body = parse_frontmatter(self._doc(result)["content"])[2]
        for element in self.arch["elements"]:
            self.assertIn(element["id"], body)
            self.assertIn(element["responsibility"], body)
        self.assertIn(self.arch["interfaces"][0]["id"], body)

    def test_adr_body_comes_from_adr_artifact(self):
        result = self._render()
        body = parse_frontmatter(self._doc(result, "adr")["content"])[2]
        entry = self.adr_entries[0]
        self.assertIn(entry["context"], body)
        self.assertIn(entry["decision"], body)
        self.assertIn(entry["alternatives"][0]["rejected_reason"], body)

    def test_elements_sorted_by_id(self):
        result = self._render()
        body = parse_frontmatter(self._doc(result)["content"])[2]
        self.assertLess(body.index("E-001"), body.index("E-002"))

    def test_default_output_root_is_repo_relative(self):
        """AC1/AC2：默认根 = `<repo_root>/docs/generated/`（**计算**可单测，不写仓库）。"""
        resolved = dp.resolve_output_root(None, self.repo)
        self.assertEqual(str((self.repo / "docs" / "generated").resolve()), str(resolved))

    def test_relative_output_root_is_repo_relative(self):
        resolved = dp.resolve_output_root("out/x", self.repo)
        self.assertEqual(str((self.repo / "out" / "x").resolve()), str(resolved))

    def test_governance_dirs_are_untouched(self):
        """AC2：投影不得触碰 `docs/adr` / `docs/architecture`（前后快照一致）。"""
        def snapshot():
            state = {}
            for base in (ROOT / "docs" / "adr", ROOT / "docs" / "architecture"):
                for path in sorted(base.rglob("*")):
                    if path.is_file():
                        stat = path.stat()
                        state[str(path)] = (stat.st_mtime_ns, stat.st_size)
            return state

        before = snapshot()
        dp.project_documents(
            [{"graph": load_sample_graph(), "artifacts_dir": DESIGN / "sample" / "artifacts"}],
            output_root=self.out, category="design", g2_passed="ADR-001",
            repo_root=self.repo)
        self.assertEqual(before, snapshot())

    def test_repo_default_root_is_not_written(self):
        """AC8：测试不写仓库 `docs/generated/`。"""
        repo_default = ROOT / "docs" / "generated"
        existed = repo_default.exists()
        dp.project_documents(
            [{"graph": load_sample_graph(), "artifacts_dir": DESIGN / "sample" / "artifacts"}],
            output_root=self.out, category="design", g2_passed="ADR-001",
            repo_root=self.repo)
        self.assertEqual(existed, repo_default.exists())

    def test_identical_across_processes_with_different_hash_seed(self):
        """确定性：两个独立进程（不同 `PYTHONHASHSEED`）⇒ 逐字节一致。"""
        script = (
            "import json,sys,pathlib\n"
            "sys.path.insert(0, %r)\n"
            "import doc_projection as dp\n"
            "g=json.loads(pathlib.Path(%r).read_text(encoding='utf-8'))\n"
            "r=dp.render_documents([{'graph':g,'artifacts_dir':pathlib.Path(%r)}],\n"
            "    output_root=%r, category='design', g2_passed='ADR-001', repo_root=%r)\n"
            "sys.stdout.write(''.join(d['content'] for d in r['documents']))\n"
        ) % (str(DESIGN), str(SAMPLE_GRAPH), str(self.arts), str(self.out), str(self.repo))
        outs = []
        for seed in ("0", "12345"):
            env = dict(os.environ, PYTHONHASHSEED=seed)
            proc = subprocess.run([sys.executable, "-c", script], env=env,
                                  capture_output=True, text=True, check=True)
            outs.append(proc.stdout)
        self.assertEqual(outs[0], outs[1])
        self.assertTrue(outs[0].strip())


# ══════════════════════════════════════════════════════════════════════
# Task 5 · 漂移检测（只读）
# ══════════════════════════════════════════════════════════════════════


class DriftTest(unittest.TestCase):
    """D6：`--check-drift` 只读逐字节比对。"""

    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp(prefix="dp-drift-"))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.repo = self.tmp / "repo"
        self.repo.mkdir()
        self.out = self.tmp / "out"
        self.graph = load_sample_graph()
        self.arts = make_artifacts(self.graph, out_dir=self.tmp / "arts")

    def _render(self):
        return dp.render_documents(
            [{"graph": self.graph, "artifacts_dir": self.arts}],
            output_root=self.out, category="design", g2_passed="ADR-001",
            repo_root=self.repo)

    def _check(self):
        return dp.check_drift(
            [{"graph": self.graph, "artifacts_dir": self.arts}],
            output_root=self.out, category="design", g2_passed="ADR-001",
            repo_root=self.repo)

    def _write_all(self):
        result = self._render()
        for doc in result["documents"]:
            path = pathlib.Path(doc["abs_path"])
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(doc["content"], encoding="utf-8")
        return result

    def test_empty_dir_first_check_is_drift(self):
        result = self._check()
        self.assertTrue(result["drift"])
        self.assertEqual(2, len(result["missing"]))

    def test_written_docs_have_no_drift(self):
        self._write_all()
        result = self._check()
        self.assertFalse(result["drift"], result)
        self.assertEqual([], result["missing"])
        self.assertEqual([], result["extra"])
        self.assertEqual([], result["modified"])

    def test_modified_is_detected(self):
        result = self._write_all()
        target = pathlib.Path(result["documents"][0]["abs_path"])
        target.write_text(target.read_text(encoding="utf-8") + "改动\n", encoding="utf-8")
        drift = self._check()
        self.assertTrue(drift["drift"])
        self.assertEqual([str(target.resolve())], drift["modified"])

    def test_missing_is_detected(self):
        result = self._write_all()
        target = pathlib.Path(result["documents"][0]["abs_path"])
        target.unlink()
        drift = self._check()
        self.assertTrue(drift["drift"])
        self.assertEqual([str(target.resolve())], drift["missing"])

    def test_extra_file_is_detected(self):
        result = self._write_all()
        extra = pathlib.Path(result["documents"][0]["abs_path"]).parent / "extra.md"
        extra.write_text("多余\n", encoding="utf-8")
        drift = self._check()
        self.assertTrue(drift["drift"])
        self.assertEqual([str(extra.resolve())], drift["extra"])

    def test_unrelated_dirs_are_ignored(self):
        self._write_all()
        other = self.out / "other-key" / "design"
        other.mkdir(parents=True, exist_ok=True)
        (other / "architecture.md").write_text("别的项目\n", encoding="utf-8")
        sibling = self.out / "sibling"
        sibling.mkdir(parents=True, exist_ok=True)
        (sibling / "x.md").write_text("无关\n", encoding="utf-8")
        drift = self._check()
        self.assertFalse(drift["drift"], drift)
        self.assertEqual([], drift["extra"])

    def test_unmarked_file_is_conflict(self):
        result = self._render()
        target = pathlib.Path(result["documents"][0]["abs_path"])
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("手写的文档\n", encoding="utf-8")
        with self.assertRaises(project_mod.ProjectionError) as ctx:
            self._check()
        self.assertEqual("OUTPUT_CONFLICT", ctx.exception.code)

    def test_identity_mismatch_is_conflict(self):
        result = self._render()
        target = pathlib.Path(result["documents"][0]["abs_path"])
        target.parent.mkdir(parents=True, exist_ok=True)
        content = result["documents"][0]["content"].replace(
            dp.project_key(self.graph["project"]) and "design", "design")
        # 改 frontmatter 的 project 值 ⇒ 身份不符
        lines = content.split("\n")
        for i, line in enumerate(lines):
            if line.startswith("project:"):
                lines[i] = 'project: "别的项目"'
        target.write_text("\n".join(lines), encoding="utf-8")
        with self.assertRaises(project_mod.ProjectionError) as ctx:
            self._check()
        self.assertEqual("OUTPUT_CONFLICT", ctx.exception.code)

    def test_check_drift_does_not_write(self):
        result = self._write_all()
        before = {}
        for doc in result["documents"]:
            path = pathlib.Path(doc["abs_path"])
            stat = path.stat()
            before[doc["abs_path"]] = (path.read_bytes(), stat.st_mtime_ns, stat.st_size)
        self._check()
        for abs_path, (data, mtime, size) in before.items():
            path = pathlib.Path(abs_path)
            stat = path.stat()
            self.assertEqual(data, path.read_bytes())
            self.assertEqual(mtime, stat.st_mtime_ns)
            self.assertEqual(size, stat.st_size)


# ══════════════════════════════════════════════════════════════════════
# Task 6 · 写模式（staging + 原子移入 + 冲突）
# ══════════════════════════════════════════════════════════════════════


class WriteModeTest(unittest.TestCase):
    """D6：`--write` 预检 → staging 写全 → 原子移入；整批零部分写出。"""

    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp(prefix="dp-write-"))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.repo = self.tmp / "repo"
        self.repo.mkdir()
        self.out = self.tmp / "out"
        self.graph = load_sample_graph()
        self.arts = make_artifacts(self.graph, out_dir=self.tmp / "arts")

    def _inputs(self):
        return [{"graph": self.graph, "artifacts_dir": self.arts}]

    def _write(self, **kw):
        params = dict(output_root=self.out, category="design", g2_passed="ADR-001",
                      repo_root=self.repo)
        params.update(kw)
        return dp.project_documents(self._inputs(), **params)

    def _check(self):
        return dp.check_drift(self._inputs(), output_root=self.out, category="design",
                              g2_passed="ADR-001", repo_root=self.repo)

    def _md_files(self):
        if not self.out.exists():
            return []
        return sorted(str(p) for p in self.out.rglob("*.md"))

    def test_write_creates_files_and_is_idempotent(self):
        written = self._write()
        self.assertEqual(2, len(written))
        for path in written:
            self.assertTrue(pathlib.Path(path).is_file())
        drift = self._check()
        self.assertFalse(drift["drift"], drift)

    def test_write_overwrites_manually_edited_doc_with_same_identity(self):
        self._write()
        arch = sorted(self.out.rglob("architecture.md"))[0]
        arch.write_text(arch.read_text(encoding="utf-8") + "手改\n", encoding="utf-8")
        drift = self._check()
        self.assertTrue(drift["drift"])
        self._write()
        drift = self._check()
        self.assertFalse(drift["drift"], drift)

    def test_unmarked_existing_file_is_conflict_and_not_written(self):
        key = dp.project_key(self.graph["project"])
        arch = self.out / key / "design" / "architecture.md"
        arch.parent.mkdir(parents=True, exist_ok=True)
        arch.write_text("手写内容\n", encoding="utf-8")
        with self.assertRaises(project_mod.ProjectionError) as ctx:
            self._write()
        self.assertEqual("OUTPUT_CONFLICT", ctx.exception.code)
        self.assertEqual("手写内容\n", arch.read_text(encoding="utf-8"))
        self.assertEqual([], sorted(str(p) for p in self.out.rglob("ADR-*.md")))

    def test_identity_mismatch_is_conflict_and_not_written(self):
        self._write()
        arch = sorted(self.out.rglob("architecture.md"))[0]
        text = arch.read_text(encoding="utf-8")
        arch.write_text(text.replace('project: "%s"' % self.graph["project"],
                                     'project: "别的项目"'), encoding="utf-8")
        with self.assertRaises(project_mod.ProjectionError) as ctx:
            self._write()
        self.assertEqual("OUTPUT_CONFLICT", ctx.exception.code)

    def test_hash_prefix_collision_between_two_projects_is_conflict(self):
        """批内两个不同原始 `project` 映射到同一 `project_key` ⇒ 整批零写出。

        ⚠ 8 位哈希碰撞不可自然构造 ⇒ 用注入 seam（patch `project_key`）固定 key。
        """
        other_graph = json.loads(json.dumps(self.graph))
        other_graph["project"] = "另一个项目"
        other_arts = make_artifacts(other_graph, out_dir=self.tmp / "arts2")
        with unittest.mock.patch.object(dp, "project_key", return_value="fixed-key-0000"):
            with self.assertRaises(project_mod.ProjectionError) as ctx:
                dp.project_documents(
                    [{"graph": self.graph, "artifacts_dir": self.arts},
                     {"graph": other_graph, "artifacts_dir": other_arts}],
                    output_root=self.out, category="design", g2_passed="ADR-001",
                    repo_root=self.repo)
        self.assertEqual("OUTPUT_CONFLICT", ctx.exception.code)
        self.assertEqual([], self._md_files())

    def test_invalid_second_adr_id_yields_zero_partial_write(self):
        """同批 ≥2 个 ADR，第二个 id 非法 ⇒ 第一个也不落盘（整批零写出）。"""
        arts = make_artifacts(self.graph, adrs=[
            {"id": "ADR-001", "status": "accepted", "context": "c", "decision": "d",
             "alternatives": [], "consequences": {}},
            {"id": "ADR-XX", "status": "accepted", "context": "c", "decision": "d",
             "alternatives": [], "consequences": {}},
        ], out_dir=self.tmp / "arts-bad")
        with self.assertRaises(project_mod.ProjectionError) as ctx:
            dp.project_documents([{"graph": self.graph, "artifacts_dir": arts}],
                                 output_root=self.out, category="design",
                                 g2_passed="ADR-001,ADR-XX", repo_root=self.repo)
        self.assertEqual("INVALID_ADR_ID", ctx.exception.code)
        self.assertEqual([], self._md_files())

    def test_replace_failure_leaves_no_half_written_files(self):
        with unittest.mock.patch.object(dp.os, "replace", side_effect=OSError("boom")):
            with self.assertRaises(OSError):
                self._write()
        self.assertEqual([], self._md_files())


# ══════════════════════════════════════════════════════════════════════
# Task 7 · CLI 与错误契约
# ══════════════════════════════════════════════════════════════════════


class CliTest(unittest.TestCase):
    """D7：CLI 真跑（子进程）⇒ 真退出码 + 真 stderr 信封。"""

    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp(prefix="dp-cli-"))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.graph_dir = self.tmp / "g"
        self.graph_dir.mkdir()
        self.graph = load_sample_graph()
        self.graph_path = self.graph_dir / "graph.json"
        self.graph_path.write_text(json.dumps(self.graph, ensure_ascii=False), encoding="utf-8")
        make_artifacts(self.graph, out_dir=self.graph_dir / "artifacts")
        self.out = self.tmp / "out"

    def _run(self, *args):
        return subprocess.run([sys.executable, str(CLI)] + list(args),
                              cwd=str(ROOT), capture_output=True, text=True)

    def _base(self, *extra):
        return ["--output-root", str(self.out), "--g2-passed", "ADR-001"] + list(extra)

    def _stderr_code(self, proc):
        lines = [line for line in proc.stderr.split("\n") if line.strip()]
        self.assertTrue(lines, "stderr 为空")
        payload = json.loads(lines[0])
        self.assertEqual({"code", "affected"}, set(payload))
        self.assertIsInstance(payload["affected"], list)
        return payload["code"]

    def test_check_drift_on_empty_root_exits_1(self):
        proc = self._run(str(self.graph_path), *self._base())
        self.assertEqual(1, proc.returncode, proc.stderr)
        self.assertIn("MISSING", proc.stdout)

    def test_check_drift_after_write_exits_0(self):
        proc = self._run(str(self.graph_path), *self._base("--write"))
        self.assertEqual(0, proc.returncode, proc.stderr)
        proc = self._run(str(self.graph_path), *self._base())
        self.assertEqual(0, proc.returncode, proc.stdout + proc.stderr)
        self.assertIn("零漂移", proc.stdout)

    def test_default_mode_is_check_drift(self):
        """默认 = `--check-drift`（只读）⇒ 不写盘。"""
        proc = self._run(str(self.graph_path), "--output-root", str(self.out),
                         "--g2-passed", "ADR-001")
        self.assertEqual(1, proc.returncode, proc.stderr)
        self.assertEqual([], sorted(str(p) for p in self.out.rglob("*.md")) if self.out.exists() else [])

    def test_write_and_check_drift_are_exclusive(self):
        proc = self._run(str(self.graph_path), *self._base("--write", "--check-drift"))
        self.assertEqual(2, proc.returncode)
        self.assertEqual("USAGE_ERROR", self._stderr_code(proc))

    def test_events_and_g2_passed_are_exclusive(self):
        events = write_events(self.tmp / "events.jsonl", [G2_APPROVE])
        proc = self._run(str(self.graph_path), "--output-root", str(self.out),
                         "--events", str(events), "--g2-passed", "ADR-001")
        self.assertEqual(2, proc.returncode)
        self.assertEqual("USAGE_ERROR", self._stderr_code(proc))

    def test_missing_graph_argument(self):
        proc = self._run()
        self.assertEqual(2, proc.returncode)
        self.assertEqual("USAGE_ERROR", self._stderr_code(proc))

    def test_unknown_option(self):
        proc = self._run(str(self.graph_path), "--nope")
        self.assertEqual(2, proc.returncode)
        self.assertEqual("USAGE_ERROR", self._stderr_code(proc))

    def test_graph_not_found(self):
        proc = self._run(str(self.tmp / "missing.json"), *self._base())
        self.assertEqual(2, proc.returncode)
        self.assertEqual("GRAPH_INVALID", self._stderr_code(proc))

    def test_missing_g2_evidence(self):
        proc = self._run(str(self.graph_path), "--output-root", str(self.out))
        self.assertEqual(2, proc.returncode)
        self.assertEqual("MISSING_G2_EVIDENCE", self._stderr_code(proc))

    def test_invalid_category(self):
        proc = self._run(str(self.graph_path), "--output-root", str(self.out),
                         "--category", "adr", "--g2-passed", "ADR-001")
        self.assertEqual(2, proc.returncode)
        self.assertEqual("INVALID_CATEGORY", self._stderr_code(proc))

    def test_output_path_forbidden(self):
        """`--output-root` 指向治理目录 ⇒ FORBIDDEN 且零写出。"""
        proc = self._run(str(self.graph_path), "--output-root", "docs/adr",
                         "--g2-passed", "ADR-001")
        self.assertEqual(2, proc.returncode)
        self.assertEqual("OUTPUT_PATH_FORBIDDEN", self._stderr_code(proc))

    def test_artifacts_missing(self):
        shutil.rmtree(self.graph_dir / "artifacts")
        proc = self._run(str(self.graph_path), *self._base())
        self.assertEqual(2, proc.returncode)
        self.assertEqual("ARTIFACTS_MISSING", self._stderr_code(proc))

    def test_artifacts_stale(self):
        path = self.graph_dir / "artifacts" / "arch-doc.json"
        obj = json.loads(path.read_text(encoding="utf-8"))
        obj["validation"]["graph_hash"] = "sha256:deadbeefdeadbeef"
        path.write_text(json.dumps(obj, ensure_ascii=False), encoding="utf-8")
        proc = self._run(str(self.graph_path), *self._base())
        self.assertEqual(2, proc.returncode)
        self.assertEqual("ARTIFACTS_STALE", self._stderr_code(proc))

    def test_graph_invalid(self):
        self.graph_path.write_text(json.dumps({"nodes": [], "edges": []}), encoding="utf-8")
        proc = self._run(str(self.graph_path), *self._base())
        self.assertEqual(2, proc.returncode)
        self.assertEqual("GRAPH_INVALID", self._stderr_code(proc))

    def test_missing_project(self):
        """`project` 为空白（schema 只要求 string）⇒ MISSING_PROJECT。

        ⚠ 改图 ⇒ `graph_hash` 变 ⇒ 必须同步重建 artifacts，否则先命中 ARTIFACTS_STALE。
        """
        bad = json.loads(json.dumps(self.graph))
        bad["project"] = "   "
        self.graph_path.write_text(json.dumps(bad, ensure_ascii=False), encoding="utf-8")
        make_artifacts(bad, out_dir=self.graph_dir / "artifacts")
        proc = self._run(str(self.graph_path), *self._base())
        self.assertEqual(2, proc.returncode)
        self.assertEqual("MISSING_PROJECT", self._stderr_code(proc))

    def test_invalid_project(self):
        bad = json.loads(json.dumps(self.graph))
        bad["project"] = "带\n换行"
        self.graph_path.write_text(json.dumps(bad, ensure_ascii=False), encoding="utf-8")
        make_artifacts(bad, out_dir=self.graph_dir / "artifacts")
        proc = self._run(str(self.graph_path), *self._base())
        self.assertEqual(2, proc.returncode)
        self.assertEqual("INVALID_PROJECT", self._stderr_code(proc))

    def test_invalid_adr_id(self):
        arts = self.graph_dir / "artifacts"
        adr_path = arts / "adr.json"
        obj = json.loads(adr_path.read_text(encoding="utf-8"))
        obj["adrs"] = [{"id": "ADR-XX", "status": "accepted", "context": "c",
                        "decision": "d", "alternatives": [], "consequences": {}}]
        adr_path.write_text(json.dumps(obj, ensure_ascii=False), encoding="utf-8")
        proc = self._run(str(self.graph_path), "--output-root", str(self.out),
                         "--g2-passed", "ADR-XX")
        self.assertEqual(2, proc.returncode)
        self.assertEqual("INVALID_ADR_ID", self._stderr_code(proc))

    def test_output_conflict(self):
        key = dp.project_key(self.graph["project"])
        arch = self.out / key / "design" / "architecture.md"
        arch.parent.mkdir(parents=True, exist_ok=True)
        arch.write_text("手写\n", encoding="utf-8")
        proc = self._run(str(self.graph_path), *self._base("--write"))
        self.assertEqual(2, proc.returncode)
        self.assertEqual("OUTPUT_CONFLICT", self._stderr_code(proc))
        self.assertEqual("手写\n", arch.read_text(encoding="utf-8"))

    def test_no_traceback_on_error(self):
        proc = self._run(str(self.graph_path), "--output-root", str(self.out))
        self.assertNotIn("Traceback", proc.stderr)
        self.assertEqual(1, len([line for line in proc.stderr.split("\n") if line.strip()]))


if __name__ == "__main__":
    unittest.main()
