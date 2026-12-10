#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""接口契约校验：J1–J7

用法: python3 design/check_handoff.py design/<case>/graph.json
"""
import hashlib, json, os, sys
from jsonschema import Draft202012Validator

HERE = os.path.dirname(os.path.abspath(__file__))
FORBIDDEN = ("start", "end_date", "deadline", "duration", "effort", "assignee",
             "sprint", "due", "man_day", "工时", "排期")


def canon(o):
    return json.dumps(o, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def h(o):
    return "sha256:" + hashlib.sha256(canon(o).encode()).hexdigest()[:16]


def leaks(node, path="", hits=None):
    hits = hits if hits is not None else []
    if isinstance(node, dict):
        for k, v in node.items():
            if any(f in str(k).lower() for f in FORBIDDEN):
                hits.append(path + "/" + str(k))
            leaks(v, path + "/" + str(k), hits)
    elif isinstance(node, list):
        for i, v in enumerate(node):
            leaks(v, path + "[%d]" % i, hits)
    return hits


def check(graph_path, handoff_path=None):
    with open(graph_path, encoding="utf-8") as f:
        g = json.load(f)
    hp = handoff_path or os.path.join(os.path.dirname(os.path.abspath(graph_path)), "handoff.json")
    with open(hp, encoding="utf-8") as f:
        rec = json.load(f)
    fails, oks = [], []

    def ck(cond, msg, sec="接口契约"):
        (oks if cond else fails).append((sec, msg))

    with open(os.path.join(HERE, "schema", "handoff.schema.json"), encoding="utf-8") as f:
        schema = json.load(f)
    errs = list(Draft202012Validator(schema).iter_errors(rec))
    for e in errs:
        fails.append(("Schema", "%s: %s" % ("/".join(map(str, e.absolute_path)) or "<root>", e.message)))
    if errs:
        return fails, ["结构不合 schema，跳过后续检查"]

    g_elem = {n["id"] for n in g["nodes"] if n["type"] == "ELEM"}
    g_req = {n["id"] for n in g["nodes"] if n["type"] == "REQ"}
    g_ms = {n["id"] for n in g["nodes"] if n["type"] == "MS"}

    # J1 元素一致
    ck({e["id"] for e in rec["elements"]} == g_elem,
       "J1 元素集合与源图一致（%d 个）" % len(g_elem))

    # J2 可验收：每个元素的来源需求都有验收判据，且每个需求被覆盖
    acc = {a["req_id"] for a in rec["acceptance"]}
    bad = [e["id"] for e in rec["elements"] if not set(e["source_reqs"]) <= acc]
    ck(not bad, "J2 每个元素的来源需求都有验收判据" if not bad
       else "J2 以下元素引用了无验收判据的需求: %s" % bad)
    covered = {r for e in rec["elements"] for r in e["source_reqs"]} | \
              {r for m in rec["milestones"] for r in m["verifies_reqs"]}
    miss = g_req - covered
    ck(not miss, "J2 每个需求都有承载元素或验收里程碑" if not miss
       else "J2 以下需求既无元素承载也无里程碑验收: %s" % sorted(miss))

    # J3 接口闭合
    ids = {e["id"] for e in rec["elements"]}
    bad3 = [i["id"] for i in rec["interfaces"] if i["provider"] not in ids or i["consumer"] not in ids]
    ck(not bad3, "J3 接口的提供方与消费方均在元素集合内" if not bad3
       else "J3 接口端点悬空: %s" % bad3)

    # J4 冻结可追溯
    ck(rec["design_hash"] == h(g), "J4 design_hash 与源图一致")
    ck(any(a["status"] == "accepted" for a in rec["adrs"]), "J4 至少一条 ADR 已 Accepted")
    ck({m["id"] for m in rec["milestones"]} == g_ms, "J4 验收里程碑与源图一致")

    # J5 负向声明
    ck(rec["excluded"] == {"as_is": "not_provided", "effort": "not_provided",
                           "schedule": "not_provided", "resources": "not_provided"},
       "J5 明确声明不提供现状/工期/排期/资源")

    # J6 反馈可追溯
    rf = rec["feedback"]["required_fields"]
    ck("handoff_id" in rf and "element_id" in rf and "design_hash" in rf,
       "J6 反馈必填字段含 handoff_id / design_hash / element_id")

    # J7 无排期泄漏
    # 负向声明与反馈契约本身不参与泄漏扫描（它们正是在说明"不提供"）
    scope = {k: v for k, v in rec.items() if k not in ("excluded", "feedback")}
    hits = leaks(scope)
    ck(not hits, "J7 契约中不含任何排期/工时字段" if not hits
       else "J7 检测到排期泄漏: %s" % hits[:5])
    return fails, oks


if __name__ == "__main__":
    gp = sys.argv[1]
    fails, oks = check(gp, sys.argv[2] if len(sys.argv) > 2 else None)
    print("\n=== 接口契约校验 %s ===" % os.path.basename(os.path.dirname(os.path.abspath(gp))))
    for s, m in oks:
        print("  [ OK ]", m)
    for s, m in fails:
        print("  [FAIL]", s + ":", m)
    print("\n  结果: %s  (FAIL=%d, OK=%d)" % ("通过" if not fails else "未通过", len(fails), len(oks)))
    sys.exit(1 if fails else 0)
