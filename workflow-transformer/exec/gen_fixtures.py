# -*- coding: utf-8 -*-
"""执行域夹具：一个工作包的完整闭环（提交 + 判定）"""
import json, os, sys
sys.path.insert(0, "exec")
from exec_kernel import build_workorder, Fx

def gen(case, wp):
    plan = json.load(open("plan/%s/plan.json" % case, encoding="utf-8"))
    h = json.load(open("design/%s/handoff.json" % case, encoding="utf-8"))
    wo = build_workorder(plan, h, wp)
    d = next(x for x in plan["work_packages"] if x["id"] == wp)["deliverable"]
    sub = {"sub_version": "1.0", "wp_id": wp, "author": "dev-agent",
           "verifier": None, "criteria_hash": wo["criteria_hash"],
           "work_order_hash": wo["wo_hash"],
           "claims": [{"criterion": c["criterion"], "statement": "已实现：见证据"}
                      for c in wo["criteria"]],
           "evidence": [{"criterion": c["criterion"],
                         "command": c["verification"]["steps"],
                         "output": "实测通过：%s" % c["criterion"],
                         "executed_at": "2026-12-09T17:00:00+08:00"}
                        for c in wo["criteria"]],
           "artifacts": [{"path": "src/%s.py" % d.split()[0].replace(" ", "-"),
                          "kind": "source", "hash": Fx.sha({"p": wp, "v": 1})}],
           "actual_days": plan["efforts"][[x["wp_id"] for x in plan["efforts"]].index(wp)]["likely"]}
    sub["sub_hash"] = Fx.sha(sub)
    vd = {"vd_version": "1.0", "wp_id": wp, "verifier": "qa-agent",
          "work_order_hash": wo["wo_hash"],
          "submission_hash": Fx.sha({k: v for k, v in sub.items() if k != "sub_hash"}),
          "results": [{"criterion": c["criterion"],
                       "evidence_ref": "evidence[%d]" % i, "conclusion": "pass",
                       "note": "复现命令与输出一致"}
                      for i, c in enumerate(wo["criteria"])],
          "defects": [], "conclusion": "VERIFIED"}
    out = "exec/%s/%s" % (case, wp)
    os.makedirs(out, exist_ok=True)
    json.dump(wo, open(out + "/work_order.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    json.dump(sub, open(out + "/submission.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    json.dump(vd, open(out + "/verdict.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("%s/%s: 判据 %d 条，证据 %d 条" % (case, wp, len(wo["criteria"]), len(sub["evidence"])))

gen("case2", "WP-004")
gen("case4", "WP-002")
