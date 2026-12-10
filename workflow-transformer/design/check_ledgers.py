#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""台账校验：graph_hash 是否与源图一致、条目是否完整、有无未填占位"""
import hashlib
import json
import os
import re
import sys

REQ_FILE = "台账-需求.md"
DEC_FILE = "台账-决策.md"


def canon(o):
    return json.dumps(o, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def h(o):
    return "sha256:" + hashlib.sha256(canon(o).encode()).hexdigest()[:16]


def main():
    gp = sys.argv[1] if len(sys.argv) > 1 else "design/sample/graph.json"
    d = sys.argv[2] if len(sys.argv) > 2 else os.path.dirname(os.path.abspath(gp))
    g = json.load(open(gp, encoding="utf-8"))
    gh = h(g)
    fails, oks = [], []

    def check(c, m):
        (oks if c else fails).append(m)

    texts = {}
    for fn in (REQ_FILE, DEC_FILE):
        p = os.path.join(d, fn)
        if not os.path.exists(p):
            fails.append("缺少 " + fn)
            continue
        texts[fn] = open(p, encoding="utf-8").read()

    for fn, t in texts.items():
        m = re.search(r"graph_hash:\s*(sha256:[0-9a-f]{16})", t)
        check(bool(m), fn + " 头部带 graph_hash")
        if m:
            check(m.group(1) == gh, fn + " graph_hash 与源图一致")
        check("（缺失）" not in t, fn + " 无未填字段")
        check("{{" not in t, fn + " 无模板占位")

    def ids(t, prefix):
        return set(re.findall(r"\b" + prefix + r"-\d{3}\b", t))

    need = texts.get(REQ_FILE, "")
    for t in ("N", "V", "R", "A"):
        want = {n["id"] for n in g["nodes"] if n["type"] == {"N": "NEED", "V": "VOICE",
                                                             "R": "REQ", "A": "ASSUME"}[t]}
        got = ids(need, t)
        check(want <= got, "需求台账覆盖全部 {} 类节点（{} 个）".format(t, len(want)))

    exts = [n for n in g["nodes"] if n["type"] == "EXT"]
    if exts:
        for x in exts:
            check(x["id"] in need, "外部约束 {} 在需求台账中可见".format(x["id"]))
        seg = need.split("## 4. 我替你做的假设")[-1].split("## 4b")[0] if "## 4. 我替你做的假设" in need else ""
        for x in exts:
            check(x["id"] not in seg,
                  "外部约束 {} 未被误列为「我替你做的假设」".format(x["id"]))
        check("不可协商" in need, "需求台账明确声明外部约束不可协商")

    dec = texts.get(DEC_FILE, "")
    want = {n["id"] for n in g["nodes"] if n["type"] == "CHOICE"}
    check(want <= ids(dec, "C"), "决策台账覆盖全部 CHOICE（{} 个）".format(len(want)))

    print("\n=== 台账校验 ===")
    for m in oks:
        print("  [ OK ]", m)
    for m in fails:
        print("  [FAIL]", m)
    print("\n  结果: {}  (FAIL={}, OK={})".format("通过" if not fails else "未通过",
                                                len(fails), len(oks)))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
