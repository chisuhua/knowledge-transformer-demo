#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""设计编译器 · 图 → artifact 投影器

从 graph.json 生成六类 artifact（七份文件），每份带信封：
  producer / inputs(内容寻址) / schema_version / created_at

用法:
    python3 design/project.py design/sample/graph.json
输出:
    design/sample/artifacts/*.json
"""
import datetime as _dt
import hashlib
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import stage_capability
import validate as validate_mod
from validate import validate as graph_validate


def canon(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def h(obj):
    """ADR-design-004：`created_at` 移出内容哈希域（非变异剔顶层键；嵌套仍参与）。"""
    if isinstance(obj, dict) and "created_at" in obj:
        obj = {k: v for k, v in obj.items() if k != "created_at"}
    return "sha256:" + hashlib.sha256(canon(obj).encode()).hexdigest()[:16]


class ProjectionError(Exception):
    """结构化投影错误（ADR-design-003 §2：不是 SystemExit 文本，可被上层消费）。

    `code` 是稳定的机读标识，`affected` 列出受影响的对象，便于门禁与回退路由。
    """

    def __init__(self, code, affected=None):
        super().__init__(code)
        self.code = code
        self.affected = list(affected or [])

    def to_dict(self):
        return {"code": self.code, "affected": self.affected}


_CLOCK_RE = re.compile(
    r"^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2}):(\d{2})"
    r"(?:\.(\d{1,9}))?(Z|[+-]\d{2}:\d{2})$")
_CANON_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")


def is_canonical_clock(s):
    """严格规范串校验器（ADR-design-004 决策 2）：只判是否恰好为规范串，不归一。"""
    if not isinstance(s, str) or not _CANON_RE.fullmatch(s):
        return False
    try:
        _dt.datetime(int(s[0:4]), int(s[5:7]), int(s[8:10]),
                     int(s[11:13]), int(s[14:16]), int(s[17:19]))
    except ValueError:
        return False
    return True


def _normalize_clock(s):
    """受限 RFC 3339 子集 → UTC 秒精度规范串（ADR-design-004 决策 1）。"""
    if not isinstance(s, str) or not s:
        raise ProjectionError("INVALID_CLOCK", [{"clock": s}])
    m = _CLOCK_RE.fullmatch(s)
    if not m:
        raise ProjectionError("INVALID_CLOCK", [{"clock": s}])
    y, mo, d, H, M, S = (int(x) for x in m.groups()[:6])
    tz = m.group(8)
    if tz == "Z":
        off = 0
    else:
        hh, mm = int(tz[1:3]), int(tz[4:6])
        if tz == "-00:00" or hh > 23 or mm > 59:
            raise ProjectionError("INVALID_CLOCK", [{"clock": s}])
        off = (1 if tz[0] == "+" else -1) * (hh * 60 + mm)
    try:
        dt = _dt.datetime(y, mo, d, H, M, S) - _dt.timedelta(minutes=off)
    except (ValueError, OverflowError):
        raise ProjectionError("INVALID_CLOCK", [{"clock": s}])
    return (f"{dt.year:04d}-{dt.month:02d}-{dt.day:02d}"
            f"T{dt.hour:02d}:{dt.minute:02d}:{dt.second:02d}Z")


def resolve_clock(clock=None, *, restored=None):
    """解析投影时钟（ADR-design-004 决策 2/3；归一口 + 恢复冲突 fail-closed）。

    非重放：显式 `clock` > `PROJECT_CLOCK` > `MISSING_CLOCK`；空串 / 显式非法不
    回退 env。重放：`restored` 必须严格规范（不归一）；显式注入先归一后比较；
    重放模式下已设置的 `PROJECT_CLOCK` 也须与恢复值一致。**禁止**回退挂钟。
    """
    if restored is not None:
        if not is_canonical_clock(restored):
            raise ProjectionError("INVALID_CLOCK", [{"clock": restored}])
        if clock is not None:
            if not isinstance(clock, str) or not clock:
                raise ProjectionError("INVALID_CLOCK", [{"clock": clock}])
            if _normalize_clock(clock) != restored:
                raise ProjectionError("INVALID_CLOCK",
                                      [{"clock": clock, "restored": restored}])
            return restored
        if "PROJECT_CLOCK" in os.environ:
            env = os.environ["PROJECT_CLOCK"]
            if not env or _normalize_clock(env) != restored:
                raise ProjectionError("INVALID_CLOCK",
                                      [{"clock": env, "restored": restored}])
        return restored
    if clock is not None:
        if not isinstance(clock, str) or not clock:
            raise ProjectionError("INVALID_CLOCK", [{"clock": clock}])
        return _normalize_clock(clock)
    if "PROJECT_CLOCK" not in os.environ:
        raise ProjectionError("MISSING_CLOCK",
                              [{"hint": "注入 PROJECT_CLOCK 或显式传 clock="}])
    env = os.environ["PROJECT_CLOCK"]
    if not env:
        raise ProjectionError("INVALID_CLOCK", [{"clock": env}])
    return _normalize_clock(env)


def _env(aid, atype, role, inputs, graph_hash, clock):
    return {
        "id": aid,
        "type": atype,
        "schema_version": "1.0",
        "producer": {
            "role": role,
            "instance": role + "-1",
            # 档位而非型号：真实部署时由配置映射到具体模型
            "model": "tier:" + {"specifier": "strong", "driver": "medium",
                                "architect": "diverse", "evaluator": "strong",
                                "author": "long-ctx"}.get(role, "medium"),
            "prompt_hash": "sha256:" + hashlib.sha256(role.encode()).hexdigest()[:8],
        },
        "inputs": inputs,
        "created_at": clock,
        "validation": {"passed": True, "graph_hash": graph_hash},
    }


def edges_of(g, etype, src=None):
    return [e for e in g["edges"] if e["type"] == etype and (src is None or e["from"] == src)]


def by_type(g, t):
    return [n for n in g["nodes"] if n["type"] == t]


def find_arch_choice(g):
    """按 **P7**（定义 D）取架构选型题。

    定义 D：`is_arch_choice(c) ⇔ len(c.options) ≥ 2 且 ∀o ∈ c.options: o.option_id ∈ OPTION.id`
    （真源 = `docs/architecture/design-e2e-predicates.md` **P7**）。

    ⚠️ **禁止**按「带 `recommendation`」或「`deadline_stage=GATE2`」识别 —— 实测均会
    误取需求题（其 `options[].option_id` 是 `a`/`b`/`c`，与 `OPTION.id` 不相交）。
    ⚠️ D19（内核物化载体）落地前，`options[].option_id` 与 `OPTION.id` 恒不相交
    ⇒ 本函数**恒返回空** ⇒ 投影按 ADR-003 §2 fail-closed。这是**期望状态**，不是缺陷。
    """
    opt_ids = {n["id"] for n in g["nodes"] if n.get("type") == "OPTION"}
    return [c for c in by_type(g, "CHOICE")
            if len(c.get("options") or []) >= 2
            and all(o.get("option_id") in opt_ids for o in c["options"])]


def resolve_arch_selection(g):
    """返回 `(option_id, reason)`：推荐项**与理由**都取自同空间载体。

    ADR-design-003 §2 / AC3：**不得**回退到首个存活候选，**也不得**把 `a`/`b`
    改写成看起来像 `O-001` 的值（那是代行 ADR-010 的决策）。
    本 change 只用一个错误码 `MISSING_ARCH_RECOMMENDATION`，具体分支进 `affected`。
    """
    hits = find_arch_choice(g)
    if not hits:
        raise ProjectionError("MISSING_ARCH_RECOMMENDATION",
                              [{"reason": "no_arch_choice",
                                "hint": "图内没有满足 P7 的架构选型题（载体由 ADR-010 物化）"}])
    if len(hits) > 1:
        # P7：支持范围是**单架构选型图**；多个 ⇒ 阻断待人工裁决（无出路的阻断等于死锁）
        raise ProjectionError("MISSING_ARCH_RECOMMENDATION",
                              [{"reason": "multiple_arch_choices",
                                "choices": [c["id"] for c in hits]}])
    rec = hits[0].get("recommendation") or {}
    opt_ids = {n["id"] for n in g["nodes"] if n.get("type") == "OPTION"}
    if rec.get("option") not in opt_ids:
        raise ProjectionError("MISSING_ARCH_RECOMMENDATION",
                              [{"reason": "recommendation_not_an_option_id",
                                "value": rec.get("option")}])
    return rec["option"], rec.get("reason", "")


def resolve_arch_recommendation(g):
    """只要被推荐的 `OPTION.id`（见 `resolve_arch_selection`）。"""
    return resolve_arch_selection(g)[0]


def _build(g, clock, require_carrier=True):
    """纯构建：返回 `(graph_hash, [(name, obj)])`。**不写盘、不做校验**。

    `require_carrier=False` 只服务于**阶段视图 / 诊断**（ADR-003 AC6）：S4 尚无载体，
    此时 `recommendation` 置 `None` 并记 `blocked_reason` —— 这类产物**永不发布**，
    且**通不过** `decision-matrix.schema.json`（那正是「它不是 artifact」的正向证明）。
    """
    def env(aid, atype, role, inputs, graph_hash):
        return _env(aid, atype, role, inputs, graph_hash, clock)

    gh = h(g)
    nodes_by = {n["id"]: n for n in g["nodes"]}
    out = []

    # ---------- 1. Spec ----------
    spec = env("SPEC-001", "Spec", "specifier", [], gh)
    spec.update({
        "requirement_id": "REQ-SET-001",
        "voices": [{"id": n["id"], "text": n["text"], "span": n["span"], "source": n["source"]}
                   for n in by_type(g, "VOICE")],
        "needs": [{"id": n["id"], "statement": n["statement"],
                   "inference_basis": n["inference_basis"], "confidence": n["confidence"],
                   "falsifier": n["falsifier"],
                   "refines": [e["to"] for e in edges_of(g, "refines", n["id"])]}
                  for n in by_type(g, "NEED")],
        "reqs": [{"id": n["id"], "statement": n["statement"], "kind": n["kind"],
                  "strength": n.get("strength", "soft"),
                  "acceptance": n["acceptance"]} for n in by_type(g, "REQ")],
        "assumptions": [{"id": n["id"], "statement": n["statement"], "basis": n["basis"],
                         "risk": n["risk"], "invalid_impact": n["invalid_impact"]}
                        for n in by_type(g, "ASSUME")],
        "goal": g.get("goal", ""),
        "out_of_scope": g.get("out_of_scope", []),
        "conflicts": [{"a": e["from"], "b": e["to"]} for e in edges_of(g, "conflicts_with")],
        "must_ask": [{"slot": n["id"], "why": "置信度为 low，不得直接派生 REQ"}
                     for n in by_type(g, "NEED") if n["confidence"] == "low"],
    })
    out.append(("spec", spec))

    # ---------- 2. DriverSet ----------
    ds = env("DS-001", "DriverSet", "driver",
             [{"artifact_id": spec["id"], "hash": h(spec)}], gh)
    ds.update({
        "drivers": [{"id": n["id"], "kind": n["kind"], "metric": n["metric"],
                     "target": n["target"], "weight": n["weight"], "source_ref": n["source_ref"]}
                    for n in by_type(g, "DRIVER")],
        "tensions": [{"id": n["id"], "a": n["a"], "b": n["b"], "nature": n["nature"],
                      "disposition": n.get("disposition", "")} for n in by_type(g, "TENSION")],
        "rejected_drivers": [{"id": n["id"], "reason": n["invalid_impact"]}
                             for n in by_type(g, "ASSUME")],
    })
    out.append(("driver-set", ds))

    # ---------- 2.5 IntentBrief：给 Architect 的意图简报（内核投影） ----------
    need_of_req = {}
    for e in edges_of(g, "refines"):
        need_of_req.setdefault(e["to"], []).append(e["from"])
    entries = []
    for d in by_type(g, "DRIVER"):
        rid = d.get("source_ref")
        r = nodes_by.get(rid) or {}
        nds = [nodes_by[x] for x in need_of_req.get(rid, []) if x in nodes_by]
        entry = {
            "driver_id": d["id"], "metric": d["metric"], "target": d["target"],
            "weight": d["weight"], "strength": r.get("strength", "soft"),
            "req": {"id": rid, "statement": r.get("statement", "")},
        }
        if r.get("type") == "EXT":
            entry["strength"] = "hard"
            entry["external"] = {"id": r["id"], "statement": r["statement"],
                                 "citation": r.get("citation", "")}
        elif nds:
            entry["needs"] = [{"id": x["id"], "statement": x["statement"],
                               "confidence": x["confidence"], "falsifier": x.get("falsifier", "")}
                              for x in nds]
        entries.append(entry)
    blind = []
    for nn in by_type(g, "NEED"):
        rs = [e["to"] for e in edges_of(g, "refines", nn["id"])]
        if not any(x["from"] in rs for x in edges_of(g, "derives")):
            blind.append({"need_id": nn["id"], "reason": "未派生任何 DRIVER，需求未被量化为设计约束"})
    brief = env("IB-001", "IntentBrief", "kernel", [{"artifact_id": ds["id"], "hash": h(ds)}], gh)
    brief.update({"entries": entries,
                  "assumptions": [{"id": a["id"], "statement": a["statement"], "risk": a["risk"],
                                   "invalid_impact": a["invalid_impact"]} for a in by_type(g, "ASSUME")],
                  "blind_spots": blind})
    out.append(("intent-brief", brief))

    # ---------- 3. Option（每个实例一份） ----------
    options = []
    for n in by_type(g, "OPTION"):
        o = env(n["id"], "Option", "architect",
                [{"artifact_id": brief["id"], "hash": h(brief)}], gh)
        o.update({
            "instance": n["instance"], "style": n["style"],
            "decomposition": n["decomposition"], "mechanisms": n["mechanisms"],
            "costs": n["costs"],
            "claims": [{"driver_id": e["to"], "impact": e.get("impact", "neutral")}
                       for e in edges_of(g, "claims", n["id"])],
            # P1（ADR-003 AC2）：读边字段 `how`，**不读** `note`、**不填**套话。
            # `how` 的存在性由 graph schema 强制（serves 分支 then.required）。
            "serves": [{"need_id": e["to"], "how": e["how"]}
                       for e in edges_of(g, "serves", n["id"])],
        })
        options.append(o)
        out.append((f"option-{n['instance']}", o))

    # ---------- 4. DecisionMatrix ----------
    drivers = by_type(g, "DRIVER")
    opt_nodes = by_type(g, "OPTION")
    matrix = {}
    for o in opt_nodes:
        row = {}
        for d in drivers:
            # P2（ADR-003 §1）：每个 (DRIVER, OPTION) **恰好一条** assesses。
            # 0 条 ⇒ 失败（不填 neutral）；≥2 条且 impact 冲突 ⇒ 失败（不 hit[0] 隐式选定）。
            hits = [e for e in edges_of(g, "assesses", d["id"]) if e["to"] == o["id"]]
            if not hits:
                raise ProjectionError("MISSING_ASSESSES",
                                      [{"option": o["id"], "driver": d["id"]}])
            impacts = sorted({e["impact"] for e in hits})
            if len(impacts) > 1:
                raise ProjectionError("CONFLICTING_ASSESSES",
                                      [{"option": o["id"], "driver": d["id"],
                                        "impacts": impacts}])
            row[d["id"]] = hits[0]["impact"]
        matrix[o["id"]] = row

    gaps = []
    for o in opt_nodes:
        for d in drivers:
            cl = [e for e in edges_of(g, "claims", o["id"]) if e["to"] == d["id"]]
            claimed = cl[0].get("impact") if cl else None
            assessed = matrix[o["id"]][d["id"]]
            if claimed and claimed != assessed:
                gaps.append({"option": o["id"], "driver": d["id"],
                             "claimed": claimed, "assessed": assessed})

    hard = {d["id"] for d in drivers if d["kind"] == "constraint"}
    # ⚠️ 必须**排序后**迭代：集合的迭代顺序随进程的 PYTHONHASHSEED 变化 ⇒ 会把顺序
    # 泄漏进产物字节 ⇒ 两个独立进程投影同一图不逐字节一致（ADR-011 AC4(b)）。
    breakers = [{"option": o["id"], "driver": d}
                for o in opt_nodes for d in sorted(hard) if matrix[o["id"]][d] == "violated"]

    # P3：推荐必须取自**同空间载体**（ADR-003 §2）。缺失 / 歧义 / 值不合法 ⇒ 整次中止，
    # 不写出任何 artifact。**不得**回退到首个存活候选（那是 P3 的缺陷本身）。
    # `require_carrier=False`（阶段视图 / 诊断）时允许缺载体：recommendation 置 None。
    blocked_reason = ""
    if require_carrier:
        chosen, chosen_reason = resolve_arch_selection(g)
        # P5（ADR-003 AC5）：top3_regrets = **被推荐候选**的 costs 前 3 项（不足取全部），
        # 不补套话、不读 ADR 的负面后果。costs 为空 ⇒ 整次中止（ADR-003 §3 的表）。
        chosen_costs = nodes_by[chosen].get("costs") or []
        if not chosen_costs:
            raise ProjectionError("MISSING_ARCH_RECOMMENDATION",
                                  [{"reason": "recommended_option_has_no_costs",
                                    "option": chosen}])
        recommendation = {"option": chosen, "reason": chosen_reason,
                          "top3_regrets": chosen_costs[:3]}
    else:
        recommendation = None
        blocked_reason = "尚无同空间推荐载体（阶段视图 / 诊断不判 P3）"

    dm = env("DM-001", "DecisionMatrix", "evaluator",
             [{"artifact_id": ds["id"], "hash": h(ds)}] +
             [{"artifact_id": o["id"], "hash": h(o)} for o in options], gh)
    dm.update({
        "matrix": matrix,
        "self_perception_gap": gaps,
        "deal_breakers": breakers,
        "recommendation": recommendation,
        **({"blocked_reason": blocked_reason} if blocked_reason else {}),
    })
    out.append(("decision-matrix", dm))

    # ---------- 5. ADR ----------
    adr = env("ADR-SET-001", "ADR", "author",
              [{"artifact_id": dm["id"], "hash": h(dm)}], gh)
    adrs = []
    for n in by_type(g, "ADR"):
        sel = [e["from"] for e in edges_of(g, "selected_as") if e["to"] == n["id"]]
        rej = [{"option_id": e["from"], "rejected_reason": e.get("note", "")}
               for e in edges_of(g, "rejected_in") if e["to"] == n["id"]]
        adrs.append({
            "id": n["id"], "status": n["status"], "context": n["context"],
            "relaxes": [e["to"] for e in edges_of(g, "relaxes") if e["from"] == n["id"]],
            "decision": n["decision"], "alternatives": rej,
            "consequences": n["consequences"], "approved_by": n["approved_by"],
            **({"supersedes": n["supersedes"]} if n.get("supersedes") else {}),
        })
    adr.update({"adrs": adrs})
    out.append(("adr", adr))

    # ---------- 5.5 DESIGN（ADR → 结构 的桥） ----------
    dsn_nodes = by_type(g, "DESIGN")
    design_obj = None
    for n in dsn_nodes:
        up = [e["from"] for e in edges_of(g, "specifies") if e["to"] == n["id"]]
        d = env(n["id"], "Design", "author",
                [{"artifact_id": adr["id"], "hash": h(adr)}], gh)
        d.update({
            "adr_ref": n["adr_ref"],
            "approach": n["approach"],
            "decomposition": n["decomposition"],
            "interfaces": n.get("interfaces", []),
            "data_flow": n.get("data_flow", []),
            "design_invariants": n["design_invariants"],
            "mitigations": n["mitigations"],
            "rejected_structures": n.get("rejected_structures", []),
        })
        design_obj = d
        out.append(("design", d))

    # ---------- 6. ArchDoc ----------
    arch_inputs = ([{"artifact_id": design_obj["id"], "hash": h(design_obj)}]
                   if design_obj else [{"artifact_id": adr["id"], "hash": h(adr)}])
    arch = env("ARCH-001", "ArchDoc", "author", arch_inputs, gh)
    elems = by_type(g, "ELEM")
    elem_by_id = {e["id"]: e for e in elems}
    ifaces = []
    for e in elems:
        if e.get("kind") != "interface":
            continue
        prov = [x["from"] for x in edges_of(g, "exposes") if x["to"] == e["id"]]
        cons = [x["from"] for x in edges_of(g, "consumes") if x["to"] == e["id"]]
        ifaces.append({
            "id": e["id"],
            "provider": prov[0] if prov else None,
            "consumer": cons[0] if cons else None,
            "contract": {"direction": "in-process",
                         "payload_ref": elems[0]["id"] if elems else None,
                         "errors": []},
        })
    arch.update({
        "views": ["context", "container", "component", "deployment"],
        "elements": [{"id": e["id"], "name": e["name"], "kind": e["kind"],
                      "responsibility": e["responsibility"],
                      "source_reqs": e["source_reqs"],
                      "justified_by": [x["from"] for x in edges_of(g, "justifies") if x["to"] == e["id"]]}
                     for e in elems],
        "interfaces": ifaces,
        "scenarios": [{"id": s["id"], "trigger": s["trigger"], "steps": s["steps"],
                       "drivers_covered": s.get("drivers_covered", [])}
                      for s in by_type(g, "SCENARIO")],
        "graph_hash": gh,
    })
    out.append(("arch-doc", arch))

    # ---------- 7. WorkBreakdown ----------
    wb = env("WB-001", "WorkBreakdown", "author",
             [{"artifact_id": arch["id"], "hash": h(arch)}], gh)
    ms = by_type(g, "MS")
    wb.update({
        "milestones": [{"id": m["id"], "deliverable": m["deliverable"],
                        "depends_on": m["depends_on"], "verifies_reqs": m["verifies_reqs"],
                        "exit_criteria": m["exit_criteria"]} for m in ms],
        "critical_path": [m["id"] for m in sorted(ms, key=lambda x: len(x["depends_on"]))],
    })
    out.append(("work-breakdown", wb))
    return gh, out


def project(graph_path, clock=None, *, restored=None):
    """终态投影（发布路径）：校验通过 + 有载体 ⇒ 写出 11 份 artifact。

    时钟只解析一次（ADR-003 AC4）；用闭包注入到 `_build`，使 `env(…)` 调用点
    无需逐个改签名。
    """
    clock = resolve_clock(clock, restored=restored)
    g = json.load(open(graph_path, encoding="utf-8"))
    rep = graph_validate(graph_path)
    bad = [i for i in rep.items if i[0] == "FAIL"]
    if bad:
        raise SystemExit("投影中止：图未通过校验（%d 项失败）。fail-closed，不产出 artifact。" % len(bad))
    gh, out = _build(g, clock, require_carrier=True)

    dest = os.path.join(os.path.dirname(os.path.abspath(graph_path)), "artifacts")
    os.makedirs(dest, exist_ok=True)
    for name, obj in out:
        with open(os.path.join(dest, f"{name}.json"), "w", encoding="utf-8") as f:
            json.dump(obj, f, ensure_ascii=False, indent=2)
    print(f"graph_hash = {gh}")
    print(f"投影完成：{len(out)} 份 artifact → {dest}")
    for name, obj in out:
        print(f"  - {name:16s} id={obj['id']:<12s} inputs={len(obj['inputs'])}")
    return gh, out


# ---------------------------------------------------------------- 阶段视图 / 诊断（ADR-003 AC6）
def is_publishable(obj):
    """发布检查的唯一判据：带 `stage_view` 或标了 `diagnostic` 的产物**一律拒绝**。

    ADR-003 AC6：阶段视图与诊断通道**永不发布**；它们的「不是 artifact」由
    「通不过 `decision-matrix.schema.json`」正向证明。
    """
    return not (isinstance(obj, dict) and ("stage_view" in obj or obj.get("diagnostic") is True))


def project_stage(stage, graph_path, clock=None, *, restored=None):
    """阶段视图：**不跑阶段闸门、永不发布**，但字段要求同对应阶段（ADR-003 §3 表）。

    ⚠️ 只做**结构**校验（schema + 引用完整性）；不变量按阶段激活子集的判定
    由 `validate_stage`（当前只有 `G2`）承担，其余阶段随 change `design-gate-machine`。
    """
    clock = resolve_clock(clock, restored=restored)
    g = json.load(open(graph_path, encoding="utf-8"))
    validate_mod.validate_structure(graph_path)
    gh, out = _build(g, clock, require_carrier=False)
    return {
        "stage_view": {
            "stage": stage,
            "publishable": False,
            "graph_hash": gh,
            "capability": stage_capability.capability_of(stage),
            "note": "阶段视图永不发布（ADR-003 AC6）；发布资格只在终态 project() 取得",
        },
        "artifacts": [{"name": n, "id": o["id"]} for n, o in out],
    }


def project_diagnose(stage, graph_path, clock=None, *, restored=None):
    """诊断通道：**不跑阶段闸门、永不发布**，`recommendation` 允许为 `null`。

    与 `project_stage` 的分工：诊断通道**不带** `stage_view`，且**通不过**
    `decision-matrix.schema.json`；它不落在 `artifacts/` 下（本函数**不写盘**）。
    缺时钟时与终态一样失败（AC-A6）。
    """
    clock = resolve_clock(clock, restored=restored)
    g = json.load(open(graph_path, encoding="utf-8"))
    validate_mod.validate_structure(graph_path)
    _gh, out = _build(g, clock, require_carrier=False)
    dm = next(o for n, o in out if n == "decision-matrix")
    return {
        "diagnostic": True,
        "stage": stage,
        "blocked_reason": dm.get("blocked_reason", ""),
        "decision_matrix": dm,
    }


if __name__ == "__main__":
    try:
        project(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "sample", "graph.json"))
    except ProjectionError as e:
        # 结构化错误（ADR-design-003 §2）：机读 JSON 进 stderr，退出码 2
        print(json.dumps(e.to_dict(), ensure_ascii=False), file=sys.stderr)
        sys.exit(2)
