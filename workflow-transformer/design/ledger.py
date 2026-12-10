#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""设计编译器 · 图 → 台账投影（面向用户的 markdown）

用法: python3 design/ledger.py [graph.json] [输出目录]
产物: 台账-需求.md / 台账-决策.md
投影是纯函数：同一张图永远产出同一份文本，不含时间戳。
"""
import hashlib
import json
import os
import sys

CONF = {"high": "高", "medium": "中", "low": "低"}


def canon(o):
    return json.dumps(o, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def h(o):
    return "sha256:" + hashlib.sha256(canon(o).encode()).hexdigest()[:16]


def main():
    gp = sys.argv[1] if len(sys.argv) > 1 else "design/sample/graph.json"
    dest = sys.argv[2] if len(sys.argv) > 2 else os.path.dirname(os.path.abspath(gp))
    g = json.load(open(gp, encoding="utf-8"))
    gh = h(g)
    nodes = g["nodes"]

    def by(t):
        return [n for n in nodes if n["type"] == t]

    out, inc = {}, {}
    for e in g["edges"]:
        out.setdefault(e["from"], []).append(e)
        inc.setdefault(e["to"], []).append(e)

    byid = {n["id"]: n for n in nodes}
    STR = {"hard": "硬", "soft": "软"}
    relaxed = {e["to"] for e in g["edges"] if e["type"] == "relaxes"}

    def outgoing(x, etype):
        return [e["to"] for e in out.get(x, []) if e["type"] == etype]

    def incoming(x, etype):
        return [e["from"] for e in inc.get(x, []) if e["type"] == etype]

    head = [
        "# 需求台账 · " + g["project"],
        "",
        "> `graph_hash: " + gh + "` · 由 graph.json 投影生成 · **请勿手改**，改动请改图后重新投影",
        "",
        "## 1. 一句话目标",
        "",
        g.get("goal") or "（缺失）",
        "",
        "## 2. 你的原话（保真存证，未作改写）",
        "",
        "| # | 原话 | 字符区间 |",
        "|---|---|---|",
    ]
    for v in by("VOICE"):
        head.append("| {} | {} | [{}, {}] |".format(v["id"], v["text"], v["span"][0], v["span"][1]))

    ORIGIN = {"stated": "本人自述", "proxy_stated": "他人代述", "inferred": "我的推断"}
    def shname(i):
        n = byid.get(i) or {}
        return n.get("role", i or "—")

    head += ["", "## 3. 你说的 vs 我理解的", "",
             "| # | 谁说的 | 为谁做的 | 我理解的（真需求） | 出处 | 置信度 | 据此要求系统 |",
             "|---|---|---|---|---|---|---|"]
    for n in by("NEED"):
        vs = "、".join(incoming(n["id"], "expresses")) or "—"
        rs = "、".join("{}（{}）".format(x, STR.get(byid[x].get("strength", "soft"), ""))
                      for x in outgoing(n["id"], "refines")) or "—"
        st = "待确认" if n["confidence"] == "low" else "已确认"
        speakers = "、".join(sorted({shname(byid.get(x, {}).get("attributed_to"))
                                    for x in incoming(n["id"], "expresses")})) or "—"
        head.append("| {} | {} | {} | {} | {} | {} | {} |".format(
            n["id"], speakers, shname(n.get("subject")), n["statement"],
            ORIGIN.get(n.get("origin"), "—"),
            CONF.get(n["confidence"], n["confidence"]), rs))

    head += ["", "## 4. 我替你做的假设", "",
             "| # | 假设 | 依据 | 如果不成立会怎样 |", "|---|---|---|---|"]
    for a in by("ASSUME"):
        head.append("| {} | {} | {} | {} |".format(
            a["id"], a["statement"], a["basis"], a["invalid_impact"]))
    if not by("ASSUME"):
        head.append("| — | 无 | — | — |")

    exts = by("EXT")
    if exts:
        head += ["", "## 4b. 外部约束（不可协商，不是我的假设）", "",
                 "| # | 约束 | 出处 | 权威 |", "|---|---|---|---|"]
        for x in exts:
            head.append("| {} | {} | {} | {} |".format(
                x["id"], x["statement"], x["citation"], x.get("authority", "—")))
        head += ["", "这些约束不由你选择，也不能被任何决策放宽。", ""]

    head += ["", "## 5. 明确不做的", ""]
    if g.get("out_of_scope"):
        head += ["- " + x for x in g["out_of_scope"]]
    else:
        head.append("- （未声明）")

    hard = [x for x in by("REQ") if x.get("strength") == "hard"]
    if hard:
        head += ["", "## 3b. 其中的硬需求（不可被选项悄悄削弱）", "",
                 "| # | 需求 | 验收判据 |", "|---|---|---|"]
        for x in hard:
            head.append("| {} | {} | {} |".format(x["id"], x["statement"], "；".join(x["acceptance"][:2])))

    must = [n for n in by("NEED") if n["confidence"] == "low"]
    pend = [c for c in by("CHOICE") if c["status"] == "pending"]
    head += ["", "## 6. 需要你回答的问题", ""]
    if must or pend:
        head += ["| # | 问题 | 为什么问你 |", "|---|---|---|"]
        for n in must:
            head.append("| {} | {} 这条我拿不准，对吗？ | 置信度为低，不敢直接当作需求 |".format(
                n["id"], n["statement"]))
        for c in pend:
            head.append("| {} | {} | 截止 {}, 不选则默认 {} |".format(
                c["id"], c["question"], c.get("deadline_stage", "—"),
                c.get("default_if_silent", "—")))
    else:
        head.append("无。所有必答项都已确认。")

    # ------------------------------------------------ 决策台账
    tag = [
        "# 决策台账 · " + g["project"],
        "",
        "> `graph_hash: " + gh + "` · 由 graph.json 投影生成 · **请勿手改**",
        "",
        "## 1. 待你决定",
        "",
    ]
    if pend:
        for c in pend:
            tag.append("### {} · {}".format(c["id"], c["question"]))
            tag.append("")
            for o in c["options"]:
                tag.append("- **{}. {}** — 差异：{}".format(
                    o["option_id"], o["label"], o.get("difference", "—")))
                tag.append("  - 代价：{}".format(o["consequence"]))
                for im in o.get("impact", []):
                    if im["effect"] == "undermine":
                        rq = byid.get(im["req_id"], {})
                        if rq.get("strength") == "hard":
                            tag.append("  - **注意**：会削弱你的硬需求 {}（{}）— {}".format(
                                im["req_id"], rq.get("statement", ""), im.get("why", "未说明")))
            rec = c.get("recommendation")
            if rec:
                tag.append("")
                tag.append("**我推荐 {}**：{}".format(rec["option"], rec["reason"]))
                tag.append("")
                tag.append("  除非：{}".format(rec["flip_condition"]))
            tag.append("")
            tag.append("**不选则默认**：{} · 截止：{}".format(
                c.get("default_if_silent", "—"), c.get("deadline_stage", "—")))
            tag.append("")
    else:
        tag.append("无。当前没有待决事项。")

    tag += ["", "## 2. 你已经做的决定", "",
            "| # | 问题 | 你选的 | 另一个选项意味着什么 | 谁决定 / 为谁 | 与硬需求的冲突 |",
            "|---|---|---|---|---|---|"]
    decided = [c for c in by("CHOICE") if c["status"] != "pending"]
    for c in decided:
        chosen = c.get("chosen")
        label = next((o["label"] for o in c["options"] if o["option_id"] == chosen), "")
        other = [o for o in c["options"] if o["option_id"] != chosen]
        alt = other[0]["consequence"] if other else "—"
        who = "你本人" if c["status"] == "user_chosen" else "**系统默认**（你未选择）"
        d, b = c.get("decider"), c.get("beneficiary")
        if d and b and d != b:
            who = "{} 代 {} 决定".format(shname(d), shname(b))
            if c.get("proxy_note"):
                who += "（依据：{}）".format(c["proxy_note"])
        clashes = []
        ch = next((o for o in c["options"] if o["option_id"] == chosen), None)
        for im in (ch or {}).get("impact", []):
            if im["effect"] == "undermine" and byid.get(im["req_id"], {}).get("strength") == "hard":
                mark = "已记录放宽" if im["req_id"] in relaxed else "**未处理**"
                clashes.append("{} {}".format(im["req_id"], mark))
        tag.append("| {} | {} | {} | {} | {} | {} |".format(
            c["id"], c["question"], "{} {}".format(chosen, label).strip(), alt, who,
            "；".join(clashes) or "无"))
    if not decided:
        tag.append("| — | 无 | — | — | — |")

    tag += ["", "## 3. 我替你决定的（技术类，仅供查阅）", "",
            "| 决定 | 我否掉了什么 | 对你能感知到的影响 |", "|---|---|---|"]
    style_of = {o["id"]: o["style"] for o in by("OPTION")}
    for a in by("ADR"):
        rejected = ["{}（{}）".format(e["from"], style_of.get(e["from"], ""))
                    for e in inc.get(a["id"], []) if e["type"] == "rejected_in"]
        tag.append("| {} | {} | {} |".format(
            a["decision"], "；".join(rejected) or "—",
            "；".join(a["consequences"]["negative"])))
    if not by("ADR"):
        tag.append("| — | — | — |")

    tag += ["", "## 4. 已被推翻 / 撤销的", ""]
    sup = [a for a in by("ADR") if a.get("supersedes")]
    if sup:
        tag += ["| # | 原决定 | 替代 |", "|---|---|---|"]
        for a in sup:
            tag.append("| {} | {} | {} |".format(a["id"], a["supersedes"], a["decision"]))
    else:
        tag.append("无。")

    os.makedirs(dest, exist_ok=True)
    for name, lines in (("台账-需求.md", head), ("台账-决策.md", tag)):
        with open(os.path.join(dest, name), "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
    print("台账已生成 →", dest)
    print("  - 台账-需求.md  {} 行".format(len(head)))
    print("  - 台账-决策.md  {} 行".format(len(tag)))


if __name__ == "__main__":
    main()
