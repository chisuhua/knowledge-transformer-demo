"""BL-5 实施：三份反例图的**指定缺陷码**断言。

依据：`docs/adr/ADR-design-012-data-ownership.md` §「指定缺陷码清单（BL-5 闭合，2026-12-22）」
（commit `222cb9b`；`.rddf/reviews/bl3-bl5-bl18-closure.md`）。

⚠️ 判别力要求（BL-5 的根因是「只看退出码 ⇒ schema 提前拦也算被拦截」）：
1. 三图必须**通过 schema**（`[ OK ] Schema`）—— 不得再被 schema 抢先拦；
2. `[FAIL]` **恰 1 条**且 = 指定不变量，消息含指定 target；
3. **对照**：主夹具干净（rc=0，0 条 FAIL）⇒ 上述判据不是恒真。

用法：``python3 -m unittest discover -s compiler/tests``
"""
import copy
import json
import pathlib
import re
import subprocess
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
DESIGN = ROOT / "workflow-transformer" / "design"
VALIDATE = DESIGN / "validate.py"

# 指定缺陷码清单（ADR-design-012 §指定缺陷码清单）：图 → (不变量名, 消息内 target)
EXPECTED = {
    "sample/graph-pregate.json": ("I5 归属性", "C-002"),
    "sample/graph-broken.json": ("I10 可测性", "D-001"),
    "case/graph-nodegate.json": ("I7 约束一致性", "C-002"),
}
# 各反例图的当前主夹具基线（重建来源）
BASES = {
    "sample/graph-pregate.json": "sample/graph.json",
    "sample/graph-broken.json": "sample/graph.json",
    "case/graph-nodegate.json": "case/graph.json",
}

FAIL_LINE = re.compile(r"^\s*\[FAIL\]\s*([^:]+):\s*(.*)$")


def run_validate(rel):
    return subprocess.run(
        ["python3", str(VALIDATE), str(DESIGN / rel)],
        capture_output=True, text=True,
    )


def parse_fails(stdout):
    """从 `validate.py` 输出提取 [(不变量名, 消息)]。"""
    out = []
    for line in stdout.splitlines():
        m = FAIL_LINE.match(line)
        if m:
            out.append((m.group(1).strip(), m.group(2).strip()))
    return out


def load(rel):
    return json.loads((DESIGN / rel).read_text(encoding="utf-8"))


def mutated_from_base(rel):
    """按 design.md §2 的单点变异，从当前主夹具重建该反例图（返回序列化文本）。"""
    g = copy.deepcopy(load(BASES[rel]))
    if rel == "sample/graph-pregate.json":
        hit = 0
        for n in g["nodes"]:
            if n.get("id") == "C-002" and n.get("type") == "CHOICE":
                n["status"] = "pending"
                n.pop("chosen", None)
                hit += 1
        assert hit == 1, "基线里找不到 C-002 (CHOICE)"
    elif rel == "sample/graph-broken.json":
        hit = 0
        for n in g["nodes"]:
            if n.get("id") == "D-001" and n.get("type") == "DRIVER":
                n["measurement"]["verifiable"] = False
                n["measurement"]["proxy"] = ""
                hit += 1
        assert hit == 1, "基线里找不到 D-001 (DRIVER)"
    elif rel == "case/graph-nodegate.json":
        before = len(g["edges"])
        g["edges"] = [
            e for e in g["edges"]
            if not (e.get("type") == "relaxes" and e.get("from") == "ADR-001"
                    and e.get("to") == "R-002")
        ]
        assert before - len(g["edges"]) == 1, "基线里找不到 ADR-001 --relaxes--> R-002"
    else:
        raise AssertionError(rel)
    return json.dumps(g, ensure_ascii=False, indent=2)


class CounterexampleDesignatedFailTest(unittest.TestCase):
    """AC-BL5-1 / AC-BL5-2 / 单点变异等价 / 对照。"""

    def test_schema_passes(self):
        """AC-BL5-1：三图必须通过 schema（不再是 schema 提前拦）。"""
        for rel in EXPECTED:
            r = run_validate(rel)
            self.assertIn("[ OK ] Schema", r.stdout,
                          f"{rel} 未通过 schema ⇒ 仍被 schema 提前拦（BL-5 假绿原因）")
            self.assertNotIn("[FAIL] Schema", r.stdout, f"{rel} 有 schema FAIL")

    def test_exactly_one_designated_fail(self):
        """AC-BL5-2：rc≠0，[FAIL] 恰 1 条 = 指定不变量，消息含指定 target。"""
        for rel, (inv, target) in EXPECTED.items():
            r = run_validate(rel)
            self.assertNotEqual(0, r.returncode, f"{rel} 应当失败")
            fails = parse_fails(r.stdout)
            self.assertEqual(1, len(fails),
                             f"{rel} 的 FAIL 应恰 1 条，实为 {fails}")
            self.assertEqual(inv, fails[0][0], f"{rel} 的不变量应为 {inv}")
            self.assertIn(target, fails[0][1], f"{rel} 的消息不含 target {target}")

    def test_single_point_mutation_from_current_base(self):
        """从当前主夹具按单点变异重建 ⇒ 与盘上文件逐字节相等。"""
        for rel in EXPECTED:
            actual = (DESIGN / rel).read_text(encoding="utf-8")
            self.assertEqual(mutated_from_base(rel), actual,
                             f"{rel} 不再等于「当前主夹具 + 指定单点变异」⇒ 已漂移")

    def test_main_fixtures_are_clean_control(self):
        """对照（反例自检）：无缺陷主夹具必须 rc=0 且 0 条 FAIL ⇒ 判据非恒真。"""
        for rel in sorted(set(BASES.values())):
            r = run_validate(rel)
            self.assertEqual(0, r.returncode, f"{rel} 应通过：\n{r.stdout[-500:]}")
            self.assertEqual([], parse_fails(r.stdout), f"{rel} 不应有 FAIL 行")

    def test_parse_fails_selfcheck(self):
        """解析器反例自检：合成 FAIL 串必须命中；无 FAIL 串必须为空。"""
        synthetic = ("  [FAIL] I5 归属性: CHOICE C-002 仍为 pending，关键选择未归属\n"
                     "  [ OK ] Schema: 图结构通过 graph.schema.json\n")
        self.assertEqual(
            [("I5 归属性", "CHOICE C-002 仍为 pending，关键选择未归属")],
            parse_fails(synthetic),
        )
        self.assertEqual([], parse_fails("  [ OK ] Schema: x\n"))


if __name__ == "__main__":
    unittest.main()
