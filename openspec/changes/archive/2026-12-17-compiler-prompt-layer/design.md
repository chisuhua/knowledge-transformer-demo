# compiler-prompt-layer · design

> 配套提案：`proposal.md`（AC1–AC11）。决策：`docs/adr/ADR-compiler-001-prompt-artifact-layer.md`；机制唯一真源：`docs/architecture/prompt-artifact-layer.md`。
> 本文钉死机制真源要求「写入 change 的 `design.md`」的字节级口径；与真源冲突时以真源为准（本文只细化，不另立规则）。

## 1. 文件结构

### 1.1 内核模块（`compiler/kernel/prompt/`）

| 文件 | 职责 |
|---|---|
| `__init__.py` | 对外 API：`PromptError`、`PromptCall`、`load_kernel_manifest`、`load_manifest`、`load_runtime_manifest`、`resolve_scenario`、`resolve_scenario_for_call`、`render_prompt`、`compute_content_hash`、`compute_renderer_hash`、`canonical_json_bytes`、`sha256_text` |
| `errors.py` | `PromptError(KernelError)`：带 `code` 属性（如 `PROMPT_MANIFEST_INVALID` / `PROMPT_PATH` / `PROMPT_HASH` / `PROMPT_RESOLVE` / `PROMPT_RENDER`） |
| `canonical.py` | `canonical_json_bytes(obj)` / `sha256_bytes` / `sha256_text`（域无关纯函数） |
| `manifest.py` | schema 校验、路径守卫、`content_hash` 复算、lockfile 校验、生命周期解析（`resolve_scenario` / `resolve_scenario_for_call`） |
| `renderer.py` | 模板语法、五层组装、K2 定界、K3 构造、`prompt_hash` / `context_hash` / `renderer_hash`（`renderer_hash` 覆盖本文件字节） |
| `assets/k1_protocol.txt` | K1 固定协议块（域无关） |
| `manifest.json` | 内核块 manifest（`protocol_version`/`protocol_hash`、`renderer_version`/`renderer_hash`） |
| `versions.lock.json` | 内核版本锁（append-only） |

### 1.2 域包（本 change 只 design 域）

`compiler/domains/design/prompts/`：`manifest.json` + `templates/*.md`（D1 角色契约 / D2 场景任务）+ `versions.lock.json`。本 change 的 scenario 一律 `status: "draft"`（go-live 前置未闭环，见 `compiler-prompt-domain-rollout`）。

### 1.3 测试与夹具

| 文件 | 职责 |
|---|---|
| `compiler/tests/test_prompt_manifest.py` | manifest schema / 路径守卫 / active 唯一 / 哈希等式链 / lockfile 历史基线 / 生命周期解析 |
| `compiler/tests/test_prompt_render.py` | 渲染确定性（跨进程）、五层顺序、模板语法、K2/K3、哈希 |
| `compiler/tests/test_prompt_runner.py` | runner/ledger 接线、legacy 兼容、fail-closed、快照、`prompt_ref`/`prompt_source` |
| `compiler/tests/test_single_impl.py`（改） | `DATA_DRIVEN_WHITELIST` 前缀例外、扩展白名单、`kernel/prompt/**` 语义词表守卫 |
| `compiler/tests/fixtures/prompts/manifest.json` + `templates/*.md` | `live_e2e_test.py` 夹具 prompt（fixture manifest，低层 loader；运行时入口拒绝） |
| `compiler/tests/live_e2e_test.py`（改） | 三段内联 f-string → fixture 模板渲染（数据走 K2、失败反馈走 K3） |

## 2. 字节与哈希规范（唯一口径）

### 2.1 canonical JSON 与哈希串

- `canonical_json_bytes(obj) = json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")`（无尾随换行；与既有 `live_e2e_test.py` / `project.py` 的 canonical 口径一致）。
- 所有哈希串 = `"sha256:" + 64 位小写 hex`（完整、不截断）。
- 块文本读取规则（模板与 K1 资产同用）：UTF-8 解码后 `rstrip("\n")`（只去尾随换行，不 strip 空格）。

### 2.2 域 manifest（`compiler/domains/<domain>/prompts/manifest.json`）

```json
{
  "schema": "prompt-domain-manifest-v1",
  "scenarios": [
    {
      "scenario_id": "design-specifier-draft",
      "domain": "design",
      "stage": "S1_SPEC_DRAFT",
      "role": "specifier",
      "variant": "default",
      "status": "draft",
      "version": 1,
      "meta_vars": ["stage", "role", "instance", "variant", "run_id", "attempt"],
      "layers": {
        "role": {"path": "templates/specifier.role.md", "sha256": "sha256:<64hex>"},
        "task": {"path": "templates/s1_spec_draft.task.md", "sha256": "sha256:<64hex>"}
      },
      "content_hash": "sha256:<64hex>"
    }
  ]
}
```

校验规则（任一不满足 ⇒ `PromptError(PROMPT_MANIFEST_INVALID)`）：

- 顶层键只允许 `schema`、`scenarios`；`schema == "prompt-domain-manifest-v1"`。
- scenario 必填：`scenario_id` / `domain` / `stage` / `role` / `status` / `version` / `meta_vars` / `layers` / `content_hash`；可选 `variant`（缺省归一为 `"default"`）；未知键 ⇒ 拒。
- `status ∈ {draft, active, deprecated, retired}`；`version` 为 int ≥ 1（bool 不算 int）；`(scenario_id, version)` 全局唯一（跨运行时 manifest 集合）。
- `meta_vars`：无重复的字符串数组；每项必须属于闭集 `{stage, role, instance, variant, run_id, attempt}`。
- `layers`：键只允许 `role` / `task` 且两者都必须存在；每项恰为 `{"path": str, "sha256": "sha256:<64hex>"}`。
- 路径守卫：`path` 为相对 `prompts/` 根的相对路径；禁绝对路径、禁 `..` 段、`realpath` 必须仍在根内（逃根 symlink ⇒ 拒）；必须为普通文件；后缀只允许 `.md` / `.txt`（大小写敏感）。
- 每个绑定键 `(domain, stage, role, variant)` 至多一个 `active`（跨 scenario_id 同键同样计数）。
- `content_hash` 输入 = canonical JSON：

```json
{
  "scenario_id": "...", "domain": "...", "stage": "...", "role": "...", "variant": "...",
  "version": 1,
  "meta_vars": ["..."],
  "layers": {"templates/....md": "sha256:<该文件 sha>", "templates/....md": "sha256:..."}
}
```
  其中 `layers` 为 `{相对路径: 文件字节 SHA-256}`；`content_hash = sha256_text(canonical_json_bytes(输入).decode("utf-8"))`。**不含 `status`**。

### 2.3 域版本锁

`compiler/domains/<domain>/prompts/versions.lock.json`：

```json
{
  "schema": "prompt-domain-lock-v1",
  "entries": {
    "design-specifier-draft@1": "sha256:<content_hash>"
  }
}
```

- 键 = `"<scenario_id>@<version>"`；值 = `content_hash`。
- 守卫等式链（逐条相等）：重算 `content_hash` == manifest `content_hash` == lockfile `entries[key]`；且 lockfile 键集合 == manifest 的 `(scenario_id, version)` 键集合。
- 提交历史基线：`git log --format=%H -- <lockfile>` 的**每个**提交读出的 `entries`，其每个键在当前 `entries` 中必须存在且值相等（只允许新增键；既有键不得改值/删除）。⚠️ 历史基线守卫落在 `compiler/tests/test_prompt_manifest.py` 侧（运行时 `compiler/kernel/prompt/` 不 shell out，遵守 `ADR-design-002` AC-B5 的宿主调用白名单）；`kernel` 模块只提供当前树的等式链 `validate_lockfile`。
- 旧版本条目与模板文件不删除（`retired` 亦保留）。

### 2.4 内核块 manifest / 版本锁 / `renderer_hash`

`compiler/kernel/prompt/manifest.json`：

```json
{
  "schema": "prompt-kernel-manifest-v1",
  "protocol_version": 1,
  "protocol_hash": "sha256:<K1 block 文本字节>",
  "protocol_block": "assets/k1_protocol.txt",
  "renderer_version": 1,
  "renderer_hash": "sha256:<§下式>",
  "renderer_source": "renderer.py"
}
```

`compiler/kernel/prompt/versions.lock.json`：

```json
{
  "schema": "prompt-kernel-lock-v1",
  "protocol": {"1": "sha256:<protocol_hash>"},
  "renderer": {"1": "sha256:<renderer_hash>"}
}
```

- `protocol_hash = sha256_text(block_text(assets/k1_protocol.txt))`。
- `renderer_hash` 输入 material = canonical JSON：

```json
{
  "renderer_version": 1,
  "separator": "\n\n",
  "k2_open": "<<<CONTEXT_DATA>>>",
  "k2_close": "<<<END_CONTEXT_DATA>>>",
  "k3_open": "<<<RETRY_FEEDBACK>>>",
  "k3_close": "<<<END_RETRY_FEEDBACK>>>",
  "k3_sort_key": ["code", "target", "field", "reason"],
  "k3_limit": 8,
  "protocol_version": 1,
  "protocol_hash": "sha256:...",
  "renderer_source_sha256": "sha256:<renderer.py 文件字节 SHA-256>",
  "canonical_source_sha256": "sha256:<canonical.py 文件字节 SHA-256>"
}
```
  `renderer_hash = sha256_text(canonical_json_bytes(material).decode("utf-8"))`。⇒ 渲染规则/分隔符/K3 上限/渲染器与规范序列化源码任一改动而未升 `renderer_version` ⇒ 重算不等 ⇒ 守卫红。
- 内核块等式链与历史基线与 §2.3 同规则（`protocol` / `renderer` 两组键）。

## 3. 分层与渲染（`renderer.py`）

### 3.1 五块组装

- 块文本：K1 = 内核资产；D1 = `layers.role` 文件；D2 = `layers.task` 文件；K2 / K3 由渲染器构造；所有块文本 `rstrip("\n")`。
- `prompt = "\n\n".join([K1, D1, D2, K2] + ([K3] if K3 else []))`（无尾随换行）。
- K3 **仅在过滤后非空时**存在（恒在最后）；不存在时不留下分隔符残迹。
- 渲染纯函数，输入 = `(entry, call_meta, k2, k3, kernel_manifest, block_texts)`（`block_texts = {"k1", "role", "task"}`，模板字节由调用方注入，渲染器不读文件）；不含时间/路径/环境/随机/宿主信息。
- `call_meta`：键恰为闭集 6 项 `{stage, role, instance, variant, run_id, attempt}`；`attempt` 为 int ≥ 1，其余为非空 `str`。

### 3.2 K1 协议块（固定资产）

内容 = 域无关输出协议：**只输出一个 JSON 对象**；`ops` 为数组；op 动词仅 `add_node` / `add_edge` / `set_field`；禁止其他 op、代码围栏、工具、解释。`compiler/kernel/prompt/**` 所有源码与资产不得含 `DESIGN_TOKENS` 子串（既有守卫；如避免 `REQUIRED` / `OPTIONAL` 等），也不得含 §6 的新语义词表标识符/整词。

### 3.3 模板语法（D1/D2）

- 占位符：`{{name}}`，`name` 匹配 `^[a-z][a-z0-9_]*$`，且必须同时：在 `meta_vars` 中声明、属于闭集 `{stage, role, instance, variant, run_id, attempt}`。
- 取值 = `str(call_meta[name])`（`attempt` 为十进制）；模板引用未声明/闭集外变量、或 `call_meta` 缺键/类型不符 ⇒ `PromptError(PROMPT_RENDER)`（fail-closed，不得空串）。
- 转义：`{{{{` ⇒ 字面 `{{`。单花括号 `{` / `}` 为普通字面（JSON 示例直接写）。
- 非法：未闭合 `{{`（含 `{{name` 无 `}}`）、`{{` 后内容不匹配 name 语法、出现 `{%` / `{#` / `${`（视为不支持的 include / 循环 / 表达式语法）⇒ `PromptError`。
- 替换只作用于 D1/D2；K1/K2/K3 不做任何替换（K2 里的 `{{stage}}` 等保持原样）。

### 3.4 K2 上下文块

- 块文本 = `<<<CONTEXT_DATA>>>\n{k2}\n<<<END_CONTEXT_DATA>>>`。
- `k2` 为调用方传入的投影文本（不截断、按原样嵌入）。
- **定界符碰撞**：`k2` 含 `<<<CONTEXT_DATA>>>` 或 `<<<END_CONTEXT_DATA>>>` 字面量 ⇒ `PromptError(PROMPT_RENDER)`（fail-closed 处理，不转义、不截断；`design.md` 即此登记，不另立已知限制）。
- `context_hash = sha256_text(k2)`（只覆盖 K2 投影载荷；K3 字节不入 `context_hash`）。

### 3.5 K3 重试反馈块

- 输入条目 = 结构化失败项 `{"code": str, "target": str, "field": str, "reason": str}`（四键恰齐、值均 str；否则 `PromptError`）。
- 可见性过滤 `filter_structured_failures(items, *, visible_targets, written_targets)`：仅保留 `target ∈ visible_targets ∪ written_targets` 的条目（`visible_targets` 由 K2 同一可见范围导出 —— 域侧对齐归 `compiler-prompt-domain-rollout`）。未被保留的失败项不进 K3，由 runner 按 patch 协议 §6（L1/L2）处置。
- 确定性：按 `(code, target, field, reason)` 字典序升序排序；取前 `8`（上限随 `renderer_version` 冻结）。
- 过滤后为空 ⇒ **不生成 K3 块**。
- 块文本 = `<<<RETRY_FEEDBACK>>>\n{canonical_json(items)}\n<<<END_RETRY_FEEDBACK>>>`（`items` 为排序后的四键对象数组）。

### 3.6 结果与哈希

`render_prompt(...)` 返回 `RenderResult`：`prompt`（str）、`prompt_hash = sha256_text(prompt)`、`context_hash`、`prompt_ref = {scenario_id, version, content_hash, protocol_version, protocol_hash, renderer_version, renderer_hash}`。

## 4. 生命周期与解析 API

- 解析 API 为**显式路径**的两层契约（低层查询 / 运行时入口）：`resolve_scenario(path, scenario_id, version=None)`（**只读查询**）：无 version ⇒ 只返回 `status=="active"` 的唯一版本；带 version ⇒ 精确返回该 `(scenario_id, version)`（`retired` 也可读；模板字节不删）。`resolve_scenario_for_call(path, scenario_id, version=None)`（**调用解析**）：无 version ⇒ 必须为 `active`，`prompt_source = "active_default"`；带 version ⇒ 拒绝 `retired`，`prompt_source = "explicit_pin"`（`draft`/`deprecated` 允许显式钉选）；无匹配或歧义 ⇒ `PromptError(PROMPT_RESOLVE)`。两者本身不做根检查（与低层 `load_manifest` 同层，供夹具 / 合成测试使用）。
- 运行时解析根 = `compiler/domains/*/prompts/manifest.json`；`load_runtime_manifest(path)` 是运行时入口：若 `path` 不在该集合 ⇒ `PromptError`，消息含「不在运行时 manifest 根」；fixture manifest 走低层 `load_manifest(path)`（同一 schema 校验、不做根检查），运行时入口不接受它。runner prompt 模式先 `load_runtime_manifest` 再解析 ⇒ 运行时路径不接受 fixture。

## 5. runner / 台账接线

### 5.1 `ledger.py`

- 新增 `EVENT_CONTEXT_RENDERED = "context_rendered"` 并加入 `EVENT_NAMES`（**只加这一项**；不顺手补协议 §4 其他事件）。

### 5.2 `runner.py`

- `RunOptions` 新增 `prompt: PromptCall | None = None`（默认 None ⇒ **legacy 路径完全不变**：`records`/`model_called` payload/既有 `test_kernel_runner` 全部保持）。
- `PromptCall`（`kernel/prompt/__init__.py`）：`domain`、`scenario_id`、`stage`、`role`、`instance`、`variant="default"`、`attempt=1`、`version: int | None = None`、`k2: str = ""`、`k3: tuple = ()`。
- **prompt 模式**（`options.prompt is not None`）流程：
  1. 在**任何台账写入与 `start_session()` 之前**：`resolve_scenario_for_call` → `render_prompt`；失败 ⇒ 抛 `PromptError`（不改台账、不建会话、不落 prompt 文件）。
  2. 校验：`options.prompt` 必须是 `PromptCall` 实例（否则 `PromptError`）；`role` 匹配 `^[a-z][a-z0-9_]*$`、`attempt` 为 int ≥ 1（否则 `PromptError`）；`options.fragments` 非空 ⇒ 拒绝（`PromptError`；`fragments` 必须恰为单一 fragment = 渲染结果）；解析出的 entry 绑定键 `(domain, stage, role, variant)` 必须与 `PromptCall` 一致（否则 `PromptError(PROMPT_RESOLVE)`）。
  3. 落盘快照：`ledger_path.parent / "raw" / f"{role}-{attempt}.prompt.txt"`，内容 = `result.prompt.encode("utf-8")`（先写 `.tmp` 再 `os.replace`，不留半截文件）。
  4. 既有探测/`run_started` 流程不变；`run_started` 之后追加 `context_rendered` 事件：`payload = {"stage", "role", "attempt", "context_hash"}`；`session.feed([result.prompt])`（恰一元素）。
  5. `model_called` payload 追加 `prompt_hash`、`prompt_ref`、`prompt_source`（既有 `session_id/provider/model/raw_output_hash` 不变）。`prompt_ref` 不进 `RolePatchEnvelope`（信封字段集不动）。
- CLI 不加新参数（prompt 模式经 `RunOptions.prompt` 程序化使用）；`--fragments` 省略时为空数组，不触发拒绝。

## 6. `test_single_impl.py` 同步与词表守卫

- `DATA_DRIVEN_WHITELIST`：保留既有两文件精确项 + 新增**前缀** `compiler/kernel/prompt/`（`ADR-compiler-001` 窄例外）。非该前缀的模块读 `domains/**` 并 raise/返回 bool ⇒ 仍红（既有自检保持）。
- `test_iii_no_py_under_domains` → 扩展白名单：`compiler/domains/**` 仅允许 `.json`/`.yaml`，且**仅** `compiler/domains/<domain>/prompts/**` 下额外允许 `.md`/`.txt`；其他扩展名（含 `.py`）违规。自检：`design/x.txt` ⇒ 红；`design/prompts/x.md` ⇒ 绿；`design/prompts/x.py` ⇒ 红。
- 新增 `PROMPT_SEMANTIC_TOKENS`（词表载体在 `compiler/tests/test_single_impl.py` 侧）= `DESIGN_TOKENS` ∪ 域角色名 `{specifier, driver, architect, evaluator, author, auditor, decomposer, estimator, reporter}`；**只扫** `compiler/kernel/prompt/**`（`.py` AST 的标识符/字符串 + 资产文本），按**标识符/整词**匹配（正则边界 `[A-Za-z0-9_]`）；排除裸目录名 `design`/`plan`/`exec` 与 `domains/...` 路径字面量（字符串含 `domains/` ⇒ 跳过）。
- 自检：注入 `CHOICE` / `architect` ⇒ 红；样本含 `/proc/<pid>/status` 与 `compiler/domains/<domain>/prompts/manifest.json` ⇒ 绿。
- 既有 `DESIGN_TOKENS` 扫描口径不变（`test_vi_kernel_has_no_design_vocabulary` 继续扫全 `compiler/kernel/**/*.py`，含新模块 ⇒ prompt 模块须避让这些子串）。

## 7. 夹具迁移（`compiler/tests/live_e2e_test.py`）

- `compiler/tests/fixtures/prompts/manifest.json`：同域 schema（`domain: "fixture"`），三个活跃 scenario（`fixture-s1-specifier` / `fixture-s2-mixed` / `fixture-s3-author`，`status: "active"`，`version: 1`，`meta_vars: []`）；模板在 `templates/*.md`；**不建 versions.lock.json**（fixture 非运行时）。content_hash 按 §2.2 计算。
- 模板只放静态指令文本；**图内容 / 需求文本走 K2**（fixture 侧 k2 = canonical JSON 文本，按阶段含 `requirement` 与所需节点字段）；**失败反馈走 K3**（`_structure_failures(errors)` 把既有错误行转为四键条目：`code` = 行首 token、`target` = `"graph"`、`field` = `""`、`reason` = 余下文本）。
- `_phase1_prompt` / `_phase2_prompt` / `_phase3_prompt` 改为：用低层 `load_manifest` 取 fixture entry → `render_prompt(entry, call_meta, k2=..., k3=...)` 返回 `result.prompt`；不再有内联 f-string 运行时 prompt。
- AC8 断言：`live_e2e_test.py` 源码不含内联 prompt f-string 形态（静态检查）；运行时入口传 fixture manifest 路径 ⇒ 报「不在运行时 manifest 根」；渲染结果含 `<<<CONTEXT_DATA>>>`；D2 模板文本不含被插值的需求/节点字段。

## 8. 风险与边界

- 本 change **不**完成 K2 上下文投影器 / read allowlist 对齐 / 域侧 K3 可见性数据，design scenario 保持 `draft`（`compiler-prompt-domain-rollout`）。
- `renderer_hash` 覆盖 `renderer.py` 源码字节 ⇒ 渲染器任何编辑必须升 `renderer_version` 并同步 manifest/lockfile（守卫生效即预期）。
- 既有 kernel `.py` 内域角色名不在收窄后的 `DESIGN_TOKENS` 机判内（ADR 残余风险，另案）。
