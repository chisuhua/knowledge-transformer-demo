# -*- coding: utf-8 -*-
"""案例构造助手：自动派生可推导的边，减少手写出错"""
import json, os

def build(path, project, goal, oos, raw, nodes, edges):
    idx = {n["id"]: n for n in nodes}
    have = {(e["from"], e["to"], e["type"]) for e in edges}
    def add(a, b, t, **k):
        if (a, b, t) not in have:
            edges.append(dict({"from": a, "to": b, "type": t}, **k)); have.add((a, b, t))
    for n in nodes:
        if n["type"] == "ELEM":
            for r in n.get("source_reqs", []): add(n["id"], r, "realizes")
        if n["type"] == "MS":
            for r in n.get("verifies_reqs", []): add(n["id"], r, "verifies")
        if n["type"] == "DESIGN":
            for d in n["decomposition"]: add(n["id"], d["element_id"], "justifies")
    # VOICE span 按原文定位
    for n in nodes:
        if n["type"] == "VOICE":
            i = raw.find(n["text"])
            assert i >= 0, "原文找不到: " + n["text"]
            n["span"] = [i, i + len(n["text"])]
    g = {"version": "1.0", "schema_version": "1.7", "project": project, "goal": goal,
         "out_of_scope": oos, "raw_requirement": raw, "nodes": nodes, "edges": edges}
    os.makedirs(os.path.dirname(path), exist_ok=True)
    json.dump(g, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(f"{path}: {len(nodes)} 节点 {len(edges)} 边")

def SH(i, role, can, beneficiary=False):
    return {"id": i, "type": "SH", "role": role, "can_express": can, "is_beneficiary": beneficiary}
def V(i, text, who): return {"id": i, "type": "VOICE", "text": text, "span": [0, 0], "source": who, "attributed_to": who}
def ND(i, st, basis, conf, fals, subject, origin="stated"):
    d = {"id": i, "type": "NEED", "statement": st, "inference_basis": basis, "confidence": conf,
         "falsifier": fals, "subject": subject, "origin": origin}
    return d
def RQ(i, st, kind, strength, acc):
    return {"id": i, "type": "REQ", "statement": st, "kind": kind, "strength": strength, "acceptance": acc}
def AS(i, st, basis, risk, impact):
    return {"id": i, "type": "ASSUME", "statement": st, "basis": basis, "risk": risk, "invalid_impact": impact}
def EXT(i, st, cite, authority):
    return {"id": i, "type": "EXT", "statement": st, "citation": cite, "authority": authority, "non_negotiable": True}
def DR(i, kind, metric, target, w, src, method, verifiable=True, proxy=""):
    return {"id": i, "type": "DRIVER", "kind": kind, "metric": metric, "target": target, "weight": w,
            "source_ref": src, "measurement": {"method": method, "verifiable": verifiable, "proxy": proxy}}
def CH(i, q, opts, stage, default, chosen, rec, decider, beneficiary, proxy_note="", snap="sha256:00000000"):
    return {"id": i, "type": "CHOICE", "question": q, "options": opts, "deadline_stage": stage,
            "default_if_silent": default, "status": "user_chosen", "chosen": chosen,
            "recommendation": rec, "decider": decider, "beneficiary": beneficiary,
            "proxy_note": proxy_note, "info_snapshot_hash": snap}
def OPT(i, inst, style, dec, mech, costs):
    return {"id": i, "type": "OPTION", "instance": inst, "style": style, "decomposition": dec,
            "mechanisms": mech, "costs": costs}
def EL(i, name, kind, resp, reqs, prov=None):
    d = {"id": i, "type": "ELEM", "name": name, "kind": kind, "responsibility": resp, "source_reqs": reqs}
    if prov: d["provenance"] = prov
    return d
def MS(i, deliv, dep, reqs, exit_):
    return {"id": i, "type": "MS", "deliverable": deliv, "depends_on": dep, "verifies_reqs": reqs, "exit_criteria": exit_}
def SCN(i, trig, steps, drv):
    return {"id": i, "type": "SCENARIO", "trigger": trig, "steps": steps, "drivers_covered": drv}
def assess(matrix, drivers):
    return [{"from": d, "to": o, "type": "assesses", "impact": v}
            for o, row in matrix.items() for d, v in zip(drivers, row)]
