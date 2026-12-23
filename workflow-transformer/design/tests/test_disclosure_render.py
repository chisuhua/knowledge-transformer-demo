"""AC10（ADR-008 §8）：渲染缓存被手改不影响判定；render_hash 不符仅令缓存作废。"""
import importlib.util
import json
import pathlib
import sys
import tempfile
import unittest

DESIGN = pathlib.Path(__file__).resolve().parents[1]
REPO = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(DESIGN))

import gate_predicates as gp  # noqa: E402
import snapshot  # noqa: E402


def _load_kernel_render():
    kernel_dir = REPO / "compiler" / "kernel"
    if "kernel" not in sys.modules:
        spec = importlib.util.spec_from_file_location(
            "kernel", kernel_dir / "__init__.py", submodule_search_locations=[str(kernel_dir)])
        module = importlib.util.module_from_spec(spec)
        sys.modules["kernel"] = module
        spec.loader.exec_module(module)
    from kernel import render
    return render


def _layout():
    path = REPO / "compiler" / "domains" / "design" / "render_layout.json"
    return json.loads(path.read_text(encoding="utf-8"))


def _fixture():
    nodes = [
        {"id": "C-001", "type": "CHOICE", "status": "user_chosen", "chosen": "a",
         "info_snapshot_hash": "sha256:s1",
         "options": [{"option_id": "a",
                      "impact": [{"req_id": "R-001", "effect": "undermine"}],
                      "label": "L", "difference": "D", "consequence": "C"}]},
        {"id": "R-001", "type": "REQ", "strength": "hard"},
    ]
    ops = [{"op": "add_node", "node": n} for n in nodes]
    rows = [{"event": "patch_applied", "payload": {"ops": ops}}]
    state = snapshot.reconstruct_at(rows, seq=1)
    g_snap = {"nodes": list(state["nodes"].values()), "edges": state["edges"]}
    ev = {"event": "gate_decision", "gate": "G2", "rev": 1,
          "snapshot_hash": "sha256:s1", "graph_hash": snapshot.graph_hash(g_snap),
          "covers": ["C-001"],
          "disclosed": [{"choice": "C-001", "chosen_option_id": "a", "req": "R-001",
                         "effect": "undermine", "req_strength": "hard",
                         "ext_supported": False, "verdict": "hard_disclose",
                         "label": "L", "difference": "D", "consequence": "C"}],
          "unselectable": [], "expected_hash": gp.expected_hash(g_snap),
          "confirmed_conflicts": []}
    return {"nodes": nodes, "edges": []}, rows, ev


class AC10RenderCacheTest(unittest.TestCase):
    def setUp(self):
        self.render = _load_kernel_render()
        self.layout = _layout()
        self.g, self.rows, self.ev = _fixture()

    def _with_render(self, digest=None):
        text, ref, real = self.render.render_event(self.ev, self.layout, "G2", 1)
        ev = dict(self.ev, render_ref=ref, render_hash=digest or real)
        return text, ref, real, ev

    def test_i14_passes_with_render_ref_and_hash(self):
        _text, _ref, _real, ev = self._with_render()
        r = gp.evaluate_i14(self.g, self.rows + [ev])
        self.assertTrue(r.ok, [i.to_dict() for i in r.items if i.result == "fail"])

    def test_hand_edited_markdown_does_not_change_verdict(self):
        text, ref, real, ev = self._with_render()
        with tempfile.TemporaryDirectory() as tmp:
            run_dir = pathlib.Path(tmp)
            self.render.write_cache(run_dir, ref, text)
            self.assertTrue(self.render.cache_valid(run_dir, ev))
            (run_dir / ref).write_text("# tampered\n", encoding="utf-8")
            self.assertFalse(self.render.cache_valid(run_dir, ev))
            r = gp.evaluate_i14(self.g, self.rows + [ev])
            self.assertTrue(r.ok)

    def test_missing_cache_file_does_not_change_verdict(self):
        _text, ref, _real, ev = self._with_render()
        with tempfile.TemporaryDirectory() as tmp:
            self.assertFalse(self.render.cache_valid(tmp, ev))
        self.assertTrue(gp.evaluate_i14(self.g, self.rows + [ev]).ok)

    def test_render_hash_mismatch_only_invalidates_cache(self):
        text, ref, _real, ev = self._with_render(digest="sha256:deadbeef")
        with tempfile.TemporaryDirectory() as tmp:
            run_dir = pathlib.Path(tmp)
            self.render.write_cache(run_dir, ref, text)
            self.assertFalse(self.render.cache_valid(run_dir, ev))
        self.assertTrue(gp.evaluate_i14(self.g, self.rows + [ev]).ok)


if __name__ == "__main__":
    unittest.main()
