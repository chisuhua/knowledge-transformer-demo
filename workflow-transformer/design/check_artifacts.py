#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""设计编译器 · artifact 一致性校验

做两层：
  A. 每份 artifact 用对应 JSON Schema 校验
  B. 与源图做往返比对（投影可逆），并校验内容寻址链

用法:
    python3 design/check_artifacts.py [graph.json]
"""
import datetime
import hashlib
import json
import os
import re
import sys

from jsonschema import Draft202012Validator, FormatChecker
from referencing import Registry, Resource
from referencing.jsonschema import DRAFT202012

HERE = os.path.dirname(os.path.abspath(__file__))
SCHEMA_DIR = os.path.join(HERE, "schema")

SCHEMA_OF = {
    "spec": "spec", "driver-set": "driver-set",
    "decision-matrix": "decision-matrix", "adr": "adr",
    "arch-doc": "arch-doc", "work-breakdown": "work-breakdown",
}


def canon(o):
    return json.dumps(o, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def h(o):
    """ADR-design-004：`created_at` 移出内容哈希域（非变异剔顶层键）。"""
    if isinstance(o, dict) and "created_at" in o:
        o = {k: v for k, v in o.items() if k != "created_at"}
    return "sha256:" + hashlib.sha256(canon(o).encode()).hexdigest()[:16]


_CANON_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
KNOWN_TYPES = {"Spec", "DriverSet", "Option", "DecisionMatrix", "ADR", "Design",
               "IntentBrief", "ArchDoc", "WorkBreakdown"}


def is_canonical_clock(s):
    if not isinstance(s, str) or not _CANON_RE.fullmatch(s):
        return False
    try:
        datetime.datetime(int(s[0:4]), int(s[5:7]), int(s[8:10]),
                          int(s[11:13]), int(s[14:16]), int(s[17:19]))
    except ValueError:
        return False
    return True


def check_completeness(arts, gp, check):
    """ADR-design-004 决策 5 的完整性补偿（规范串 / 同值 / 对 run_clock / 全量 inputs）。"""
    stamps = {}
    for key, obj in arts.items():
        if obj.get("type") not in KNOWN_TYPES or "stage_view" in obj or obj.get("diagnostic") is True:
            check(False, f"非终态 artifact：{key}.json")
            continue
        stamps[key] = obj.get("created_at")
    for key, v in stamps.items():
        check(is_canonical_clock(v), f"created_at 非规范串：{key}.json={v!r}")
    vals = set(stamps.values())
    check(len(vals) == 1, f"created_at 跨 artifact 不一致：{sorted(map(str, vals))[:3]}")

    ids = {k: v.get("id") for k, v in arts.items() if isinstance(v, dict)}
    base_of = {"driver-set": "spec", "intent-brief": "driver-set",
               "adr": "decision-matrix", "design": "adr",
               "arch-doc": "design" if "design" in arts else "adr",
               "work-breakdown": "arch-doc"}
    expected = {}
    if "spec" in arts:
        expected["spec"] = set()
    for key, up in base_of.items():
        if key in arts and up in ids and ids.get(up):
            expected[key] = {ids[up]}
    if "decision-matrix" in arts and ids.get("driver-set"):
        expected["decision-matrix"] = {ids["driver-set"]} | {
            ids[k] for k in ids if k.startswith("option-")}
    opt_keys = [k for k in arts if k.startswith("option-")]
    if opt_keys and ids.get("intent-brief"):
        for k in opt_keys:
            expected[k] = {ids["intent-brief"]}

    by_id = {v.get("id"): v for v in arts.values() if isinstance(v, dict)}
    for key, want in expected.items():
        obj = arts[key]
        got = [x.get("artifact_id") for x in obj.get("inputs", [])]
        check(set(got) == want,
              f"inputs 边集合不一致：{key}.json got={sorted(map(str, got))} want={sorted(want)}")
        for x in obj.get("inputs", []):
            up = by_id.get(x.get("artifact_id"))
            if up is None or x.get("hash") != h(up):
                check(False, f"inputs hash 不一致：{key}.json->{x.get('artifact_id')}")

    ev_path = os.path.join(os.path.dirname(os.path.abspath(gp)), "events.jsonl")
    if os.path.isfile(ev_path):
        rows, bad = [], False
        for line in open(ev_path, encoding="utf-8"):
            if not line.strip():
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                bad = True
        check(not bad, "台账 JSON 损坏")
        clocks, seen = [], set()
        for r in rows:
            if r.get("event") != "run_clock":
                continue
            c = (r.get("payload") or {}).get("clock", r.get("clock"))
            rid = r.get("run_id")
            if rid in seen:
                check(False, f"run_clock 重复：run_id={rid}")
            seen.add(rid)
            clocks.append(c)
            check(is_canonical_clock(c), f"run_clock 非规范：{c!r}")
        for c in clocks:
            check(c in vals, f"created_at 与 run_clock 不一致：{c!r}")


def registry():
    res = []
    for n in sorted(os.listdir(SCHEMA_DIR)):
        if n.endswith(".schema.json"):
            c = json.load(open(os.path.join(SCHEMA_DIR, n), encoding="utf-8"))
            res.append((c["$id"], Resource.from_contents(c, default_specification=DRAFT202012)))
    return Registry().with_resources(res)


def main():
    gp = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "sample", "graph.json")
    g = json.load(open(gp, encoding="utf-8"))
    d = os.path.join(os.path.dirname(os.path.abspath(gp)), "artifacts")
    reg = registry()
    fails, oks = [], []

    def check(cond, msg):
        (oks if cond else fails).append(msg)

    # ---- A. schema ----
    arts = {}
    if not os.path.isdir(d):
        check(False, "artifacts 缺 spec（目录不存在）")
        print(f"\n=== artifact 一致性校验 ({os.path.basename(gp)}) ===")
        for m in fails:
            print("  [FAIL]", m)
        return 1
    for fn in sorted(os.listdir(d)):
        if not fn.endswith(".json"):
            continue
        obj = json.load(open(os.path.join(d, fn), encoding="utf-8"))
        if obj.get("type") not in KNOWN_TYPES:
            check(False, f"非终态 artifact：{fn}")
            continue
        key = {"Spec": "spec", "DriverSet": "driver-set", "Option": "option",
               "DecisionMatrix": "decision-matrix", "ADR": "adr", "Design": "design",
               "IntentBrief": "intent-brief",
               "ArchDoc": "arch-doc", "WorkBreakdown": "work-breakdown"}[obj["type"]]
        schema = json.load(open(os.path.join(SCHEMA_DIR, key + ".schema.json"),
                                encoding="utf-8"))
        errs = list(Draft202012Validator(schema, registry=reg,
                                         format_checker=FormatChecker()).iter_errors(obj))
        check(not errs, f"schema:{fn} " + ("通过" if not errs else str(errs[0].message)))
        arts[fn.replace(".json", "")] = obj

    # ---- A.5 完整性补偿（§5）----
    check_completeness(arts, gp, check)

    required = ("spec", "driver-set", "decision-matrix", "adr", "arch-doc", "work-breakdown")
    if not all(k in arts for k in required):
        check(False, "artifacts 缺 spec（或缺少必需终态 artifact）")
        print(f"\n=== artifact 一致性校验 ({os.path.basename(gp)}) ===")
        for m in fails:
            print("  [FAIL]", m)
        return 1

    # ---- B. 往返一致性 ----
    spec = arts["spec"]
    ds = arts["driver-set"]
    dm = arts["decision-matrix"]
    adr = arts["adr"]
    arch = arts["arch-doc"]
    wb = arts["work-breakdown"]
    opts = {k: v for k, v in arts.items() if k.startswith("option-")}

    g_req = {n["id"] for n in g["nodes"] if n["type"] == "REQ"}
    g_need = {n["id"] for n in g["nodes"] if n["type"] == "NEED"}
    g_drv = {n["id"] for n in g["nodes"] if n["type"] == "DRIVER"}
    g_opt = {n["id"] for n in g["nodes"] if n["type"] == "OPTION"}
    g_elem = {n["id"] for n in g["nodes"] if n["type"] == "ELEM"}
    g_ms = {n["id"] for n in g["nodes"] if n["type"] == "MS"}

    check({r["id"] for r in spec["reqs"]} == g_req, "Spec.reqs 与图 REQ 集合一致")
    check({r["id"] for r in spec["needs"]} == g_need, "Spec.needs 与图 NEED 集合一致")
    check({x["id"] for x in ds["drivers"]} == g_drv, "DriverSet.drivers 与图 DRIVER 一致")
    check(set(opts.keys()).__len__() == len(g_opt), "Option 份数与图 OPTION 数一致")

    # 决策矩阵覆盖：以**源图 assesses 边集合**为准（ADR-003 §1）——
    # 不得以「投影器刚写出的矩阵」自证（那会把「投影器漏写一格」判成通过）。
    g_pairs = {(e["from"], e["to"]) for e in g["edges"] if e["type"] == "assesses"}
    art_pairs = {(d, o) for o, row in dm["matrix"].items() for d in row}
    check(art_pairs == g_pairs,
          f"决策矩阵单元格集合与源图 assesses 一致（{len(art_pairs)} vs {len(g_pairs)}）")
    # 候选归属：以**源图 selected_as / rejected_in 边集合**为准（ADR-003 §1 / AC9）——
    # 不得用 `dm.recommendation.option` 代替「被选中」：那会在「推荐 A、用户选 B」时误报 FAIL。
    g_selected = {e["from"] for e in g["edges"] if e["type"] == "selected_as"}
    g_rejected = {e["from"] for e in g["edges"] if e["type"] == "rejected_in"}
    check((g_selected | g_rejected) >= g_opt,
          "所有候选均被归属（源图 selected_as / rejected_in）")
    # 架构元素与图一致，且都有依据
    check({e["id"] for e in arch["elements"]} == g_elem, "ArchDoc.elements 与图 ELEM 一致")
    check(all(e["justified_by"] for e in arch["elements"]), "每个架构元素都有 ADR 依据")
    check({m["id"] for m in wb["milestones"]} == g_ms, "WorkBreakdown 与图 MS 一致")
    # graph_hash 与图一致
    check(arch["graph_hash"] == h(g), "ArchDoc.graph_hash 与源图哈希一致")
    # 内容寻址链
    check(bool(ds["inputs"]) and ds["inputs"][0]["hash"] == h(spec),
          "DriverSet.inputs 指向的 Spec 哈希一致")
    check(bool(adr["inputs"]) and adr["inputs"][0]["hash"] == h(dm),
          "ADR.inputs 指向的 DecisionMatrix 哈希一致")
    if "design" in arts:
        dsn = arts["design"]
        check(bool(arch["inputs"]) and arch["inputs"][0]["hash"] == h(dsn),
              "ArchDoc.inputs 指向的 Design 哈希一致")
        check(dsn["adr_ref"] in {a["id"] for a in adr["adrs"]}, "Design.adr_ref 指向真实 ADR")
        check({d["element_id"] for d in dsn["decomposition"]} == g_elem,
              "Design.decomposition 与图 ELEM 一致")
        check(len(dsn["mitigations"]) >= len(adr["adrs"][0]["consequences"]["negative"]),
              "Design.mitigations 覆盖全部负面后果")

    if "intent-brief" in arts:
        ib = arts["intent-brief"]
        check(len(ib["entries"]) == len(g_drv), "IntentBrief.entries 覆盖全部 DRIVER")
        covered = ({x["id"] for e in ib["entries"] for x in e.get("needs", [])}
                   | {b["need_id"] for b in ib["blind_spots"]})
        check(covered >= g_need, "IntentBrief 覆盖全部 NEED（含盲区标注）")
        check(all(o.get("inputs") and o["inputs"][0]["hash"] == h(ib) for o in opts.values()),
              "每个 Option 的 inputs 指向 IntentBrief")
        served = {sv["need_id"] for o in opts.values() for sv in o.get("serves", [])}
        check(served >= g_need, "每个 NEED 都有候选方案承接")
        hard = [e for e in ib["entries"] if e["strength"] == "hard"]
        check(len(hard) >= 1, "IntentBrief 标注了硬需求（{} 条）".format(len(hard)))
    check(bool(wb["inputs"]) and wb["inputs"][0]["hash"] == h(arch),
          "WorkBreakdown.inputs 指向的 ArchDoc 哈希一致")

    print(f"\n=== artifact 一致性校验 ({os.path.basename(gp)}) ===")
    for m in oks:
        print("  [ OK ]", m)
    for m in fails:
        print("  [FAIL]", m)
    print(f"\n  结果: {'通过' if not fails else '未通过'}  (FAIL={len(fails)}, OK={len(oks)})")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())