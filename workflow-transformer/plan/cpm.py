#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""关键路径（CPM）。计划侧唯一必须自证正确的算法。

cpm(effort, deps) -> {"duration": float, "path": [ids], "es": {}, "ef": {}}
"""


def _topo(ids, deps):
    indeg = {i: 0 for i in ids}
    succ = {i: [] for i in ids}
    for i in ids:
        for d in deps.get(i, []):
            if d not in indeg:
                raise ValueError("依赖指向未知任务: %s -> %s" % (i, d))
            indeg[i] += 1
            succ[d].append(i)
    q = [i for i in ids if indeg[i] == 0]
    order = []
    while q:
        n = q.pop(0)
        order.append(n)
        for s in succ[n]:
            indeg[s] -= 1
            if indeg[s] == 0:
                q.append(s)
    if len(order) != len(ids):
        raise ValueError("依赖成环，无法排序")
    return order


def cpm(effort, deps):
    ids = list(effort)
    order = _topo(ids, deps)
    es, ef = {}, {}
    for i in order:
        es[i] = max([ef[d] for d in deps.get(i, [])], default=0.0)
        ef[i] = es[i] + float(effort[i])
    duration = max(ef.values()) if ef else 0.0
    # 回溯关键路径：从最晚结束者出发，每次选前驱中结束最晚的
    cur = max(ids, key=lambda x: (ef[x], -ids.index(x)))
    path = [cur]
    while deps.get(cur):
        cur = max(deps[cur], key=lambda d: ef[d])
        path.append(cur)
    path.reverse()
    return {"duration": round(duration, 4), "path": path, "es": es, "ef": ef}
