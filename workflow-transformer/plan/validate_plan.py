#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""实施计划编译器 · 计划校验（P1–P8）

用法: python3 plan/validate_plan.py plan/<case>/plan.json
"""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from cpm import cpm

FEEDBACK_REQUIRED = ("handoff_id", "design_hash", "element_id", "kind", "evidence")
CONF = ("high", "medium", "low")


def _effort(e):
    return (float(e["optimistic"]) + 4 * float(e["likely"]) + float(e["pessimistic"])) / 6.0


def check_feedback(fb):
    fails, oks = [], []
    missing = [k for k in FEEDBACK_REQUIRED if not str(fb.get(k, "")).strip()]
    if missing:
        fails.append(("P8 回传完备", "回传缺少必填字段: %s" % missing))
    else:
        oks.append(("P8 回传完备", "回传字段完备"))
    if fb.get("kind") not in ("infeasible", "design_conflict", "estimate_blowup"):
        fails.append(("P8 回传完备", "kind 取值非法: %r" % fb.get("kind")))
    return fails, oks


def check(plan, handoff):
    fails, oks = [], []
    def ck(cond, sec, msg):
        (oks if cond else fails).append((sec, msg))

    # 结构底线
    need = ["work_packages", "efforts", "capacities", "risks", "milestones", "critical_path"]
    miss = [k for k in need if k not in plan]
    if miss:
        fails.append(("结构", "计划缺少字段: %s" % miss))
        return fails, oks
    ck(plan.get("design_hash") == handoff.get("design_hash"), "同步",
       "计划绑定的是当前设计版本" if plan.get("design_hash") == handoff.get("design_hash")
       else "计划的 design_hash 与当前设计不一致，需重算")

    wps = plan["work_packages"]
    wp_by_id = {w["id"]: w for w in wps}
    accepts = {a["req_id"]: a for a in handoff["acceptance"]}
    elem_ids = {e["id"] for e in handoff["elements"]}

    # ---- P1 覆盖性 ----
    impl = {}
    for w in wps:
        impl.setdefault(w["element_id"], []).append(w["id"])
    no_wp = sorted(elem_ids - set(impl))
    ck(not no_wp, "P1 覆盖性",
       "每个架构元素都有工作包" if not no_wp else "以下元素没有任何工作包: %s" % no_wp)
    bad_elem = sorted({w["element_id"] for w in wps} - elem_ids)
    ck(not bad_elem, "P1 覆盖性",
       "工作包绑定的元素均存在" if not bad_elem else "工作包绑定了不存在的元素: %s" % bad_elem)
    covered_req = {c["req_id"] for w in wps for c in w.get("completion", [])}
    ms_req = set()
    for m in plan["milestones"]:
        src = next((x for x in handoff["milestones"] if x["id"] == m.get("ref")), None)
        if src:
            ms_req |= set(src["verifies_reqs"])
    uncovered = sorted(set(accepts) - covered_req - ms_req)
    ck(not uncovered, "P1 覆盖性",
       "每条需求都有工作包或里程碑覆盖" if not uncovered
       else "以下需求既无工作包也无里程碑: %s" % uncovered)

    # ---- P2 依赖闭合 ----
    deps = {w["id"]: list(w.get("depends_on", [])) for w in wps}
    dangling = sorted({d for v in deps.values() for d in v} - set(wp_by_id))
    ck(not dangling, "P2 依赖闭合",
       "依赖目标均存在" if not dangling else "依赖指向不存在的任务: %s" % dangling)
    efforts = {e["wp_id"]: _effort(e) for e in plan["efforts"] if e.get("wp_id") in wp_by_id}
    for w in wps:
        efforts.setdefault(w["id"], 0.0)
    cyclic = None
    try:
        cpm(efforts, deps)
    except ValueError as ex:
        cyclic = str(ex)
    ck(cyclic is None, "P2 依赖闭合", "依赖无环" if cyclic is None else "依赖成环: %s" % cyclic)

    # ---- P3 估算可追溯 ----
    by_wp = {e["wp_id"]: e for e in plan["efforts"]}
    for w in wps:
        e = by_wp.get(w["id"])
        if not e:
            fails.append(("P3 估算可追溯", "工作包 %s 没有估算" % w["id"]))
            continue
        if not str(e.get("method", "")).strip():
            fails.append(("P3 估算可追溯", "工作包 %s 的估算没有方法说明" % w["id"]))
        if e.get("confidence") not in CONF:
            fails.append(("P3 估算可追溯", "工作包 %s 的估算置信度非法" % w["id"]))
        o, m, p = float(e["optimistic"]), float(e["likely"]), float(e["pessimistic"])
        if not (o <= m <= p) or o == p:
            fails.append(("P3 估算可追溯",
                          "工作包 %s 的三点估算无效（需 o<=(m)<=p 且区间非零），当前 %s/%s/%s"
                          % (w["id"], o, m, p)))
    if not any(s == "P3 估算可追溯" for s, _ in fails):
        oks.append(("P3 估算可追溯", "每个工作包都有带方法与置信度的三点估算"))

    # ---- P4 容量可行 ----
    cap = {c["id"]: float(c["available_days"]) for c in plan["capacities"]}
    load = {}
    for w in wps:
        for u in w.get("consumes", []):
            load[u["capacity_id"]] = load.get(u["capacity_id"], 0.0) + float(u["days"])
    over = {k: (load.get(k, 0), v) for k, v in cap.items() if load.get(k, 0) > v}
    ck(not over, "P4 容量可行",
       "所有资源分配未超容量" if not over else "资源超载（需求/可用）: %s" % over)

    # ---- P5 关键路径可计算 ----
    cp = plan["critical_path"]
    ck(cp.get("derived") is True, "P5 关键路径",
       "关键路径标记为算法推导" if cp.get("derived") is True else "关键路径未标记为算法推导（疑似手填）")
    ck(cp.get("computed_from") == plan.get("design_hash"), "P5 关键路径",
       "关键路径绑定设计版本" if cp.get("computed_from") == plan.get("design_hash")
       else "关键路径的 computed_from 与设计版本不一致")
    if cyclic is None:
        real = cpm(efforts, deps)
        ok_path = cp.get("path") == real["path"]
        ok_dur = abs(float(cp.get("duration", -1)) - real["duration"]) < 1e-6
        ck(ok_path and ok_dur, "P5 关键路径",
           "关键路径与算法结果一致" if ok_path and ok_dur
           else "关键路径与算法结果不符：登记 %s/%s，实算 %s/%s"
                % (cp.get("path"), cp.get("duration"), real["path"], real["duration"]))

    # ---- P6 验收锚定 ----
    for w in wps:
        for c in w.get("completion", []):
            a = accepts.get(c["req_id"])
            if not a:
                fails.append(("P6 验收锚定", "工作包 %s 引用了未知需求 %s" % (w["id"], c["req_id"])))
            elif c["criterion"] not in a["criteria"]:
                fails.append(("P6 验收锚定",
                              "工作包 %s 的完成判据「%s」不在需求的验收判据中" % (w["id"], c["criterion"][:24])))
    if not any(s == "P6 验收锚定" for s, _ in fails):
        oks.append(("P6 验收锚定", "所有工作包的完成判据均来自需求验收判据"))

    # ---- P7 风险显式 ----
    risk_wp = {w for r in plan["risks"] for w in r.get("affects", [])}
    for w in wps:
        hard = [c["req_id"] for c in w.get("completion", [])
                if accepts.get(c["req_id"], {}).get("strength") == "hard"]
        if hard and w["id"] not in risk_wp and not str(w.get("no_risk_reason", "")).strip():
            fails.append(("P7 风险显式",
                          "工作包 %s 承载硬需求 %s，却没有风险登记也未说明无风险理由" % (w["id"], hard)))
    if not any(s == "P7 风险显式" for s, _ in fails):
        oks.append(("P7 风险显式", "承载硬需求的工作包均已登记风险或说明无风险"))

    # ---- P9 验证规格：判据必须带"怎么验"，由计划侧固定 ----
    f0 = len(fails)
    ver = plan.get("verifications")
    if not ver:
        fails.append(("P9 验证规格", "计划没有 verifications，验证方法将由验证者现场发明"))
    else:
        vmap = {}
        for v in ver:
            vmap.setdefault(v["wp_id"], []).append(v)
        for w in wps:
            vs = vmap.get(w["id"], [])
            for c in w.get("completion", []):
                hit = next((x for x in vs if x["criterion"] == c["criterion"]), None)
                if not hit:
                    fails.append(("P9 验证规格", "工作包 %s 的判据「%s」没有验证方法"
                                  % (w["id"], c["criterion"][:22])))
                    continue
                if not str(hit.get("method", "")).strip():
                    fails.append(("P9 验证规格", "工作包 %s 的判据没有验证方法" % w["id"]))
                if not str(hit.get("expected", "")).strip():
                    fails.append(("P9 验证规格", "工作包 %s 的验证没有预期结果" % w["id"]))
                lvl = accepts.get(c["req_id"], {}).get("strength", "soft")
                if lvl == "hard" and not hit.get("executable"):
                    fails.append(("P9 验证规格",
                                  "工作包 %s 的硬判据必须可执行验证" % w["id"]))
        if len(fails) == f0:
            oks.append(("P9 验证规格", "每条判据都有方法、预期与可执行标记；硬判据均可执行验证"))

    return fails, oks


if __name__ == "__main__":
    p = sys.argv[1]
    h = os.path.join(HERE, "..", "design", os.path.basename(os.path.dirname(os.path.abspath(p))), "handoff.json")
    with open(p, encoding="utf-8") as f:
        plan = json.load(f)
    with open(h, encoding="utf-8") as f:
        handoff = json.load(f)
    fails, oks = check(plan, handoff)
    print("\n=== 计划校验 %s ===" % os.path.basename(os.path.dirname(os.path.abspath(p))))
    for s, m in oks:
        print("  [ OK ]", s + ":", m)
    for s, m in fails:
        print("  [FAIL]", s + ":", m)
    print("\n  结果: %s  (FAIL=%d, OK=%d)" % ("通过" if not fails else "未通过", len(fails), len(oks)))
    sys.exit(1 if fails else 0)
