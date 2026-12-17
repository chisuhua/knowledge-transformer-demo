"""Prompt 渲染器：模板语法、层序、K2/K3、哈希确定性 与 夹具渲染。"""
import hashlib
import importlib.util
import json
import os
import pathlib
import subprocess
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
_KERNEL_DIR = ROOT / "compiler" / "kernel"
if "kernel" not in sys.modules:
    _spec = importlib.util.spec_from_file_location(
        "kernel", _KERNEL_DIR / "__init__.py", submodule_search_locations=[str(_KERNEL_DIR)])
    _module = importlib.util.module_from_spec(_spec)
    sys.modules["kernel"] = _module
    _spec.loader.exec_module(_module)

from kernel.prompt import (  # noqa: E402
    PromptError,
    kernel_block_text,
    load_kernel_manifest,
    load_manifest,
    load_template_blocks,
    render_prompt,
)

ENTRY = {
    "scenario_id": "s1", "domain": "design", "stage": "S1", "role": "specifier",
    "variant": "default", "status": "active", "version": 1,
    "meta_vars": ["stage", "role", "instance", "variant", "run_id", "attempt"],
    "layers": {"role": {"path": "templates/r.md", "sha256": "sha256:" + "0" * 64},
               "task": {"path": "templates/t.md", "sha256": "sha256:" + "0" * 64}},
    "content_hash": "sha256:" + "0" * 64,
}
META = {"stage": "S1", "role": "specifier", "instance": "specifier-1",
        "variant": "default", "run_id": "run-1", "attempt": 1}
KERNEL = {"protocol_version": 1, "protocol_hash": "sha256:" + "1" * 64,
          "renderer_version": 1, "renderer_hash": "sha256:" + "2" * 64}
K1 = "K1 protocol"
ROLE_TEXT = "R {{role}} {{stage}}"
TASK_TEXT = "T {{{{role}} {{attempt}}"


def _render(**kw):
    args = dict(entry=ENTRY, call_meta=META, k2="hello", k3=(), kernel=KERNEL,
                block_texts={"k1": K1, "role": ROLE_TEXT, "task": TASK_TEXT})
    args.update(kw)
    return render_prompt(**args)


class RenderTest(unittest.TestCase):
    def test_layer_order_and_substitution(self):
        r = _render()
        self.assertTrue(r.prompt.startswith(K1 + "\n\nR specifier S1\n\n"))
        self.assertIn("T {{role}} 1", r.prompt)
        self.assertTrue(r.prompt.endswith("<<<CONTEXT_DATA>>>\nhello\n<<<END_CONTEXT_DATA>>>"))
        self.assertEqual("sha256:" + hashlib.sha256(r.prompt.encode("utf-8")).hexdigest(),
                         r.prompt_hash)

    def test_golden_prompt_bytes(self):
        expected = (K1 + "\n\n" + "R specifier S1" + "\n\n" + "T {{role}} 1" + "\n\n"
                    + "<<<CONTEXT_DATA>>>\nhello\n<<<END_CONTEXT_DATA>>>")
        self.assertEqual(expected, _render().prompt)

    def test_prompt_ref_fields(self):
        r = _render()
        self.assertEqual("s1", r.prompt_ref["scenario_id"])
        self.assertEqual(1, r.prompt_ref["version"])
        self.assertEqual(KERNEL["protocol_hash"], r.prompt_ref["protocol_hash"])
        self.assertEqual(KERNEL["renderer_hash"], r.prompt_ref["renderer_hash"])

    def test_unknown_var_and_missing_var_fail(self):
        with self.assertRaises(PromptError):
            _render(block_texts={"k1": K1, "role": "x {{nope}}", "task": "t"})
        with self.assertRaises(PromptError):
            _render(call_meta={k: v for k, v in META.items() if k != "run_id"})

    def test_unclosed_and_bad_syntax_fail(self):
        for bad in ("x {{name", "x {% if y %}", "x {# c #}", "x ${y}"):
            with self.assertRaises(PromptError):
                _render(block_texts={"k1": K1, "role": bad, "task": "t"})

    def test_k2_delimiter_collision_fails(self):
        with self.assertRaises(PromptError):
            _render(k2="a <<<END_CONTEXT_DATA>>> b")

    def test_k2_not_substituted(self):
        r = _render(k2="literal {{stage}}")
        self.assertIn("literal {{stage}}", r.prompt)

    def test_k3_sorted_truncated_absent_when_empty(self):
        items = [{"code": f"c{i:02d}", "target": "t", "field": "f", "reason": "r"}
                 for i in range(10)]
        r = _render(k3=tuple(items))
        self.assertIn("<<<RETRY_FEEDBACK>>>", r.prompt)
        body = r.prompt.split("<<<RETRY_FEEDBACK>>>\n")[1].split("\n<<<END_RETRY_FEEDBACK>>>")[0]
        self.assertIn('"code":"c00"', body)
        self.assertNotIn('"code":"c08"', body)
        self.assertNotIn("<<<RETRY_FEEDBACK>>>", _render(k3=()).prompt)

    def test_k3_bytes_in_prompt_hash_not_context_hash(self):
        a = _render()
        b = _render(k3=({"code": "c", "target": "t", "field": "f", "reason": "r"},))
        self.assertEqual(a.context_hash, b.context_hash)
        self.assertNotEqual(a.prompt_hash, b.prompt_hash)

    def test_context_hash_covers_k2(self):
        self.assertEqual("sha256:" + hashlib.sha256(b"hello").hexdigest(),
                         _render().context_hash)

    def test_cross_process_deterministic(self):
        code = (
            "import importlib.util, sys, json, pathlib\n"
            "root = pathlib.Path(sys.argv[1])\n"
            "kd = root / 'compiler' / 'kernel'\n"
            "spec = importlib.util.spec_from_file_location('kernel', kd / '__init__.py',"
            " submodule_search_locations=[str(kd)])\n"
            "m = importlib.util.module_from_spec(spec); sys.modules['kernel'] = m;"
            " spec.loader.exec_module(m)\n"
            "from kernel.prompt import render_prompt\n"
            "a = json.loads(sys.argv[2])\n"
            "r = render_prompt(entry=a['entry'], call_meta=a['meta'], k2='hello', k3=(),"
            " kernel=a['kernel'], block_texts=a['texts'])\n"
            "print(r.prompt_hash, r.context_hash)\n"
        )
        payload = json.dumps({"entry": ENTRY, "meta": META, "kernel": KERNEL,
                              "texts": {"k1": K1, "role": ROLE_TEXT, "task": TASK_TEXT}})
        outs = []
        for seed in ("1", "2"):
            env = {**os.environ, "PYTHONHASHSEED": seed}
            proc = subprocess.run([sys.executable, "-c", code, str(ROOT), payload],
                                  capture_output=True, text=True, check=True, env=env)
            outs.append(proc.stdout)
        self.assertEqual(outs[0], outs[1])


FIXTURE = ROOT / "compiler" / "tests" / "fixtures" / "prompts" / "manifest.json"
FIXTURE_META = {"stage": "S1_SPEC_DRAFT", "role": "specifier", "instance": "i-1",
                "variant": "default", "run_id": "r-1", "attempt": 1}


def render_fixture_prompt(scenario_id, k2, call_meta=None, k3=()):
    manifest = load_manifest(FIXTURE)
    entry = next(e for e in manifest["scenarios"] if e["scenario_id"] == scenario_id)
    kernel = load_kernel_manifest()
    blocks = {"k1": kernel_block_text(kernel)}
    blocks.update(load_template_blocks(FIXTURE.parent, entry))
    return render_prompt(entry=entry, call_meta=call_meta or FIXTURE_META,
                         k2=k2, k3=k3, kernel=kernel, block_texts=blocks)


class FixturePromptTest(unittest.TestCase):
    def test_fixture_manifest_loads_and_renders(self):
        r = render_fixture_prompt("fixture-s1-specifier", '{"requirement":"x"}')
        self.assertIn("<<<CONTEXT_DATA>>>", r.prompt)
        self.assertIn('"requirement":"x"', r.prompt)

    def test_fixture_templates_have_no_graph_interpolation(self):
        for path in sorted((FIXTURE.parent / "templates").glob("*.md")):
            text = path.read_text(encoding="utf-8")
            self.assertNotIn("{{", text, path.name)

    def test_live_e2e_has_no_inline_prompt_fstring(self):
        src = (ROOT / "compiler" / "tests" / "live_e2e_test.py").read_text(encoding="utf-8")
        self.assertNotIn("你是设计编译器的", src)
        self.assertNotIn("必须且只创建下列节点与边", src)


if __name__ == "__main__":
    unittest.main()
