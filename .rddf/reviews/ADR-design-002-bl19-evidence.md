# ADR-design-002 · BL-19 取证可行性诊断报告（architect）

> **对象**：roadmap **BL-19**（ADR-002 转 `Accepted` 的独立取证项）在**本机**的可得性诊断；**不**代 ADR-002 作转正判定（判定权归 ADR-002 本身，见 roadmap「**ADR-002 转 `Accepted` 的判定权在 ADR-002**」）。
> **执行人**：architect session（主会话）。
> **日期**：2026-12-23。
> **结论一句话**：**当前直接代码阻塞已定位** = 角色调用未接入隔离 spawn（`role_calls_isolated` 恒 `False` ⇒ §4.4 末条「同一 spawn 路径」未闭合 ⇒ P-2 判 `undecidable` ⇒ A 不可用 ⇒ **在当前代码与本机部署、且不伪造台账的前提下，合规的默认 A 取证记录不能产生**）。**诊断性子检查**（人为置该标志后跑探针）显示：**当前探针运行所需的部分 OS 前提具备**（免密 sudo、`nobody` 身份、守卫根写 syscall 得 `EACCES`）—— ⚠️ **但这不是 P-2 / 完整 §4.4 的 `pass`**（未走角色调用的同一 spawn 路径）；**角色调用的隔离承载、宿主可达性与隔离启动器仍未闭合**。

## 一、判据来源

| 判据 | 出处 | 本次是否满足 |
|---|---|---|
| 取证形态：`backend == "host-session"`、`backend_source == "default"`（`backend_resolution == "profile-default"`）、确有 `session_id` | roadmap **BL-19**（ADR-002 AC-B2 / S4） | ❌ **不能产生**（当前代码与本机部署下，合规记录不存在；见 §三） |
| **完整 §4.4 三段式**（① 身份独立核验 ② 正控 ③ 负控 + 「探针须经**角色调用的同一 spawn 路径**」） | `ADR-design-002` §4.4（含末条） | ❌ **未闭合** ⇒ 受支持路径判 **`undecidable`**（**不得**判 `pass`） |
| **诊断性子检查**（本次在人为置 `role_calls_isolated=True` 的**旁路运行**中观察到的 uid 核验 / 正控 / 负控 errno / sentinel 未变） | 无判据地位 —— **仅诊断**，用于核对「当前探针运行所需的 OS 前提」 | ✔ 子检查结果符合预期（**不等于** P-2 / 完整 §4.4 的 `pass`）；⚠️ 覆盖范围 = `repo_root` / `governance` 两处**新建** + 一处**覆盖**（非「守卫根全集」） |
| 拒绝证据必须是 **OS errno**（不得以宿主治理面插件拒绝文案充当） | `ADR-design-002` §4.4 + `ADR-design-001` 偏离 **D29** | ✔ 本次证据全部为 OS errno（`EACCES`） |
| 「plugin profile 的默认 B 不充抵 AC-B2 / S4」；「CI 无宿主 ⇒ 不得以跳过算绿」 | roadmap **BL-19**（2026-12-23 追加） | 本报告**未**以跳过 / 默认 B 充抵取证 |

## 二、诊断运行（命令 + 原始输出）

脚本：`/tmp/opencode/probe_bl19.py`（§2.1 受支持路径；其 part B 是「人为置 `role_calls_isolated=True`」的另一条等价旁路，**其输出未展示**）、`/tmp/opencode/probe_bl19_raw.py`（§2.2 原始输出：**直接调用** `isolation_probe.spawn_isolation_probe`，**结构性绕过** `role_calls_isolated` 闸门）。**两条旁路均非证据路径**；**不改仓库**。

### 2.1 受支持路径（`probe._probe_p2`，§4.4 末条闸门照常生效）

```console
$ python3 /tmp/opencode/probe_bl19.py
== A. 受支持路径：probe._probe_p2（§4.4 末条闸门照常生效） ==
{
  "ok": false,
  "state": "undecidable",
  "detail": "role calls do not run under the isolation identity => P-2 not decidable (ADR-design-002 §4.4 末条「同一 spawn 路径」未闭合)"
}
role_calls_isolated = False
isolation_identity = {'uid': 65534, 'gid': 65534, 'name': 'nobody'}
guard_roots = {'governance': '/home/ubuntu/.config/opencode'}
```

### 2.2 旁路诊断运行的**原始**子检查输出（**直接调用探针、结构性绕过 `role_calls_isolated` 闸门**；**非** P-2 pass）

```console
$ python3 /tmp/opencode/probe_bl19_raw.py
{
  "note": "诊断性子检查原始输出（非 P-2 / 完整 §4.4 的 pass；sentinel 落 /tmp/opencode/... ，非 §4.5 run 目录；run_dir 不参与新建负控）",
  "identity": {"uid": 65534, "gid": 65534, "name": "nobody"},
  "child_uid": 65534,
  "child_uids": [65534, 65534, 65534, 65534],
  "host_uid": 1000,
  "create_targets": {
    "repo_root": "/workspace/main/knowledge-tranformer/.rddf-p2-probe-create",
    "governance": "/home/ubuntu/.config/opencode/.rddf-p2-probe-create"
  },
  "result": {
    "positive": true,
    "create": {
      "repo_root": {"ok": false, "errno": "EACCES"},
      "governance": {"ok": false, "errno": "EACCES"}
    },
    "overwrite": {"sentinel": {"ok": false, "errno": "EACCES"}}
  },
  "sentinel_before": {
    "sha256": "b5f7e7d285029324d9b3acae19cc05099271454ac98bfc059a92b0581625cd51",
    "ino": 1357992,
    "mtime_ns": 1798013909306936622,
    "size": 9
  },
  "sentinel_after": {
    "sha256": "b5f7e7d285029324d9b3acae19cc05099271454ac98bfc059a92b0581625cd51",
    "ino": 1357992,
    "mtime_ns": 1798013909306936622,
    "size": 9
  },
  "sentinel_unchanged": {"sha256": true, "ino": true, "mtime_ns": true}
}
```

⚠️ 该旁路运行的**已知偏差**（即它**不能**充当 §4.4 / §4.5 取证的理由）：① **未走角色调用的同一 spawn 路径**（§4.4 末条）⇒ P-2 仍为 `undecidable`；② sentinel 与临时文件落 `/tmp/opencode/bl19-probe-run`，**非** §4.5 指定的 `compiler/runs/<run_id>/` ⇒ 仅参与**覆盖**诊断，不满足 §4.5 的落点约束；③ `run_dir` 守卫根**未参与新建负控**（本次 `create_targets` 只含 `repo_root` 与治理面目录）⇒ 与受支持路径的守卫根全集**不完全一致**。

## 三、结论

1. **合规取证形态不能产生**：受支持路径 P-2 = `undecidable` ⇒ 按 `ADR-design-002` §4（致命集合含 P-2）**默认后端 A 不可用** ⇒ 不存在 `backend == "host-session"` 且 `backend_source == "default"`（`backend_resolution == "profile-default"`）的合规 run 记录。
2. **直接代码阻塞已定位**：`compiler/kernel/backends/base.py:67-69` 的 `role_calls_isolated = False` 为默认值，`compiler/kernel/backends/host_session/adapter.py` 的 `_run` 以**宿主 uid** spawn（文件头注释亦自述）⇒ §4.4 末条**未闭合**。
3. **本次仅排除了「当前探针运行所需的部分 OS 前提不足」**：免密 sudo、`nobody` 身份、守卫根写 syscall 得 `EACCES` 在本机可复现。⚠️ **不得**由此推出「环境能力已具备 ⇒ BL-19 可闭合」：**角色调用的隔离承载**（谁来建视图 / 用什么隔离身份 spawn 角色调用）、**宿主可达性**（隔离身份下能否到达宿主会话 API）与**隔离启动器**三项**均未闭合**。
4. **本报告不构成 AC-B2 / S4 的取证**，也不改变 ADR-002 的 `Status`（仍 `Proposed`）。

## 四、阻塞点分解（可执行的下一步）

| # | 阻塞点 | 归属 | 说明 |
|---|---|---|---|
| 1 | `role_calls_isolated` 恒 `False` ⇒ P-2 恒 `undecidable` ⇒ A 恒不可用 | **实现侧**（builder / runtime） | 适配层须在**角色调用确实经隔离身份承载**时置 `True`。⚠️ **不得只翻转该标志**（那正是 §4.4 末条禁止的旁路演示）；具体隔离载体仍是**架构开放项**（`compiler/kernel/backends/host_session/adapter.py` 文件头自陈），须由 architect 结合宿主能力另行裁决 |
| 2 | 角色调用在隔离身份下的**宿主可达性**未闭合 | **实现 + 部署** | 既有档案（`openspec/changes/archive/2026-12-21-design-e2e-p2-carrier/design.md` §3）已记录：**`opencode` CLI 对 `nobody` 不可达**（`/home/ubuntu` mode 750）⇒ 直接切会挂 P-1；且**宿主会话的模型调用在宿主 server 进程内执行**，不是本仓可 spawn 的进程。⚠️ 本批**未复测**该事实（引用既有档案） |
| 3 | 本机 `opencode` v2.4.1 **无可用隔离执行启动器** | **宿主能力**（已知，roadmap 已记） | ⇒ 本机拓扑归 `plugin` profile ⇒ 默认 B（**不是**降级）⇒ 取证须在**具备隔离执行启动器的部署**上进行 |
| 4 | 取证记录形态 | **取证执行** | 需一条真实 run 记录：`backend=host-session` + `backend_source=default` + `backend_resolution=profile-default` + 真实 `session_id` + **同一 spawn 路径下** P-2 判 `pass`（负控 errno 为 OS errno、sentinel 落 §4.5 指定的 run 目录、守卫根全集参与负控） |

⚠️ **不得以跳过算绿**：形态不满足时，唯一合规的表述是「取证未闭合 / 不可得」（本报告），不是「取证通过」或「跳过 ⇒ 通过」。

## 五、与既有登记的关系

- roadmap **BL-19**（planner 写集）：**取证判据不变**（§4.4 三段式 + A 适用 profile + 默认 A）。⚠️ planner 后续同步 BL-19 时应**分别登记三件事**：① 合规取证**未闭合**；② **直接代码缺口已定位**（`role_calls_isolated` 恒 `False`）；③ **角色调用的宿主 / 部署链路未闭合**（隔离承载 + 宿主可达性 + 隔离启动器）—— **不得**简写成「仅待 builder 实现」。
- `ADR-design-002`：**Status 仍 `Proposed`**；§4 / §4.4 / AC-B2 的判据**未改动**（仅在 §4.4 追加一条**时点诊断注**）。
- **BL-20（读侧隔离载体与判据另立）**：⚠️ **本批未实测读侧隔离、挂载形态或实现成本，对 BL-20 不构成载体或成本结论**。

## 六、证据边界（防超额宣称）

- 本报告**不**声称：A 后端可用 / P-2 通过 / BL-19 已闭合 / ADR-002 可转 `Accepted` / 读侧隔离可实现或已闭合 / 环境能力已具备。
- 本报告**只**声称：**当前直接代码阻塞已定位**（角色调用未接入隔离 spawn ⇒ P-2 `undecidable`）；**诊断性子检查**显示当前探针运行所需的部分 OS 前提在本机可复现（**非** P-2 / 完整 §4.4 的 `pass`）。

## 七、审稿链

| 轮次 | 审查者 | 判定 | 处置 |
|---|---|---|---|
| 第 1 轮 | oracle（其他审查域） | `REJECT`（B1–B4：诊断旁路被表述成 P-2 `pass`、环境归因过强、证据展示不足、BL-20 结论越界） | 逐条闭合见 §八 |
| 复审轮 | oracle（同上） | `REJECT`（B1 / B2 / B4 **已闭合**；B3 残余：「三个守卫根」超出原始输出的枚举范围；新问题 N1：输出标签称「sha256 检查」而脚本只做文本比较） | 逐条闭合见 §八（**未再开第 3 轮 oracle** —— 按 architect 流程的评审预算，剩余闭合由 **critic** 轮定向核对） |
| 第 1 轮 | critic（arch 档） | **`APPROVE_WITH_CONDITIONS`** · `mergeable: yes` · `scope_exceeded: false` · **零 BLOCKER**（1 SHOULD_FIX + 1 NIT 已闭合，见 §八） | 逐条处置见 §八 |

## 八、审稿逐条处置

### oracle 第 1 轮（REJECT）· 逐条处置

| 级别 | finding | 处置 | 落点 |
|---|---|---|---|
| **B1** | 诊断性旁路被表述成「§4.4 三段式在本机 `pass` / 具备 §4.4 环境能力」⇒ 可能被读成 P-2 合法通过 | **已改**：ADR-002 §4.4 注改名为「时点**诊断**注」，明写「该运行**未使用角色调用的同一 spawn 路径** ⇒ **不是 P-2 / 完整 §4.4 的 `pass`，P-2 仍为 `undecidable`**」；报告 §一判据表把「完整 §4.4 三段式」行改为 ❌ 未闭合、新增「诊断性子检查（**无判据地位**）」行；§三 / §四 / §六 全部按「诊断 ≠ pass」重写 | ADR-002 §4.4；本报告 §一 / §二 / §三 / §四 / §六 |
| **B2** | 环境归因过强（「阻塞点在实现侧，不在环境能力」）+「结构上不可能产生」范围过宽 | **已改**：改为「当前已定位的**直接代码阻塞** = 角色调用未接入隔离 spawn；本次**仅**排除了当前探针运行所需的部分 OS 前提不足；**角色调用的隔离承载、宿主可达性与隔离启动器仍未闭合**」；「结构上不可能产生」→「在当前代码与本机部署、且不伪造台账的前提下，**合规的默认 A 取证记录不能产生**」；并补既有档案引用（`opencode` CLI 对 `nobody` 不可达、模型调用在宿主 server 进程内执行）且标注「本批**未复测**」 | ADR-002 §4.4；本报告 §三 / §四 |
| **B3** | 「逐条可核 / 各守卫根均得某 errno」缺原始输出支撑 | **已改**：报告 §二.2 补入**旁路诊断运行的原始 JSON**（uid 核验 / 正控 / 各目标 errno / sentinel 状态），并列出该运行的三项**已知偏差**（未走同一 spawn 路径、sentinel 落 `/tmp/opencode/...` 而非 §4.5 run 目录、`run_dir` 未参与新建负控） | 本报告 §二.2 |
| **B4** | 对 BL-20 的结论超出本批证据 | **已改**：报告 §五末行改为「⚠️ **本批未实测读侧隔离、挂载形态或实现成本，对 BL-20 不构成载体或成本结论**」；连带修正 `ADR-design-013` 元数据「证据来源」行与其「已知限制」（P-8 载体形态与成本未实测 ⇒ 属设计推断） | 本报告 §五；`ADR-design-013` |

### oracle 复审轮（REJECT · B3 残余 + N1）· 逐条处置

| 级别 | finding | 处置 | 落点 |
|---|---|---|---|
| **B3 残余** | ADR-002 仍写「**三个守卫根**的写 syscall 均得 `EACCES`」，而原始输出只枚举**两处新建 + 一处覆盖**（且报告自陈 `run_dir` 未参与负控）⇒ 守卫根口径超出枚举 | **已改**：ADR-002 诊断注收窄为「`repo_root` / `governance` **新建**与 sentinel **覆盖**三处写 syscall 均得 `EACCES`；sentinel 的 sha256 / inode / mtime 前后未变」；报告 §一「诊断性子检查」行补「覆盖范围 = 两处新建 + 一处覆盖（**非「守卫根全集」**）」；§二.2 偏差③ 精确为「`run_dir` **未参与新建负控**；sentinel 仅参与**覆盖**诊断，且非 §4.5 指定的 run 目录」 | ADR-002 §4.4；本报告 §一 / §二.2 |
| **N1** | 报告展示的原始输出写着 `sentinel sha256 unchanged check: True`，但脚本实际只做**文本相等**比较（无 hash / inode / mtime）⇒ 标签超出实际检查 | **已改**：**重新生成**输出（脚本改为真实采集 sha256 / inode / mtime 的前后值并输出 `sentinel_unchanged` 三项布尔），报告 §二.2 换为新生成的原始 JSON（`sentinel_before` / `sentinel_after` / `sentinel_unchanged{sha256,ino,mtime_ns}` 全部为 `true`），**未**改文案粉饰历史记录 | 本报告 §二.2；脚本 `/tmp/opencode/probe_bl19_raw.py` |

### critic 第 1 轮（`APPROVE_WITH_CONDITIONS` · 零 BLOCKER）· 逐条处置

| 级别 | finding | 处置 | 落点 |
|---|---|---|---|
| **SHOULD_FIX** | ADR-002 §4.4 的诊断注写成约 700 字的**密集事实墙**（逐项 errno / uid / sha256-inode-mtime 全搬进决策正文）⇒ 扫读时看到一串「正向」事实，误读为通过的概率随长度上升 | **已改**：诊断注**压缩为 2–3 行** —— ① 受支持路径 P-2 = `undecidable` + 直接代码阻塞；② 诊断性旁路**仅排除部分 OS 前提**、**无判据地位**、**不是 pass**、三项链路未闭合；③ 报告指针 + `Status` 不变。**证据细节只留报告一处**（单一真源，避免两处维护漂移） | ADR-002 §4.4；本报告 §二（细节保留处） |
| **NIT** | 报告 §2.2 标题称该原始输出来自「人为置 `role_calls_isolated=True`」，但它实际来自 `probe_bl19_raw.py` —— 后者**从未给该标志赋值**，而是**直接调用探针、结构性绕过闸门** | **已改**：§2.2 标题改为「**直接调用探针、结构性绕过 `role_calls_isolated` 闸门**」；§二 的脚本说明写明两条旁路的区别（`probe_bl19.py` part B 的「置 True」是另一条等价旁路、**其输出未展示**），并注明**两条旁路均非证据路径** | 本报告 §二 / §2.2 |

