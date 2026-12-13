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
import sys
import tempfile
import unittest
import unittest.mock

DESIGN = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(DESIGN))

import project as project_module                       # noqa: E402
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


def artifact_objs(graph_path):
    d = pathlib.Path(graph_path).parent / "artifacts"
    return [json.loads(p.read_text(encoding="utf-8")) for p in sorted(d.glob("*.json"))]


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
            g1, g2 = tree_copy("sample", t1), tree_copy("sample", t2)
            project(g1, clock=CLOCK)
            project(g2, clock=CLOCK)
            self.assertEqual(artifact_bytes(g1), artifact_bytes(g2),
                             "同一注入串 ⇒ 两次投影必须逐字节一致")
            self.assertTrue(artifact_bytes(g1), "投影未产出任何 artifact ⇒ 判据恒真")

    def test_all_artifacts_share_one_timestamp(self):
        with tempfile.TemporaryDirectory() as t:
            g = tree_copy("sample", t)
            project(g, clock=CLOCK)
            stamps = {o["created_at"] for o in artifact_objs(g)}
            self.assertEqual({CLOCK}, stamps,
                             f"同次投影的所有 artifact 必须共用同一时间值，实际 {stamps}")

    def test_injected_value_is_written_verbatim(self):
        """注入值原样写入：不解析、不改格式、不换时区。"""
        odd = "2030-01-02T03:04:05+00:00"
        with tempfile.TemporaryDirectory() as t:
            g = tree_copy("sample", t)
            project(g, clock=odd)
            stamps = {o["created_at"] for o in artifact_objs(g)}
            self.assertEqual({odd}, stamps)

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
        src = pathlib.Path(project_module.__file__).read_text(encoding="utf-8")
        self.assertNotIn("datetime", src,
                         "project.py 不得再有任何挂钟调用点")


if __name__ == "__main__":
    unittest.main()
