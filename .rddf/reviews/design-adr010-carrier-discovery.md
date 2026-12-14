# design-adr010-carrier · 实施期发现：投影器跨进程字节不确定 ⇒ 关闭提交的内容判据无法认证

> 记录人：builder（change `design-adr010-carrier` 实施会话）
> 日期：2026-12-14（发现当日；同日用户裁决「就地修复」并落地，见 §四）
> 落点依据：`prompts/build.md`「实施阶段的新发现」——本条曾属 **需用户决策** 类（`blocked`），
> 且本 change 未走 rdd-workflow 的 planner 阶段（`.rddf/improvements/design-adr010-carrier.md`
> 不存在 ⇒ `rddf feedback add` 报 `Improvement file not found`）⇒ 按**无 rdd-workflow 的兜底落点**
> 写入本文件 + 响应正文。**状态：已闭合**（§四）。

## 一、结论（先说是什么）

**投影器 `project.py` 的产物在两个独立进程之间不是逐字节一致的** ⇒
**ADR-011 AC8 第 1 条**（关闭提交的内容判据：固定注入串下重跑投影，已提交产物必须**逐字节相等**）
在 `sample` 与 `case2` 两张图上**不可能成立** ⇒ `compiler/tests/test_landing_order.py::DeliveryFreshnessTest::test_closing_commit_content_matches_reprojection`
**红且不稳定**（实测 6 次跑 **5 红 1 绿**）。

根因：**集合（`set`）的迭代顺序泄漏进了产物字节**。

```python
# workflow-transformer/design/project.py:278-280
hard = {d["id"] for d in drivers if d["kind"] == "constraint"}
breakers = [{"option": o["id"], "driver": d}
            for o in opt_nodes for d in hard if matrix[o["id"]][d] == "violated"]
```

`hard` 是 `set` ⇒ 迭代顺序随进程的 `PYTHONHASHSEED` 变化 ⇒ `deal_breakers` 的**元素顺序**变
⇒ `h(decision-matrix)` 变 ⇒ 其下游 4 份产物的 `inputs[].hash` 全部变。

## 二、证据（可复现）

| 判据 | 命令 | 结果 |
|---|---|---|
| 跨进程不可复现 | 同一图、两次独立子进程投影后 `diff -r` | `sample` / `case2` 的 `decision-matrix.json` 的 `deal_breakers` 顺序不同（D-005/D-007 互换），下游 4 份产物哈希随之不同 |
| 归因到 `PYTHONHASHSEED` | 两次投影加 `PYTHONHASHSEED=0` | 五张图**全部**逐字节一致 |
| 只影响「同一候选违反 ≥2 条硬约束」的图 | 逐图数 `deal_breakers` | `sample`（O-003 违反 D-002/D-003）、`case2`（O-003 违反 D-005/D-007）不确定；`case` / `case3` / `case4` 每候选至多 1 条 ⇒ 稳定 |
| 判据红 | `python3 -m unittest compiler.tests.test_landing_order.DeliveryFreshnessTest.test_closing_commit_content_matches_reprojection`（连跑 6 次） | **5 红 1 绿** |
| 一行修复可解 | 临时树内把 `for d in hard` 改为 `for d in sorted(hard)` | 三次独立子进程投影**逐字节一致**；五张图的 artifacts 重生成后再跑**逐字节一致**；`design/tests` 仍 **88 全绿** |

## 三、为什么它现在才暴露

`deal_breakers` 的顺序问题**一直存在**（既有代码缺陷），但**载体落地前投影按设计 fail-closed**
（ADR-003 §2）⇒ `projected_delivery_bytes()` 的 `produced == False` ⇒
`DeliveryFreshnessTest` 走 `skipTest` 分支 ⇒ **该判据从未被真正执行过**。
change `design-adr010-carrier` 物化载体后投影恢复成功 ⇒ 判据从 `skip` 转**硬绑定** ⇒ 缺陷显形。

同一条要求在 **ADR-011 AC4(b)** 里也已写死，且当时被标注为「**被 ADR-design-010 阻塞**」：

> 载体落地后，终态 `project()` 以**子进程连续两次**投影同一合法图 ⇒ 逐字节一致。

⇒ 载体落地 = 这条 AC 被激活 = **它当前不满足**。

## 四、裁决与处置（2026-12-14 用户裁决：**就地修复**）

用户在两条候选路径中选定 **A（就地修复）**：

| 路径 | 结论 | 说明 |
|---|---|---|
| **A. 就地修复** | ✅ **已采纳并落地** | 在 change 0 的提交**之前**插入独立提交 `abadd36`：`project.py` 的 `for d in hard` → `for d in sorted(hard)`（**一行**，不动语义：breakers 是集合语义，顺序无语义）⇒ 交付包与关闭提交重生成（`09f3f40`） |
| B. 登记为独立 change | 未采纳 | 用户已有决策，本条不再作为待办 |

**落地后的状态**：`compiler/tests` 87 项**连跑 6 次全绿**（修复前 6 跑 5 红 1 绿）⇒ 内容判据
从「不稳定红」转为**确定性绿**；`ADR-011 AC4(b)` 恢复满足。

**代价与影响面**（据实记录，供追溯）：

- 本次交付**动了产品代码**（`project.py` 一行）⇒ 偏离 change 0 的「数据侧」范围；
  该行是**修复**而非**新决策**（恢复已签批 ADR-011 AC4(b) 的要求，不改任何 ADR 决策）；
- 该提交**不能**落在 change 0 窗口内（窗口路径集须恰等于 `FROZEN_0`，不含 `project.py`）
  ⇒ 已安排在夹具提交**之前**；
- 修复改变了 DM 的 `deal_breakers` 元素顺序 ⇒ 交付包字节随之变化 ⇒ 关闭提交重新生成；
- **未**新增 openspec change（归 planner；如需独立立项，此记录可作为素材）。

## 五、当前仓的状态（修复落地后）

| 提交 | 内容 | 位置 |
|---|---|---|
| `abadd36` | `project.py` 确定性修复（一行） | change 0 窗口**之前** |
| `3354e9d` | 测试侧翻转（`test_regression.py` / `test_projection.py` / change A 提案注记） | change 0 窗口**之外**（窗口路径集相等语义不含测试文件） |
| `c4fe6d2` | **change 0 落地**：五份夹具 + 2 份 plan 级联 + `SHA256SUMS`（路径集**恰等于** `FROZEN_0`） | **change 0 窗口 = 本提交** |
| `09f3f40` | **关闭提交**：60 份交付包（内容由固定注入串投影产生） | 窗口**关闭** |
| 本文件 | 发现记录 + 裁决留痕 | 窗口之外 |

其余判据：`design/tests` 88 全绿、`plan/tests` 21 全绿、`exec/tests` 16 全绿、
`sha256sum -c` 6/6、沙箱全系统回归全绿、`compiler/tests` 87 项连跑 6 次全绿。

## 六、路由（已闭合）

用户已裁决 ⇒ 本条**不再阻塞** change 0：修复与关闭提交均已落地，机器判据全绿。
若后续要把它拆成独立 change（归 planner 立项），本文件可作为素材。

