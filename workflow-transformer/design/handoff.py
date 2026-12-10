#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""设计编译器 → 实施计划编译器 的接口契约导出器

从 graph.json 生成 handoff.json（唯一事实源是图，不读 artifact）。
用法: python3 design/handoff.py design/<case>/graph.json
"""
import hashlib, json, os, sys

EXCLUDED = {"as_is": "not_provided", "effort": "not_provided",
            "schedule": "not_provided", "resources": "not_provided"}
FEEDBACK = {"channel": "PLAN_FEEDBACK",
            "required_fields": ["handoff_id", "design_hash", "element_id", "kind", "evidence"],
            "kinds": ["infeasible", "design_conflict", "estimate_blowup"]}


def canon(o):
    return json.dumps(o, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def h(o):
    return "sha256:" + hashlib.sha256(canon(o).encode()).hexdigest()[:16]


def export(graph_path):
    with open(graph_path, encoding="utf-8") as f:
        g = json.load(f)
    nodes = {n["id"]: n for n in g["nodes"]}
    by = lambda t: [n for n in g["nodes"] if n["type"] == t]
    edges = g["edges"]
    dip = [n["design_invariants"] for n in by("DESIGN")]
    global_inv = [x for sub in dip for x in sub]

    elements = []
    for e in by("ELEM"):
        d = {"id": e["id"], "name": e["name"], "kind": e["kind"],
             "responsibility": e["responsibility"],
             "source_reqs": e["source_reqs"],
             "depends_on": [x["to"] for x in edges
                            if x["type"] == "depends_on" and x["from"] == e["id"]]}
        if e.get("design_invariants") or global_inv:
            d["design_invariants"] = global_inv
        if e.get("provenance"):
            d["provenance"] = e["provenance"]
        elements.append(d)

    interfaces = []
    for e in by("ELEM"):
        if e["kind"] != "interface":
            continue
        prov = [x["from"] for x in edges if x["type"] == "exposes" and x["to"] == e["id"]]
        cons = [x["from"] for x in edges if x["type"] == "consumes" and x["to"] == e["id"]]
        ops = []
        for dn in by("DESIGN"):
            for i in dn.get("interfaces", []):
                if i["id"] == e["id"]:
                    ops.extend(i.get("operations", []))
        interfaces.append({"id": e["id"], "provider": prov[0] if prov else "",
                           "consumer": cons[0] if cons else "",
                           "purpose": e["responsibility"], "operations": ops})

    adrs = by("ADR")
    return {
        "contract_version": "1.0",
        "design_id": "D-" + h(g)[7:15],
        "design_hash": h(g),
        "approved_by": adrs[0].get("approved_by", "human") if adrs else "human",
        "goal": g.get("goal", ""),
        "out_of_scope": g.get("out_of_scope", []),
        "elements": elements,
        "interfaces": interfaces,
        "acceptance": [{"req_id": r["id"], "statement": r["statement"],
                        "strength": r.get("strength", "soft"),
                        "criteria": r["acceptance"]} for r in by("REQ")],
        "milestones": [{"id": m["id"], "deliverable": m["deliverable"],
                        "verifies_reqs": m["verifies_reqs"],
                        "exit_criteria": m["exit_criteria"]} for m in by("MS")],
        "measurements": [{"req_id": d["source_ref"],
                          "driver_id": d["id"],
                          "method": d["measurement"]["method"],
                          "verifiable": d["measurement"].get("verifiable", True),
                          "proxy": d["measurement"].get("proxy", "")}
                         for d in by("DRIVER")
                         if d.get("measurement") and d.get("source_ref") in {r["id"] for r in by("REQ")}],
        "adrs": [{"id": a["id"], "status": a["status"], "decision": a["decision"],
                  "negative_consequences": a["consequences"]["negative"]} for a in adrs],
        "excluded": dict(EXCLUDED),
        "feedback": dict(FEEDBACK),
    }


if __name__ == "__main__":
    gp = sys.argv[1]
    rec = export(gp)
    out = os.path.join(os.path.dirname(os.path.abspath(gp)), "handoff.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(rec, f, ensure_ascii=False, indent=2)
    print("handoff 导出:", out, "| design_hash", rec["design_hash"],
          "| elements", len(rec["elements"]), "| acceptance", len(rec["acceptance"]))
