# -*- coding: utf-8 -*-
"""执行域内核：WorkOrder / Submission / Verdict / 状态机 / 归档

职责只有两件：把契约钉死（E1–E8），把状态写对（写入权分离）。
实施者不写结论，验证者不写产出，内核不写判断。
"""
import hashlib, json, os


class Fx:
    @staticmethod
    def canon(o):
        return json.dumps(o, sort_keys=True, ensure_ascii=False, separators=(",", ":"))

    @staticmethod
    def sha(o):
        return "sha256:" + hashlib.sha256(Fx.canon(o).encode()).hexdigest()[:16]


# ---------------- WorkOrder：计划 → 实施者 ----------------
def build_workorder(plan, handoff, wp_id, author="planner"):
    w = next(x for x in plan["work_packages"] if x["id"] == wp_id)
    acc = {a["req_id"]: a for a in handoff["acceptance"]}
    ver = {v["criterion"]: v for v in plan.get("verifications", []) if v["wp_id"] == wp_id}
    elems = {e["id"]: e for e in handoff["elements"]}
    el = elems[w["element_id"]]
    criteria = []
    for c in w["completion"]:
        for crit in acc[c["req_id"]]["criteria"]:
            v = ver.get(crit)
            if v is None:
                continue
            criteria.append({"req_id": c["req_id"], "criterion": crit,
                             "level": acc[c["req_id"]]["strength"],
                             "verification": {"method": v["method"], "steps": v["steps"],
                                              "expected": v["expected"],
                                              "executable": v["executable"]}})
    ef = next(e for e in plan["efforts"] if e["wp_id"] == wp_id)
    wo = {
        "wo_version": "1.0", "wp_id": wp_id, "element_id": w["element_id"],
        "deliverable": w["deliverable"], "author": "planner",
        "design_hash": plan["design_hash"], "plan_hash": plan.get("plan_hash", Fx.sha(plan)),
        "criteria": criteria,
        "context": {"design_invariants": el.get("design_invariants", []),
                    "interfaces": [i for i in handoff["interfaces"]
                                   if i["provider"] == w["element_id"] or i["consumer"] == w["element_id"]],
                    "adr_decisions": [a["decision"] for a in handoff["adrs"]]},
        "preconditions": [{"wp_id": d, "required_state": "VERIFIED"} for d in w.get("depends_on", [])],
        "effort": {"optimistic": ef["optimistic"], "likely": ef["likely"],
                   "pessimistic": ef["pessimistic"], "method": ef["method"]},
    }
    wo["criteria_hash"] = Fx.sha(wo["criteria"])
    wo["wo_hash"] = Fx.sha({k: v for k, v in wo.items() if k != "wo_hash"})
    return wo


def check_workorder(wo):
    fails, oks = [], []
    if not wo["criteria"]:
        fails.append(("契约", "WorkOrder 没有任何判据，无法验收"))
    for c in wo["criteria"]:
        v = c.get("verification", {})
        if not str(v.get("method", "")).strip():
            fails.append(("契约", "判据「%s」缺验证方法" % c["criterion"][:20]))
        if not str(v.get("expected", "")).strip():
            fails.append(("契约", "判据「%s」缺预期结果" % c["criterion"][:20]))
        if c["level"] == "hard" and not v.get("executable"):
            fails.append(("契约", "硬判据「%s」不可执行验证" % c["criterion"][:20]))
    if not fails:
        oks.append(("契约", "WorkOrder 判据完备（%d 条），验证方法已固定" % len(wo["criteria"])))
    return fails, oks


# ---------------- Submission：实施者 → 验证者 ----------------
def check_submission(wo, sub):
    fails, oks = [], []
    if sub.get("criteria_hash") != wo["criteria_hash"]:
        fails.append(("E1", "提交的判据集与设计不一致（%s ≠ %s）"
                      % (sub.get("criteria_hash"), wo["criteria_hash"])))
    want = {c["criterion"] for c in wo["criteria"]}
    got = {e["criterion"] for e in sub.get("evidence", [])}
    miss = want - got
    if miss:
        fails.append(("E3", "提交未覆盖全部判据，缺: %s" % sorted(miss)[:3]))
    if sub.get("author") == sub.get("verifier"):
        fails.append(("E5", "提交与验证同源"))
    for e in sub.get("evidence", []):
        if not str(e.get("command", "")).strip() or not str(e.get("output", "")).strip():
            fails.append(("E2", "判据「%s」的证据不可复现（缺命令或输出）" % e["criterion"][:20]))
    for a in sub.get("artifacts", []):
        if not str(a.get("hash", "")).startswith("sha256:"):
            fails.append(("契约", "产出物 %s 缺哈希" % a.get("path")))
    if not isinstance(sub.get("actual_days"), (int, float)) or sub["actual_days"] <= 0:
        fails.append(("E7", "提交未记录实际用时 actual_days"))
    if not fails:
        oks.append(("E1–E7", "提交合法：%d 条判据均有可复现证据" % len(sub["evidence"])))
    return fails, oks


# ---------------- Verdict：验证者 → 内核 ----------------
def derive_conclusion(results):
    if any(r["conclusion"] == "blocked" for r in results):
        return "BLOCKED"
    if any(r["conclusion"] == "fail" for r in results):
        return "REJECTED"
    return "VERIFIED"


def check_verdict(wo, sub, vd):
    fails, oks = [], []
    if vd.get("verifier") == sub.get("author"):
        fails.append(("E5", "验证者与实施者同源，判定无效"))
    if vd.get("submission_hash") != Fx.sha({k: v for k, v in sub.items() if k != "sub_hash"}):
        fails.append(("契约", "判定绑定的提交版本不一致"))
    eids = {e["criterion"]: e for e in sub.get("evidence", [])}
    want = {c["criterion"] for c in wo["criteria"]}
    got = {r["criterion"] for r in vd.get("results", [])}
    if want - got:
        fails.append(("E3", "判定未覆盖全部判据，缺: %s" % sorted(want - got)[:3]))
    for r in vd.get("results", []):
        if r["criterion"] not in eids:
            fails.append(("E2", "判据「%s」的结论没有引用证据" % r["criterion"][:20]))
        if not str(r.get("evidence_ref", "")).strip():
            fails.append(("E2", "判据「%s」结论缺 evidence_ref" % r["criterion"][:20]))
        if r["conclusion"] == "blocked" and not str(r.get("note", "")).strip():
            fails.append(("E8", "blocked 未说明阻塞对象与所需决策"))
        if r["conclusion"] == "fail" and not vd.get("defects"):
            fails.append(("契约", "判 fail 必须给出可执行的缺陷说明"))
    derived = derive_conclusion(vd.get("results", []))
    if vd.get("conclusion") != derived:
        fails.append(("派生", "结论与逐条结果不符：登记 %s，应为 %s"
                      % (vd.get("conclusion"), derived)))
    if not fails:
        oks.append(("E2–E8", "判定合法：结论由逐条结果推导（%s）" % derived))
    return fails, oks


# ---------------- 状态机 ----------------
LEGAL = {
    ("PLANNED", "start", "executor"): "IN_PROGRESS",
    ("IN_PROGRESS", "submit", "executor"): "SUBMITTED",
    ("SUBMITTED", "verify", "verifier"): "VERIFIED",
    ("SUBMITTED", "reject", "verifier"): "REJECTED",
    ("SUBMITTED", "block", "executor"): "BLOCKED",
    ("SUBMITTED", "block", "verifier"): "BLOCKED",
    ("REJECTED", "start", "executor"): "IN_PROGRESS",
    ("BLOCKED", "start", "executor"): "IN_PROGRESS",
    ("VERIFIED", "archive", "kernel"): "DONE",
}
EVENT_ROLE = {"start": "executor", "submit": "executor", "verify": "verifier",
              "reject": "verifier", "archive": "kernel", "block": None}


def transition(current, event, who):
    if EVENT_ROLE.get(event) and EVENT_ROLE[event] != who and event != "block":
        return current, False, "E5: 事件 %s 只能由 %s 触发，%s 无权写入" % (event, EVENT_ROLE[event], who)
    nxt = LEGAL.get((current, event, who))
    if nxt is None:
        return current, False, "E4: %s --%s--▶ ? 由 %s 触发，属非法转移" % (current, event, who)
    return nxt, True, "OK"


# ---------------- 归档 ----------------
def archive(wo, sub, vd, dest):
    fails, _ = check_submission(wo, sub)
    fails += check_verdict(wo, sub, vd)[0]
    if any(derive_conclusion(vd["results"]) != "VERIFIED" for _ in [0]):
        raise RuntimeError("未通过判定，不得归档")
    if fails:
        raise RuntimeError("契约不合法，拒绝归档：%s" % fails[:2])
    payload = {"work_order": wo, "submission": sub, "verdict": vd}
    ah = Fx.sha(payload)
    d = os.path.join(dest, wo["wp_id"])
    os.makedirs(d, exist_ok=True)
    mp = os.path.join(d, "manifest.json")
    if os.path.exists(mp):
        with open(mp, encoding="utf-8") as f:
            old = json.load(f)
        if old.get("archive_hash") != ah:
            raise RuntimeError("E6: %s 已归档（%s），归档不可变，改动须另起版本"
                               % (wo["wp_id"], old.get("archive_hash")))
        return old
    man = {"archive_hash": ah, "wp_id": wo["wp_id"], "design_hash": wo["design_hash"],
           "criteria_hash": wo["criteria_hash"], "actual_days": sub["actual_days"],
           "verifier": vd["verifier"], "state": "DONE"}
    with open(mp, "w", encoding="utf-8") as f:
        json.dump(man, f, ensure_ascii=False, indent=2)
    with open(os.path.join(d, "bundle.json"), "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    return man
