# -*- coding: utf-8 -*-
"""计划夹具生成：从 handoff 推导工作包、估算、验证规格（含全部验收判据）"""
import json, os, sys
sys.path.insert(0, "plan"); sys.path.insert(0, "exec")
from cpm import cpm
from exec_kernel import Fx

def build(case, base_days=3.0):
    h = json.load(open("design/%s/handoff.json" % case, encoding="utf-8"))
    acc = {a["req_id"]: a for a in h["acceptance"]}
    meas = {}
    for m in h.get("measurements", []):
        meas.setdefault(m["req_id"], m)
    elems = h["elements"]
    idx = {e["id"]: "WP-%03d" % (i + 1) for i, e in enumerate(elems)}
    wps, efforts, ver = [], [], []
    for i, e in enumerate(elems, 1):
        wid = "WP-%03d" % i
        m = round(base_days + i * 0.5, 1)
        completion = [{"req_id": r, "criterion": acc[r]["criteria"][0]}
                      for r in e["source_reqs"] if r in acc]
        wps.append({"id": wid, "name": e["name"], "element_id": e["id"],
                    "deliverable": e["responsibility"],
                    "depends_on": [idx[d] for d in e.get("depends_on", []) if d in idx],
                    "completion": completion,
                    "consumes": [{"capacity_id": "CAP-001", "days": m}]})
        efforts.append({"id": "EF-%03d" % i, "wp_id": wid, "optimistic": round(m*0.7,1),
                        "likely": m, "pessimistic": round(m*1.6,1),
                        "method": "analogy", "confidence": "medium"})
        for c in completion:
            r = c["req_id"]; mm = meas.get(r, {})
            lvl = acc[r]["strength"]
            for crit in acc[r]["criteria"]:
                ver.append({"wp_id": wid, "req_id": r, "criterion": crit, "level": lvl,
                            "method": mm.get("method") or "按判据逐项核对",
                            "steps": mm.get("method") or "按判据逐项核对",
                            "expected": crit,
                            "executable": bool(mm.get("verifiable", True)) if lvl == "hard" else bool(mm)})
    covered = {c["req_id"] for w in wps for c in w["completion"]}
    for r in sorted(acc):
        if r not in covered:
            for crit in acc[r]["criteria"]:
                wps[-1]["completion"].append({"req_id": r, "criterion": crit})
                mm = meas.get(r, {})
                ver.append({"wp_id": wps[-1]["id"], "req_id": r, "criterion": crit,
                            "level": acc[r]["strength"],
                            "method": mm.get("method") or "按判据逐项核对",
                            "steps": mm.get("method") or "按判据逐项核对",
                            "expected": crit,
                            "executable": bool(mm.get("verifiable", True))
                                          if acc[r]["strength"] == "hard" else bool(mm)})
    hard_wps = [w["id"] for w in wps
                if any(acc.get(c["req_id"], {}).get("strength") == "hard" for c in w["completion"])]
    top = max(efforts, key=lambda x: x["likely"])["wp_id"]
    target = top if top in hard_wps else (hard_wps[0] if hard_wps else None)
    for w in wps:
        if w["id"] in hard_wps and w["id"] != target:
            w["no_risk_reason"] = "范围小且无外部依赖，暂不单独登记风险"
    risks = ([{"id": "RSK-001", "description": "该包估算误差最大", "trigger": "首次实现超出悲观值",
               "impact": "整体工期顺延", "mitigation": "提前一周做技术验证", "affects": [target]}]
             if target else [])
    total = sum(u["days"] for w in wps for u in w["consumes"])
    plan = {"plan_version": "1.0", "design_hash": h["design_hash"],
            "horizon_days": int(total * 2), "work_packages": wps, "efforts": efforts,
            "capacities": [{"id": "CAP-001", "role": "dev", "available_days": round(total*1.5,1)}],
            "risks": risks,
            "milestones": [{"id": "MS-%03d" % (i+1), "ref": m["id"], "requires": [],
                            "criteria": m["exit_criteria"]} for i, m in enumerate(h["milestones"])],
            "as_is": [{"id": "AS-001", "subject": "现有实现", "state": "无对应实现",
                       "evidence": "仓库中无相关模块", "as_of": "2026-12-09"}],
            "verifications": ver, "critical_path": {}}
    plan["plan_hash"] = Fx.sha(plan)
    eff = {e["wp_id"]: (e["optimistic"] + 4*e["likely"] + e["pessimistic"])/6.0 for e in efforts}
    r = cpm(eff, {w["id"]: w["depends_on"] for w in wps})
    plan["critical_path"] = {"derived": True, "computed_from": plan["design_hash"],
                             "path": r["path"], "duration": r["duration"]}
    json.dump(plan, open("plan/%s/plan.json" % case, "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)
    print("%s: %d 包 / %d 验证规格 / 关键路径 %s (%.2f)"
          % (case, len(wps), len(ver), " -> ".join(r["path"]), r["duration"]))

for c in ["case2", "case4"]:
    build(c)
