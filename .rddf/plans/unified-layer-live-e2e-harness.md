# unified-layer-live-e2e-harness Implementation Plan

> **For agentic workers:** Implement this plan task-by-task, following the TDD 5-step structure below. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 在 `poc/unified-layer-stack/` 内交付 change-B 的第二层真实 LLM 对照实验根：`e2e/`（`provider.py` 唯一网络点 + prompt 渲染链 / `arms.py` 三臂编排调 change-A `run_one_arm` / `cases.py` 三臂输入构造 / `classify.py` 确定性 gold 比较器 / `report.py` 封闭 schema 报告构造器）、`prompts/` 钉版本链制品包、`config/` 协议数值唯一真源、`fixtures/live/` 配对 fixture + gold；并接通 `--scenario live-arms --live` CLI（含四态 rc 与产物零偏离落点）。

**Architecture:** `e2e/` 是**第二层专用实验根**，与第一层零交互、对门禁零效力。渲染归 `provider.py`（唯一网络 import 点、单点写 `request_path`/`raw/`、预算事前硬闸、脱敏、失败分类 9 类）；判定归 `classify.py`（**确定性** gold 比较器，**不用** LLM-as-judge）；UL2 判定**不重写**，直接调唯一 `evaluate_predicate("UL2", …)`；报告 schema 构造器**只留一份**（`e2e/report.py`），`live_report.py` **退役删除**；协议数值**只存** `config/`，`protocol.md` 只做指针。既有 `gate.py`/`assess.py`/`rules.py`/`ul.py` 相对 base **零 diff**。

**Tech Stack:** Python 3.12 stdlib only（json / hashlib / pathlib / urllib.request / os / re / tempfile）+ 仓内既有 `jsonschema`（`Draft202012Validator`，已在 PoC 使用，**不新造校验框架**）；测试 `unittest` 风格，经 `pytest` 运行；离线 stub 用 `http.server.ThreadingHTTPServer` 绑 `127.0.0.1`。

**契约真源（只读，不复制到代码/文档中）:**
- `docs/architecture/knowledge-e2e-live-contract.md`（§1 验收分层 / §2 输入契约 / §3 CLI / §4 报告 schema / §5 指标代数 / §6 失败分类 / §7 两层隔离 / §8 守卫契约 / §9 T1–T16 / §10 迁移清单）——**机制契约唯一真源**（ADR-006 §五/§六 授权：两处不一致时以契约为准）。
- `docs/architecture/knowledge-e2e-orchestration-driver-contract.md`（§2 `run_one_arm` / §3 端口协议 / §5.1 失败分类归属）——change-A 侧契约。
- `docs/adr/ADR-knowledge-006-unified-layer-live-e2e-harness.md`（`Proposed`，用户 2026-12-28 批准 9 条裁决）。
- **improvement 的 D1–D17 固定输入表**（`.rddf/improvements/unified-layer-live-e2e-harness.md` §固定输入）——**封闭实施合同**，实施方不得自行另选；需改 ADR-006 判定式者属 `design_drift`，按 `rddf feedback add --kind ac-fail` 停手上报。

> ⚠️ **proposal.md 不含 D 表**：P0 重新生成的 `proposal.md` 是 openspec 面（`## 验收标准` 21 条 AC 齐全），**D1–D17 只在 improvement 里** ⇒ 本 plan 与实施**必须读 improvement**，不得只读 proposal。

**提交门禁（每次改动后必跑）:**
```bash
python3 -m pytest poc/unified-layer-stack/tests -q
python3 -m pytest compiler/tests/test_single_impl.py compiler/tests/test_guards.py -q
```

---

## File Structure

### Production Code

| File | Responsibility |
|---|---|
| `poc/unified-layer-stack/e2e/__init__.py`（新） | 第二层实验根包入口；**唯一** `compiler/` 导入引导行（§8.2.1 白名单允许式），且**只在**需要渲染时导入（默认路径不触网 ⇒ `e2e` 不进 `sys.modules`） |
| `poc/unified-layer-stack/e2e/provider.py`（新） | **唯一**网络 import 点；D5 prompt 渲染链（顺序钉死）+ HTTP 客户端 + 失败分类 **9 类** + 脱敏 + 预算事前硬闸 + `request_path`/`raw/` **单点写入** |
| `poc/unified-layer-stack/e2e/arms.py`（新） | 三臂（`baseline`/`kb_constrained`/`world_assisted`）+ `hypothesis_draft` 演示分支编排；调 change-A `run_one_arm`；三臂 `meta_vars`/`instance` 匿名化 |
| `poc/unified-layer-stack/e2e/cases.py`（新） | case 与 fixture 装载 + **三臂逐臂** `seed_input`/`bundle_view`/`protocol` 构造（共享逐字节相同种子输入） |
| `poc/unified-layer-stack/e2e/classify.py`（新） | **确定性** gold 比较器 `compare_to_gold`（**禁**与 `rules`/`assess`/`gate` 同名）+ provider 9 类 → 11 类封闭枚举映射 |
| `poc/unified-layer-stack/e2e/report.py`（新） | 报告 schema 构造器（**唯一一份**）+ `evaluate_live_acceptance` 实跑判定函数（返回 `not_verified` 而非 PASS） |
| `poc/unified-layer-stack/e2e/protocol.md`（新） | 实验协议**指针与说明**；**不得出现任何协议数值**（数值唯一真源在 `config/`） |
| `poc/unified-layer-stack/e2e/README.md`（新） | 实验根说明（无数值） |
| `poc/unified-layer-stack/prompts/manifest.json`（新） | 场景集合 = 三角色正式场景 + hypothesis 场景（**精确相等**） |
| `poc/unified-layer-stack/prompts/versions.lock.json`（新） | 钉版本链锁文件（过 `validate_lockfile`） |
| `poc/unified-layer-stack/prompts/blocks/*.md`（新） | 角色块 / 任务块模板 |
| `poc/unified-layer-stack/config/protocol.json`（新） | **协议数值唯一机读真源**：币种 / 单价 / 预算上限 / 重复次数 / 模型参数 / 重试策略 / `planned_samples` 预注册值 |
| `poc/unified-layer-stack/fixtures/live/<case_id>/gold.json`（新） | 按 `(case_id, arm)` 索引的 gold + **唯一哨兵串** |
| `poc/unified-layer-stack/fixtures/live/<case_id>/schema/*.json`（新） | 配对知识 fixture + 世界记录（过 `validate_rule_binding` + 生命周期字段 schema） |
| `poc/unified-layer-stack/unified_layer_poc/exit_codes.py`（**纯增**） | 新增 `LIVE_COMPLETED`/`LIVE_SKIPPED`/`LIVE_PARTIAL`/`LIVE_FAILED`（0/4/5/6）；**既有 6 成员映射逐字不变** |
| `poc/unified-layer-stack/run_poc.py`（改） | `--live` 分支**委派 `e2e/`**；`--scenario` 增 `live-arms`；`--out` 解析基准 = 仓库根；`:18` PoC 根自举**保留**；**不再**借 `PUBLISHED` 表达 skip/fail；`RDDF_LIVE` **不再被读取** |
| `poc/unified-layer-stack/unified_layer_poc/live_report.py`（**删除**） | 退役；报告构造器移入 `e2e/report.py`；`RDDF_LIVE` 读取点随之消失 |

**不变（AC-B1 零 diff）：** `unified_layer_poc/{gate,assess,rules,ul}.py`；`unified_layer_poc/matrices.py`（只引用 `SEMANTIC_BLIND_SPOTS`，**不改**）；`docs/adr/**`、`docs/architecture/**`；`tests/test_guards.py` 的 9 条 `GUARD_IDS`；`compiler/tests/test_single_impl.py` 既有断言行 `:245,263` **不动**。

### Tests

| File | Responsibility |
|---|---|
| `poc/unified-layer-stack/tests/_e2e_fixtures.py` | 每用例现场构造 case / bundle / view / stub endpoint / 断言 helper（不共享可变 fixture） |
| `poc/unified-layer-stack/tests/test_e2e_protocol_config.py` | D15/D16⑥：`config/` 数值真源 + `protocol.md` 无数值 |
| `poc/unified-layer-stack/tests/test_e2e_prompts.py` | AC-B4：manifest 场景集合精确相等 + lockfile + retired 必拒载 + `prompt_ref` 复算 |
| `poc/unified-layer-stack/tests/test_e2e_provider.py` | AC-B8/D6/D13⑥：9 类失败分类 + 脱敏顺序 + 预算硬闸 + 存证分离 + 端口 20 键 |
| `poc/unified-layer-stack/tests/test_e2e_cases.py` | AC-B5/D4：三臂种子输入逐字节相等 + 配对键名 + 匿名性 + gold 哨兵不泄漏 |
| `poc/unified-layer-stack/tests/test_e2e_classify.py` | AC-B5/D7①：`compare_to_gold` 确定性判定 + 三独立事件 + 指标代数 |
| `poc/unified-layer-stack/tests/test_e2e_arms.py` | AC-B3/D3：三臂编排 + `run_one_arm` 调用形式 + `hypothesis_draft` 分支 |
| `poc/unified-layer-stack/tests/test_e2e_report.py` | AC-B6/B7：封闭 schema + §4.2 恒等式 + 9 项指标 + UL2 spy 断言 |
| `poc/unified-layer-stack/tests/test_e2e_cli.py` | AC-B9/D8④：`live-arms`×`--live` 组合矩阵 + rc 优先级 + `--out`/`--run-id` 语义 |
| `poc/unified-layer-stack/tests/test_e2e_stub_run.py` | AC-B3：loopback stub + **不 mock** 的 `provider.py` + 真实三臂编排完整跑一轮（7 场景） |
| `poc/unified-layer-stack/tests/test_e2e_isolation.py` | AC-B10/B14：三层隔离三组断言 + 第一层产物禁键 |
| `poc/unified-layer-stack/tests/test_e2e_receipt.py` | AC-B12：产物边界 + `receipt.json` 封闭键 + 与报告 `calls[]` 一一对账 |
| `poc/unified-layer-stack/tests/test_e2e_guards.py`（新） | AC-B2/D12：EG1–EG10 + M1–M10 mutant（`tempfile` 合成目录，不污染工作树） |
| `poc/unified-layer-stack/tests/test_live_report.py`（**改写**） | 旧断言作废 ⇒ 改为断言新 schema + 清空 `ULS_E2E_LLM_*` |
| `poc/unified-layer-stack/tests/test_cli_contract.py`（**同步**） | 随 `--out`/rc 扩展同步；**不得改既有断言语义** |

---

### Task 1: `e2e/` 包骨架 + `config/protocol.json`（协议数值唯一真源）

**Files:**
- Create: `poc/unified-layer-stack/e2e/__init__.py`
- Create: `poc/unified-layer-stack/config/protocol.json`
- Create: `poc/unified-layer-stack/e2e/protocol.md`
- Create: `poc/unified-layer-stack/e2e/README.md`
- Test: `poc/unified-layer-stack/tests/test_e2e_protocol_config.py`

- [ ] **Step 1: Write the failing test** — 断言 `config/protocol.json` 是协议数值的**唯一**真源（键集合封闭、含 `planned_samples` / `limits` / `currency` / `retry`），且 `e2e/protocol.md` **不出现任何数值**（D16⑥ 消除第二真源）：

```python
import json, pathlib, re, unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
CONFIG = ROOT / "config" / "protocol.json"
PROTOCOL_MD = ROOT / "e2e" / "protocol.md"

class ProtocolConfigTest(unittest.TestCase):
    def test_config_is_single_numeric_source(self):
        cfg = json.loads(CONFIG.read_text(encoding="utf-8"))
        self.assertEqual(set(cfg), {
            "schema", "currency", "unit_prices", "limits", "planned_samples",
            "retry", "model", "hypothesis_scenario",
        })
        self.assertEqual(cfg["schema"], "live-e2e-protocol/1")
        self.assertEqual(set(cfg["limits"]), {
            "max_calls", "max_wall_s", "per_call_timeout_s", "max_cost_minor"})
        self.assertIsInstance(cfg["planned_samples"], int)
        self.assertGreater(cfg["planned_samples"], 0)
        self.assertEqual(set(cfg["retry"]), {
            "retryable_failure_classes", "max_retries", "counts_toward_max_calls"})

    def test_protocol_md_has_no_numeric_values(self):
        text = PROTOCOL_MD.read_text(encoding="utf-8")
        # 只允许 markdown 标题序号 / 章节引用这类非协议数值；协议数值一律不得出现
        self.assertIsNone(re.search(r"\b\d+(\.\d+)?\b", text),
                          "protocol.md 复述了协议数值（第二真源）")
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m pytest poc/unified-layer-stack/tests/test_e2e_protocol_config.py -q`
Expected: FAIL — `FileNotFoundError: .../config/protocol.json`

- [ ] **Step 3: Write minimal implementation** — `config/protocol.json` 落协议数值（`planned_samples` 为**预注册**值，AC-R2 以硬编码期望常量核对，**不得**从实现自己的 `config/` 读出 expected 再比较）；`protocol.md` 只写指针与说明：

```json
{
  "schema": "live-e2e-protocol/1",
  "currency": "CNY",
  "unit_prices": {"prompt_token_minor": 0, "completion_token_minor": 0},
  "limits": {"max_calls": 0, "max_wall_s": 0, "per_call_timeout_s": 0, "max_cost_minor": 0},
  "planned_samples": 0,
  "retry": {"retryable_failure_classes": [], "max_retries": 0, "counts_toward_max_calls": true},
  "model": {"provider": "", "name": "", "temperature": 0, "max_tokens": 0},
  "hypothesis_scenario": {"scenario_id": "", "version": 0}
}
```
> 各数值由实施方按协议填定；`e2e/protocol.md` **只**指向 `config/protocol.json` 的键路径（例：「预算上限见 `config/protocol.json` 的 `limits` 键」），**不写数字**。
> `e2e/__init__.py` **空壳**（仅 docstring + `__all__`）——**不得**在 import 期导入 `provider.py`（否则默认路径触网，AC-B3 违反）。

- [ ] **Step 4: Run test to verify it passes**

Run: `python3 -m pytest poc/unified-layer-stack/tests/test_e2e_protocol_config.py -q`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add poc/unified-layer-stack/e2e poc/unified-layer-stack/config poc/unified-layer-stack/tests/test_e2e_protocol_config.py
git commit -m "feat(e2e): add e2e package skeleton + protocol config single source"
```

---

### Task 2: `prompts/` 制品包（manifest + lockfile + 模板块）

**Files:**
- Create: `poc/unified-layer-stack/prompts/manifest.json`
- Create: `poc/unified-layer-stack/prompts/versions.lock.json`
- Create: `poc/unified-layer-stack/prompts/blocks/d-spec.role.md`
- Create: `poc/unified-layer-stack/prompts/blocks/d-spec.task.md`
- Create: `poc/unified-layer-stack/prompts/blocks/d-eval.role.md`
- Create: `poc/unified-layer-stack/prompts/blocks/d-eval.task.md`
- Create: `poc/unified-layer-stack/prompts/blocks/d-auth.role.md`
- Create: `poc/unified-layer-stack/prompts/blocks/d-auth.task.md`
- Create: `poc/unified-layer-stack/prompts/blocks/hypothesis.role.md`
- Create: `poc/unified-layer-stack/prompts/blocks/hypothesis.task.md`
- Test: `poc/unified-layer-stack/tests/test_e2e_prompts.py`

- [ ] **Step 1: Write the failing test** — 断言 manifest 场景 id 集合**精确等于**「三角色正式场景 + hypothesis 场景」（**不多不少**）、lockfile 过 `validate_lockfile`、`retired` 版本必拒载：

```python
import json, pathlib, sys, unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
PROMPTS = ROOT / "prompts"
sys.path.insert(0, str(ROOT.parent.parent))
from compiler.kernel.prompt.manifest import (
    load_manifest, validate_lockfile, resolve_scenario_for_call)

EXPECTED_SCENARIOS = {
    "live-d-spec", "live-d-eval", "live-d-auth", "live-hypothesis"}

class PromptsTest(unittest.TestCase):
    def test_scenario_set_is_exact(self):
        manifest = load_manifest(PROMPTS / "manifest.json")
        self.assertEqual({e["scenario_id"] for e in manifest["scenarios"]},
                         EXPECTED_SCENARIOS)

    def test_lockfile_validates(self):
        manifest = load_manifest(PROMPTS / "manifest.json")
        validate_lockfile(PROMPTS, manifest)

    def test_retired_version_is_rejected(self):
        entry = json.loads((PROMPTS / "manifest.json").read_text(encoding="utf-8"))
        retired = [e for e in entry["scenarios"] if e["status"] == "retired"]
        self.assertTrue(retired, "manifest 需含至少一个 retired 版本以覆盖拒载路径")
        with self.assertRaises(Exception):
            resolve_scenario_for_call(PROMPTS / "manifest.json",
                                      retired[0]["scenario_id"], retired[0]["version"])
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m pytest poc/unified-layer-stack/tests/test_e2e_prompts.py -q`
Expected: FAIL — `FileNotFoundError: .../prompts/manifest.json`

- [ ] **Step 3: Write minimal implementation** — manifest 遵守仓内既有 schema（`prompt-domain-manifest-v1`；scenario 必填 `scenario_id`/`domain`/`stage`/`role`/`status`/`version`/`meta_vars`/`layers`/`content_hash`，`content_hash` 形如 `sha256:<64hex>`；`meta_vars` 只能是闭集 `("stage","role","instance","variant","run_id","attempt")` 的子集 ⇒ **臂名天然不可能进模板变量**）：

```json
{
  "schema": "prompt-domain-manifest-v1",
  "scenarios": [
    {"scenario_id": "live-d-spec", "domain": "unified-layer-live", "stage": "candidate",
     "role": "D-SPEC", "variant": "default", "status": "active", "version": 1,
     "meta_vars": ["instance", "run_id"],
     "layers": {"role": "blocks/d-spec.role.md", "task": "blocks/d-spec.task.md"},
     "content_hash": "sha256:<64hex>"},
    {"scenario_id": "live-d-eval", "domain": "unified-layer-live", "stage": "candidate",
     "role": "D-EVAL", "variant": "default", "status": "active", "version": 1,
     "meta_vars": ["instance", "run_id"],
     "layers": {"role": "blocks/d-eval.role.md", "task": "blocks/d-eval.task.md"},
     "content_hash": "sha256:<64hex>"},
    {"scenario_id": "live-d-auth", "domain": "unified-layer-live", "stage": "candidate",
     "role": "D-AUTH", "variant": "default", "status": "active", "version": 1,
     "meta_vars": ["instance", "run_id"],
     "layers": {"role": "blocks/d-auth.role.md", "task": "blocks/d-auth.task.md"},
     "content_hash": "sha256:<64hex>"},
    {"scenario_id": "live-hypothesis", "domain": "unified-layer-live", "stage": "candidate",
     "role": "D-SPEC", "variant": "hypothesis", "status": "active", "version": 1,
     "meta_vars": ["instance", "run_id"],
     "layers": {"role": "blocks/hypothesis.role.md", "task": "blocks/hypothesis.task.md"},
     "content_hash": "sha256:<64hex>"},
    {"scenario_id": "live-d-spec", "domain": "unified-layer-live", "stage": "candidate",
     "role": "D-SPEC", "variant": "default", "status": "retired", "version": 0,
     "meta_vars": ["instance", "run_id"],
     "layers": {"role": "blocks/d-spec.role.md", "task": "blocks/d-spec.task.md"},
     "content_hash": "sha256:<64hex>"}
  ]
}
```
> `versions.lock.json` 形如 `{"schema": "prompt-domain-lock-v1", "entries": {"live-d-spec@1": "sha256:<64hex>", ...}}`；`content_hash` 必须由模板块**实际字节**复算（仓内既有 `sha256_text` 口径），**不得**写死占位。
> ⚠️ `retired` 条目与 `active` 条目**共用** `scenario_id` + 不同 `version` ⇒ `resolve_scenario(path, id)`（无 version）只命中 `active`；`resolve_scenario_for_call(path, id, 0)` 命中 retired ⇒ 拒载。

- [ ] **Step 4: Run test to verify it passes**

Run: `python3 -m pytest poc/unified-layer-stack/tests/test_e2e_prompts.py -q`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add poc/unified-layer-stack/prompts poc/unified-layer-stack/tests/test_e2e_prompts.py
git commit -m "feat(e2e): add prompts manifest + lockfile + template blocks"
```

---

### Task 3: `e2e/provider.py` — D5 prompt 渲染链（含渲染域 call_meta 派生）

**Files:**
- Create: `poc/unified-layer-stack/e2e/provider.py`
- Test: `poc/unified-layer-stack/tests/test_e2e_provider.py`

- [ ] **Step 1: Write the failing test** — 断言渲染链**顺序**与产物哈希（AC-B4）：

```python
import pathlib, sys, unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT.parent.parent))
from e2e import provider

class ProviderRenderTest(unittest.TestCase):
    def test_render_chain_order_and_hashes(self):
        kernel = provider.load_kernel_manifest()
        k1 = provider.kernel_block_text(kernel)
        manifest = provider.load_manifest(provider.PROMPTS_ROOT / "manifest.json")
        provider.validate_lockfile(provider.PROMPTS_ROOT, manifest)
        entry, mode = provider.resolve_scenario_for_call(
            provider.PROMPTS_ROOT / "manifest.json", "live-d-spec")
        self.assertEqual(mode, "active_default")
        blocks = provider.load_template_blocks(provider.PROMPTS_ROOT, entry)
        result = provider.render_for_call(
            scenario_id="live-d-spec", call_meta=provider.derive_render_call_meta(
                role="D-SPEC", instance="inst-1", run_id="run-1", attempt=0),
            k2="K2-BODY", k3=[])
        self.assertTrue(result.prompt_hash.startswith("sha256:"))
        self.assertEqual(result.context_hash, provider.sha256_text("K2-BODY"))
        self.assertEqual(result.prompt_ref["scenario_id"], "live-d-spec")
        self.assertIn("k1", blocks)   # provider 必须补 k1（load_template_blocks 只给 role/task）
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m pytest poc/unified-layer-stack/tests/test_e2e_provider.py -q`
Expected: FAIL — `ModuleNotFoundError: No module named 'e2e'`

- [ ] **Step 3: Write minimal implementation** — `provider.py` 首段（**只**渲染，暂不联网）：

```python
"""第二层唯一网络点：prompt 渲染链 + LLM 客户端。

D5 钉版本链顺序**不可调换**：
  load_kernel_manifest() / kernel_block_text() → load_manifest → validate_lockfile
  → resolve_scenario_for_call → load_template_blocks → render_prompt
"""
from __future__ import annotations

import pathlib
import sys

REPO_ROOT = pathlib.Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:                     # §8.2.1 唯一允许式
    sys.path.insert(0, str(REPO_ROOT))

from compiler.kernel.prompt.manifest import (           # noqa: E402
    load_kernel_manifest, kernel_block_text, load_manifest, validate_lockfile,
    resolve_scenario_for_call, load_template_blocks,
)
from compiler.kernel.prompt.renderer import render_prompt  # noqa: E402

PROMPTS_ROOT = pathlib.Path(__file__).resolve().parents[1] / "prompts"
CONFIG_PATH = pathlib.Path(__file__).resolve().parents[1] / "config" / "protocol.json"

#: 渲染域 call_meta（**不是** driver 端口域的 11 键）—— 仓内渲染器的封闭 6 键。
RENDER_CALL_META_FIELDS = ("stage", "role", "instance", "variant", "run_id", "attempt")


def derive_render_call_meta(*, role: str, instance: str, run_id: str, attempt: int,
                            stage: str = "candidate", variant: str = "default") -> dict:
    """从端口域参数派生渲染域 call_meta。

    ⚠️ 渲染器要求 `attempt >= 1`，而 driver 端口域 `attempt` 是 **0 基** ⇒ 此处 +1。
    ⚠️ `variant` / `instance` / `run_id` **不得含臂名**（D4⑦ 匿名性）。
    """
    return {"stage": stage, "role": role, "instance": instance,
            "variant": variant, "run_id": run_id, "attempt": attempt + 1}


def render_for_call(*, scenario_id: str, call_meta: dict, k2: str, k3) -> object:
    """按 D5 顺序渲染；返回渲染器的 `RenderResult`。"""
    kernel = load_kernel_manifest()
    k1 = kernel_block_text(kernel)
    manifest = load_manifest(PROMPTS_ROOT / "manifest.json")
    validate_lockfile(PROMPTS_ROOT, manifest)
    entry, _mode = resolve_scenario_for_call(PROMPTS_ROOT / "manifest.json", scenario_id)
    blocks = load_template_blocks(PROMPTS_ROOT, entry)
    blocks = {**blocks, "k1": k1}          # load_template_blocks 只给 role/task ⇒ 补 k1
    return render_prompt(entry=entry, call_meta=call_meta, k2=k2, k3=k3,
                         kernel=kernel, block_texts=blocks)
```
> `sha256_text` 若不在 `compiler.kernel.prompt.renderer` 导出，改从 `compiler.kernel.prompt.canonical` 取（**实施时以实际导出为准**，不得自造哈希口径）。

- [ ] **Step 4: Run test to verify it passes**

Run: `python3 -m pytest poc/unified-layer-stack/tests/test_e2e_provider.py -q`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add poc/unified-layer-stack/e2e/provider.py poc/unified-layer-stack/tests/test_e2e_provider.py
git commit -m "feat(e2e): add provider prompt render chain (D5 pinned order)"
```

---

### Task 4: `e2e/provider.py` — HTTP 客户端 + 9 类失败分类 + 脱敏 + 预算硬闸 + 存证

**Files:**
- Modify: `poc/unified-layer-stack/e2e/provider.py`
- Test: `poc/unified-layer-stack/tests/test_e2e_provider.py`

- [ ] **Step 1: Write the failing test** — 断言端口返回**封闭 20 键**、失败分类**恰 9 类**（**不含** `unparseable_response`/`invalid_response_shape`）、脱敏**先于落盘与哈希**、预算超限**不发起请求**：

```python
class ProviderClientTest(unittest.TestCase):
    def test_failure_classes_are_exactly_nine(self):
        self.assertEqual(len(provider.PROVIDER_FAILURE_CLASSES), 9)
        self.assertNotIn("unparseable_response", provider.PROVIDER_FAILURE_CLASSES)
        self.assertNotIn("invalid_response_shape", provider.PROVIDER_FAILURE_CLASSES)

    def test_budget_blocks_before_request(self):
        sent = []
        class _FakeHTTP:
            def post(self, url, *, body, headers, timeout):
                sent.append(url); raise AssertionError("超预算不得发起请求")
        client = provider.LLMClient(config={"limits": {"max_calls": 0}},
                                    transport=_FakeHTTP())
        result = client.call(role="D-SPEC", layer="L1", bundle_view={}, call_meta={})
        self.assertEqual(sent, [])
        self.assertEqual(result["failure_class"], "rate_limited")

    def test_redaction_precedes_hash(self):
        red = provider.redact({"headers": {"Authorization": "Bearer sk-secret"},
                                "url": "https://x/api?token=sk-secret"})
        blob = repr(red)
        self.assertNotIn("sk-secret", blob)

    def test_port_result_has_twenty_keys(self):
        self.assertEqual(len(provider.PORT_RESULT_KEYS), 20)
        self.assertIn("content_hash_mismatches", provider.PORT_RESULT_KEYS)
        self.assertIn("cost_complete", provider.PORT_RESULT_KEYS)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m pytest poc/unified-layer-stack/tests/test_e2e_provider.py -q`
Expected: FAIL — `AttributeError: module 'e2e.provider' has no attribute 'PROVIDER_FAILURE_CLASSES'`

- [ ] **Step 3: Write minimal implementation** — 追加到 `provider.py`：

```python
#: provider 只产 **9 类**传输/协议失败（driver 契约 §5.1）；
#: `unparseable_response` / `invalid_response_shape` 由 change-A 接纳器产出。
PROVIDER_FAILURE_CLASSES = (
    "timeout", "rate_limited", "auth_failed", "endpoint_unreachable", "http_5xx",
    "empty_response", "context_length_exceeded", "content_refused",
    "unexpected_tool_call",
)

#: 端口返回封闭 20 键（driver 契约 §3.3）。
PORT_RESULT_KEYS = (
    "content", "http_status", "observed_model", "usage", "failure_class",
    "request_path", "request_sha256", "response_raw_path", "response_raw_sha256",
    "error_record_path", "prompt_hash", "context_hash", "rendered_context_refs",
    "actual_view_refs", "render_block_hashes", "request_block_hashes",
    "content_hash_mismatches", "latency_ms", "cost_minor", "cost_complete",
)

_SECRET_QUERY_KEYS = ("token", "key", "api_key", "api-key", "access_token", "sig")


def redact(payload: dict) -> dict:
    """脱敏：headers 的 Authorization / URL query 的 secret 键 / 异常消息 / HTTP 错误体。"""
    ...


class LLMClient:
    """单协议最小客户端：无连接池 / 无异步 / 无内置重试器（重试走 `config/` 协议）。"""

    def call(self, *, role, layer, bundle_view, call_meta) -> dict:
        """发一次请求并返回端口 20 键；**不得**吞掉端口违约。"""
        ...
```
> 实施要点：
> - **预算事前硬闸**：`limits.max_calls` 在**发请求前**扣减，超限 ⇒ **不发起**（记 `not_run`，`failure_class="rate_limited"`）。
> - **单点写入**：`request_path` / `response_raw_path` 指向的文件**只由本模块写**；路径**相对 `work_dir`**。
> - **脱敏顺序**：**先脱敏 → 后落盘 → 再算 sha256**（sha256 算的是脱敏后字节）。
> - **请求体**：单 JSON `{"model", "messages", "stream": false}`，**无 `tools` 键**。
> - **响应判定顺序**：`tool_calls` 非空 ⇒ `unexpected_tool_call`（**优先于**空 content 判据）；否则 `choices` 空 / content 空或仅空白 ⇒ `empty_response`。
> - **`data.model` 缺失** ⇒ `observed_model="unverified"` + 记原因（**不**触发 `model_drift_detected`）。

- [ ] **Step 4: Run test to verify it passes**

Run: `python3 -m pytest poc/unified-layer-stack/tests/test_e2e_provider.py -q`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add poc/unified-layer-stack/e2e/provider.py poc/unified-layer-stack/tests/test_e2e_provider.py
git commit -m "feat(e2e): add provider LLM client with 9-class failure taxonomy"
```

---

### Task 5: `e2e/cases.py` — fixture 装载 + 三臂输入构造（共享种子 + 匿名化）

**Files:**
- Create: `poc/unified-layer-stack/e2e/cases.py`
- Create: `poc/unified-layer-stack/fixtures/live/<case_id>/gold.json`
- Create: `poc/unified-layer-stack/fixtures/live/<case_id>/schema/*.json`
- Test: `poc/unified-layer-stack/tests/test_e2e_cases.py`

- [ ] **Step 1: Write the failing test** — 断言三臂种子输入**逐字节相同**、配对键名固定、匿名性、`fixtures/live/` 非空、gold 哨兵不入任何臂输入：

```python
class CasesTest(unittest.TestCase):
    def test_seed_input_is_byte_identical_across_arms(self):
        case = load_case("pairing-001")
        seeds = [case.seed_input(arm=a) for a in ("baseline", "kb_constrained", "world_assisted")]
        blobs = [canonical_json(s["requirement_snapshot"]) for s in seeds]
        self.assertEqual(len(set(blobs)), 1, "三臂种子输入必须逐字节相同")

    def test_meta_vars_are_anonymous(self):
        case = load_case("pairing-001")
        for arm in ("baseline", "kb_constrained", "world_assisted"):
            meta = case.protocol(arm)["meta_vars"]
            self.assertNotIn("arm", meta)
            for value in meta.values():
                for token in ("baseline", "kb_constrained", "world_assisted"):
                    self.assertNotIn(token, value)
            self.assertNotIn("kb", case.protocol(arm)["instance"])
            self.assertNotIn("world", case.protocol(arm)["instance"])

    def test_fixture_dir_non_empty(self):
        root = FIXTURES_ROOT
        self.assertTrue([p for p in root.iterdir() if p.is_dir()],
                        "fixtures/live/ 至少 1 个 case_id")

    def test_pairing_keys_are_fixed(self):
        case = load_case("pairing-001")
        for binding in case.rule_bindings:
            self.assertTrue(set(binding) >= {"rule_id", "kb_claim_id", "world_ref"})
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m pytest poc/unified-layer-stack/tests/test_e2e_cases.py -q`
Expected: FAIL — `ModuleNotFoundError: No module named 'e2e.cases'`

- [ ] **Step 3: Write minimal implementation** — `cases.py` 骨架：

```python
"""case 与 fixture 装载 + 三臂逐臂 `seed_input`/`bundle_view`/`protocol` 构造。

三臂共享**逐字节相同**的处理前种子输入与需求哈希；各臂**各自产出候选图**。
臂名**不得**泄进 prompt（`meta_vars` 逐键相等、值不含臂名；`instance`/`run_id` 匿名且同轮三臂同标识）。
"""
from __future__ import annotations

import json
import pathlib

from unified_layer_poc import bridge
from unified_layer_poc.rules import validate_rule_binding

FIXTURES_ROOT = pathlib.Path(__file__).resolve().parents[1] / "fixtures" / "live"
ARMS = ("baseline", "kb_constrained", "world_assisted")


def load_case(case_id: str) -> "Case":
    """装载 `fixtures/live/<case_id>/`（schema/ + gold.json）。"""
    ...


class Case:
    def seed_input(self, *, arm: str) -> dict:
        """三臂**逐字节相同**的 `seed_input`（含 `protocol`）。"""
        ...

    def bundle_view(self, *, arm: str) -> dict:
        """按臂预过滤后的 `bundle_view`（driver **不再**过滤、不改写）。"""
        ...

    def protocol(self, *, arm: str) -> dict:
        """`protocol`（含 `arm`/`store_root`/`meta_vars`/`id_slots`/冻结 `evaluation_time`）。"""
        ...
```
> 实施要点：
> - 配对关系由 fixture **显式字段**声明，键名固定 `rule_id` ↔ `kb_claim_id` ↔ `world_ref`（**禁止**文本相似/词面匹配）。
> - 每 case 须含**共享规则对 ≥1**、**KB 独有 ≥1**、**world 独有或冲突 ≥1**（防空集平凡通过）。
> - `RuleBinding` 须过 `validate_rule_binding`；世界记录须过生命周期字段 schema（`world_ref`/`world_tier`/`status`/`review_record`/`valid_until`/`as_of`/`source_ref`）。
> - **禁止**复制既有夹具字节（`tests/fixtures/matrices/` 一律不得进第二层）。

- [ ] **Step 4: Run test to verify it passes**

Run: `python3 -m pytest poc/unified-layer-stack/tests/test_e2e_cases.py -q`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add poc/unified-layer-stack/e2e/cases.py poc/unified-layer-stack/fixtures poc/unified-layer-stack/tests/test_e2e_cases.py
git commit -m "feat(e2e): add case/fixture loader with arm-anonymous inputs"
```

---

### Task 6: `e2e/classify.py` — 确定性 gold 比较器 + 失败分类映射

**Files:**
- Create: `poc/unified-layer-stack/e2e/classify.py`
- Test: `poc/unified-layer-stack/tests/test_e2e_classify.py`

- [ ] **Step 1: Write the failing test** — 断言判定**确定性**（无 LLM-as-judge）、三事件独立、比较器命名不与既有模块冲突：

```python
class ClassifyTest(unittest.TestCase):
    def test_compare_to_gold_is_deterministic(self):
        gold = {"case_id": "pairing-001", "arm": "baseline",
                "expected_option_id": "opt-a", "expected_refs": ["rule-1"]}
        candidate = {"selected_option_id": "opt-a", "referenced_refs": ["rule-1"]}
        first = classify.compare_to_gold(candidate, gold)
        second = classify.compare_to_gold(candidate, gold)
        self.assertEqual(first, second)
        self.assertEqual(first["verdict"], "correct")

    def test_refs_mismatch_is_incorrect(self):
        gold = {"case_id": "pairing-001", "arm": "baseline",
                "expected_option_id": "opt-a", "expected_refs": ["rule-1"]}
        candidate = {"selected_option_id": "opt-a", "referenced_refs": ["rule-2"]}
        self.assertEqual(classify.compare_to_gold(candidate, gold)["verdict"], "incorrect")

    def test_no_name_collision_with_existing_modules(self):
        import unified_layer_poc.rules, unified_layer_poc.assess, unified_layer_poc.gate
        for name in ("compare_to_gold", "evaluate_rule_binding"):
            self.assertFalse(hasattr(unified_layer_poc.rules, name))
            self.assertFalse(hasattr(unified_layer_poc.assess, name))
            self.assertFalse(hasattr(unified_layer_poc.gate, name))
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m pytest poc/unified-layer-stack/tests/test_e2e_classify.py -q`
Expected: FAIL — `ModuleNotFoundError: No module named 'e2e.classify'`

- [ ] **Step 3: Write minimal implementation** — `classify.py` 骨架：

```python
"""确定性正确性判定（**不用** LLM-as-judge）+ 失败分类映射。

比较器命名用 `compare_to_gold`，**禁**与 `unified_layer_poc/{rules,assess,gate}.py`
同名（EG3 单实现纪律）。
"""
from __future__ import annotations

#: 11 类封闭失败枚举（未知值使 schema 失败）。
ALL_FAILURE_CLASSES = (
    "timeout", "rate_limited", "auth_failed", "endpoint_unreachable", "http_5xx",
    "empty_response", "context_length_exceeded", "content_refused",
    "unexpected_tool_call",            # ↑ provider 9 类
    "unparseable_response",            # ↓ change-A 接纳器 2 类
    "invalid_response_shape",
)

#: provider 只产前 9 类；后 2 类由 change-A 产出。
PROVIDER_OWNED = ALL_FAILURE_CLASSES[:9]
ADAPTER_OWNED = ALL_FAILURE_CLASSES[9:]


def compare_to_gold(candidate: dict, gold: dict) -> dict:
    """被选 option **与**期望引用集合**全部**匹配才算 `correct`。"""
    ...
```
> 实施要点：`correct_gold` / `published` / `correct_published` 是**三个独立事件**；`correct_published := published ∧ verdict == "correct"`（D7④）⇒ 判定函数只管 `verdict`，`published` 谓词对齐 UL4 重算。

- [ ] **Step 4: Run test to verify it passes**

Run: `python3 -m pytest poc/unified-layer-stack/tests/test_e2e_classify.py -q`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add poc/unified-layer-stack/e2e/classify.py poc/unified-layer-stack/tests/test_e2e_classify.py
git commit -m "feat(e2e): add deterministic gold comparator and failure taxonomy"
```

---

### Task 7: `e2e/arms.py` — 三臂 + hypothesis_draft 编排（调 change-A `run_one_arm`）

**Files:**
- Create: `poc/unified-layer-stack/e2e/arms.py`
- Test: `poc/unified-layer-stack/tests/test_e2e_arms.py`

- [ ] **Step 1: Write the failing test** — 断言调 change-A 的**唯一入口**、目录布局钉死（`work_dir` / `store_root` 相对关系）、`hypothesis_draft` 分支独立：

```python
class ArmsTest(unittest.TestCase):
    def test_calls_change_a_run_one_arm(self):
        seen = {}
        class _FakeDriver:
            @staticmethod
            def run_one_arm(*, seed_input, bundle_view, model_port, work_dir):
                seen["call"] = dict(seed_input=seed_input, bundle_view=bundle_view,
                                    model_port=model_port, work_dir=work_dir)
                return {"release_result": {"release_present": False}}
        arms.run_arm(arm="baseline", case=load_case("pairing-001"),
                     model_port=object(), live_run_dir=tmpdir, driver=_FakeDriver)
        self.assertIn("call", seen)
        self.assertEqual(set(seen["call"]), {"seed_input", "bundle_view", "model_port", "work_dir"})

    def test_work_dir_and_store_root_layout(self):
        # work_dir = <live_run_dir>/work/<sample_key>
        # store_root = <live_run_dir>/work/store/<sample_key>
        self.assertTrue(str(work_dir).endswith("/work/pairing-001/baseline/r0"))
        self.assertTrue(str(store_root).endswith("/work/store/pairing-001/baseline/r0"))

    def test_hypothesis_is_a_separate_branch(self):
        self.assertIn("hypothesis_draft", arms.ARM_NAMES)
        self.assertNotIn("hypothesis_draft", arms.FORMAL_ARMS)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m pytest poc/unified-layer-stack/tests/test_e2e_arms.py -q`
Expected: FAIL — `ModuleNotFoundError: No module named 'e2e.arms'`

- [ ] **Step 3: Write minimal implementation** — `arms.py` 骨架：

```python
"""三臂 + `hypothesis_draft` 演示分支编排；调 change-A 的唯一入口 `run_one_arm`。

⚠️ 以**函数调用**方式调 change-A（**不做子进程、不做端口服务**）。
⚠️ `model_port` 由 `e2e/provider.py` 实现并**注入**；change-A 只调端口、不自己调模型。
"""
from __future__ import annotations

import pathlib

FORMAL_ARMS = ("baseline", "kb_constrained", "world_assisted")
ARM_NAMES = FORMAL_ARMS + ("hypothesis_draft",)


def sample_key(case_id: str, arm: str, repeat_idx: int) -> str:
    """`<case_id>/<arm>/r<repeat_idx>`（D3⑤ 钉死）。"""
    return f"{case_id}/{arm}/r{repeat_idx}"


def work_dir_for(live_run_dir, case_id, arm, repeat_idx) -> pathlib.Path:
    """`<live_run_dir>/work/<sample_key>`。"""
    return pathlib.Path(live_run_dir) / "work" / sample_key(case_id, arm, repeat_idx)


def store_root_for(live_run_dir, case_id, arm, repeat_idx) -> pathlib.Path:
    """`<live_run_dir>/work/store/<sample_key>`（满足 driver 契约 §2.8 越界规则）。"""
    return pathlib.Path(live_run_dir) / "work" / "store" / sample_key(case_id, arm, repeat_idx)


def run_arm(*, arm, case, model_port, live_run_dir, driver) -> dict:
    """跑一臂：构造输入 ⇒ 调 `run_one_arm` ⇒ 返回结果 + 台账。"""
    ...
```
> 实施要点：
> - **每次 `run_one_arm` 调用前断言布局成立**（`store_root.resolve()` 相对 `work_dir.resolve().parent/"store"`），否则 `work_dir_escape`。
> - `bundle_view` 由 change-B **按臂预过滤**后传入（driver 不再过滤、不改写）。
> - `hypothesis_draft` 分支：产出 `proposal_events` → 调 `pollution_verdict` / UL1 ⇒ `proposal_verdict`；其成本与三臂**分栏另计**。

- [ ] **Step 4: Run test to verify it passes**

Run: `python3 -m pytest poc/unified-layer-stack/tests/test_e2e_arms.py -q`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add poc/unified-layer-stack/e2e/arms.py poc/unified-layer-stack/tests/test_e2e_arms.py
git commit -m "feat(e2e): add three-arm orchestration over change-A run_one_arm"
```

---

### Task 8: `e2e/report.py` — 封闭 schema 报告构造器 + `evaluate_live_acceptance`

**Files:**
- Create: `poc/unified-layer-stack/e2e/report.py`
- Test: `poc/unified-layer-stack/tests/test_e2e_report.py`

- [ ] **Step 1: Write the failing test** — 断言封闭 schema（`additionalProperties: false`）、常量字段、§4.2 恒等式、9 项指标形状、UL2 由**唯一** `evaluate_predicate` 得出（spy）：

```python
class ReportTest(unittest.TestCase):
    def test_constant_fields(self):
        report = build_minimal_report(status="skipped", skip_reason="missing_credentials:X")
        self.assertEqual(report["schema_version"], "live-e2e-report/1")
        self.assertEqual(report["layer"], "live_llm")
        self.assertEqual(report["replay_mode"], "non_deterministic_model")
        self.assertEqual(report["s7_release"], "not_evaluated")
        self.assertIs(report["not_claiming_semantic_superiority"], True)
        self.assertIs(report["live_backend_wired"], True)
        self.assertEqual(report["protocol_completed"], report["status"] == "completed")
        self.assertEqual(report["semantic_blind_spots"],
                         matrices.SEMANTIC_BLIND_SPOTS)

    def test_unknown_key_is_rejected(self):
        report = build_minimal_report(status="skipped", skip_reason="x")
        report["unexpected_key"] = 1
        with self.assertRaises(Exception):
            validate_report(report)

    def test_ul2_comes_from_single_evaluate_predicate(self):
        import unified_layer_poc.ul as ul
        calls = []
        original = ul.evaluate_predicate
        def spy(predicate_id, evidence):
            calls.append(predicate_id)
            return original(predicate_id, evidence)
        ul.evaluate_predicate = spy
        try:
            build_minimal_report(status="completed")
        finally:
            ul.evaluate_predicate = original
        self.assertIn("UL2", calls)

    def test_metric_shape(self):
        report = build_minimal_report(status="completed")
        for arm in ("baseline", "kb_constrained", "world_assisted"):
            for metric in report["arms"][arm]["metrics"].values():
                self.assertEqual(set(metric), {"numerator", "denominator", "value"})
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m pytest poc/unified-layer-stack/tests/test_e2e_report.py -q`
Expected: FAIL — `ModuleNotFoundError: No module named 'e2e.report'`

- [ ] **Step 3: Write minimal implementation** — `report.py` 骨架：

```python
"""`live-e2e-report.json` 构造器（**唯一一份**）+ 实跑判定函数。

复用仓内既有 `jsonschema` `Draft202012Validator` + `additionalProperties: false`
（**不新造校验框架**）。`semantic_blind_spots` 引用 `matrices.SEMANTIC_BLIND_SPOTS`
（**唯一常量来源**，只引用不改）。
"""
from __future__ import annotations

from jsonschema import Draft202012Validator

from unified_layer_poc import matrices
from unified_layer_poc.ul import evaluate_predicate   # **唯一** UL2 判定来源

REPORT_SCHEMA_VERSION = "live-e2e-report/1"


def validate_report(report: dict) -> None:
    """封闭 schema 校验；未声明键被拒。"""
    ...


def build_report(*, status, arms, calls, limits, input_hashes, ...) -> dict:
    """构造报告；常量字段逐项落定。"""
    ...


def evaluate_live_acceptance(report: dict) -> str:
    """实跑判定：缺凭据 / 未尝试 ⇒ `not_verified`（**不得** PASS）。"""
    ...
```
> 实施要点：
> - `schema_version` / `layer` / `replay_mode` / `s7_release`（**字符串**）/ `not_claiming_semantic_superiority` / `live_backend_wired` 全部**逐项断言**（含 **skipped** 报告）。
> - **条件键** `proposal_events` / `proposal_verdict` / `handoff_publishable` **只允许**出现在 `arms.hypothesis_draft`；其余三臂出现即「未声明键」⇒ schema 失败。
> - `failed_samples[]` 元素 = `{call_id, failure_class, reason}`（引用 `calls[].call_id`，**不重复存哈希**）。
> - `input_hashes` = 角色 → `{path, sha256}`；`limits` = `{max_calls, max_wall_s, per_call_timeout_s, max_cost_minor}`。
> - `latency_ms` / `tokens` / `calls` 三个统计对象 = `{p50, max, total}`；`tokens` 按调用求和后再取分位；`calls` 只出 `total`。
> - §4.2 恒等式**全整数**逐条成立；skipped ⇒ 各臂 `attempted` 与其余结果计数全 0、`not_run == planned`、`attempt_status == "not_attempted"`。
> - `observed_model == "unverified"` ⇒ **不**触发 `model_drift_detected=true`、**不**降级 `status`，但**必须**记原因。
> - 路径基准：顶层相对 `<out>/<run_id>/`；**例外** —— `calls[]` 内 `request_path`/`response_raw_path`/`error_record_path` 与 `release_result` 的两个路径以 **`work_dir`** 为基准。

- [ ] **Step 4: Run test to verify it passes**

Run: `python3 -m pytest poc/unified-layer-stack/tests/test_e2e_report.py -q`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add poc/unified-layer-stack/e2e/report.py poc/unified-layer-stack/tests/test_e2e_report.py
git commit -m "feat(e2e): add closed-schema live report builder and acceptance judge"
```

---

### Task 9: `unified_layer_poc/exit_codes.py` — `LIVE_*` 四值（纯增）

**Files:**
- Modify: `poc/unified-layer-stack/unified_layer_poc/exit_codes.py`
- Test: `poc/unified-layer-stack/tests/test_e2e_cli.py`

- [ ] **Step 1: Write the failing test** — 断言四态 rc **互不相同**且**第一层既有映射逐字不变**：

```python
class ExitCodesTest(unittest.TestCase):
    def test_four_live_states_are_distinct(self):
        codes = {exit_code_for(o) for o in (
            Outcome.LIVE_COMPLETED, Outcome.LIVE_SKIPPED,
            Outcome.LIVE_PARTIAL, Outcome.LIVE_FAILED)}
        self.assertEqual(len(codes), 4)
        self.assertEqual(codes, {0, 4, 5, 6})

    def test_existing_mapping_unchanged(self):
        self.assertEqual(exit_code_for(Outcome.MATCHED), 0)
        self.assertEqual(exit_code_for(Outcome.PUBLISHED), 0)
        self.assertEqual(exit_code_for(Outcome.MISMATCHED), 1)
        self.assertEqual(exit_code_for(Outcome.INTERNAL_ERROR), 1)
        self.assertEqual(exit_code_for(Outcome.BAD_INPUT), 2)
        self.assertEqual(exit_code_for(Outcome.GATE_BLOCKED), 3)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m pytest poc/unified-layer-stack/tests/test_e2e_cli.py -q`
Expected: FAIL — `AttributeError: type object 'Outcome' has no attribute 'LIVE_COMPLETED'`

- [ ] **Step 3: Write minimal implementation** — `exit_codes.py` **纯增**（既有成员与映射行**逐字不动**）：

```python
class Outcome(Enum):
    """一次 `verify` / `run` 的终态。"""

    MATCHED = "matched"
    MISMATCHED = "mismatched"
    PUBLISHED = "published"
    GATE_BLOCKED = "gate_blocked"
    BAD_INPUT = "bad_input"
    INTERNAL_ERROR = "internal_error"
    # ↓ 第二层 live 四态（纯增；**禁止**借 PUBLISHED 表达 skip/fail）
    LIVE_COMPLETED = "live_completed"
    LIVE_SKIPPED = "live_skipped"
    LIVE_PARTIAL = "live_partial"
    LIVE_FAILED = "live_failed"
```
```python
_EXIT_CODES: dict[Outcome, int] = {
    Outcome.MATCHED: 0,
    Outcome.PUBLISHED: 0,
    Outcome.MISMATCHED: 1,
    Outcome.INTERNAL_ERROR: 1,
    Outcome.BAD_INPUT: 2,
    Outcome.GATE_BLOCKED: 3,
    # ↓ 第二层 live 四态（纯增）
    Outcome.LIVE_COMPLETED: 0,
    Outcome.LIVE_SKIPPED: 4,
    Outcome.LIVE_PARTIAL: 5,
    Outcome.LIVE_FAILED: 6,
}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `python3 -m pytest poc/unified-layer-stack/tests/test_e2e_cli.py -q`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add poc/unified-layer-stack/unified_layer_poc/exit_codes.py poc/unified-layer-stack/tests/test_e2e_cli.py
git commit -m "feat(e2e): add LIVE_* exit codes (0/4/5/6)"
```

---

### Task 10: `run_poc.py` — `--live` 委派 `e2e/` + `live-arms` 场景 + rc 优先级

**Files:**
- Modify: `poc/unified-layer-stack/run_poc.py`
- Test: `poc/unified-layer-stack/tests/test_e2e_cli.py`

- [ ] **Step 1: Write the failing test** — 断言组合矩阵与 rc 优先级（`--out` 非法 / `--run-id` 非法 / `<out>/<run_id>` 已存在 ⇒ **rc=2 先判**；否则 skip(4) → 跑(0/5/6)）；`--live` 搭配非 `live-arms` ⇒ rc=2：

```python
class CliContractTest(unittest.TestCase):
    def test_live_arms_without_live_is_skipped_with_rc4(self):
        code = run_cli(["run", "--scenario", "live-arms", "--out", str(out_root)])
        self.assertEqual(code, 4)
        report = json.loads((out_root / "<run_id>" / "live-e2e-report.json").read_text())
        self.assertEqual(report["status"], "skipped")
        self.assertEqual(report["skip_reason"], "live_not_requested")

    def test_live_with_non_live_arms_is_bad_input(self):
        self.assertEqual(run_cli(["run", "--scenario", "offline-arms", "--live"]), 2)

    def test_out_must_resolve_to_canonical_dir(self):
        self.assertEqual(run_cli(["run", "--scenario", "live-arms", "--live",
                                  "--out", "/tmp/not-canonical"]), 2)

    def test_run_id_traversal_is_rejected(self):
        self.assertEqual(run_cli(["run", "--scenario", "live-arms", "--live",
                                  "--run-id", "../escape"]), 2)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m pytest poc/unified-layer-stack/tests/test_e2e_cli.py -q`
Expected: FAIL — rc 不符（当前 `--live` 走 `live_report.write_live_report` ⇒ rc=0）

- [ ] **Step 3: Write minimal implementation** — `run_poc.py` 改：

```python
LIVE_ARMS_SCENARIO = "live-arms"
LIVE_ARMS_DEFAULT_OUT = REPO_ROOT / "compiler" / "runs" / "unified-layer-poc"
#: `--out` 解析后**必须等于**该绝对路径（基准 = 仓库根）。
LIVE_ARMS_CANONICAL_OUT = LIVE_ARMS_DEFAULT_OUT.resolve()


def _resolve_live_out(raw: str) -> pathlib.Path | None:
    """`--out` 解析基准 = 仓库根；解析后必须等于 canonical 目录，否则 `None`。"""
    candidate = pathlib.Path(raw)
    resolved = (candidate if candidate.is_absolute() else REPO_ROOT / candidate).resolve()
    return resolved if resolved == LIVE_ARMS_CANONICAL_OUT else None


def _run_live_arms(args) -> "Outcome":
    """`live-arms` 场景 handler：委派 `e2e/`（**仅此分支**允许 import `e2e`）。"""
    import importlib
    e2e = importlib.import_module("e2e")            # **仅** `--live` 分支允许
    ...
    return e2e.run_live_arms(...)
```
> 实施要点：
> - **`--live` 搭配非 `live-arms` 场景 ⇒ rc=2**（在既有 `--live` 分支**前**拦截）。
> - **rc 优先级**：`--out` 非法 / `--run-id` 非法（含路径穿越字符 `/`、`..`）/ `<out>/<run_id>` 已存在 ⇒ **rc=2 先判**（此时**不产出报告**、旧字节不变）⇒ 再判 skip（rc=4，**报告照常落盘**）⇒ 跑（0/5/6）。
> - `RDDF_LIVE` **不再被读取**（退役 `live_report.py` 后无读取点）。
> - `--run-id` **已存在**于 CLI（change-A 加的）⇒ **复用**，不重复添加；`:18` PoC 根自举**保留**。
> - `SCENARIO_REGISTRY` **新增** `live-arms` 条目；`MATRIX_REGISTRY` **不动**。

- [ ] **Step 4: Run test to verify it passes**

Run: `python3 -m pytest poc/unified-layer-stack/tests/test_e2e_cli.py -q`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add poc/unified-layer-stack/run_poc.py poc/unified-layer-stack/tests/test_e2e_cli.py
git commit -m "feat(e2e): wire run_poc live-arms scenario to e2e/ with rc precedence"
```

---

### Task 11: 退役 `live_report.py` + 改写 `tests/test_live_report.py` + 同步 `tests/test_cli_contract.py`

**Files:**
- Delete: `poc/unified-layer-stack/unified_layer_poc/live_report.py`
- Modify: `poc/unified-layer-stack/tests/test_live_report.py`
- Modify: `poc/unified-layer-stack/tests/test_cli_contract.py`
- Test: `poc/unified-layer-stack/tests/test_e2e_report.py`

- [ ] **Step 1: Write the failing test** — 断言 `live_report.py` **已不存在**、`RDDF_LIVE` **零读取点**、新报告 schema 生效：

```python
class LiveReportRetiredTest(unittest.TestCase):
    def test_live_report_module_removed(self):
        self.assertFalse((ROOT / "unified_layer_poc" / "live_report.py").exists())

    def test_rddf_live_is_not_read_anywhere(self):
        hits = []
        for path in list((ROOT / "unified_layer_poc").rglob("*.py")) + [ROOT / "run_poc.py"]:
            text = path.read_text(encoding="utf-8")
            if "RDDF_LIVE" in text:
                hits.append(str(path))
        self.assertEqual(hits, [], "RDDF_LIVE 已被废弃（D8③），不得有读取点")
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m pytest poc/unified-layer-stack/tests/test_e2e_report.py -q`
Expected: FAIL — `live_report.py` 仍存在

- [ ] **Step 3: Write minimal implementation** —
> - **删除** `poc/unified-layer-stack/unified_layer_poc/live_report.py`（D2「退役 = 删除文件」）。其 `known_residuals` / `0.0` 占位 / `live_backend_wired: false` 全作废。
> - `matrices.py:61-66` 的 `SEMANTIC_BLIND_SPOTS` **保留**为唯一常量来源（**只引用不改**）。
> - **改写** `tests/test_live_report.py`：旧断言作废 ⇒ 改为断言新 schema（经 `e2e.report`）+ **清空** `ULS_E2E_LLM_*`。
> - **同步** `tests/test_cli_contract.py`：随 `--out`/rc 扩展同步，**不得改既有断言语义**。
> - ⚠️ 删除 `live_report.py` ⇒ `test_guards.py::_runtime_files()` 扫描集少该文件 ⇒ `scan_hash` **现场复算值**随之变化（**非** golden 常量，按「现场复算 == 落盘值」判定 ⇒ 不破归档 AC-1 的「9 条守卫必备」）。
> - ⚠️ `test_guards.py:448-452` 对**全部** `tests/test_*.py` 正则匹配 `UL\d+` 并断言**恰等于** `UL1–UL6` ⇒ 新测试源码**不得出现**字面 `"UL7"`；需要引用时**用拼接**（`"UL" + "7"`）或从文档集合推导。

- [ ] **Step 4: Run test to verify it passes**

Run: `python3 -m pytest poc/unified-layer-stack/tests -q`
Expected: PASS（既有 196 条不回归 + 新增全绿）

- [ ] **Step 5: Commit**

```bash
git add -A poc/unified-layer-stack
git commit -m "refactor(e2e): retire live_report.py and rewrite its test"
```

---

### Task 12: `tests/test_e2e_guards.py` — EG1–EG10 + M1–M10 mutant

**Files:**
- Create: `poc/unified-layer-stack/tests/test_e2e_guards.py`
- Test: `poc/unified-layer-stack/tests/test_e2e_guards.py`

- [ ] **Step 1: Write the failing test** — 断言 EG1–EG10 逐条报**指定错误码**、10 组 mutant 逐个被抓、**扫描覆盖断言**（实际扫到的文件集合覆盖 `unified_layer_poc/**` + `run_poc.py` + `e2e/**`）、既有 9 条 `GUARD_IDS` **仍恰 9 条**：

```python
class E2eGuardsTest(unittest.TestCase):
    def test_existing_guard_ids_still_nine(self):
        self.assertEqual(len(test_guards.GUARD_IDS), 9)

    def test_eg5_allows_only_provider(self):
        # 正例：provider.py 含网络 import ⇒ 不报红
        # 反例：e2e/arms.py 含网络 import ⇒ 报红（指定错误码）
        self.assertEqual(check_e2e_network_imports(FAKE_PROVIDER_OK), [])
        self.assertEqual(check_e2e_network_imports(FAKE_ARMS_BAD),
                         ["EG5_NETWORK_IMPORT_OUTSIDE_PROVIDER"])

    def test_scan_coverage_is_asserted(self):
        scanned = scanned_files()
        self.assertTrue(any("unified_layer_poc" in p for p in scanned))
        self.assertTrue(any(p.endswith("run_poc.py") for p in scanned))
        self.assertTrue(any("e2e" in p for p in scanned))

    def test_mutants_are_caught(self):
        for mutant, expected_code in MUTANT_TABLE.items():
            with self.assertRaises(GuardViolation) as ctx:
                run_guard(mutant)
            self.assertEqual(ctx.exception.code, expected_code)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m pytest poc/unified-layer-stack/tests/test_e2e_guards.py -q`
Expected: FAIL — `ModuleNotFoundError: No module named 'tests.test_e2e_guards'`

- [ ] **Step 3: Write minimal implementation** — `test_e2e_guards.py` 骨架：

```python
"""EG1–EG10 独立守卫面 + M1–M10 mutant 矩阵。

**复用既有检查器**（`compiler/tests/test_single_impl.py::check_domain_imports` +
`test_guards.py` 的正则），**不**为 EG1–EG10 各写一份 AST walker。
**全部在 `tempfile` 合成目录运行**（不污染工作树）。
⚠️ 本文件源码**不得**出现字面 `"UL7"`（`test_guards.py` 对全部 `tests/test_*.py`
匹配 `UL\d+` 并断言恰等于 UL1–UL6）⇒ 用拼接构造目标串。
"""
from __future__ import annotations

import pathlib
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT.parent.parent))

#: 目标串用**拼接**构造（避免字面量被守卫正则命中）。
FORBIDDEN_TOKEN = "UL" + "7"

#: EG5 例外：`e2e/` 内**仅** `provider.py` 允许网络模块 import。
NETWORK_MODULES = ("socket", "urllib", "http", "requests", "httpx", "aiohttp",
                   "ftplib", "smtplib", "telnetlib", "xmlrpc")

#: M1–M10 mutant → 期望错误码（逐个报**指定**错误码）。
MUTANT_TABLE = {
    "M1_network_import_in_arms": "EG5_NETWORK_IMPORT_OUTSIDE_PROVIDER",
    # …（实施时补全 10 条）
}
```
> 实施要点：
> - **扫描覆盖断言**：检查器实际扫到的文件集合**必须覆盖** `unified_layer_poc/**` + `run_poc.py` + `e2e/**`（防「传单文件路径 ⇒ `rglob` 真空绿」陷阱）。
> - **EG1/EG2 复用** `compiler/tests/test_single_impl.py::check_domain_imports`（带 §8.2.1 精确白名单）与 `test_guards.py:56-57,119-136` 的正则。
> - **EG2 不套用** `check_semantic_judge`（会误报合法 gold 比较器）。
> - **动态导入**（`__import__` / `importlib.import_module`）同样计入 EG5 网络检测。
> - 既有 9 条 `GUARD_IDS` **不动**、**不**扩 `_runtime_files()`。

- [ ] **Step 4: Run test to verify it passes**

Run: `python3 -m pytest poc/unified-layer-stack/tests/test_e2e_guards.py -q`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add poc/unified-layer-stack/tests/test_e2e_guards.py
git commit -m "test(e2e): add EG1-EG10 guards with M1-M10 mutant matrix"
```

---

### Task 13: `compiler/tests/test_single_impl.py` — 纯增量扩展（单文件路径输入）

**Files:**
- Modify: `compiler/tests/test_single_impl.py`
- Test: `compiler/tests/test_single_impl.py`

- [ ] **Step 1: Write the failing test** — 断言检查器**支持单文件路径输入**（现状按目录 `rglob`，传文件会**真空绿**）、扩展覆盖 `e2e/**` 与 `run_poc.py`、**既有断言行 `:245,263` 未动**：

```python
class SingleImplIncrementTest(unittest.TestCase):
    def test_checker_accepts_single_file_path(self):
        # 传单文件不得**真空绿**：必须真扫到该文件
        self.assertTrue(scan_single_file(FAKE_BAD_FILE))
        self.assertFalse(scan_single_file(FAKE_GOOD_FILE))

    def test_e2e_and_run_poc_covered(self):
        covered = new_test_targets()
        self.assertTrue(any("e2e" in t for t in covered))
        self.assertTrue(any(t.endswith("run_poc.py") for t in covered))
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m pytest compiler/tests/test_single_impl.py -q`
Expected: FAIL — 单文件路径传入后扫描集为空 ⇒ 真空绿

- [ ] **Step 3: Write minimal implementation** — 改 `compiler/tests/test_single_impl.py`：
> - **纯增量**：新增**独立测试方法**（既有 `:245,263` 断言行**逐字不动**）。
> - 改 `iter_py` / `_scan`：当传入路径是**文件**时，扫描集 = `[该文件]`（**不是**空集）。
> - 新测试方法把 `e2e/**` 与 `run_poc.py` 逐个喂给检查器（**自建文件列表**，不扩既有扫描面）。

- [ ] **Step 4: Run test to verify it passes**

Run: `python3 -m pytest compiler/tests/test_single_impl.py compiler/tests/test_guards.py -q`
Expected: PASS（既有断言不回归）

- [ ] **Step 5: Commit**

```bash
git add compiler/tests/test_single_impl.py
git commit -m "test(single-impl): support single-file scan paths and cover e2e/ + run_poc"
```

---

### Task 14: 离线 stub 真跑（loopback + **不 mock** 的 `provider.py` + 真实三臂编排）

**Files:**
- Create: `poc/unified-layer-stack/tests/_e2e_fixtures.py`
- Create: `poc/unified-layer-stack/tests/test_e2e_stub_run.py`

- [ ] **Step 1: Write the failing test** — 断言 7 个 stub 场景真跑一轮、各臂请求体 K2 集合**严格等于**授权集合、跨臂读取/缓存 = 0、429 双态、**默认路径零触网**：

```python
class StubRunTest(unittest.TestCase):
    def test_default_path_never_imports_e2e(self):
        # 探针：跑默认 pytest 时 `e2e` **不进** sys.modules、socket 连接数 = 0
        self.assertNotIn("e2e", sys.modules)

    def test_full_round_trip_with_real_provider(self):
        with stub_endpoint() as stub:
            report = run_live_arms_with(stub.base_url, case="pairing-001")
            self.assertEqual(report["status"], "completed")
            # 各臂请求体 K2 集合**严格等于**该臂授权集合
            for arm, allowed in stub.allowed_k2.items():
                self.assertEqual(stub.k2_set_for(arm), allowed)

    def test_429_double_state(self):
        with stub_endpoint(rate_limit_on=("baseline", 0)) as stub:
            report = run_live_arms_with(stub.base_url, case="pairing-001")
            arm = report["arms"]["baseline"]
            self.assertEqual(arm["attempted_samples"], 1)
            self.assertEqual(arm["failure_classes"][0], "rate_limited")
            self.assertGreater(arm["not_run_samples"], 0)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m pytest poc/unified-layer-stack/tests/test_e2e_stub_run.py -q`
Expected: FAIL — stub fixture 不存在

- [ ] **Step 3: Write minimal implementation** — `_e2e_fixtures.py` 提供 loopback stub：

```python
"""loopback HTTP stub + 每用例现场构造的夹具（**不** mock `provider.py`）。"""
from __future__ import annotations

import http.server
import pathlib
import threading


class StubEndpoint:
    """`127.0.0.1` HTTP stub：捕获各臂请求体 / 回放预置响应 / 实算 K2 台账。"""

    def __enter__(self) -> "StubEndpoint":
        ...
    def __exit__(self, *exc) -> None:
        ...
```
> 实施要点（**全部**离线入口强制覆写）：
> - **强制**把 `ULS_E2E_LLM_ENDPOINT` 覆写为 loopback 并**清空其余** `ULS_E2E_LLM_*`（含 `--live` 用例 ⇒ 已 export 真凭据的机器上仍**零外连**）。
> - 7 个 stub 场景：正常可判 / 非 JSON 文本（⇒ change-A 接纳器判 `unparseable_response`）/ 超时无响应字节 / 401 / 429 / 含 `tool_calls` / hypothesis 提议响应。
> - **跨臂读取尝试 / 缓存命中**由**网关台账实算**（不采信自报字段）。
> - `baseline` 授权 K2 集合 = 0 条（无 KB/world）；`kb_constrained` 仅授权 KB；`world_assisted` 仅授权 world。

- [ ] **Step 4: Run test to verify it passes**

Run: `python3 -m pytest poc/unified-layer-stack/tests/test_e2e_stub_run.py -q`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add poc/unified-layer-stack/tests/_e2e_fixtures.py poc/unified-layer-stack/tests/test_e2e_stub_run.py
git commit -m "test(e2e): add loopback stub round-trip with real provider"
```

---

### Task 15: 两层隔离三组断言 + 第一层产物禁键

**Files:**
- Create: `poc/unified-layer-stack/tests/test_e2e_isolation.py`
- Test: `poc/unified-layer-stack/tests/test_e2e_isolation.py`

- [ ] **Step 1: Write the failing test** — 断言①独立沙箱重算第一层（`gate_decision_hash` + 排除 `{telemetry, envelope_hash}` 的 envelope 哈希一致）②`gate.py`/`assess.py`/`rules.py`/`ul.py` 相对 base **零 diff** ③注入 live 报告 ⇒ 被拒或零影响 ④第一层产物禁键交集为空：

```python
class IsolationTest(unittest.TestCase):
    def test_first_layer_recompute_is_identical(self):
        before = recompute_first_layer_in_sandbox()
        run_live_arms_with(stub.base_url, case="pairing-001")
        after = recompute_first_layer_in_sandbox()
        self.assertEqual(before["gate_decision_hash"], after["gate_decision_hash"])
        self.assertEqual(before["envelope_hash_without_telemetry"],
                         after["envelope_hash_without_telemetry"])

    def test_gate_modules_are_zero_diff(self):
        for name in ("gate.py", "assess.py", "rules.py", "ul.py"):
            self.assertEqual(diff_vs_base(name), "", f"{name} 相对 base 必须零 diff")

    def test_first_layer_artifacts_have_no_live_keys(self):
        for report_path in first_layer_reports():
            data = json.loads(report_path.read_text(encoding="utf-8"))
            self.assertEqual(FORBIDDEN_TOP_KEYS & set(data), set())
            self.assertNotEqual(data.get("replay_mode"), "non_deterministic_model")
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m pytest poc/unified-layer-stack/tests/test_e2e_isolation.py -q`
Expected: FAIL — 模块不存在

- [ ] **Step 3: Write minimal implementation** — `test_e2e_isolation.py` 骨架：

```python
"""两层隔离三组断言 + §8.6 第一层产物隔离。

⚠️ **禁止**用「live 输入喂 Gate 后 `GateDecision` 字节相等」作判据。
"""
from __future__ import annotations

#: §8.6 禁键 17 项（第一层产物顶层键交集须为空）。
FORBIDDEN_TOP_KEYS = {
    "protocol_completed", "live_call_attempted", "model_drift_detected",
    "not_claiming_semantic_superiority", "correct_gold", "correct_published",
    "failed_samples", "gold_accuracy", "cpc", "publish_rate",
    "hard_rule_violation_rate", "citation_closure_rate", "grade_distribution",
    "block_reason_distribution", "semantic_rubric", "cost", "limits",
}
#: 路径子串（命中数须为 0）。
FORBIDDEN_PATH_SUBSTRINGS = ("reports/live", "compiler/runs/unified-layer-poc",
                              "e2e/", "live-e2e-report.json")
```
> 实施要点：
> - 独立沙箱重算：**子进程** + 临时 out + **指定的第一层重算命令**（不是同进程内重跑）。
> - `gate.py`/`assess.py`/`rules.py`/`ul.py` 零 diff 基准 = **D1 基准**（`b50e22e`）。
> - 注入反例：向 Gate/矩阵 handler 注入 live 报告路径/字段 ⇒ 被拒或**零影响**。
> - ⚠️ **不得**为过此断言去改 `matrices.py`。

- [ ] **Step 4: Run test to verify it passes**

Run: `python3 -m pytest poc/unified-layer-stack/tests/test_e2e_isolation.py -q`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add poc/unified-layer-stack/tests/test_e2e_isolation.py
git commit -m "test(e2e): assert two-layer isolation and first-layer artifact purity"
```

---

### Task 16: 产物边界 + `receipt.json` 回执

**Files:**
- Create: `poc/unified-layer-stack/tests/test_e2e_receipt.py`
- Modify: `poc/unified-layer-stack/e2e/report.py`
- Test: `poc/unified-layer-stack/tests/test_e2e_receipt.py`

- [ ] **Step 1: Write the failing test** — 断言产物**零偏离**落点、**回执键封闭**且与报告 `calls[]` **逐条一一对账**、**不含任何正文**、`<live_run_dir>` 之外目录字节哈希不变：

```python
class ReceiptTest(unittest.TestCase):
    def test_receipt_keys_are_closed(self):
        receipt = json.loads((live_run_dir / "receipt.json").read_text(encoding="utf-8"))
        self.assertEqual(set(receipt), {"schema_version", "calls", "metrics_summary"})
        for call in receipt["calls"]:
            self.assertEqual(set(call), {"call_id", "request_sha256", "response_raw_sha256",
                                         "prompt_hash", "context_hash"})

    def test_receipt_matches_report_calls_one_by_one(self):
        receipt = json.loads((live_run_dir / "receipt.json").read_text(encoding="utf-8"))
        report = json.loads((live_run_dir / "live-e2e-report.json").read_text(encoding="utf-8"))
        self.assertEqual([c["call_id"] for c in receipt["calls"]],
                         [c["call_id"] for c in report["calls"]])
        for rc, pc in zip(receipt["calls"], report["calls"]):
            self.assertEqual(rc["request_sha256"], pc["request_sha256"])

    def test_no_prompt_or_response_body_in_receipt(self):
        raw = (live_run_dir / "receipt.json").read_text(encoding="utf-8")
        self.assertNotIn("messages", raw)
        self.assertNotIn("choices", raw)

    def test_store_roots_stay_inside_live_run_dir(self):
        for root in collect_store_roots():
            self.assertTrue(str(root).startswith(str(live_run_dir / "work" / "store")))
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m pytest poc/unified-layer-stack/tests/test_e2e_receipt.py -q`
Expected: FAIL — 无回执产物

- [ ] **Step 3: Write minimal implementation** — 在 `e2e/report.py` 追加回执构造：

```python
def build_receipt(*, calls: list, metrics_summary: dict) -> dict:
    """最小哈希回执（键封闭；**不含任何 prompt/response 正文**）。"""
    return {
        "schema_version": "live-e2e-receipt/1",
        "calls": [{"call_id": c["call_id"], "request_sha256": c["request_sha256"],
                   "response_raw_sha256": c["response_raw_sha256"],
                   "prompt_hash": c["prompt_hash"], "context_hash": c["context_hash"]}
                  for c in calls],
        "metrics_summary": metrics_summary,
    }
```
> 实施要点：
> - 产物**零偏离**落 `compiler/runs/unified-layer-poc/<run_id>/`（`.gitignore` 已覆盖 ⇒ `git ls-files` 不含）。
> - `official/`/`staging/`/`draft/`/`release/`/`quarantine/` **仅**出现在 `<live_run_dir>/work/` 内。
> - **运行代码不写 `.rddf/`**（只生成 `<live_run_dir>/receipt.json`）。
> - 报告**原子写**、**不静默覆盖**（已存在 ⇒ rc=2 且旧字节不变）。

- [ ] **Step 4: Run test to verify it passes**

Run: `python3 -m pytest poc/unified-layer-stack/tests/test_e2e_receipt.py -q`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add poc/unified-layer-stack/e2e/report.py poc/unified-layer-stack/tests/test_e2e_receipt.py
git commit -m "feat(e2e): add hash-only receipt and artifact boundary enforcement"
```

---

### Task 17: T1–T16 判据自测样例（逐项挂到对应 AC）

**Files:**
- Create: `poc/unified-layer-stack/tests/test_e2e_acceptance_samples.py`
- Test: `poc/unified-layer-stack/tests/test_e2e_acceptance_samples.py`

- [ ] **Step 1: Write the failing test** — 契约 §9 的 **T1–T16** 全部按期望结论通过，且**逐项挂到对应 AC**（T1 → AC-B6/B7/B8，**只调消费报告的纯校验函数**并断言**实跑判定函数** `e2e/report.py::evaluate_live_acceptance` 输出 `not_verified`；**T1 不引用本 AC 自身**，避免循环自证）：

```python
class AcceptanceSamplesTest(unittest.TestCase):
    def test_t1_skipped_report_is_not_verified(self):
        report = build_minimal_report(status="skipped", skip_reason="missing_credentials:X")
        validate_report(report)                       # 纯校验函数
        self.assertEqual(report_module.evaluate_live_acceptance(report), "not_verified")

    def test_t2_t3_zero_numerator_is_not_undefined(self):
        self.assertEqual(metric_value(0, 10), 0.0)
        self.assertEqual(metric_value(0, 0), "undefined")

    def test_t5_response_raw_may_be_null(self):
        sample = failed_sample_with_null_raw()
        self.assertIsNone(sample["response_raw_path"])
        self.assertTrue(sample["error_record_path"])

    def test_t9_attempted_one_calls_two(self):
        sample = attempted_one_calls_two()
        self.assertEqual(sample["attempted_samples"], 1)
        self.assertEqual(sample["llm_calls_made"], 2)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m pytest poc/unified-layer-stack/tests/test_e2e_acceptance_samples.py -q`
Expected: FAIL — 模块不存在

- [ ] **Step 3: Write minimal implementation** — `test_e2e_acceptance_samples.py` 逐条实现 T1–T16（**每条标挂 AC 编号**）：

```python
"""契约 §9 的 T1–T16 自测样例；每条**标挂**对应 AC 编号。

T1 → AC-B6/B7/B8（**只调用消费报告的纯校验函数**；并断言**实跑判定函数**
`e2e/report.py::evaluate_live_acceptance` 输出 `not_verified`；**T1 不引用本 AC 自身**）
T2/T3 → AC-B7   T4 → AC-B6   T5 → AC-B8   T6 → AC-B12
T7 → AC-B2     T8 → AC-B3     T9 → AC-B6    T10 → AC-B7
T11 → AC-B7 + AC-B14  T12 → AC-B15   T13 → AC-B2  T14 → AC-B7
T15 → AC-B3    T16 → AC-B3
"""
```
> 实施要点：
> - T11（`judged=0` ⇒ `gold_accuracy == "undefined"` 而 `publish_rate == 0.0`）⇒ **实跑 AC-R1 判不通过**。
> - T12 → §8.6 第一层产物隔离（复用 Task 15 的断言）。
> - T13 → §8.2.1 白名单不误伤 + 白名单外 `sys.path` 写入判红。
> - T14 → 9 项指标原始输入字段**无悬空引用**（逐项核对契约 §2.2 DTO / §4 schema 已声明字段）。
> - T16 → hypothesis 提议 ⇒ UL1 可算 + **无** `release/`。

- [ ] **Step 4: Run test to verify it passes**

Run: `python3 -m pytest poc/unified-layer-stack/tests/test_e2e_acceptance_samples.py -q`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add poc/unified-layer-stack/tests/test_e2e_acceptance_samples.py
git commit -m "test(e2e): add T1-T16 acceptance samples mapped to AC"
```

---

### Task 18: 边界断言（AC-B1）+ 守卫兼容 + 收口回归

**Files:**
- Create: `poc/unified-layer-stack/tests/test_e2e_boundary.py`
- Test: `poc/unified-layer-stack/tests/test_e2e_boundary.py`

- [ ] **Step 1: Write the failing test** — 断言 AC-B1 三集合并列判：新增/修改**仅限 D2 白名单内的纯增**、删除**仅** `live_report.py`、`examples/`/`workflow-transformer/`/`compiler/`（除白名单增量）**零 diff**、`docs/adr/**` 与 `docs/architecture/**` 相对 D1 基准**零 diff**、仓库顶层目录集合**无新增**：

```python
class BoundaryTest(unittest.TestCase):
    def test_only_whitelisted_additions(self):
        added, modified, deleted = diff_sets_vs_base()
        self.assertTrue(added <= ALLOWED_ADDITIONS, f"白名单外新增: {added - ALLOWED_ADDITIONS}")
        self.assertTrue(modified <= ALLOWED_MODIFICATIONS)
        self.assertEqual(deleted, {"unified_layer_poc/live_report.py"})

    def test_bounded_prefixes_are_zero_diff(self):
        for prefix in ("examples/", "workflow-transformer/"):
            self.assertEqual(diff_vs_base(prefix), "")

    def test_docs_are_zero_diff(self):
        self.assertEqual(diff_vs_base("docs/adr/"), "")
        self.assertEqual(diff_vs_base("docs/architecture/"), "")

    def test_no_new_top_level_dir(self):
        self.assertEqual(top_level_dirs() - BASE_TOP_LEVEL_DIRS, set())
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python3 -m pytest poc/unified-layer-stack/tests/test_e2e_boundary.py -q`
Expected: FAIL — 模块不存在

- [ ] **Step 3: Write minimal implementation** — `test_e2e_boundary.py` 骨架：

```python
"""AC-B1 边界断言：改动面**封闭**在 D2 白名单内。

基准 = D1 基准（`b50e22e`；文档零 diff 基准与 change-A 归档提交上的 `docs/**` 状态**不分歧**）。
"""
from __future__ import annotations

#: D2 白名单（新增 / 改写 / 纯增 / 纯增量）。
ALLOWED_ADDITIONS = {
    "e2e/", "prompts/", "config/", "fixtures/live/", "tests/test_e2e_guards.py",
    # …（实施时按实际新增路径列全）
}
```
> 实施要点：
> - 「新增 = D2 白名单内的**纯增**」；「修改 = D2 白名单内的**纯增**」；「删除 = **仅** `unified_layer_poc/live_report.py`」。
> - 断言用 **diff + 未跟踪非忽略文件枚举**两路并列（`git diff --name-only <base>` + `git ls-files --others --exclude-standard`）。
> - `docs/architecture/unified-layer-poc-predicates.md` 相对 D1 基准**零 diff**。

- [ ] **Step 4: Run test to verify it passes**

Run: `python3 -m pytest poc/unified-layer-stack/tests -q`
Expected: PASS（全量回归绿：既有 196 条 + 新增全绿）

- [ ] **Step 5: Commit**

```bash
git add poc/unified-layer-stack/tests/test_e2e_boundary.py
git commit -m "test(e2e): assert change boundary is closed to D2 whitelist"
```

---

## Self-Review

- [ ] **AC 覆盖对账**：21 条 AC（B1–B15 + R1–R6）逐条映射到 Task —— AC-B1 → T18；AC-B2 → T12/T13/T17；AC-B3 → T14/T17；AC-B4 → T2/T3；AC-B5 → T5/T6/T17；AC-B6 → T8/T17；AC-B7 → T8/T17；AC-B8 → T4/T6/T17；AC-B9 → T9/T10；AC-B10 → T15；AC-B11 → T4/T17；AC-B12 → T16/T17；AC-B13 → T17；AC-B14 → T15/T17；AC-B15 → T17；AC-R1–R6 → T8/T17（**opt-in，不进门禁**）。
- [ ] **D 表覆盖对账**：D1 → T15/T18（基准）；D2 → T1/T11/T18（白名单）；D3 → T5/T7；D4 → T5; D5 → T2/T3；D6 → T4；D7 → T6/T8；D8 → T9/T10；D9 → T4/T6；D10 → T8；D11 → T15/T16；D12 → T12/T13; D13 → T10/T16；D14 → T18（不写 `docs/**`）；D15 → T1/T4；D16 → T1/T4/T8/T12；D17 → 无实施动作（契约留白已由 D7–D10 定案）。
- [ ] **反 slop 自查**：无自造 schema 校验框架（复用 `jsonschema`）；无重写 UL2（调唯一 `evaluate_predicate` + spy 断言）；无通用实验框架（固定 3 臂 + 1 演示分支）；provider 无连接池/异步/内置重试器；`config/` 是协议数值唯一真源（`protocol.md` 无数值）；EG 检查器复用 + 参数化（新增 3–4 个）。
- [ ] **零 diff 面复查**：`gate.py`/`assess.py`/`rules.py`/`ul.py`/`matrices.py`/`docs/**` 均不在任何 Task 的 Files 列表中。
- [ ] **遗留清扫**：本 plan 无 TODO / 占位实现 / 被 skip 的测试 / 临时日志；所有 `…` 均为**实施时补全项**标注，不是半截实现。
