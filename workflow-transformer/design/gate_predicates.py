#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""设计域 · G1/G2 闸门判定（P1–P10 的域侧执行）。

判定式真源 = `docs/architecture/design-e2e-predicates.md`（本文只引用编号 P1–P10）。
本模块不复制真源定义式到 ADR/机制文档；阈值与边方向表读
`compiler/domains/design/gate_config.json`（纯数据、单真源）。
"""
from __future__ import annotations

import hashlib
import json
import pathlib
import re as _re
from dataclasses import dataclass, field
from typing import Any, Iterable

import project

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CONFIG_PATH = ROOT / "compiler" / "domains" / "design" / "gate_config.json"


def _config() -> dict:
    return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))


def _canon(o: Any) -> str:
    return json.dumps(o, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def _hash(o: Any) -> str:
    return "sha256:" + hashlib.sha256(_canon(o).encode()).hexdigest()[:16]


@dataclass
class EvalItem:
    invariant: str
    result: str          # pass | fail | skipped | not_wired
    stage: str = ""
    reason: str = ""
    code: str = ""

    def to_dict(self) -> dict:
        return {"invariant": self.invariant, "result": self.result,
                "stage": self.stage, "reason": self.reason, "code": self.code}


@dataclass
class EvalResult:
    status: str = "pass"          # pass | fail | skipped
    items: list[EvalItem] = field(default_factory=list)
    reason_code: str = ""

    @property
    def ok(self) -> bool:
        return self.status == "pass" and not any(i.result == "fail" for i in self.items)

    def fail(self, invariant: str, code: str, reason: str, stage: str = "") -> None:
        self.status = "fail"
        self.items.append(EvalItem(invariant, "fail", stage, reason, code))

    def skipped(self, invariant: str, reason_code: str, stage: str = "") -> None:
        self.status = "skipped"
        self.reason_code = reason_code
        self.items.append(EvalItem(invariant, "skipped", stage, reason_code, reason_code))

    def to_dict(self) -> dict:
        return {"status": self.status, "reason_code": self.reason_code,
                "items": [i.to_dict() for i in self.items]}


def _index(g: dict):
    nodes = {n["id"]: n for n in g.get("nodes", [])}
    out: dict = {}
    inc: dict = {}
    for e in g.get("edges", []):
        out.setdefault(e["from"], []).append(e)
        inc.setdefault(e["to"], []).append(e)
    return nodes, out, inc


def _event_body(row: dict) -> dict:
    """事件体：兼容核侧台账的 `payload` 包装（事件名在行级）与协议的平铺字段。"""
    if isinstance(row.get("payload"), dict):
        body = dict(row["payload"])
        body.setdefault("event", row.get("event"))
        return body
    return row


def _by_type(g: dict, t: str) -> list:
    return [n for n in g.get("nodes", []) if n.get("type") == t]


# ---------------------------------------------------------------- P1 / P2 / P2c
def _chosen_option(c: dict):
    chosen = c.get("chosen")
    for o in c.get("options") or []:
        if o.get("option_id") == chosen:
            return o
    return None


def E_disclose(g: dict) -> set:
    """P1: {(choice_id, option_id, req_id, effect)}，仅 status ≠ pending 且 effect=undermine。"""
    rows = set()
    for c in _by_type(g, "CHOICE"):
        if c.get("status") == "pending":
            continue
        o = _chosen_option(c)
        if o is None:
            continue
        for im in o.get("impact") or []:
            if im.get("effect") == "undermine":
                rows.add((c["id"], o.get("option_id"), im.get("req_id"), "undermine"))
    return rows


def E_unselect(g: dict) -> set:
    """P2: {(option_id, driver_id)}，带求值图参数 G（快照图口径）。"""
    nodes, _, _ = _index(g)
    rejected = {e["from"] for e in g.get("edges", []) if e.get("type") == "rejected_in"}
    rows = set()
    for e in g.get("edges", []):
        if e.get("type") != "assesses":
            continue
        if e.get("impact") != "violated":
            continue
        d = nodes.get(e["from"])
        o = e["to"]
        if d is None or d.get("kind") != "constraint":
            continue
        if o in rejected:
            continue
        rows.add((o, e["from"]))
    return rows


def V_cur(g: dict) -> set:
    """P2c: 当前图口径硬违反候选集（不含 rejected_in 子句）。"""
    nodes, _, _ = _index(g)
    rows = set()
    for e in g.get("edges", []):
        if e.get("type") != "assesses" or e.get("impact") != "violated":
            continue
        d = nodes.get(e["from"])
        if d is not None and d.get("kind") == "constraint":
            rows.add(e["to"])
    return rows


# ---------------------------------------------------------------- P3 / P4
def verdict(g: dict, choice_id: str, option_id: str, req_id: str) -> str:
    """P3: first-match 披露分级。"""
    if ext_supported(g, req_id):
        return "blocked_disclose"
    nodes, _, _ = _index(g)
    req = nodes.get(req_id) or {}
    if req.get("strength") == "soft":
        return "soft_disclose"
    return "hard_disclose"


def ext_supported(g: dict, req_id: str) -> bool:
    """EXT 支撑链（图侧重算）：REQ --derives--> DRIVER <--obligates-- EXT。"""
    ext_drv = {e["to"] for e in g.get("edges", []) if e.get("type") == "obligates"}
    return any(e.get("type") == "derives" and e.get("from") == req_id
               and e.get("to") in ext_drv for e in g.get("edges", []))


def basis_allowed(strength: str | None, basis: str | None, ext_supported_flag: bool) -> bool:
    """P4: basis 白名单。"""
    if ext_supported_flag:
        return False
    if basis == "silent_default":
        return False
    if strength == "hard":
        return basis == "user_chosen"
    if strength == "soft":
        return basis in ("user_chosen", "self_approved")
    return False


# ---------------------------------------------------------------- P9
def structural_difference(o1: dict, o2: dict) -> bool:
    """P9: 三维析取，集合相等比较（顺序/重复不影响；不做大小写/空白归一）。"""
    for dim in ("decomposition", "mechanisms", "data_ownership"):
        a = set(o1.get(dim) or [])
        b = set(o2.get(dim) or [])
        if a != b:
            return True
    return False


# ---------------------------------------------------------------- P10
def invalidated(choice: dict, ev_old: dict, current_graph: dict) -> bool:
    """P10 `Invalidated(c)`: 逐 CHOICE 的确认失效判据（基线 = ev_old 历史事件）。"""
    if choice.get("status") == "pending":
        return True
    nodes, _, _ = _index(current_graph)
    cid = choice["id"]
    old_writes = (ev_old or {}).get("kernel_writes") or []
    old_chosen = None
    for w in old_writes:
        if w.get("node") == cid and w.get("field") == "chosen":
            old_chosen = w.get("value")
    if choice.get("chosen") != old_chosen:
        return True
    old_rows = [r for r in (ev_old or {}).get("disclosed") or [] if r.get("choice") == cid]
    old_quads = {(cid, r.get("chosen_option_id"), r.get("req"), r.get("effect")) for r in old_rows}
    cur_quads = {q for q in E_disclose(current_graph) if q[0] == cid}
    if cur_quads != old_quads:
        return True
    opt = _chosen_option(choice)
    if opt is not None:
        for field_name in ("label", "difference", "consequence"):
            if not any(r.get(field_name) == opt.get(field_name) for r in old_rows):
                return True
    for r in old_rows:
        req = nodes.get(r.get("req")) or {}
        if req.get("strength") != r.get("req_strength"):
            return True
        if verdict(current_graph, cid, choice.get("chosen"), r.get("req")) != r.get("verdict"):
            return True
        if ext_supported(current_graph, r.get("req")) != r.get("ext_supported"):
            return True
    return False


def invalidated_choices(events: list, graph: dict, current_graph: dict | None = None) -> set:
    """整图口径的确认失效集合（P10）。"""
    current_graph = current_graph if current_graph is not None else graph
    choices = {c["id"]: c for c in _by_type(current_graph, "CHOICE")}
    result = set()
    for ev in events or []:
        body = _event_body(ev)
        if body.get("event") != "gate_decision":
            continue
        for cid, c in choices.items():
            if c.get("status") == "pending":
                continue
            if cid in (body.get("covers") or []) or any(
                    r.get("choice") == cid for r in (body.get("disclosed") or [])):
                if invalidated(c, body, current_graph):
                    result.add(cid)
    return result


def expected_hash(g: dict) -> str:
    """expected_hash = h(set(E_disclose) ∪ set(E_unselect(G)))."""
    payload = {
        "disclose": sorted(E_disclose(g)),
        "unselect": sorted(E_unselect(g)),
    }
    return _hash(payload)


# ---------------------------------------------------------------- §1 B2-重指 / §5 失效锚
def _latest_gate_decision(events, gate: str):
    found = None
    for row in events or []:
        body = _event_body(row)
        if body.get("event") == "gate_decision" and body.get("gate") == gate:
            found = body
    return found


def repoint_writes(covers, snapshot_hash: str) -> list:
    """B2-重指（ADR-008 §1 / P10）：生成 `info_snapshot_hash` 重指写入。"""
    return [{"node": cid, "field": "info_snapshot_hash", "value": snapshot_hash}
            for cid in sorted(covers)]


def snapshot_change_plan(events, graph: dict, *, gate: str, new_snapshot_hash: str,
                         new_graph_hash: str, kernel_writes=None) -> dict:
    """ADR-008 §5 失效锚 / §1 B2-重指：图变化后本闸门的处置（生产入口）。

    - 无既有 `gate_decision` 或图/锚未变 ⇒ `{"action": "noop", ...}`；
    - `graph_hash` 变、`expected_hash` 不变 ⇒ `reanchor`（只重渲染 + 追加
      `snapshot_reanchored`，**不重确认**）；
    - `expected_hash` 变 ⇒ `rev_increment`（rev+1；`covers` = 本事件 `kernel_writes`
      写 `chosen/status` 者 ∪ `Invalidated(c)`（P10），∩ `status ≠ pending`；
      `repoint_writes` 重指这些 CHOICE 的 `info_snapshot_hash`）。
    """
    old = _latest_gate_decision(events, gate)
    if old is None:
        return {"action": "noop", "reason": "no_prior_decision"}
    new_expected = expected_hash(graph)
    if new_expected == old.get("expected_hash"):
        if new_graph_hash == old.get("graph_hash"):
            return {"action": "noop", "reason": "unchanged"}
        return {"action": "reanchor",
                "event": {"event": "snapshot_reanchored", "gate": gate,
                          "rev": old.get("rev"),
                          "snapshot_hash": old.get("snapshot_hash"),
                          "expected_hash": new_expected,
                          "reason": "graph_hash_changed"}}
    written = {w.get("node") for w in (kernel_writes or [])
               if w.get("field") in ("chosen", "status")}
    invalidated_ids = invalidated_choices(events, graph, graph)
    non_pending = {c["id"] for c in _by_type(graph, "CHOICE")
                   if c.get("status") != "pending"}
    covers = sorted((written | invalidated_ids) & non_pending)
    return {"action": "rev_increment",
            "rev": int(old.get("rev") or 0) + 1,
            "snapshot_hash": new_snapshot_hash,
            "graph_hash": new_graph_hash,
            "expected_hash": new_expected,
            "covers": covers,
            "repoint_writes": repoint_writes(covers, new_snapshot_hash)}


def record_snapshot_change(ledger, graph: dict, *, gate: str, new_snapshot_hash: str,
                           new_graph_hash: str, kernel_writes=None) -> dict:
    """把 §5 处置落到台账（生产入口；`ledger` 需有 `events()` / `append()`）。

    `reanchor` ⇒ 追加 `snapshot_reanchored` 事件（不重确认）；`rev_increment` 的新
    `gate_decision` 由调用方持 plan 的 `rev` / `covers` / `repoint_writes` 签发。
    """
    plan = snapshot_change_plan(ledger.events(), graph, gate=gate,
                                new_snapshot_hash=new_snapshot_hash,
                                new_graph_hash=new_graph_hash,
                                kernel_writes=kernel_writes)
    if plan["action"] == "reanchor":
        ledger.append("snapshot_reanchored", payload=plan["event"])
    return plan


# ---------------------------------------------------------------- activation subset
_ACTIVATION = {
    "G1": {
        "I0": "G1", "I1": "G1", "I5": "G1", "I9": "G1", "I10": "G1",
        "I12": "G2", "I13": "S7", "I14": "G1",
    },
    "G2": {
        "I0": "G2", "I1": "G2", "I4": "G2", "I5": "G2", "I6": "G2", "I8": "G2",
        "I9": "G2", "I10": "G2", "I12": "G2", "I13": "S7", "I14": "G2",
    },
    "S7": {
        "I0": "S7", "I1": "S7", "I2": "S7", "I3": "S7", "I4": "S7", "I5": "S7",
        "I6": "S7", "I7": "S7", "I8": "S7", "I9": "S7", "I10": "S7", "I11": "S7",
        "I12": "S7", "I13": "S7", "I14": "S7",
    },
}


def _report_inv_failed(report, inv: str) -> bool:
    """从 validate.Report 的 items 推导单个不变量结果：有 FAIL ⇒ True，否则 False。"""
    for lvl, section, _msg in getattr(report, "items", []):
        tok = section.split()[0] if section else ""
        if lvl == "FAIL" and tok == inv:
            return True
    return False


def _report_structural_failed(report) -> bool:
    structural = {"Schema", "引用完整性", "端点类型", "原话保真"}
    return any(lvl == "FAIL" and section in structural
               for lvl, section, _msg in getattr(report, "items", []))


def _eval_result_of(ev_res: EvalResult):
    """EvalResult → (result, reason, code)。skipped 优先；fail 次之；否则 pass。"""
    if ev_res.status == "skipped":
        rc = ev_res.reason_code or "skipped"
        return "skipped", rc, rc
    if not ev_res.ok:
        fail_item = next((i for i in ev_res.items if i.result == "fail"), None)
        if fail_item:
            return "fail", fail_item.reason or fail_item.code, fail_item.code
        return "fail", "fail", ""
    return "pass", ev_res.reason_code or "evaluated", ""


def activation_subset(stage: str, graph: dict, events: list | None = None,
                      report=None, raw_dir=None) -> list:
    """机器可读「激活子集」：每条含 {invariant, result, stage, reason, code}。

    - S7：`report`（`validate.Report`）必传 —— I0–I11 行取全量 Report 的真实结果
      （本模块不复制不变量实现）；I12/I13/I14 取判定器真实结果；不再有 `not_wired`。
    - G1/G2：`rep.items` 不变；表内 / 补录的 S7 行（I13/I14）同样真实评估
      （无 events ⇒ `skipped(no_events_ledger)`）。
    """
    table = _ACTIVATION.get(stage) or {}
    if stage == "S7" and report is None:
        raise ValueError("activation_subset('S7'): 需要 validate.Report（不得无条件 pass）")
    if stage == "S7" and _report_structural_failed(report):
        return [EvalItem("S7", "fail", "S7", "structural_fail", "S7_STRUCTURAL_FAIL")]
    rows = []
    i12_res = evaluate_i12(graph)
    i13_res = evaluate_i13(graph, events)
    i14_res = evaluate_i14(graph, events, raw_dir=raw_dir)

    def real_row(inv: str, act_stage: str) -> EvalItem:
        if inv == "I12":
            res, reason, code = _eval_result_of(i12_res)
            return EvalItem(inv, res, act_stage, reason, code)
        if inv == "I13":
            res, reason, code = _eval_result_of(i13_res)
            return EvalItem(inv, res, "S7", reason, code)
        if inv == "I14":
            res, reason, code = _eval_result_of(i14_res)
            return EvalItem(inv, res, "S7" if act_stage == "S7" else act_stage,
                            reason, code)
        raise KeyError(inv)

    if stage == "S7":
        for inv, act_stage in table.items():
            if inv in ("I12", "I13", "I14"):
                rows.append(real_row(inv, act_stage))
                continue
            if inv.startswith("I") and inv[1:].isdigit() and 0 <= int(inv[1:]) <= 11:
                failed = _report_inv_failed(report, inv)
                rows.append(EvalItem(inv, "fail" if failed else "pass", act_stage,
                                     "validate_report", ""))
                continue
            rows.append(EvalItem(inv, "pass", act_stage, "validate_stage", ""))
        return rows

    for inv, act_stage in table.items():
        if inv in ("I13", "I14"):
            rows.append(real_row(inv, act_stage if inv == "I14" and act_stage != "S7"
                                 else "S7"))
            continue
        if inv == "I12":
            rows.append(real_row(inv, act_stage))
            continue
        rows.append(EvalItem(inv, "pass", act_stage, "validate_stage", ""))
    if stage in ("G1", "G2"):
        for inv in ("I13", "I14"):
            if not any(r.invariant == inv and r.stage == "S7" for r in rows):
                rows.append(real_row(inv, "S7"))
    return rows


# ---------------------------------------------------------------- G1 (D5)
def evaluate_g1(g: dict, events: list | None = None,
                spec_must_ask: Iterable[str] | None = None) -> EvalResult:
    r = EvalResult()
    cfg = _config()["thresholds"]
    nodes, out, inc = _index(g)
    needs = _by_type(g, "NEED")
    reqs = _by_type(g, "REQ")
    assumes = _by_type(g, "ASSUME")
    voices = _by_type(g, "VOICE")
    choices = _by_type(g, "CHOICE")
    drivers = _by_type(g, "DRIVER")
    options = _by_type(g, "OPTION")
    # A12 空真守卫
    if (not g.get("raw_requirement", "").strip() and not voices) or not needs or not options:
        r.fail("G1", "G1_EMPTY_TRUTH", "空真守卫：空输入不得全绿")
        return r
    if not drivers:
        r.fail("G1", "G1_NO_DRIVER", "空真守卫：0 DRIVER")
    for c in choices:
        if c.get("deadline_stage") not in (None, "GATE1", "GATE2"):
            r.fail("G1", "G1_CHOICE_NO_DEADLINE", f"CHOICE {c.get('id')} deadline_stage 非法")
    # 1 VOICE span 精确
    for v in voices:
        text = v.get("text", "")
        span = v.get("span") or []
        raw = g.get("raw_requirement", "")
        if len(span) != 2 or raw[span[0]:span[1]] != text:
            r.fail("G1", "G1_VOICE_SPAN", f"VOICE {v.get('id')} span 不精确")
    # 2 NEED 三字段
    for n in needs:
        for f in ("statement", "inference_basis", "falsifier"):
            if not str(n.get(f, "")).strip():
                r.fail("G1", "G1_NEED_FIELDS", f"NEED {n.get('id')} 缺字段 {f}")
    # 3 REQ acceptance + 可上溯
    for req in reqs:
        acc = req.get("acceptance") or []
        if not acc or any(not str(a).strip() for a in acc):
            r.fail("G1", "G1_REQ_ACCEPTANCE", f"REQ {req.get('id')} acceptance 不可验证")
        if not any(e.get("type") == "refines" for e in inc.get(req.get("id"), [])):
            r.fail("G1", "G1_REQ_UPSTREAM", f"REQ {req.get('id')} 不可上溯")
    # 4 低置信 NEED 与 must_ask 缺口
    must_ask = set(spec_must_ask or [])
    if spec_must_ask is None:
        spec_must_ask = []
    for n in needs:
        if n.get("confidence") == "low" and n.get("id") not in must_ask:
            r.fail("G1", "G1_LOW_CONFIDENCE_MUST_ASK", f"NEED {n.get('id')} 低置信未进 must_ask")
    # 5 ASSUME 依据与风险
    for a in assumes:
        if not str(a.get("basis", "")).strip() or not str(a.get("risk", "")).strip():
            r.fail("G1", "G1_ASSUME_BASIS", f"ASSUME {a.get('id')} 缺依据或风险")
    # 6 GATE1 CHOICE 非 pending
    for c in choices:
        if c.get("deadline_stage") == "GATE1" and c.get("status") == "pending":
            r.fail("G1", "G1_CHOICE_PENDING", f"CHOICE {c.get('id')} 仍 pending")
        if not c.get("deadline_stage"):
            r.fail("G1", "G1_CHOICE_NO_DEADLINE", f"CHOICE {c.get('id')} 缺 deadline_stage")
    # 7 REQ 数 / 派生比
    if len(reqs) > cfg["max_reqs"]:
        r.fail("G1", "G1_REQ_LIMIT", f"REQ 数量 {len(reqs)} > {cfg['max_reqs']}")
    ratio = (len(reqs) / len(needs)) if needs else 0
    if ratio > cfg["max_derivation_ratio"]:
        r.fail("G1", "G1_DERIVATION_RATIO", f"派生比 {ratio} > {cfg['max_derivation_ratio']}")
    # 8 无 stale
    from stale import stale_nodes
    if stale_nodes(g, events or []):
        r.fail("G1", "G1_STALE", "存在 stale 节点")
    if not r.items or not any(i.result == "fail" for i in r.items):
        r.items.append(EvalItem("G1", "pass", "G1", "ok", ""))
    return r


# ---------------------------------------------------------------- I12 (010 §4)
def evaluate_i12(g: dict) -> EvalResult:
    r = EvalResult()
    nodes, _, _ = _index(g)
    opt_ids = {n["id"] for n in g.get("nodes", []) if n.get("type") == "OPTION"}
    sh_ids = {n["id"] for n in _by_type(g, "SH")}
    need_ids = {n["id"] for n in _by_type(g, "NEED")}
    voice_ids = {n["id"] for n in _by_type(g, "VOICE")}
    hits = project.find_arch_choice(g)
    if len(hits) == 0:
        r.skipped("I12", "NO_ARCH_CHOICE", "G2")
    elif len(hits) > 1:
        r.fail("I12", "I12_MULTIPLE_ARCH", "多于一个架构选型题 → BLOCKED", "S4")
    # 2026-12-23（ADR-008 §4.1 / AC13 / BL-14）：C 类「形态 + 主体准入」判据覆盖
    # **全部 CHOICE**（值层题与架构选型题同口径）；`proxy_note` 的 id 引用子句仍限 P7。
    for c in _by_type(g, "CHOICE"):
        rec_obj = c.get("recommendation") or {}
        if not str(c.get("question", "")).strip():
            r.fail("I12", "I12_SHAPE", f"{c.get('id')} question 为空", "S4")
        for field_name in ("reason", "flip_condition"):
            if not str(rec_obj.get(field_name, "")).strip():
                r.fail("I12", "I12_SHAPE",
                       f"{c.get('id')} recommendation.{field_name} 为空", "S4")
        blob = " ".join(str(x or "") for x in
                        (c.get("question"), rec_obj.get("reason"),
                         rec_obj.get("flip_condition")))
        if _re.search(r"\{[^}]*\}", blob):
            r.fail("I12", "I12_SHAPE", f"{c.get('id')} 存在未解析占位符", "S4")
        for pat, pool in (("O-", opt_ids), ("N-", need_ids),
                          ("V-", voice_ids), ("SH-", sh_ids)):
            for ref in _re.findall(pat + r"\d{3}", blob):
                if ref not in pool:
                    r.fail("I12", "I12_SHAPE", f"{c.get('id')} 引用不存在 id {ref}", "S4")
        decider, beneficiary = c.get("decider"), c.get("beneficiary")
        if decider not in sh_ids or beneficiary not in sh_ids:
            r.fail("I12", "I12_SUBJECT",
                   f"{c.get('id')} decider/beneficiary 非 SH id", "S4")
        dec = nodes.get(decider) or {}
        if dec and not dec.get("can_express", False):
            r.fail("I12", "I12_SUBJECT",
                   f"{c.get('id')} decider {decider} can_express=false", "S4")
        if decider != beneficiary and not str(c.get("proxy_note") or "").strip():
            r.fail("I12", "I12_SUBJECT", f"{c.get('id')} proxy_note 为空", "S4")
    if len(hits) == 1:
        c = hits[0]
        rec = (c.get("recommendation") or {}).get("option")
        chosen = c.get("chosen")
        if rec not in opt_ids:
            r.fail("I12", "I12_RECOMMENDATION_NOT_OPTION", "recommendation.option 非 OPTION id", "S4")
        # ⑥ default_if_silent == recommendation.option（等式）
        if c.get("default_if_silent") != rec:
            r.fail("I12", "I12_DEFAULT_NOT_RECOMMENDATION",
                   "default_if_silent != recommendation.option", "S4")
        # ⑦ `proxy_note` 的 id 引用子句仍限 P7（架构选型题）
        decider, beneficiary = c.get("decider"), c.get("beneficiary")
        if decider != beneficiary:
            note = str(c.get("proxy_note") or "").strip()
            refs = [t for t in note.replace("，", " ").replace(",", " ").split()
                    if t.startswith(("V-", "N-"))]
            if not refs:
                r.fail("I12", "I12_SUBJECT", "proxy_note 未引用受益人 id", "S4")
            for ref in refs:
                node = nodes.get(ref)
                if node is None:
                    r.fail("I12", "I12_SUBJECT", f"proxy_note 引用不存在 id {ref}", "S4")
                else:
                    subj = node.get("subject") if node.get("type") == "NEED" else node.get("attributed_to")
                    if subj != beneficiary:
                        r.fail("I12", "I12_SUBJECT", f"proxy_note 引用非受益人 {ref}", "S4")
        if c.get("status") != "pending":
            option_ids = {o.get("option_id") for o in c.get("options") or []}
            if chosen not in opt_ids or chosen not in option_ids:
                r.fail("I12", "I12_CHOSEN_NOT_IN_OPTIONS", "chosen 未命中 option_id", "G2")
            if not c.get("info_snapshot_hash"):
                r.fail("I12", "I12_NO_INFO_SNAPSHOT_HASH", "架构题缺 info_snapshot_hash", "G2")
        # ④ chosen --selected_as--> ADR_x 且无另一 OPTION 也 selected_as 到 ADR_x
        if chosen in opt_ids:
            selected_targets = {e["to"] for e in g.get("edges", [])
                                if e.get("type") == "selected_as" and e.get("from") == chosen}
            for e in g.get("edges", []):
                if (e.get("type") == "selected_as" and e.get("from") != chosen
                        and e.get("to") in selected_targets):
                    r.fail("I12", "I12_ARCH_DUPLICATE_SELECTED",
                           f"同一 ADR 被两个 OPTION selected_as ({e.get('from')} / {chosen})", "G2")
        vcur = V_cur(g)
        if rec in vcur:
            r.fail("I12", "I12_RECOMMENDATION_VIOLATED", "recommendation 命中 V_cur", "S4")
        if chosen in vcur:
            r.fail("I12", "I12_CHOSEN_VIOLATED", "chosen 命中 V_cur", "G2")
    if r.status == "skipped":
        # 无架构选型题 ⇒ 保持 skipped（不得被后面的 pass 覆盖；skipped ≠ 通过）
        return r
    if not any(i.result == "fail" for i in r.items):
        r.status = "pass"
        r.items.append(EvalItem("I12", "pass", "G2", "ok", ""))
    return r


# ---------------------------------------------------------------- I13 (010 §4)
def _resolve_valid_event(choice: dict, events: list):
    snap = choice.get("info_snapshot_hash")
    cands = []
    for idx, ev in enumerate(events or []):
        body = _event_body(ev)
        if body.get("event") == "gate_decision" and body.get("snapshot_hash") == snap:
            cands.append((idx, body))
    if not cands:
        return None
    return cands[-1][1]


def evaluate_i13(g: dict, events: list | None = None) -> EvalResult:
    r = EvalResult()
    if not events:
        r.skipped("I13", "no_events_ledger", "S7")
        return r
    nodes, out, inc = _index(g)
    relaxes = [(e["from"], e["to"]) for e in g.get("edges", []) if e.get("type") == "relaxes"]
    if not relaxes:
        r.items.append(EvalItem("I13", "pass", "S7", "no_relaxes", ""))
        return r
    for adr_id, req_id in relaxes:
        expected = {q for q in E_disclose(g) if q[2] == req_id}
        if not expected:
            r.fail("I13", "I13_EXPECTATION_EMPTY", f"{adr_id}→{req_id} 期望集为空", "S7")
            continue
        for cid, opt_id, rid, effect in expected:
            c = nodes.get(cid) or {}
            ev = _resolve_valid_event(c, events)
            if ev is None:
                if not events:
                    r.fail("I13", "RELAX_CONFIRMATION_MISSING", f"缺确认 {cid}/{rid}", "S7")
                else:
                    r.fail("I13", "I13_NO_VALID_EVENT", f"无有效 gate_decision 事件 {cid}", "S7")
                continue
            matches = [x for x in ev.get("confirmed_conflicts") or []
                       if x.get("choice") == cid and x.get("chosen_option_id") == opt_id
                       and x.get("req") == rid and x.get("effect") == effect]
            if not matches:
                r.fail("I13", "RELAX_CONFIRMATION_MISSING", f"缺确认 {cid}/{rid}", "S7")
                continue
            conf = matches[0]
            req = nodes.get(rid) or {}
            if not basis_allowed(req.get("strength"), conf.get("basis"),
                                 ext_supported(g, rid)):
                r.fail("I13", "I13_BASIS_REJECTED", f"basis {conf.get('basis')} 不被接受", "S7")
            if conf.get("ext_supported") != ext_supported(g, rid):
                r.fail("I13", "I13_EXT_MISMATCH", "ext_supported 与重算不符", "S7")
            status = c.get("status")
            basis = conf.get("basis")
            if basis == "user_chosen" and status != "user_chosen":
                r.fail("I13", "I13_BASIS_STATUS_CONFLICT", "user_chosen 要求 status=user_chosen", "S7")
            if basis == "self_approved" and status != "defaulted":
                r.fail("I13", "I13_BASIS_STATUS_CONFLICT", "self_approved 要求 status=defaulted", "S7")
    if not any(i.result == "fail" for i in r.items):
        r.status = "pass"
        r.items.append(EvalItem("I13", "pass", "S7", "ok", ""))
    return r


# ---------------------------------------------------------------- I14 (008 §3)
_GATE_DECISION_REQUIRED_FIELDS = (
    "snapshot_hash", "covers", "disclosed", "unselectable", "expected_hash", "rev")


def _gate_decision_field_violations(events: list | None) -> list:
    """AC1（ADR-008）：每条 `gate_decision` 必含六个字段；有 `render_ref` ⇒ `render_hash` 必填。"""
    out = []
    for ev in events or []:
        body = _event_body(ev)
        if not isinstance(body, dict) or body.get("event") != "gate_decision":
            continue
        for f in _GATE_DECISION_REQUIRED_FIELDS:
            if f not in body:
                out.append(f"gate_decision 缺字段 {f}")
        if body.get("render_ref") and not body.get("render_hash"):
            out.append("gate_decision 有 render_ref 但缺 render_hash")
    return out


def evaluate_i14(g: dict, events: list | None = None, raw_dir=None) -> EvalResult:
    r = EvalResult()
    if not events:
        r.skipped("I14", "no_events_ledger", "G2")
        return r
    for msg in _gate_decision_field_violations(events):
        r.fail("I14", "I14_EVENT_FIELDS", msg, "G2")
    import snapshot as snap_mod
    nodes, _, _ = _index(g)
    for c in _by_type(g, "CHOICE"):
        if c.get("status") == "pending":
            continue
        cid = c["id"]
        # ② chosen 必须在该题 options[].option_id 中恰好命中一个（BL-17 / AC12）
        option_ids = [o.get("option_id") for o in c.get("options") or []]
        if option_ids.count(c.get("chosen")) != 1:
            r.fail("I14", "I14_CHOSEN_NOT_UNIQUE",
                   f"CHOICE {cid} chosen 未唯一命中 option_id", "G2")
            continue
        ev = _resolve_valid_event(c, events)
        if ev is None:
            r.fail("I14", "I14_NO_EVENT", f"CHOICE {cid} 无有效 gate_decision", "G2")
            continue
        snap_hash = ev.get("snapshot_hash")
        try:
            g_snap = snap_mod.graph_for_snapshot(events, snap_hash, raw_dir=raw_dir)
        except Exception as exc:  # SnapshotError / 其他
            code = getattr(exc, "code", "SNAPSHOT_FAILED")
            r.fail("I14", code, f"快照重建失败：{exc}", "G2")
            continue
        expected = {q for q in E_disclose(g_snap) if q[0] == cid}
        rows = [x for x in ev.get("disclosed") or [] if x.get("choice") == cid]
        actual = {(cid, x.get("chosen_option_id"), x.get("req"), x.get("effect"))
                  for x in rows}
        if actual != expected:
            r.fail("I14", "I14_DISCLOSURE_MISMATCH", f"{cid} 披露集不相等", "G2")
        # AC11：I14 消费 disclosed[].verdict（P3 first-match 重算值比对）
        for x in rows:
            want = verdict(g_snap, cid, x.get("chosen_option_id"), x.get("req"))
            if x.get("verdict") != want:
                r.fail("I14", "I14_VERDICT_MISMATCH",
                       f"{cid}/{x.get('req')} 披露 verdict={x.get('verdict')!r} != 重算 {want}",
                       "G2")
        covers = set(ev.get("covers") or [])
        bound = {x["id"] for x in _by_type(g_snap, "CHOICE")
                 if x.get("status") != "pending" and x.get("info_snapshot_hash") == snap_hash}
        if covers != bound:
            r.fail("I14", "I14_COVERS_MISMATCH", "covers[] 与 info_snapshot_hash 不一致", "G2")
        # §3 I14：unselectable[] 投影 == π_o(E_unselect(快照图))（G2 条件 4 与 S7 共用）
        got_uns = set(ev.get("unselectable") or [])
        expected_uns = {o for (o, _d) in E_unselect(g_snap)}
        if got_uns != expected_uns:
            r.fail("I14", "I14_UNSELECTABLE_MISMATCH",
                   f"{cid} unselectable[] 与快照图 E_unselect 不相等", "G2")
        # AC5 文本保真（价值层题；架构题由 ADR-010 §2 派生校验，不归 I14）
        arch_ids = {x["id"] for x in project.find_arch_choice(g_snap)}
        if cid not in arch_ids:
            snap_choice = next((x for x in _by_type(g_snap, "CHOICE")
                                if x.get("id") == cid), None)
            opt = _chosen_option(snap_choice) if snap_choice else None
            if opt is None:
                r.fail("I14", "I14_TEXT_MISMATCH",
                       f"{cid} 快照图中取不到 chosen 选项", "G2")
            else:
                for x in rows:
                    for field_name in ("label", "difference", "consequence"):
                        if x.get(field_name) != opt.get(field_name):
                            r.fail("I14", "I14_TEXT_MISMATCH",
                                   f"{cid} 披露文本 {field_name} 与快照图选项不一致", "G2")
                            break
        if ev.get("expected_hash") != expected_hash(g_snap):
            r.fail("I14", "I14_EXPECTED_HASH", "expected_hash 不符", "G2")
    if not any(i.result == "fail" for i in r.items):
        r.status = "pass"
        r.items.append(EvalItem("I14", "pass", "G2", "ok", ""))
    return r


# ---------------------------------------------------------------- G2 (7 conditions)
def evaluate_g2(g: dict, events: list | None = None, raw_dir=None) -> EvalResult:
    r = EvalResult()
    nodes, out, inc = _index(g)
    options = _by_type(g, "OPTION")
    drivers = _by_type(g, "DRIVER")
    choices = _by_type(g, "CHOICE")
    tensions = _by_type(g, "TENSION")
    # 条件 1 三维 P9
    diff_ok = len(options) >= 2 and any(
        structural_difference(a, b)
        for i, a in enumerate(options) for b in options[i + 1:])
    if not diff_ok:
        r.fail("G2", "G2_COND1_STRUCTURAL_DIFF", "条件 1：OPTION≥2 且至少一对满足 P9", "G2")
    # 条件 2 评估全覆盖 & (OPTION,DRIVER) 恰一条 assesses
    if not drivers:
        r.fail("G2", "G2_COND2_NO_DRIVER", "条件 2：DRIVER 为空", "G2")
    for opt in options:
        for drv in drivers:
            n = [e for e in g.get("edges", []) if e.get("type") == "assesses"
                 and e.get("from") == drv["id"] and e.get("to") == opt["id"]]
            if len(n) != 1:
                r.fail("G2", "G2_COND2_ASSESSES_COUNT", f"({opt['id']},{drv['id']}) assesses 边数={len(n)}", "G2")
    # 条件 3 TENSION disposition
    for t in tensions:
        if not str(t.get("disposition", "")).strip():
            r.fail("G2", "G2_COND3_TENSION_DISPOSITION", f"TENSION {t.get('id')} disposition 为空", "G2")
    # 条件 4 快照图求值（D2-3：events 存在时不得回落当前图）
    eval_graph = g
    ev_snap = None
    if events is not None:
        import snapshot as snap_mod
        for ev in events:
            body = _event_body(ev)
            if body.get("event") == "gate_decision" and body.get("gate") == "G2":
                ev_snap = body
        if ev_snap is None or not ev_snap.get("snapshot_hash"):
            r.fail("G2", "SNAPSHOT_NOT_FOUND", "条件 4：无 G2 gate_decision 快照 ⇒ 不得回落当前图", "G2")
            eval_graph = {"nodes": [], "edges": []}
        else:
            try:
                eval_graph = snap_mod.graph_for_snapshot(events, ev_snap.get("snapshot_hash"),
                                                         raw_dir=raw_dir)
            except Exception as exc:
                r.fail("G2", getattr(exc, "code", "SNAPSHOT_FAILED"), f"快照重建失败：{exc}", "G2")
                eval_graph = {"nodes": [], "edges": []}
        # 条件 4 合取项：unselectable[] 与 π_o(E_unselect(快照图)) 相等
        if ev_snap is not None:
            expected_uns = {o for (o, _d) in E_unselect(eval_graph)}
            got_uns = set(ev_snap.get("unselectable") or [])
            if got_uns != expected_uns:
                r.fail("G2", "G2_COND4_UNSELECTABLE",
                       "unselectable[] 与快照图 E_unselect 投影不相等", "G2")
    for (o_id, d_id) in E_unselect(eval_graph):
        note = None
        for e in eval_graph.get("edges", []):
            if e.get("type") == "assesses" and e.get("from") == d_id and e.get("to") == o_id:
                note = e.get("note")
        if note is None or not str(note).strip():
            r.fail("G2", "G2_COND4_NOTE_EMPTY", f"assesses({d_id}→{o_id}).note 为空", "G2")
    # 条件 5 GATE2 已决 + chosen 唯一命中 + 架构题 defaulted 的 basis 口径
    for c in choices:
        if c.get("deadline_stage") == "GATE2":
            if c.get("status") == "pending":
                r.fail("G2", "G2_COND5_PENDING", f"GATE2 CHOICE {c.get('id')} 仍 pending", "G2")
            ids = [o.get("option_id") for o in c.get("options") or []]
            if ids.count(c.get("chosen")) != 1:
                r.fail("G2", "G2_COND5_CHOSEN", f"chosen 未唯一命中 option_id ({c.get('id')})", "G2")
    for c in project.find_arch_choice(g):
        if c.get("status") == "defaulted":
            ev = _resolve_valid_event(c, events) if events else None
            if ev is None:
                r.items.append(EvalItem("I12", "skipped", "G2", "no_valid_event",
                                        "ARCH_DEFAULT_BASIS_SKIPPED"))
                continue
            bases = {x.get("basis") for x in (ev.get("confirmed_conflicts") or [])
                     if x.get("choice") == c.get("id")}
            if "self_approved" not in bases:
                r.fail("G2", "G2_COND5_ARCH_DEFAULT_BASIS",
                       f"架构题 defaulted 要求 basis=self_approved（{c.get('id')}）", "G2")
    # 条件 6 四联
    for c in choices:
        if c.get("status") == "pending":
            continue
        opt = _chosen_option(c)
        if opt is None:
            continue
        conflicts = []
        for im in opt.get("impact") or []:
            if im.get("effect") != "undermine":
                continue
            req = nodes.get(im.get("req_id")) or {}
            conflicts.append((c["id"], opt.get("option_id"), im.get("req_id"), req))
        if not conflicts:
            continue
        if events is not None and not c.get("info_snapshot_hash"):
            r.fail("G2", "G2_COND6_B", f"{c['id']} 缺 info_snapshot_hash（无披露列表）", "G2")
            continue
        ev = _resolve_valid_event(c, events) if events else None
        if ev is None:
            if events is not None:
                r.fail("G2", "G2_COND6_A", f"{c['id']} 无 kernel 签发记录", "G2")
            else:
                r.fail("G2", "G2_COND6_A", f"{c['id']} 无 kernel 签发记录（缺 events）", "G2")
            continue
        # (b) 正式口径（ADR-008 §3 I14 / §4 / ADR-009 条件 6(b)，2026-12-23 Accepted 后放松降级）：
        # 冲突项须出现在 c.info_snapshot_hash 指向的 gate_decision 的 disclosed[] 中，
        # 且 disclosed[] 四元组与图侧 E_disclose(快照图) 的期望集相等。
        if not c.get("info_snapshot_hash") or c.get("info_snapshot_hash") != ev.get("snapshot_hash"):
            r.fail("G2", "G2_COND6_B", f"{c['id']} 披露列表缺失或 snapshot_hash 不符", "G2")
        else:
            import snapshot as _snap
            try:
                g_snap = _snap.graph_for_snapshot(events, ev.get("snapshot_hash"),
                                                  raw_dir=raw_dir)
            except Exception as exc:
                r.fail("G2", "G2_COND6_B", f"{c['id']} 快照重建失败：{exc}", "G2")
            else:
                expected = {q for q in E_disclose(g_snap) if q[0] == c["id"]}
                actual = {(c["id"], x.get("chosen_option_id"), x.get("req"), x.get("effect"))
                          for x in ev.get("disclosed") or [] if x.get("choice") == c["id"]}
                if actual != expected:
                    r.fail("G2", "G2_COND6_B",
                           f"{c['id']} disclosed[] 与快照图 E_disclose 期望集不相等", "G2")
        for cid, oid, rid, req in conflicts:
            matches = [x for x in ev.get("confirmed_conflicts") or []
                       if x.get("choice") == cid and x.get("chosen_option_id") == oid
                       and x.get("req") == rid and x.get("effect") == "undermine"]
            if not matches:
                r.fail("G2", "G2_COND6_C", f"{cid}/{rid} 缺确认记录", "G2")
                continue
            if not basis_allowed(req.get("strength"), matches[0].get("basis"),
                                 ext_supported(g, rid)):
                r.fail("G2", "G2_COND6_C", f"{cid}/{rid} basis 不被接受", "G2")
            if ext_supported(g, rid):
                r.fail("G2", "G2_COND6_D", f"{cid}/{rid} 被 EXT 支撑（I8）", "G2")
    # 条件 7 激活子集全绿 + stale 空
    from stale import stale_nodes
    if stale_nodes(g, events or []):
        r.fail("G2", "G2_COND7_STALE", "stale 非空", "G2")
    # AC8 / I8 优先级：I12⑤ 拦 violated 推荐/选中
    vcur = V_cur(g)
    for c in choices:
        rec = (c.get("recommendation") or {}).get("option")
        if rec in vcur:
            r.fail("G2", "G2_COND4_VIOLATED", f"{c.get('id')} recommendation 命中 violated", "G2")
        if c.get("chosen") in vcur:
            r.fail("G2", "G2_COND4_VIOLATED", f"{c.get('id')} chosen 命中 violated", "G2")
    # B1 接线：I12 ①–⑨ 与 I14 在 G2 激活
    i12 = evaluate_i12(g)
    for it in i12.items:
        if it.result == "fail":
            r.fail("I12", it.code, it.reason, "G2")
    i14 = evaluate_i14(g, events, raw_dir=raw_dir)
    if i14.status == "skipped":
        r.items.append(EvalItem("I14", "skipped", "G2", i14.reason_code or "no_events_ledger",
                                i14.reason_code or "no_events_ledger"))
    else:
        for it in i14.items:
            if it.result == "fail":
                r.fail("I14", it.code, it.reason, "G2")
    if not any(i.result == "fail" for i in r.items):
        r.status = "pass"
        r.items.append(EvalItem("G2", "pass", "G2", "ok", ""))
    return r


# ---------------------------------------------------------------- skipped / release readiness
def skipped_payload(reason_code: str, scope: str) -> dict:
    return {"result": "skipped", "reason_code": reason_code, "scope": scope}


def release_readiness(items: Iterable[EvalItem | dict]) -> dict:
    """发布就绪判定纯函数（唯一消费方 = `design-s7-release-gate`）。"""
    blockers = []
    for it in items:
        d = it.to_dict() if isinstance(it, EvalItem) else dict(it)
        if d.get("result") in ("fail", "skipped", "not_wired"):
            blockers.append(d)
    return {
        "releasable": len(blockers) == 0,
        "blockers": blockers,
        "consumer": "design-s7-release-gate",
    }
