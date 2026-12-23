#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""设计编译器 · 追溯图校验器

用法:
    python3 design/validate.py design/sample/graph.json

做三件事:
  1. 用 JSON Schema 校验图的结构
  2. 校验边的端点类型与引用完整性
  3. 跑五条不变量（覆盖性 / 依据性 / 闭合性 / 来源性 / 归属性），外加 GATE 前检查
"""
import json
import os
import sys

from jsonschema import Draft202012Validator, FormatChecker
from referencing import Registry, Resource
from referencing.jsonschema import DRAFT202012

HERE = os.path.dirname(os.path.abspath(__file__))
SCHEMA_DIR = os.path.join(HERE, "schema")

# ---------------------------------------------------------------- schema 装载
def load_registry():
    resources = []
    for name in sorted(os.listdir(SCHEMA_DIR)):
        if not name.endswith(".schema.json"):
            continue
        with open(os.path.join(SCHEMA_DIR, name), encoding="utf-8") as f:
            contents = json.load(f)
        resources.append((
            contents["$id"],
            Resource.from_contents(contents, default_specification=DRAFT202012),
        ))
    return Registry().with_resources(resources)


# ---------------------------------------------------------------- 边端点规则
ETYPE = {
    "expresses":   {("VOICE", "NEED")},
    "refines":     {("NEED", "REQ")},
    "derives":     {("REQ", "DRIVER"), ("ASSUME", "DRIVER")},
    "conditions":  {("ASSUME", "REQ"), ("ASSUME", "DRIVER")},
    "conflicts_with": {("REQ", "REQ")},
    "constrains":  {("CHOICE", "DRIVER")},
    "assesses":    {("DRIVER", "OPTION")},
    "claims":      {("OPTION", "DRIVER")},
    "selected_as": {("OPTION", "ADR")},
    "rejected_in": {("OPTION", "ADR")},
    "specifies":   {("ADR", "DESIGN")},
    "decomposes":  {("DESIGN", "ELEM")},
    "justifies":   {("DESIGN", "ELEM")},
    "serves":      {("OPTION", "NEED")},
    "relaxes":     {("ADR", "REQ")},
    "obligates":   {("EXT", "DRIVER")},
    "supersedes":  {("ADR", "ADR")},
    "composes":    {("ELEM", "ELEM")},
    "depends_on":  {("ELEM", "ELEM")},
    "exposes":     {("ELEM", "ELEM")},
    "consumes":    {("ELEM", "ELEM")},
    "realizes":    {("ELEM", "REQ")},
    "traverses":   {("SCENARIO", "ELEM")},
    "drives":      {("ADR", "MS")},
    "verifies":    {("MS", "REQ")},
    "invalidates": {("FINDING", "OPTION"), ("FINDING", "ADR")},
    "tensions":    {("DRIVER", "TENSION"), ("TENSION", "DRIVER")},
}


class Report:
    """校验报告。

    - `items`：**三元组** `(level, section, message)` —— 形状不变（`render()` / `count()`
      与既有 `design/tests` 断言都依赖它）。
    - `details`：**选填**结构化元数据 `{item_index: {"target","field","code","level_class"}}`
      —— 供 K3 失败项生产器使用（`workflow-transformer/design/failure_items.py`）。
      索引键 = 该条目在 `items` 中的位置（append-only ⇒ 稳定）。
    """

    def __init__(self):
        self.items = []   # (level, section, message)
        self.details = {}  # {index: {"target","field","code","level_class"}}

    def fail(self, section, msg, *, target=None, field=None, code=None, level_class="L2"):
        self.items.append(("FAIL", section, msg))
        self._record(target, field, code, level_class)

    def warn(self, section, msg, *, target=None, field=None, code=None, level_class="L2"):
        self.items.append(("WARN", section, msg))
        self._record(target, field, code, level_class)

    def ok(self, section, msg):
        self.items.append(("OK", section, msg))

    def _record(self, target, field, code, level_class):
        if target is None and field is None and code is None and level_class == "L2":
            return
        self.details[len(self.items) - 1] = {
            "target": target, "field": field, "code": code, "level_class": level_class}

    def count(self, level):
        return sum(1 for i in self.items if i[0] == level)


def build_index(g):
    nodes = {n["id"]: n for n in g["nodes"]}
    out, inc = {}, {}
    for e in g["edges"]:
        out.setdefault(e["from"], []).append(e)
        inc.setdefault(e["to"], []).append(e)
    return nodes, out, inc


def cycle(nodes, edges, etype):
    """在指定边类型上找环，返回环路径或 None"""
    adj = {}
    for e in edges:
        if e["type"] == etype:
            adj.setdefault(e["from"], []).append(e["to"])
    color, stack = {}, []

    def dfs(u):
        color[u] = 1
        stack.append(u)
        for v in adj.get(u, []):
            if color.get(v) == 1:
                return stack[stack.index(v):] + [v]
            if color.get(v, 0) == 0:
                r = dfs(v)
                if r:
                    return r
        stack.pop()
        color[u] = 2
        return None

    for n in list(adj):
        if color.get(n, 0) == 0:
            r = dfs(n)
            if r:
                return r
    return None

def _check_refs(g, nodes, out, inc, rep, partial=False):
    """不变量段落（提取自原 `validate()`，逐字保持不变）。"""
    # ---- 2. 引用完整性 + 端点类型 ----
    for e in g["edges"]:
        for side in ("from", "to"):
            if e[side] not in nodes:
                rep.fail("引用完整性", f"边 {e['type']} 引用了不存在的节点 {e[side]}")
        if e["from"] in nodes and e["to"] in nodes:
            pair = (nodes[e["from"]]["type"], nodes[e["to"]]["type"])
            if pair not in ETYPE.get(e["type"], set()):
                rep.fail("端点类型", f"{e['type']} 不允许 {pair[0]} -> {pair[1]}"
                                     f"（{e['from']} -> {e['to']}）",
                         target=e["from"], field=e["type"])
    if rep.count("FAIL") == 0:
        rep.ok("引用完整性", f"{len(g['edges'])} 条边引用全部有效且端点类型合法")


def _check_verbatim(g, nodes, out, inc, rep, partial=False):
    """不变量段落（提取自原 `validate()`，逐字保持不变）。"""
    # ---- 原话保真：span 必须命中 raw_requirement ----
    raw = g.get("raw_requirement", "")
    for n in g["nodes"]:
        if n["type"] == "VOICE":
            a, b = n["span"]
            got = raw[a:b]
            if got != n["text"]:
                rep.fail("原话保真", f"VOICE {n['id']} 的 span 截出的是 {got!r}，与登记的 text {n['text']!r} 不一致",
                         target=n["id"], field="span")


def _check_i0(g, nodes, out, inc, rep, partial=False):
    """不变量段落（提取自原 `validate()`，逐字保持不变）。"""
    # ---- 不变量 0：推断必须有出处 ----
    f0 = rep.count("FAIL")
    for n in g["nodes"]:
        if n["type"] != "NEED":
            continue
        voices = [nodes[e["from"]] for e in inc.get(n["id"], [])
                  if e["type"] == "expresses" and e["from"] in nodes]
        origin = n.get("origin")
        if origin == "inferred":
            if not n.get("inference_basis", "").strip():
                rep.fail("I0 出处", f"NEED {n['id']} 标为推断但没有推断依据",
                         target=n["id"], field="inference_basis")
            if n.get("confidence") == "high":
                rep.fail("I0 出处", f"NEED {n['id']} 是推断，推断不得标为高置信",
                         target=n["id"], field="confidence")
        elif origin == "proxy_stated":
            if not voices:
                rep.fail("I0 出处", f"NEED {n['id']} 标为他人代述，却没有任何原话支撑",
                         target=n["id"], field="origin")
            elif all(v.get("attributed_to") == n.get("subject") for v in voices):
                rep.fail("I0 出处", f"NEED {n['id']} 标为他人代述，但原话全部来自主体本人，应为 stated",
                         target=n["id"], field="origin")
        else:
            if not voices:
                rep.fail("I0 出处", f"NEED {n['id']} 标为原话陈述，却没有任何原话支撑",
                         target=n["id"], field="origin")
            elif not any(v.get("attributed_to") == n.get("subject") for v in voices):
                rep.fail("I0 出处",
                         f"NEED {n['id']} 标为主体自述，但原话全部来自他人，应为 proxy_stated",
                         target=n["id"], field="origin")
    if rep.count("FAIL") == f0:
        rep.ok("I0 出处", "自述/代述/推断三类出处均已区分且有据")

    # ELEM.source_reqs 指向真实 REQ
    for n in g["nodes"]:
        if n["type"] == "ELEM":
            for r in n.get("source_reqs", []):
                if r not in nodes or nodes[r]["type"] != "REQ":
                    rep.fail("引用完整性", f"{n['id']}.source_reqs 指向非 REQ 节点 {r}",
                             target=n["id"], field="source_reqs")


def _check_i1(g, nodes, out, inc, rep, partial=False):
    """不变量段落（提取自原 `validate()`，逐字保持不变）。

    `partial=True`（G2，见 P5.1）：**只跑** `NEED→REQ(refines)` 子句；
    `REQ←ELEM(realizes)` 与 `ELEM.source_reqs ↔ realizes` 的落点是 **S6**。
    """
    # ---- 不变量 1：覆盖性 ----
    f0 = rep.count("FAIL")
    for n in g["nodes"]:
        if n["type"] == "NEED" and not any(e["type"] == "refines" for e in out.get(n["id"], [])):
            rep.fail("I1 覆盖性", f"NEED {n['id']} 没有派生任何 REQ",
                         target=n["id"], field="refines")
        if partial:
            continue
        if n["type"] == "REQ" and not any(e["type"] == "realizes" for e in inc.get(n["id"], [])):
            rep.fail("I1 覆盖性", f"REQ {n['id']} 没有任何 ELEM 承载（缺 realizes 入边）",
                         target=n["id"], field="realizes")
        if n["type"] == "ELEM":
            declared = set(n.get("source_reqs", []))
            actual = {e["to"] for e in out.get(n["id"], []) if e["type"] == "realizes"}
            if declared != actual:
                rep.fail("I1 覆盖性",
                         f"ELEM {n['id']} 的 source_reqs {sorted(declared)} 与 realizes 边 {sorted(actual)} 不一致",
                         target=n["id"], field="source_reqs")
    if rep.count("FAIL") == f0:
        rep.ok("I1 覆盖性",
               "每个 NEED 都派生了 REQ" + ("" if partial else "，每个 REQ 都有 ELEM 承载"))


def _check_i2(g, nodes, out, inc, rep, partial=False):
    """不变量段落（提取自原 `validate()`，逐字保持不变）。"""
    # ---- 不变量 2：依据性（ADR → DESIGN → ELEM 三级链）---
    f0 = rep.count("FAIL")
    for n in g["nodes"]:
        if n["type"] == "ELEM" and not any(e["type"] == "justifies" for e in inc.get(n["id"], [])):
            rep.fail("I2 依据性", f"ELEM {n['id']} 没有方案细化依据（缺 DESIGN 的 justifies 入边）",
                         target=n["id"], field="justifies")
        if n["type"] == "DESIGN":
            if not any(e["type"] == "specifies" for e in inc.get(n["id"], [])):
                rep.fail("I2 依据性", f"DESIGN {n['id']} 没有上游 ADR（缺 specifies 入边）",
                         target=n["id"], field="specifies")
            adrs = [e["from"] for e in inc.get(n["id"], []) if e["type"] == "specifies"]
            for a in adrs:
                if a in nodes:
                    neg = len(nodes[a]["consequences"]["negative"])
                    mits = len(n.get("mitigations", []))
                    if mits < neg:
                        rep.fail("I2 依据性",
                                 f"DESIGN {n['id']} 只处理了 {mits}/{neg} 条负面后果，决策时承认的代价被设计遗忘",
                                 target=n["id"], field="mitigations")
        if n["type"] == "ADR" and n.get("status") == "accepted":
            if not any(e["type"] == "specifies" for e in out.get(n["id"], [])):
                rep.fail("I2 依据性", f"ADR {n['id']} 已 Accepted 但没有任何 DESIGN 展开它",
                         target=n["id"], field="specifies")
        if n["type"] != "ADR":
            continue
        if not any(e["type"] == "selected_as" for e in inc.get(n["id"], [])):
            rep.fail("I2 依据性", f"ADR {n['id']} 没有选中的候选（缺 selected_as）",
                         target=n["id"], field="selected_as")
        if not any(e["type"] == "rejected_in" for e in inc.get(n["id"], [])):
            rep.fail("I2 依据性", f"ADR {n['id']} 没有被否的候选（缺 rejected_in），无法填写 Alternatives",
                         target=n["id"], field="rejected_in")
    # 每个候选必须被归属：要么被选中，要么被明确否掉，不允许悬空
    for n in g["nodes"]:
        if n["type"] != "OPTION":
            continue
        owned = any(e["type"] in ("selected_as", "rejected_in") for e in out.get(n["id"], []))
        if not owned:
            rep.fail("I2 依据性", f"候选 {n['id']} 既未被选中也未被否掉，决策记录不完整",
                         target=n["id"], field="selected_as")
    if rep.count("FAIL") == f0:
        rep.ok("I2 依据性", "每个 ELEM 可追到 DESIGN 再追到 ADR；负面后果全部有缓解；候选均已归属")


def _check_i3(g, nodes, out, inc, rep, partial=False):
    """不变量段落（提取自原 `validate()`，逐字保持不变）。"""
    # ---- 不变量 3：闭合性 ----
    f0 = rep.count("FAIL")
    # 3a 接口配对
    exposes = {(e["from"], e["to"]) for e in g["edges"] if e["type"] == "exposes"}
    consumes = {(e["from"], e["to"]) for e in g["edges"] if e["type"] == "consumes"}
    iface_ids = {n["id"] for n in g["nodes"] if n["type"] == "ELEM" and n.get("kind") == "interface"}
    for (p, i) in exposes:
        if not any(c[1] == i for c in consumes):
            rep.fail("I3 闭合性", f"接口 {i} 被 {p} 暴露，但没有任何 ELEM 消费",
                             target=i, field="exposes")
    for (c, i) in consumes:
        if not any(x[1] == i for x in exposes):
            rep.fail("I3 闭合性", f"{c} 消费接口 {i}，但没有任何 ELEM 暴露它",
                             target=c, field="consumes")
    for i in iface_ids:
        if not any(x[1] == i for x in exposes):
            rep.fail("I3 闭合性", f"接口元素 {i} 没有被任何 ELEM 暴露",
                             target=i, field="exposes")
    # 3b 依赖无环
    r = cycle(nodes, g["edges"], "depends_on")
    if r:
        rep.fail("I3 闭合性", "依赖成环：" + " -> ".join(r))
    # 3c supersedes 单向且唯一
    sup = {}
    for e in g["edges"]:
        if e["type"] == "supersedes":
            sup.setdefault(e["from"], []).append(e["to"])
    for k, v in sup.items():
        if len(v) > 1:
            rep.fail("I3 闭合性", f"ADR {k} 同时替代了多个 ADR：{v}",
                             target=k, field="supersedes")
    r = cycle(nodes, g["edges"], "supersedes")
    if r:
        rep.fail("I3 闭合性", "supersedes 成环：" + " -> ".join(r))
    if rep.count("FAIL") == f0:
        rep.ok("I3 闭合性", "接口双向配对，依赖与 supersedes 均无环")


def _check_i4(g, nodes, out, inc, rep, partial=False):
    """不变量段落（提取自原 `validate()`，逐字保持不变）。

    `partial=True`（G2，见 P5.1）：只跑 `DRIVER 可上溯`；`MS.verifies` 的落点是 **S6**。
    """
    # ---- 不变量 4：来源性 ----
    f0 = rep.count("FAIL")
    for n in g["nodes"]:
        if n["type"] == "DRIVER":
            if not any(e["type"] in ("derives", "conditions", "obligates") for e in inc.get(n["id"], [])):
                rep.fail("I4 来源性", f"DRIVER {n['id']} 无法上溯到任何 REQ/ASSUME",
                         target=n["id"], field="derives")
        if partial:
            continue
        if n["type"] == "MS":
            if not any(e["type"] == "verifies" for e in out.get(n["id"], [])):
                rep.fail("I4 来源性", f"MS {n['id']} 未绑定任何验收判据（缺 verifies 出边）",
                         target=n["id"], field="verifies")
    if rep.count("FAIL") == f0:
        rep.ok("I4 来源性",
               "每个 DRIVER 可上溯需求" + ("" if partial else "，每个 MS 都绑定验收判据"))


def _check_i5(g, nodes, out, inc, rep, partial=False):
    """不变量段落（提取自原 `validate()`，逐字保持不变）。"""
    # ---- 不变量 5：归属性 ----
    f0 = rep.count("FAIL")
    for n in g["nodes"]:
        if n["type"] == "CHOICE":
            if n.get("status") == "pending":
                rep.fail("I5 归属性", f"CHOICE {n['id']} 仍为 pending，关键选择未归属",
                             target=n["id"], field="status")
            if n.get("status") in ("user_chosen", "defaulted") and not n.get("chosen"):
                rep.fail("I5 归属性", f"CHOICE {n['id']} 状态为 {n['status']} 但未记录 chosen",
                             target=n["id"], field="chosen")
        if n["type"] == "NEED" and n.get("confidence") == "low":
            rep.warn("I5 归属性", f"NEED {n['id']} 置信度低，不得直接派生 REQ，须先进 must_ask")
    if rep.count("FAIL") == f0:
        rep.ok("I5 归属性", "所有关键选择均已归属，推断均带依据与置信度")


def _check_i6(g, nodes, out, inc, rep, partial=False):
    """不变量段落（提取自原 `validate()`，逐字保持不变）。"""
    # ---- 不变量 6：意图承接 ----
    f0 = rep.count("FAIL")
    for n in g["nodes"]:
        if n["type"] == "NEED" and not any(e["type"] == "serves" for e in inc.get(n["id"], [])):
            rep.fail("I6 意图承接", f"NEED {n['id']} 没有任何候选方案承接，这个真需求没人管",
                             target=n["id"], field="serves")
    need_to_req, req_to_drv = {}, {}
    for e in g["edges"]:
        if e["type"] == "refines":
            need_to_req.setdefault(e["from"], []).append(e["to"])
        if e["type"] == "derives":
            req_to_drv.setdefault(e["from"], []).append(e["to"])
    for n in g["nodes"]:
        if n["type"] == "NEED":
            ds = [d for r in need_to_req.get(n["id"], []) for d in req_to_drv.get(r, [])]
            if not ds:
                rep.warn("I6 意图承接", f"NEED {n['id']} 未派生任何 DRIVER，需求没有被量化成设计约束")
    if rep.count("FAIL") == f0:
        rep.ok("I6 意图承接", "每个真需求都有候选方案承接")


def _check_i7(g, nodes, out, inc, rep, partial=False):
    """不变量段落（提取自原 `validate()`，逐字保持不变）。"""
    # ---- 不变量 7：选择不悄悄削弱硬需求 ----
    f0 = rep.count("FAIL")
    relaxed = {(e["from"], e["to"]) for e in g["edges"] if e["type"] == "relaxes"}
    live_adrs = [n["id"] for n in g["nodes"] if n["type"] == "ADR"
                 and n.get("status") in ("accepted", "proposed")]
    for n in g["nodes"]:
        if n["type"] != "CHOICE" or n.get("status") == "pending":
            continue
        for o in n["options"]:
            if o["option_id"] != n.get("chosen"):
                continue
            for im in o.get("impact", []):
                if im["effect"] != "undermine":
                    continue
                req = nodes.get(im["req_id"])
                if not req or req.get("strength") != "hard":
                    continue
                if not any((a, req["id"]) in relaxed for a in live_adrs):
                    rep.fail("I7 约束一致性",
                             f"CHOICE {n['id']} 选定 {n.get('chosen')} 会削弱硬需求 "
                             f"{req['id']}（{im.get('why', '未说明')}），但没有任何 ADR 记录放宽它",
                             target=n["id"], field="relaxes")
    if rep.count("FAIL") == f0:
        rep.ok("I7 约束一致性", "已做出的选择没有悄悄削弱任何硬需求")


def _check_i8(g, nodes, out, inc, rep, partial=False):
    """不变量段落（提取自原 `validate()`，逐字保持不变）。

    `partial=True`（G2，见 P5.1）：只跑「EXT 必须有 citation」；
    与 `relaxes` 边相关的分支在 **S5** 复跑（G2 时 `rejected_in`/`relaxes` 尚不存在）。
    """
    # ---- 不变量 8：外部约束不可协商 ----
    f0 = rep.count("FAIL")
    for n in g["nodes"]:
        if n["type"] == "EXT" and not n.get("citation", "").strip():
            rep.fail("I8 外部约束", f"EXT {n['id']} 外部约束必须有出处（citation 为空）",
                             target=n["id"], field="citation")
    if not partial:
        ext_drv = {e["to"] for e in g["edges"] if e["type"] == "obligates"}
        ext_req = {e["from"] for e in g["edges"] if e["type"] == "derives" and e["to"] in ext_drv}
        for e in g["edges"]:
            if e["type"] == "relaxes" and e["to"] in ext_req:
                rep.fail("I8 外部约束",
                         f"ADR {e['from']} 试图放宽 {e['to']}，但它由外部约束支撑，外部约束不可放宽",
                         target=e["from"], field="relaxes")
    if rep.count("FAIL") == f0:
        rep.ok("I8 外部约束",
               "外部约束均有出处" + ("" if partial else "，且未被任何决策放宽"))


def _check_i9(g, nodes, out, inc, rep, partial=False):
    """不变量段落（提取自原 `validate()`，逐字保持不变）。"""
    # ---- 不变量 9：主体归属 ----
    f0 = rep.count("FAIL")
    for n in g["nodes"]:
        if n["type"] == "NEED":
            sh = nodes.get(n.get("subject"))
            if not sh or sh["type"] != "SH":
                rep.fail("I9 主体归属", f"NEED {n['id']} 的 subject 指向不存在的主体 {n.get('subject')}",
                             target=n["id"], field="subject")
            elif sh.get("can_express") is False and n.get("origin") == "stated":
                rep.fail("I9 主体归属",
                         f"NEED {n['id']} 声称 {sh['id']} 说过，但该主体无法表达，必须标为 inferred",
                         target=n["id"], field="origin")
        if n["type"] == "CHOICE":
            d, b = n.get("decider"), n.get("beneficiary")
            if d and b and d != b and not n.get("proxy_note", "").strip():
                rep.fail("I9 主体归属",
                         f"CHOICE {n['id']} 替他人决定（{d} 代 {b}）但缺少 proxy_note",
                         target=n["id"], field="proxy_note")
    if rep.count("FAIL") == f0:
        rep.ok("I9 主体归属", "需求主体明确，代他人决策均已说明依据")


def _check_i10(g, nodes, out, inc, rep, partial=False):
    """不变量段落（提取自原 `validate()`，逐字保持不变）。"""
    # ---- 不变量 10：目标可测 ----
    f0 = rep.count("FAIL")
    for n in g["nodes"]:
        if n["type"] != "DRIVER":
            continue
        m = n.get("measurement")
        if not m:
            rep.fail("I10 可测性", f"DRIVER {n['id']} 缺少 measurement，目标无法验收",
                             target=n["id"], field="measurement")
        elif m.get("verifiable") is False and not m.get("proxy", "").strip():
            rep.fail("I10 可测性", f"DRIVER {n['id']} 不可客观验证，必须给出代理指标（proxy）",
                             target=n["id"], field="proxy")
    if rep.count("FAIL") == f0:
        rep.ok("I10 可测性", "每个目标都有测量方式，不可测的已给代理指标")


def _check_i11(g, nodes, out, inc, rep, partial=False):
    """不变量段落（提取自原 `validate()`，逐字保持不变）。"""
    # ---- 不变量 11：外部资产来源 ----
    f0 = rep.count("FAIL")
    for n in g["nodes"]:
        if n["type"] == "ELEM" and "provenance" in n:
            for k in ("source", "license", "review"):
                if not str(n["provenance"].get(k, "")).strip():
                    rep.fail("I11 资产来源", f"ELEM {n['id']} 的 provenance 缺少 {k}",
                             target=n["id"], field="provenance")
    if rep.count("FAIL") == f0:
        rep.ok("I11 资产来源", "外部引入的资产均登记来源、授权与复核方式")


def _check_gate_prechecks(g, nodes, out, inc, rep, partial=False):
    """不变量段落（提取自原 `validate()`，逐字保持不变）。"""
    # ---- 附加：GATE 前检查 ----
    for n in g["nodes"]:
        if n["type"] == "TENSION" and not n.get("disposition"):
            rep.warn("GATE2", f"TENSION {n['id']} 尚无处置方式，不得进入 GATE 2")
    opt = [n for n in g["nodes"] if n["type"] == "OPTION"]
    if len(opt) < 2:
        rep.warn("GATE2", f"候选方案只有 {len(opt)} 个，无法构成架构决策")


_ALL_CHECKS = [
    ("_check_refs", _check_refs),
    ("_check_verbatim", _check_verbatim),
    ("_check_i0", _check_i0),
    ("_check_i1", _check_i1),
    ("_check_i2", _check_i2),
    ("_check_i3", _check_i3),
    ("_check_i4", _check_i4),
    ("_check_i5", _check_i5),
    ("_check_i6", _check_i6),
    ("_check_i7", _check_i7),
    ("_check_i8", _check_i8),
    ("_check_i9", _check_i9),
    ("_check_i10", _check_i10),
    ("_check_i11", _check_i11),
    ("_check_gate_prechecks", _check_gate_prechecks),
]

# G2 阶段**整条关闭**的不变量（真源 = `docs/architecture/design-e2e-predicates.md` **P5.1**）
G2_CLOSED = ("_check_i2", "_check_i3", "_check_i7", "_check_i11")
# G2 阶段**只跑部分子句**的不变量（同上表）
G2_PARTIAL = ("_check_i1", "_check_i4", "_check_i8")


def _run(path, stage=None):
    rep = Report()
    with open(path, encoding="utf-8") as f:
        g = json.load(f)

    # ---- 1. JSON Schema ----
    registry = load_registry()
    with open(os.path.join(SCHEMA_DIR, "graph.schema.json"), encoding="utf-8") as f:
        schema = json.load(f)
    errs = sorted(Draft202012Validator(schema, registry=registry,
                                       format_checker=FormatChecker()).iter_errors(g),
                  key=lambda e: list(e.absolute_path))
    if errs:
        for e in errs:
            rep.fail("Schema", f"{'/'.join(map(str, e.absolute_path)) or '<root>'}: {e.message}", level_class="L1")
        return rep            # 结构都不对，不变量没意义
    rep.ok("Schema", "图结构通过 graph.schema.json")

    nodes, out, inc = build_index(g)

    for name, fn in _ALL_CHECKS:
        if stage is not None and name in G2_CLOSED:
            continue
        fn(g, nodes, out, inc, rep, partial=(stage is not None and name in G2_PARTIAL))
    return rep


def validate(path):
    """全量入口：跑 I0–I11 全部子句 + GATE 前检查。"""
    return _run(path, stage=None)


def validate_structure(path):
    """只做**结构**校验：schema + 引用完整性/端点类型 + 原话保真。

    供**阶段视图 / 诊断**使用（它们不跑阶段闸门，但结构必须成立）。
    返回 `Report`；`FAIL` 非空时调用方应中止。
    """
    rep = Report()
    with open(path, encoding="utf-8") as f:
        g = json.load(f)
    registry = load_registry()
    with open(os.path.join(SCHEMA_DIR, "graph.schema.json"), encoding="utf-8") as f:
        schema = json.load(f)
    errs = sorted(Draft202012Validator(schema, registry=registry,
                                       format_checker=FormatChecker()).iter_errors(g),
                  key=lambda e: list(e.absolute_path))
    if errs:
        for e in errs:
            rep.fail("Schema", f"{'/'.join(map(str, e.absolute_path)) or '<root>'}: {e.message}", level_class="L1")
        return rep
    rep.ok("Schema", "图结构通过 graph.schema.json")
    nodes, out, inc = build_index(g)
    for fn in (_check_refs, _check_verbatim):
        fn(g, nodes, out, inc, rep)
    return rep


def _load_events_arg(events):
    """返回 (rows, warnings)；A15 半截行告警不丢弃（由 S7 报告 WARN 透传）。"""
    if events is None:
        return None, []
    if isinstance(events, (str, os.PathLike)):
        import snapshot as _snap
        rows, warnings = _snap.parse_events_truncated(events)
        return rows, warnings
    return list(events), []


def _s7_ledger_error_report(code, msg):
    """S7 台账读取错误的结构化 Report（FAIL 条目 + 不可发布，不抛 traceback）。"""
    rep = Report()
    rep.fail("S7", f"{code}: {msg}", target="S7", code=code)
    blocker = {"invariant": "S7", "result": "fail", "stage": "S7",
               "reason": "ledger_error", "code": code}
    rep.activation_subset = [blocker]
    rep.release_gate = {"releasable": False, "blockers": [blocker],
                        "consumer": "design-s7-release-gate"}
    return rep


def validate_stage(stage, path, events=None, g2_rev=None, raw_dir=None):
    """按阶段的**激活子集**跑不变量（真源 = `design-e2e-predicates.md` P5.1）。

    支持 **`G1`** / **`G2`** / **`S7`**；其余阶段显式报错，不静默退化成全量。
    `events` / `g2_rev` 为新增可选参数：不传时 G1/G2 的 `rep.items` 与旧版一致。
    """
    if raw_dir is None and isinstance(events, (str, os.PathLike)):
        raw_dir = os.path.dirname(os.path.abspath(os.fspath(events)))
    if stage not in ("G1", "G2", "S7"):
        raise ValueError(
            f"validate_stage: 阶段 {stage!r} 不在本 change 支持范围（仅 'G1'/'G2'/'S7'）")
    if stage == "S7":
        import snapshot as _snapshot
        try:
            rows, warnings = _load_events_arg(events)
        except FileNotFoundError as exc:
            return _s7_ledger_error_report("EVENTS_FILE_MISSING", str(exc))
        except json.JSONDecodeError as exc:
            return _s7_ledger_error_report("EVENTS_CORRUPT", str(exc))
        except _snapshot.SnapshotError as exc:
            return _s7_ledger_error_report(getattr(exc, "code", "EVENTS_CORRUPT"), str(exc))
    else:
        rows, warnings = _load_events_arg(events)
    if stage == "S7":
        import gate_predicates
        import release_gate
        rep = _run(path, stage=None)  # 全量 I0–I11（绝不套 G2_CLOSED / G2_PARTIAL）
        with open(path, encoding="utf-8") as f:
            g = json.load(f)
        for w in warnings:
            rep.warn("S7", w)
        schema_failed = any(lvl == "FAIL" and sec == "Schema" for lvl, sec, _ in rep.items)
        if not schema_failed:
            for inv, res in (("I12", gate_predicates.evaluate_i12(g)),
                             ("I13", gate_predicates.evaluate_i13(g, rows)),
                             ("I14", gate_predicates.evaluate_i14(g, rows, raw_dir=raw_dir))):
                if res.status == "skipped":
                    rep.fail(inv, f"{res.reason_code}: skipped",
                             target=inv, code=res.reason_code)
                else:
                    for item in res.items:
                        if item.result == "fail":
                            rep.fail(inv, f"{item.code}: {item.reason}",
                                     target=inv, code=item.code)
                    if res.ok:
                        rep.ok(inv, res.reason_code or "ok")
        gate = release_gate.release_gate(g, rows, report=rep, raw_dir=raw_dir)
        rep.activation_subset = gate["activation_subset"]
        rep.release_gate = {k: gate[k] for k in ("releasable", "blockers", "consumer")}
        return rep
    if stage == "G1":
        import gate_predicates
        with open(path, encoding="utf-8") as f:
            g = json.load(f)
        result = gate_predicates.evaluate_g1(g, events=rows)
        rep = Report()
        for item in result.items:
            if item.result == "fail":
                rep.fail(item.invariant, f"{item.code}: {item.reason}",
                         target=item.invariant, code=item.code)
            elif item.result == "skipped":
                rep.warn(item.invariant, f"{item.code}: {item.reason}",
                         target=item.invariant, code=item.code)
            else:
                rep.ok(item.invariant, item.reason or "ok")
        i14 = gate_predicates.evaluate_i14(g, rows, raw_dir=raw_dir)
        if i14.status == "skipped":
            rep.warn("I14", f"{i14.reason_code}: skipped")
        else:
            for item in i14.items:
                if item.result == "fail":
                    rep.fail("I14", f"{item.code}: {item.reason}",
                             target="I14", code=item.code)
        rep.activation_subset = [i.to_dict()
                                 for i in gate_predicates.activation_subset("G1", g, rows, raw_dir=raw_dir)]
        return rep
    rep = _run(path, stage="G2")
    if rows is not None:
        import gate_predicates
        with open(path, encoding="utf-8") as f:
            g = json.load(f)
        result = gate_predicates.evaluate_g2(g, events=rows, raw_dir=raw_dir)
        for item in result.items:
            if item.result == "fail":
                rep.fail(item.invariant, f"{item.code}: {item.reason}",
                         target=item.invariant, code=item.code)
        rep.activation_subset = [i.to_dict()
                                 for i in gate_predicates.activation_subset("G2", g, rows, raw_dir=raw_dir)]
    return rep


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    stage = None
    events = None
    g2_rev = None
    positional = []
    it = iter(argv)
    for arg in it:
        if arg == "--stage":
            stage = next(it)
        elif arg == "--events":
            events = next(it)
        elif arg == "--g2-rev":
            g2_rev = int(next(it))
        else:
            positional.append(arg)
    target = positional[0] if positional else os.path.join(HERE, "sample", "graph.json")
    rep = validate_stage(stage, target, events=events, g2_rev=g2_rev) if stage else validate(target)
    rc = render(rep, target)
    if stage == "S7" and not getattr(rep, "release_gate", {}).get("releasable", False):
        return 1
    return 1 if rc else 0


def render(rep, path):
    print(f"\n=== 校验 {os.path.basename(path)} ===")
    order = {"FAIL": 0, "WARN": 1, "OK": 2}
    for level, sec, msg in sorted(rep.items, key=lambda i: (order[i[0]], i[1])):
        mark = {"FAIL": "  [FAIL]", "WARN": "  [WARN]", "OK": "  [ OK ]"}[level]
        print(f"{mark} {sec}: {msg}")
    f, w = rep.count("FAIL"), rep.count("WARN")
    print(f"\n  结果: {'通过' if f == 0 else '未通过'}  (FAIL={f}, WARN={w})")
    return f


if __name__ == "__main__":
    sys.exit(main())
