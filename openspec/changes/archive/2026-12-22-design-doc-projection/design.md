# design-doc-projection · design

> 配套：`openspec/changes/design-doc-projection/{proposal,tasks}.md` · `.rddf/plans/design-doc-projection.md`
> 依据：`.rddf/improvements/design-doc-projection.md`（D1–D7 固定输入 + AC1–AC9 + metis 复审处置）
> 本文件是 **D 表的实施形态落点**（细化，不改 D）；D 与本文件冲突时以 D 为准。

## 范围与固定输入

按 improvement 的「固定输入（D 决策）」执行，逐项落点：

| # | 决策 | 本文件落点 |
|---|---|---|
| **D1** | 投影器形态与入口 | §1 公共 API、§7 CLI；默认 `--check-drift`（只读）；`--write`/`--check-drift` 互斥；库层多图入口 `plan_documents(inputs, ...)` |
| **D2** | 落点 / 编号 / 禁令 | §2 落点解析（`output_root` / `project_key` / `category` / `nnn` / 禁写目录 / 路径预检） |
| **D3** | 交付集（A9 + 过 G2） | §4 交付集过滤（`--events` / `--g2-passed`；未给 ⇒ `MISSING_G2_EVIDENCE`） |
| **D4** | 输入、预测校验与内容 | §3 投影前校验（`GRAPH_INVALID` / `ARTIFACTS_MISSING` / `ARTIFACTS_STALE`）；§5 文档内容模板 |
| **D5** | 文档头与正文模板 | §5 frontmatter + 正文最小段契约 |
| **D6** | 漂移检测与写模式 | §6 漂移检测（只读，逐字节）与写模式（staging + 原子移入） |
| **D7** | 错误 / 退出码 / 守卫 | §7 错误契约与退出码；§8 守卫与回归 |

**不得改**（D7）：`compiler/kernel/**`、`compiler/domains/**`、`graph.schema.json`、五份主夹具、`compiler/fixtures/SHA256SUMS`、`docs/adr/**`、`docs/architecture/**`、`compiler/runs/**` 落点、`check_e2e.py` / S7 发布门。

## 模块边界

| 文件 | 职责（改动） |
|---|---|
| `workflow-transformer/design/doc_projection.py`（**新建**） | 全部实现：落点解析 → 投影前校验 → 交付集过滤 → 文档渲染 → 漂移检测 / 写模式 → CLI。**唯一**新增生产模块 |
| `workflow-transformer/design/tests/test_doc_projection.py`（**新建**） | 正例 + 反例 + 交付集 + 冲突 + 漂移 + 安全预检 + 确定性 + 守卫交互 |
| `workflow-transformer/design/project.py` | **不改**（只被 import：`project.h` / `project.canon` / `project.ProjectionError`） |
| `workflow-transformer/design/validate.py` | **不改**（只被 import：`validate.validate`） |
| `workflow-transformer/design/check_artifacts.py` | **不改**（PROJ_FILES 冻结，见 §9 实施期说明） |
| `workflow-transformer/design/gate_predicates.py` / `snapshot.py` | **不改**（只被 import：`snapshot.parse_events_truncated`） |

⇒ 生产改动**只新增 2 个文件**，既有模块零改动。

## 接口契约

### 1. 公共 API（`doc_projection`）

```python
# 复用既有类型，不新造错误信封
from project import ProjectionError          # {code, affected} → .to_dict()

def plan_documents(inputs, *, output_root=None, category="design",
                   g2_passed=None, events=None, repo_root=None) -> dict:
    """inputs: list[GraphInput]
       GraphInput = {"graph": dict, "artifacts_dir": str|Path}
       返回 {"documents": [Document...], "expected_paths": [str...]}
       Document = {"path": str(相对 repo_root), "abs_path": str, "kind": "architecture"|"adr",
                   "adr_id": str|None, "content": str, "identity": {...}}
    只做「计划」：不写盘、不删盘。
    """

def project_documents(inputs, *, output_root=None, category="design",
                      g2_passed=None, events=None, repo_root=None) -> list[str]:
    """写模式：全量预检 → staging 写全 → os.replace 原子移入。返回写入的相对路径列表。"""

def check_drift(inputs, *, output_root=None, category="design",
                g2_passed=None, events=None, repo_root=None) -> dict:
    """只读漂移检测。返回 {"drift": bool, "missing": [...], "extra": [...], "modified": [...]}"""
```

- 三函数**共用同一条内部管线**（`_prepare(inputs, ...)` → `_render(...)`）：校验 / 交付集 / 渲染只实现一次，漂移与写模式消费同一批 `Document` ⇒ 幂等与「写后零漂移」由构造保证，不靠事后对齐。
- `inputs` 支持 **N ≥ 1** 张图；**批内**与**盘上**的冲突都在写盘前一次性检出（D1 / AC4）。

### 2. 落点解析

**`output_root`**
- 默认 `docs/generated/`；相对**仓库根**解析。仓库根 = `git rev-parse --show-toplevel`，失败 ⇒ `cwd`（`project.py` 同款口径）。
- `--output-root` 给绝对路径 ⇒ 按绝对路径；给相对路径 ⇒ 相对仓库根。
- `output_root` 允许指向仓库外（临时根）—— 测试与跨机用法需要；**禁写目录**判定只针对**仓库内**的治理目录（§ 禁写目录）。

**`project_key`**
- `slug` 规则（定死）：
  1. `project` 为空或仅空白 ⇒ `MISSING_PROJECT`；
  2. `project` 含换行 / 控制字符 ⇒ `INVALID_PROJECT`；
  3. `slug0` = `project.lower()` 按「非 `[a-z0-9]` 字符」切段 → 丢弃空段 → 用 `-` 连接；
  4. `slug0` 为空 ⇒ `slug = project` 原文；此时原文若含 `/`、`\` 或整体为 `.` / `..` ⇒ `INVALID_PROJECT`；
  5. `project_key = f"{slug}-{sha256(project.encode('utf-8')).hexdigest()[:8]}"`。
- 哈希输入 = `project` 的**原始 UTF-8 字节**，**不做 Unicode 规范化**（NFC/NFD 不归一）。
- 例：`"My Note App"` ⇒ `slug0="my-note-app"` ⇒ `my-note-app-<hash8>`；`"个人离线笔记工具"` ⇒ `slug0=""` ⇒ `slug="个人离线笔记工具"` ⇒ `个人离线笔记工具-<hash8>`。
- **口径说明**（对齐 ADR-design-007 §4）：ADR 原文「ASCII 字母数字小写段」的实现口径定为「**先小写、再取 `[a-z0-9]` 连续段**」—— 该口径满足 ADR AC2 要求的「**归一后 slug 相同但原始字符串不同**」（两项目 slug 归一后相同 ⇒ 靠哈希段区分 ⇒ `project_key` 不同）。
- `project_key` 是**单一路径段**（ADR §3：禁 `/`、`..`、控制字符）：`slug` 只由 `[a-z0-9]` 与 `-` 构成（fallback 分支已在 §2 步骤 4 拒绝含 `/`、`\`、`.`、`..` 的原文）⇒ 天然满足。
- `project_key` **不得取保留名** `adr` / `architecture`（ADR §4）：`project_key` 恒含 `-<hash8>` ⇒ 永不等于保留名 ⇒ 该约束**自动满足**（实现仍显式断言，不靠推断）。

**`category`**
- 默认 `design`；须匹配 `^[a-z][a-z0-9_-]*$`；保留名 `adr` / `architecture` 禁用 ⇒ 否则 `INVALID_CATEGORY`。

**`<nnn>` 与 ADR id**
- 取自 **`adr` artifact 的 `adrs[]` 条目的 `id` 字段**（该字段逐字来自图内 `ADR.id`）。
- 必须匹配 `^ADR-[0-9]{3}$` ⇒ 否则 `INVALID_ADR_ID`（`ADR-000` / `ADR-1000` / `adr-001` / `ADR-1` 均拒）。
- `<nnn>` = `ADR.id` 的 3 位数字，逐字使用（`ADR-007` ⇒ `007`，不重编号、不去前导零）。

**最终目标路径**

```
<output_root>/<project_key>/<category>/architecture.md
<output_root>/<project_key>/<category>/adr/ADR-<category>-<nnn>.md
```

**禁写目录（`OUTPUT_PATH_FORBIDDEN`）** —— 仓库内：`docs/adr/`、`docs/architecture/`、`workflow-transformer/`（含各自子路径）。判定在**最终解析目标路径**上做（`Path.resolve()` 后比较）：

| 情形 | 判定 |
|---|---|
| 目标 resolve 后位于 `<repo_root>/docs/adr` 之下 | 拒 |
| 目标 resolve 后位于 `<repo_root>/docs/architecture` 之下 | 拒 |
| 目标 resolve 后位于 `<repo_root>/workflow-transformer` 之下 | 拒 |
| 目标经 `..` 逃出 `<output_root>/<project_key>/<category>/` | 拒 |
| `output_root` 本身是指向上述目录的符号链接 | 拒（resolve 后命中） |
| 目标路径的任一父目录是符号链接且 resolve 后命中禁写目录 | 拒 |

**禁写判定只作用于最终目标路径**；`output_root` 落在 `docs/`（但非 `docs/adr` / `docs/architecture`）**允许**（默认 `docs/generated/` 即在此）。

**旧布局一并禁写**（ADR §2）：`design/<req-id>/doc|adr` 位于 `workflow-transformer/` 之下 ⇒ 已被上表 `workflow-transformer` 条目覆盖（无需单列）。

**`output_root` 本身是符号链接**（如指向 `docs/adr`）⇒ `output_root` 与最终目标路径**都**做 `resolve()` ⇒ 命中治理目录 ⇒ 拒（ADR AC1 反例）。

### 3. 投影前校验（fail-closed，零写出）

顺序固定，**任一失败即整体中止，零文件写出**：

1. **图校验** ⇒ `GRAPH_INVALID`
   - 调用 `validate.validate(path)`（既有全量入口，I0–I11 + GATE 前检查）；`Report` 中存在 `FAIL` ⇒ `GRAPH_INVALID`。
   - ⚠ `validate.validate` 的入参是**文件路径**，而库层入口收**内存图** ⇒ 实现层把内存图写入**临时文件**再调用（见 §9 实施期说明），**不复制 I0–I11 判定**。
2. **artifacts 目录** ⇒ `ARTIFACTS_MISSING`
   - `<artifacts_dir>` 不存在，或缺 `arch-doc.json` / `adr.json` ⇒ `ARTIFACTS_MISSING`。
3. **artifacts 一致性** ⇒ `ARTIFACTS_STALE`
   - `arch-doc.json` 的 `validation.graph_hash == project.h(graph)`（**哈希真源 = `project.h`**，不另造 sha256 实现）；
   - `adr.json` 的 `inputs[0].hash == project.h(decision-matrix artifact)`（`decision-matrix.json` 存在时）；
   - `arch-doc.json` 的 `inputs[0].hash == project.h(adr artifact)`（有 `design` artifact 时改为 `project.h(design artifact)`）；
   - 任一不符 ⇒ `ARTIFACTS_STALE`。
   - ⚠ **一致性的判据集合仅限本表三项**（D4 明列口径）；完整往返一致性仍由既有 `check_artifacts.py` CLI 负责，两者共用 `project.h` 同一哈希真源。

### 4. 交付集过滤（`status != proposed` ∩ 过 G2）

- **过 G2 证据**（二者互斥，同给 ⇒ usage error，退出 2）：
  - `--events <path>`：读 JSONL（每行一个 JSON 对象；空行跳过；**坏行 ⇒ 退出 2**）。复用 `snapshot.parse_events_truncated(path)` 取 rows。存在 `event == "gate_decision"` 且 `gate == "G2"` 且 `decision == "approve"` 的记录 ⇒ **图级过 G2** ⇒ 全部 `status != proposed` 的 ADR 进入交付集。
  - `--g2-passed <IDS>`：逗号分隔的 ADR id 集合（如 `ADR-001,ADR-002`）；**仅**集合内的 ADR 过 G2。
  - **两者都未给 ⇒ `MISSING_G2_EVIDENCE`（fail-closed，零写出）** —— 不猜、不默认通过。
- 交付集 = `{条目 : 条目.status != "proposed"}` ∩ `{过 G2 集合}`。
  - `status` 取自 `adr` artifact 条目的 `status` 字段（逐字来自图内 `ADR.status`）。
  - `superseded`（`status != proposed`）**按口径生成**。
- 交付集为空（0 ADR / 全 proposed / 全部被 G2 排除）⇒ **仍生成 `architecture.md`**，漂移期望集只含它。
- 非交付集的 ADR **不生成、不进漂移期望集**。

### 5. 文档内容模板

**frontmatter（受限 YAML，固定键序，UTF-8 + LF）**

```
---
source: design-doc-projection
project: <project 原文，单行>
category: <category>
graph_hash: <graph_hash>
adr_id: <ADR.id>          # 仅 ADR 文档；architecture.md 无此键
---
```

- 键序固定：`source` / `project` / `category` / `graph_hash` / [`adr_id`]。
- `project` 单行原文（换行 / 控制字符已在 §2 拒）；不加引号、不转义（原文即值）。
- **不含 `created_at` / 任何时钟字段** ⇒ 不同 `PROJECT_CLOCK` 下逐字节一致。

**`architecture.md` 正文最小段**（不得删；空集保留段标题并标明空）

| 段 | 来源（`arch-doc` artifact） |
|---|---|
| `## 视图` | `views[]` |
| `## 元素` | `elements[]`：`id` / `name` / `kind` / `responsibility` / `source_reqs` / `justified_by` |
| `## 接口` | `interfaces[]`：`id` / `provider` / `consumer` / `contract.{direction,payload_ref,errors}` |
| `## 场景` | `scenarios[]`：`id` / `trigger` / `steps[{from,to,action}]` / `drivers_covered` |

**`ADR-<category>-<nnn>.md` 正文最小段**（来源：`adr` artifact 对应条目）

| 段 | 来源 |
|---|---|
| `## 背景` | `context` |
| `## 决策` | `decision` |
| `## 后果` | `consequences.positive[]` / `consequences.negative[]` / `consequences.tensions_resolved[]` |
| `## 替代方案` | `alternatives[]`：`option_id` + `rejected_reason` |

**排序与确定性**
- `elements` / `interfaces` / `scenarios` / `adrs` 一律**按 `id` 升序**输出（不用集合迭代序）。
- 不写 `created_at` / 时间戳 / 机器相关路径 ⇒ 同图 + 同 artifacts ⇒ 两次独立进程（不同 `PYTHONHASHSEED`）**逐字节一致**。
- **只投影不新判定**：不复制 P1–P10 判定式，不引入新的门禁语义；文档内容与 artifacts 字段一一对应。

### 6. 漂移检测与写模式

**期望文件集** = 交付集对应的目标路径集合（`architecture.md` + 每个交付 ADR 一份）。

**扫描范围**：仅 `<output_root>/<project_key>/<category>/**`（其他目录、其他 `project_key` 一律忽略）。

**`--check-drift`（默认，只读）**

1. 先做 §3 投影前校验与 §4 交付集过滤（失败 ⇒ 退出 2，零写出）；
2. 再做冲突预检（§6 冲突）：期望路径上的既有文件**无 `source: design-doc-projection` 标记**或**身份不符**（`project` / `category` 不同；ADR 文档另比 `adr_id`）⇒ `OUTPUT_CONFLICT`（退出 2，**属错误非漂移**，优先级高于漂移判定）；
3. 重投影到**临时目录**，与期望路径上的文件**逐字节比对**：
   - 缺文件 ⇒ `missing`；期望集之外的多余文件 ⇒ `extra`；字节不等 ⇒ `modified`；
   - `drift = bool(missing or extra or modified)`；
4. `drift` ⇒ 退出 **1** 并在 stdout 列出受影响路径（`missing` / `extra` / `modified` 三类分组）；无漂移 ⇒ 退出 **0**；
5. **全程不写盘**（目标文件的 mtime / 字节不变）；空目录首次检查 ⇒ `missing` 非空 ⇒ 退出 1。

**`--write`**

1. 全量预检（§3 校验 + §4 交付集 + §6 冲突检测：目标已存在但身份不符 ⇒ `OUTPUT_CONFLICT`，**不写**；身份一致 ⇒ 允许覆盖手改内容）；
2. **staging**：在 `output_root` 同级的临时目录里写全所有文档（写全后才动目标）⇒ staging 阶段失败 ⇒ 删临时目录，**盘上零半截文件**；
3. **原子移入**：`os.replace` 逐文件替换到最终目标路径；
4. 成功 ⇒ 退出 **0**；再跑 `--check-drift` ⇒ **0**（幂等，由构造保证：写模式与漂移检测消费同一批 `Document`）。

**冲突判定汇总（`OUTPUT_CONFLICT`）**

⚠ **覆盖 / 冲突身份 = `(project, category)`（ADR 文档再加 `adr_id`）**（ADR-design-007 §7：**不以 `project_key` 代替原始 `project`**；**`graph_hash` 不参与身份** —— 源图变化后 `graph_hash` 随之变化，但身份不变 ⇒ 允许按显式重投影原子替换；否则「图一变就冲突」会让重投影永远无法执行）。

| 情形 | 判定点 |
|---|---|
| 目标已存在、无 `source: design-doc-projection` 标记 | 盘上 |
| 目标已存在、身份不符（`project` / `category` 不同；ADR 文档另比 `adr_id`） | 盘上 |
| 批内两个**不同原始 `project`** 映射到同一 `project_key` | 批内 |
| 同一批内两个 ADR 条目的目标路径相撞 | 批内 |
| 预检或 staging 失败 | 整批零写出（不产生半截文件） |

### 7. 错误契约与退出码

**退出码**

| 码 | 含义 |
|---|---|
| **0** | 成功（写成功，或 `--check-drift` 零漂移） |
| **1** | 漂移（**仅** `--check-drift`） |
| **2** | 输入 / 校验 / 冲突 / 禁写路径 / usage 错误 |

**错误码（10 个，全部 fail-closed）**

`OUTPUT_PATH_FORBIDDEN` · `OUTPUT_CONFLICT` · `INVALID_ADR_ID` · `INVALID_CATEGORY` · `MISSING_PROJECT` · `INVALID_PROJECT` · `MISSING_G2_EVIDENCE` · `GRAPH_INVALID` · `ARTIFACTS_MISSING` · `ARTIFACTS_STALE`

**stderr 信封**：单行 JSON `{"code": "...", "affected": [...]}` —— 复用 `project.ProjectionError.to_dict()`（既有风格，不新造信封）。`affected` 为受影响路径 / id 列表（可空）。

**usage error**（退出 2）：`--write` 与 `--check-drift` 同给；`--events` 与 `--g2-passed` 同给；缺位置参数 `<graph.json>`；`--category` / `--output-root` 缺值。

### 8. CLI

```
python3 workflow-transformer/design/doc_projection.py <graph.json> \
    [--output-root DIR] [--category design] \
    [--events PATH | --g2-passed IDS] \
    [--write | --check-drift]
```

- 默认动作 = `--check-drift`（**只读**）。
- `artifacts_dir` 由 `<graph.json>` 所在目录推导（`<graph_dir>/artifacts`），符合 D4 的 `<graph_dir>/artifacts/` 口径。
- stdout：与既有 `check_*.py` 风格一致（`=== doc_projection · <mode> ===` + 逐条结果 + `结果: ...`）；漂移时列出 `missing` / `extra` / `modified` 路径。
- stderr：错误信封单行 JSON；**不打印 traceback**。

## 9. 既有测试变更清单（AC 映射）

**既有测试：零改动。** 本 change 不修改任何既有测试文件（`compiler/tests/**`、`workflow-transformer/design/tests/**` 既有文件一律不动）。

**新增测试**：`workflow-transformer/design/tests/test_doc_projection.py`

| AC | 用例组 | 断言要点 |
|---|---|---|
| AC1 | 正例投影 + 元数据头 | 默认根落 `docs/generated/<project_key>/design/architecture.md` 与 `adr/ADR-design-<nnn>.md`；frontmatter 键序 / `source` / `project` / `category` / `graph_hash` / `adr_id`；正文最小段齐全；**无 `created_at`** |
| AC2 | 落点 / 禁令 | 默认根计算函数可单测（不写仓库）；`docs/adr` / `docs/architecture` / `workflow-transformer` / 子路径 / `./docs/../docs/adr` / 指向治理目录的符号链接 ⇒ `OUTPUT_PATH_FORBIDDEN` + 零写出；治理目录前后快照一致 |
| AC3 | 编号 / 交付集 / 边界 | `<nnn>` 逐字等于 `ADR.id` 3 位；非 `ADR-[0-9]{3}` ⇒ `INVALID_ADR_ID`；非法 / 保留 `category` ⇒ `INVALID_CATEGORY`；`project` 空 ⇒ `MISSING_PROJECT`、含换行 ⇒ `INVALID_PROJECT`；中文 `project` 的哈希段 == `sha256(utf8(project))[:8]`；`proposed` / 未过 G2 不生成、不进期望集；`superseded` 生成；0 ADR / 全 proposed ⇒ 仅 `architecture.md`；无 G2 证据 ⇒ `MISSING_G2_EVIDENCE` 零写出 |
| AC4 | 冲突与零部分写出 | 目标已存在无标记 / 身份不符 ⇒ `OUTPUT_CONFLICT`；库层多图入口注入两个不同 `project` 映射同一 `project_key` ⇒ `OUTPUT_CONFLICT`；同批 ≥2 ADR 第二个冲突 ⇒ 第一个也不落盘；staging 失败 ⇒ 无半截文件 |
| AC5 | 漂移检测 | 手改 / 删 / 多放 / 空目录 ⇒ 退出 1 且列路径；`--check-drift` 不写盘（mtime / 字节不变）；无标记文件 ⇒ `OUTPUT_CONFLICT` 退出 2；无关目录 / 其他 `project_key` 被忽略；`--write` 后退出 0 且幂等；`--write` 覆盖身份一致的手改文档；`--write --check-drift` 同给 ⇒ exit 2 |
| AC6 | 预测校验与内容保真 | 缺 artifacts ⇒ `ARTIFACTS_MISSING`；`graph_hash` 不符 ⇒ `ARTIFACTS_STALE`；`inputs[]` 链不符 ⇒ `ARTIFACTS_STALE`；图校验不过 ⇒ `GRAPH_INVALID`；三者均**零写出**；文档 `graph_hash` == 源图；ADR 正文取自 `adr` artifact（**哨兵 / 结构断言**，非宽泛 grep）；架构文档元素 / 接口集合 == `arch-doc` artifact；不同 `PROJECT_CLOCK` / 不同 `PYTHONHASHSEED` 两次独立进程 ⇒ 逐字节一致 |
| AC7 | 错误契约 / 退出码 | 10 个错误码各有反例（stderr JSON `{code, affected}` + 退出 2）；漂移退出 1；成功退出 0 |
| AC8 | 守卫与回归 | `test_single_impl` / `test_predicate_source` / `test_landing_order` 全绿；`compiler/kernel/**`、`compiler/domains/**`、schema、五份主夹具、`docs/adr/**`、`docs/architecture/**` 零 diff；`compiler/tests` / design / knowledge / plan / exec 回归全绿（写实测数）；`sha256sum -c compiler/fixtures/SHA256SUMS` 7/7；测试不写仓库 `docs/generated/` |
| AC9 | 遗留清扫 | 本 change 范围内无 TODO / 临时日志 / 被 skip 的测试 / 未替换的 mock；范围外既存登记项只记录 |

**测试夹具策略（关键，避免造「能过 I0–I11 的多 ADR 合成图」）**

- **图**：复用真实 `workflow-transformer/design/sample/graph.json`（能过 `validate.validate` 全量校验）⇒ 正例走真图。
- **artifacts**：测试在**临时根**合成 artifacts 目录 —— `arch-doc.json` 带 `validation.graph_hash = project.h(g)`（真值）、`inputs[]` 链自洽；`adr.json` 的 `adrs[]` 可含多 ADR / `proposed` / `superseded` / 非法 id 等 ⇒ 交付集与编号场景**不依赖造图**。
- ⇒ **交付集 / 编号 / 多 ADR / 碰撞场景全部可在真实图 + 合成 artifacts 下覆盖**；造图成本为零。
- ⚠ **口径落点**：交付集与 `<nnn>` 取自 **`adr` artifact 条目**（其 `id` / `status` 逐字来自图内 `ADR.id` / `ADR.status`）。D4 明列的 artifacts 一致性判据**仅三项**（§3），**不含**「`adr.adrs[].id` 集合 == 图内 ADR id 集合」⇒ 交付集可与图内节点数不同（合成 artifacts 场景）。
  - **与 ADR-design-007 §5 的关系**：ADR 要求「`<nnn>` = **图内** `ADR.id` 的数字后缀」。真实路径下 `adr` artifact 是图的投影、`id` **逐字复制** ⇒ 本实现的编号**恒等于**图内 `ADR.id` 的 3 位；合成 artifacts 场景是**测试构造**（真实投影器产不出图外 ADR）。
  - **为什么不能用「造一个含 2 个 ADR 的图」替代合成 artifacts**：I2（依据性）要求每个 Accepted ADR 有 DESIGN 展开 + `selected_as` / `rejected_in` 候选归属 ⇒ 派生第二个 ADR 需连带造 DESIGN 节点与候选边，成本与失败面远超收益（已实测：加 ADR-002 ⇒ 3 项 I2 FAIL）。合成 artifacts 是**成本更低、判据更强**的做法（交付集 / 编号 / 多 ADR 整批原子性全部可达）。
  - ⇒ AC4「同图 ≥2 个 ADR」在本 change 中的可判定形态 = **同一批 artifacts 内 ≥2 个 ADR**（第 2 个可给非法 id ⇒ `INVALID_ADR_ID` ⇒ 整批零写出）。

## 实施基线

- 实施基线 HEAD = `b2d1b2d9f7f4189f9d61d9a999e95934bc050da1`（含 ADR-design-004/005/007 裁决 `bae0771` + 台账同步 `ecb5a95` + planner 立项 `b2d1b2d`）。
- 基线文件哈希（自检用）：

  | 文件 | sha256 |
  |---|---|
  | `docs/adr/ADR-design-007-doc-output-namespace.md` | `7e37d7f0ce61db52fcaea1f14275baaaae36dd76fe5ec482c9b8c38b0f7cd6b2` |
  | `docs/adr/ADR-design-011-project-layout.md` | `bf149e613cdd7d3464bef6f40bb3120e7694aee1c14da567f2fb600b50a03f68` |
  | `docs/adr/ADR-design-001-e2e-flow.md` | `fba4b12ecc356d28548e54703d10813d15ba87d12215a0b7eb4dd1b5f702dd16` |
  | `docs/architecture/design-e2e-projections.md` | `32ea01b622f0286bb2a138ee65242d8d380ec29ff77098e99667433bd055881f` |

- ADR-design-007 当前 `Status = Proposed` —— 按本仓先例（`ADR-compiler-001` / `ADR-knowledge-001` 在 `Proposed` 时即立项 / 实施）可作为实施依据；A22 实施基线集合在其 `Accepted` 后才计入，本 change 以**上表 hash** 作基线自检。
- 基线回归：`python3 -m unittest discover -s workflow-transformer/design/tests` ⇒ **281 OK**。

## 实施影响评估

- **不改**：`graph.schema.json`、五份主夹具、`compiler/fixtures/SHA256SUMS`、`compiler/kernel/**`、`compiler/domains/**`、`docs/adr/**`、`docs/architecture/**`、`compiler/runs/**` 落点。
- **只新增**：`workflow-transformer/design/doc_projection.py`、`workflow-transformer/design/tests/test_doc_projection.py`。
- **守卫交互**：
  - `test_single_impl` 只扫 `compiler/**` ⇒ 新模块在 `workflow-transformer/design/` 无冲突；
  - `test_predicate_source` 的 **G-k** 会扫 `workflow-transformer/design/*.py`（顶层）⇒ 新模块**不得**出现「`all`/`any` 调用 + 含 `option_id` + 含 `In` 比较」形态 —— 本模块不触碰 `option_id`（架构选型题概念与文档投影无关）⇒ 天然不命中；
  - `test_predicate_source` 的 **G-d** 扫 `docs/**/*.md` ⇒ 生成物**不入库**（`docs/generated/` 是否入库属 Out of Scope）⇒ 不触发；测试一律临时根；
  - `test_landing_order.PROJ_FILES = {project.py, validate.py, check_artifacts.py}` ⇒ 本 change **不改**这三者；`DELIVERY_GLOBS` 不含 `docs/generated/` ⇒ 无冲突。

## 实施期说明

- **`validate.validate` 只收路径**：D4 原文写 `validate.validate(graph)`，实际 API 入参是**文件路径**。实现层把内存图写入临时文件再调用（`tempfile` 临时目录，随函数结束清理）⇒ **不复制** I0–I11 判定，也**不改** `validate.py`。
- **`check_artifacts.py` 无库级 API**：其判定内联在 `main()` 里。本 change **不重构**它（`PROJ_FILES` 冻结，且重构会扩大改动面），改以 `project.h` + §3 明列三项做一致性子集判定；完整往返一致性仍由既有 `check_artifacts.py` CLI 负责。⇒ **不新增第三份哈希实现**（`project.h` 为唯一新增使用点）。
- **`check_artifacts.h` 与 `project.h` 是既有重复实现** —— 范围外既存登记项，本 change 只记录、不顺手清理。
- **spec delta 未生成**：P0 报「未声明 `**delta**` ⇒ 不生成 spec delta」—— improvement 未提供 `**delta**` / `**语义要求**` ⇒ 本 change 无 `specs/**` 目录。归档时 `openspec archive` 不产生 spec 变更（能力口径变更已由 ADR-design-007 承载）。

## 遗留

- **写模式无并发锁**：两进程同时 `--write` 最后写者生效（improvement 已声明为已知限制）。
- **`docs/generated/` 是否入库**未决（Out of Scope，另立决定）⇒ 本 change 的测试一律临时根，仓库内不产生 `docs/generated/`。
- **`check_artifacts.h` 与 `project.h` 重复** —— 范围外既存登记项。
- **G-k 覆盖边界**：`test_predicate_source` 的 G-k 是形态检测器，不完备（既有登记 R8）；本 change 不依赖它断言「全仓唯一」。
