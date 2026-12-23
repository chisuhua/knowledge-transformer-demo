"""S7 测试夹具（非 test_ 前缀，不被 discover 收集）。"""
import copy
import json
import pathlib

DESIGN = pathlib.Path(__file__).resolve().parents[1]
SAMPLE = DESIGN / "sample" / "graph.json"
CASE = DESIGN / "case" / "graph.json"

import gate_predicates as gp  # noqa: E402


def load_graph(path):
    return json.loads(pathlib.Path(path).read_text(encoding="utf-8"))


def full_s7_ledger(g):
    """合成台账：全图一次 patch_applied + 每个 info_snapshot_hash 一条 gate_decision。"""
    ops = [{"op": "add_node", "node": copy.deepcopy(n)} for n in g["nodes"]]
    # 台账重放（snapshot._apply_op）用平铺 add_edge 形态
    ops += [dict({"op": "add_edge"}, **copy.deepcopy(e)) for e in g["edges"]]
    rows = [{"event": "patch_applied", "payload": {"ops": ops}}]
    g_snap = {"nodes": copy.deepcopy(g["nodes"]), "edges": copy.deepcopy(g["edges"])}
    snaps = []
    for c in g["nodes"]:
        if c.get("type") == "CHOICE" and c.get("status") != "pending":
            s = c.get("info_snapshot_hash")
            if s not in snaps:
                snaps.append(s)
    for i, snap in enumerate(snaps, start=1):
        covered = [c["id"] for c in g["nodes"]
                   if c.get("type") == "CHOICE" and c.get("status") != "pending"
                   and c.get("info_snapshot_hash") == snap]
        disclosed = []
        for q in sorted(gp.E_disclose(g_snap)):
            if q[0] not in covered:
                continue
            cnode = next((n for n in g_snap["nodes"] if n.get("id") == q[0]), {})
            opt = next((o for o in cnode.get("options") or []
                        if o.get("option_id") == q[1]), {})
            req = next((n for n in g_snap["nodes"] if n.get("id") == q[2]), {})
            row = {"choice": q[0], "chosen_option_id": q[1], "req": q[2],
                   "effect": q[3], "req_strength": req.get("strength"),
                   "ext_supported": gp.ext_supported(g_snap, q[2]),
                   "verdict": gp.verdict(g_snap, q[0], q[1], q[2])}
            for field_name in ("label", "difference", "consequence"):
                if field_name in opt:
                    row[field_name] = opt[field_name]
            disclosed.append(row)
        rows.append({
            "event": "gate_decision", "gate": "G2", "rev": i,
            "snapshot_hash": snap, "covers": covered, "disclosed": disclosed,
            "unselectable": sorted({o for o, _ in gp.E_unselect(g_snap)}),
            "expected_hash": gp.expected_hash(g_snap),
            "confirmed_conflicts": [],
        })
    return rows


def write_graph(g, tmpdir):
    p = pathlib.Path(tmpdir) / "graph.json"
    p.write_text(json.dumps(g, ensure_ascii=False), encoding="utf-8")
    return str(p)
