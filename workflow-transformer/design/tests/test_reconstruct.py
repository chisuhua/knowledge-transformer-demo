"""架构选型 CHOICE 的事件重建（ADR-design-010 AC9 / AC11）的可执行判据。

「物化 → 记事件 → 重建 ⇒ 与夹具逐字节相等」：三步序列（① 内核 add_node 骨架、
② Evaluator 写 recommendation 与 C 类四字段、③ 内核回填 default_if_silent 与全部
`options[].difference`）加 G2 的 B 类写入落成 `events.jsonl` + `raw/` 后，仅凭这两样
重建出的节点必须与夹具里的架构选型 CHOICE 逐字节相同。

用法：``python3 -m unittest discover -s workflow-transformer/design/tests -p "test_reconstruct.py"``
"""
import hashlib
import json
import pathlib
import sys
import tempfile
import unittest

DESIGN = pathlib.Path(__file__).resolve().parents[1]
ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(DESIGN))

from derive import derive_difference  # noqa: E402
from materialize import build_skeleton, find_arch_choice, option_nodes  # noqa: E402
from reconstruct import ReconstructionError, load_events, reconstruct_choice  # noqa: E402

CASES = ["sample", "case", "case2", "case3", "case4"]


def load(case):
    path = ROOT / "workflow-transformer" / "design" / case / "graph.json"
    return json.loads(path.read_text(encoding="utf-8"))


def arch_choice(graph):
    node = find_arch_choice(graph)
    assert node is not None, "夹具缺架构选型 CHOICE"
    return node


def fixture_without_arch_choice(graph):
    """S4 之前的图：有 OPTION，还没有那道架构选型 CHOICE。"""
    target = arch_choice(graph)
    g = json.loads(json.dumps(graph, ensure_ascii=False))
    g["nodes"] = [
        n for n in g["nodes"]
        if not (n.get("type") == "CHOICE" and n.get("id") == target["id"])
    ]
    return g


def build_run(fixture, raw_ref_mode=True):
    """物化 → 记事件（→ raw/），返回 `(events, raw_files, truth)`。"""
    truth = arch_choice(fixture)
    pre = fixture_without_arch_choice(fixture)
    skeleton = find_arch_choice(build_skeleton(pre, choice_id=truth["id"]))
    opts = option_nodes(fixture)
    rec = truth["recommendation"]
    rec_option = opts[rec["option"]]

    events = [
        {"ts": "1970-01-01T00:00:00Z", "event": "run_clock", "run_id": "run-1",
         "clock": "1970-01-01T00:00:00Z", "source": "injected"},
        {"ts": "1970-01-01T00:00:00Z", "event": "run_started", "run_id": "run-1",
         "backend": "host-session", "backend_source": "default"},
        # ① 内核 add_node（AC9：以 add_node 形态记入 kernel_writes）
        {"ts": "1970-01-01T00:00:01Z", "event": "patch_applied", "run_id": "run-1",
         "graph_hash_before": "sha256:pre", "graph_hash_after": "sha256:skeleton",
         "kernel_writes": [{"op": "add_node", "node": skeleton}]},
    ]

    c_ops = [
        {"op": "set_field", "node": truth["id"], "field": "recommendation", "value": rec},
        {"op": "set_field", "node": truth["id"], "field": "question", "value": truth["question"]},
        {"op": "set_field", "node": truth["id"], "field": "decider", "value": truth["decider"]},
        {"op": "set_field", "node": truth["id"], "field": "beneficiary", "value": truth["beneficiary"]},
        {"op": "set_field", "node": truth["id"], "field": "proxy_note", "value": truth["proxy_note"]},
    ]
    envelope = {
        "run_id": "run-1", "stage": "S4_EVALUATE", "role": "evaluator",
        "instance": "evaluator-1", "ops": c_ops, "finish_reason": "stop",
    }
    raw_text = json.dumps(envelope, ensure_ascii=False, sort_keys=True) + "\n"
    raw_files = {"raw/evaluator-1.txt": raw_text}
    events.append({
        "ts": "1970-01-01T00:00:02Z", "event": "model_called", "run_id": "run-1",
        "backend": "host-session", "session_id": "sess-1",
        "provider": "opencode-go", "model": "test/model",
        "raw_ref": "raw/evaluator-1.txt",
        "raw_output_hash": "sha256:" + hashlib.sha256(raw_text.encode("utf-8")).hexdigest(),
    })
    if raw_ref_mode:
        # ② Evaluator patch：事件只给不可变内容引用，ops 在 raw/
        events.append({
            "ts": "1970-01-01T00:00:03Z", "event": "patch_applied", "run_id": "run-1",
            "graph_hash_before": "sha256:skeleton", "graph_hash_after": "sha256:s4",
            "raw_ref": "raw/evaluator-1.txt",
        })
    else:
        events.append({
            "ts": "1970-01-01T00:00:03Z", "event": "patch_applied", "run_id": "run-1",
            "graph_hash_before": "sha256:skeleton", "graph_hash_after": "sha256:s4",
            "ops": c_ops,
        })

    # ③ 内核回填 default_if_silent 与全部 options[].difference
    step3 = [
        {"node": truth["id"], "field": "options[%s].difference" % row["option_id"],
         "value": derive_difference(opts[row["option_id"]], rec_option)}
        for row in skeleton["options"]
    ]
    step3.append({"node": truth["id"], "field": "default_if_silent", "value": rec["option"]})
    events.append({
        "ts": "1970-01-01T00:00:04Z", "event": "patch_applied", "run_id": "run-1",
        "role": "kernel",
        "graph_hash_before": "sha256:s4", "graph_hash_after": "sha256:s4_3",
        "kernel_writes": step3,
    })

    # G2：B 类（chosen / status / info_snapshot_hash）
    events.append({
        "ts": "1970-01-01T00:00:05Z", "event": "gate_decision", "run_id": "run-1",
        "gate": "G2", "decision": "approve", "by": "user", "rev": 1, "g2_rev": 1,
        "kernel_writes": [
            {"node": truth["id"], "field": "chosen", "value": truth["chosen"]},
            {"node": truth["id"], "field": "status", "value": truth["status"]},
            {"node": truth["id"], "field": "info_snapshot_hash", "value": truth["info_snapshot_hash"]},
        ],
    })
    return events, raw_files, truth


def write_run(run_dir, events, raw_files):
    run_dir = pathlib.Path(run_dir)
    (run_dir / "raw").mkdir(parents=True, exist_ok=True)
    with (run_dir / "events.jsonl").open("w", encoding="utf-8") as fh:
        for ev in events:
            fh.write(json.dumps(ev, ensure_ascii=False, sort_keys=True) + "\n")
    for rel, text in raw_files.items():
        target = run_dir / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")


def dumps(node):
    return json.dumps(node, ensure_ascii=False, sort_keys=True)


class ReconstructTest(unittest.TestCase):
    def test_reconstruct_matches_fixture_bytewise(self):
        """五份夹具：物化 → 记事件 → 重建 ⇒ 与夹具里的 CHOICE 逐字节相等。"""
        for case in CASES:
            with self.subTest(case=case), tempfile.TemporaryDirectory() as tmp:
                fixture = load(case)
                truth = arch_choice(fixture)
                events, raw_files, _ = build_run(fixture)
                write_run(tmp, events, raw_files)
                out = reconstruct_choice(
                    pathlib.Path(tmp) / "events.jsonl", raw_dir=tmp, choice_id=truth["id"])
                self.assertEqual(dumps(truth), dumps(out), case)

    def test_reconstruct_covers_b_and_c_fields(self):
        """B 类与 C 类字段都在重建结果里（不是只重建 options[]）。"""
        fixture = load("case2")
        truth = arch_choice(fixture)
        events, raw_files, _ = build_run(fixture)
        with tempfile.TemporaryDirectory() as tmp:
            write_run(tmp, events, raw_files)
            out = reconstruct_choice(
                pathlib.Path(tmp) / "events.jsonl", raw_dir=tmp, choice_id=truth["id"])
        for field in ("chosen", "status", "info_snapshot_hash",
                      "question", "recommendation", "decider", "beneficiary", "proxy_note"):
            self.assertEqual(truth[field], out[field], field)
        self.assertEqual(truth["recommendation"]["reason"], out["recommendation"]["reason"])
        self.assertEqual(truth["recommendation"]["flip_condition"], out["recommendation"]["flip_condition"])

    def test_raw_channel_is_required_when_ops_are_referenced(self):
        """raw_ref 形态下 raw/ 是重建的必要输入（删掉 raw 文件 ⇒ 重建失败）。"""
        fixture = load("sample")
        truth = arch_choice(fixture)
        events, raw_files, _ = build_run(fixture)
        with tempfile.TemporaryDirectory() as tmp:
            write_run(tmp, events, raw_files)
            (pathlib.Path(tmp) / "raw" / "evaluator-1.txt").unlink()
            with self.assertRaises(ReconstructionError):
                reconstruct_choice(
                    pathlib.Path(tmp) / "events.jsonl", raw_dir=tmp, choice_id=truth["id"])

    def test_inline_ops_reconstruct_without_raw_dir(self):
        """ops 内联在事件里时不需要 raw/（同一结果，两种载荷形态等价）。"""
        fixture = load("case2")
        truth = arch_choice(fixture)
        events, _, _ = build_run(fixture, raw_ref_mode=False)
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "events.jsonl"
            path.write_text(
                "".join(json.dumps(e, ensure_ascii=False, sort_keys=True) + "\n" for e in events),
                encoding="utf-8")
            out = reconstruct_choice(path, raw_dir=None, choice_id=truth["id"])
        self.assertEqual(dumps(truth), dumps(out))

    def test_payload_wrapped_rows_are_accepted(self):
        """核侧台账的 `payload` 包装形态同样可重建。"""
        fixture = load("case")
        truth = arch_choice(fixture)
        events, raw_files, _ = build_run(fixture)
        wrapped = [
            {"run_id": ev.get("run_id"), "event": ev["event"],
             "payload": {k: v for k, v in ev.items() if k not in ("event", "run_id", "ts")}}
            for ev in events
        ]
        with tempfile.TemporaryDirectory() as tmp:
            write_run(tmp, wrapped, raw_files)
            out = reconstruct_choice(
                pathlib.Path(tmp) / "events.jsonl", raw_dir=tmp, choice_id=truth["id"])
        self.assertEqual(dumps(truth), dumps(out))

    def test_unknown_option_addressing_is_rejected(self):
        """op 寻址到不存在的 option_id ⇒ 抛结构化错误（不得静默跳过）。"""
        skeleton = find_arch_choice(build_skeleton(load("sample"), choice_id="C-003"))
        events = [
            {"event": "patch_applied",
             "kernel_writes": [{"op": "add_node", "node": skeleton}]},
            {"event": "patch_applied",
             "ops": [{"op": "set_field", "node": "C-003",
                      "field": "options[O-999].difference", "value": "x"}]},
        ]
        with self.assertRaises(ReconstructionError):
            reconstruct_choice(events)

    def test_missing_choice_is_rejected(self):
        """台账里没有 CHOICE ⇒ 重建失败（不得返回空节点）。"""
        with self.assertRaises(ReconstructionError):
            reconstruct_choice([{"event": "run_started"}])

    def test_load_events_skips_blank_lines(self):
        """events.jsonl 的空行被忽略。"""
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "events.jsonl"
            path.write_text('{"event":"run_started"}\n\n{"event":"run_clock"}\n', encoding="utf-8")
            rows = load_events(path)
        self.assertEqual(["run_started", "run_clock"], [r["event"] for r in rows])


if __name__ == "__main__":
    unittest.main()
