"""design 域 prompt 重试编排（D5=A′：域侧编排 + 协议偏离登记）。

口径：

- attempt 连续递增（1..max_attempts；默认 **3 = 2 次重试**，对齐协议 §6 L2「最多 2 轮」）。
- 上一轮的结构化失败项经可见性过滤（层 1 `filter_visible_failures` + 层 2
  `filter_failure_items`）后作为本轮 `k3`；过滤在**本轮**按当前图重算范围。
- 无失败项 ⇒ 不重试；达上限 ⇒ `retry_exhausted=True`（交调用方按既有 patch 协议 L1/L2 升级）。
- **模块零依赖**：内核 runner 以 `run_one` 注入 ⇒ 模块级不 import kernel（门禁可 importlib 加载）。
- `main()` 是**非 tests** 的产品调用点（门禁的「真实调用点」判据依赖它）⇒ 它是
  `produce_failure_items` 的真实消费者，而不是只有测试在用。
- **P-7b 域侧接线（ADR-design-013 §2 / AC-R9）**：每 attempt 由派生纯函数
  `derive_canary_tokens` 产出越权 canary 串并传 `RunOptions.canary_tokens`；
  `run()` 返回 `failed=True` ⇒ 编排级致命（不校验 / 不回喂 K3 / 不续轮）。

⚠️ 边界（本 change 的显式取舍）：本模块**不做 patch 应用**（模型产出的 patch 落到图上
不在本 change 范围）⇒ 每轮校验的是**当前图状态**，`written_targets` 恒为空
（⇒ 只有可见范围参与过滤）。
"""
from __future__ import annotations

DEFAULT_MAX_ATTEMPTS = 3

#: 派生 canary 串为空时写 stderr 的固定标记（AC-R9-7：不得静默空转；不新增台账字段）
CANARY_EMPTY_NOTICE = (
    "canary-empty: derived canary token set is empty; isolation_canary not asserted"
)

#: 写集真源 / schema 枚举来源（相对仓库根）
WRITE_ALLOWLIST_REL = "compiler/domains/design/role_write_allowlist.json"
SCHEMA_DIR_REL = "workflow-transformer/design/schema"


class PromptRunFatal(RuntimeError):
    """一轮 `run()` 返回 `failed=True`（任何原因）⇒ 编排级致命（不校验 / 不回喂 / 不续轮）。"""


def run_prompt_attempts(attempt_fn, *, max_attempts=DEFAULT_MAX_ATTEMPTS):
    """跑 attempt 1..max_attempts。

    `attempt_fn(attempt, k3)` ⇒ `{"ok": bool, "failure_items": tuple}`；
    `failure_items` 是**已过滤**的可见失败项（下一轮的 k3 输入）；
    `attempt_fn` 抛 `PromptRunFatal` ⇒ 异常穿透（编排级致命，不续轮）。
    返回 `{"attempts", "retry_exhausted", "last"}`。
    """
    attempts = 0
    feedback = ()
    last = None
    for attempt in range(1, max_attempts + 1):
        attempts = attempt
        last = attempt_fn(attempt, feedback)
        items = tuple(last.get("failure_items") or ())
        if last.get("ok") or not items:
            return {"attempts": attempts, "retry_exhausted": False, "last": last}
        feedback = items
    return {"attempts": attempts, "retry_exhausted": True, "last": last}


def build_domain_attempt_fn(*, graph_path, role, allowlist, run_one, validate_graph=None):
    """域侧 attempt_fn：跑一轮 prompt → 按当前图重算范围 → 产并过滤失败项。

    - `run_one(attempt, k3, scope, graph)`：执行一次 prompt 调用（注入 ⇒ 本模块零 kernel
      依赖；`graph` 与本轮 `scope` **同一次读入** ⇒ 编排层不重读 `graph_path`）
    - `validate_graph`：默认用域校验器 `validate.validate`
    - `run_one` 返回 `{"failed": True, ...}` ⇒ 编排级致命（`PromptRunFatal`，AC-R9-6）：
      不调 `validate_graph` / `produce_failure_items`、不回喂 K3、不续轮（只看 `failed` 键，
      不按 `reason` 文案、不扫台账 `leaked` 行）
    """
    import json

    import failure_items
    import validate as validate_mod
    from prompt_projection import filter_failure_items, project_role_scope

    def attempt_fn(attempt, k3):
        # 范围先算后跑：K2 字节与 K3 过滤必须**同源**（同一次 project_role_scope 的产物）
        with open(graph_path, encoding="utf-8") as fh:
            graph = json.load(fh)
        scope = project_role_scope(role, graph, allowlist)
        outcome = run_one(attempt, k3, scope, graph)
        if isinstance(outcome, dict) and outcome.get("failed"):
            raise PromptRunFatal(outcome.get("reason") or "run failed")
        report = (validate_graph(graph_path) if validate_graph is not None
                  else validate_mod.validate(graph_path))
        items = failure_items.produce_failure_items(report)
        visible = filter_failure_items(items, visible_targets=scope["visible_targets"],
                                       hidden_markers=scope["hidden_markers"])
        return {"ok": not visible, "failure_items": visible}

    return attempt_fn


#: allowlist 真源（相对仓库根）
ALLOWLIST_REL = "compiler/domains/design/role_read_allowlist.json"


def _read_scope(role, override_path=""):
    """读集取自 allowlist 真源（`read_scopes[role]`）；override 仅供显式指定文件。

    ⚠️ 不硬编码读集：CLI 的读集不得比真源宽（机制真源 §3「prompt 包不得扩大读集」）。
    """
    import json
    import pathlib

    if override_path:
        path = pathlib.Path(override_path)
    else:
        path = pathlib.Path(__file__).resolve().parents[2] / ALLOWLIST_REL
    data = json.loads(path.read_text(encoding="utf-8"))
    scopes = data.get("read_scopes") or {}
    if role not in scopes:
        raise ValueError(f"allowlist 真源里没有角色 {role!r}（合法：{sorted(scopes)}）")
    return list(scopes[role])


def _load_write_allowlist(repo_root):
    """写集真源（canary 写集排除用；纯数据、不定义判定逻辑）。"""
    import json
    import pathlib

    path = pathlib.Path(repo_root) / WRITE_ALLOWLIST_REL
    return json.loads(path.read_text(encoding="utf-8"))


def _collect_schema_enums(schema_dir):
    """从 `design/schema/*.schema.json` 递归收集 `enum` 字符串（资格规则②的公开词表）。"""
    import json
    import pathlib

    enums = set()

    def walk(obj):
        if isinstance(obj, dict):
            values = obj.get("enum")
            if isinstance(values, list):
                enums.update(v for v in values if isinstance(v, str))
            for v in obj.values():
                walk(v)
        elif isinstance(obj, list):
            for v in obj:
                walk(v)

    for path in sorted(pathlib.Path(schema_dir).glob("*.schema.json")):
        walk(json.loads(path.read_text(encoding="utf-8")))
    return frozenset(enums)


def _canary_corpus(rendered_prompt, config_values):
    """碰撞剔除语料（AC-R9-3）= 渲染后 prompt（K1 + D1/D2〔替换 call_meta〕+ K2 + 实际 K3 块）
    + 合法配置值。

    ⚠️ **不得**并入 `final_output` / `tool_trace`（调用后观测面 —— 并入会把真泄漏剔掉 ⇒
    恒假绿）。
    """
    parts = [rendered_prompt or ""]
    parts.extend(str(v) for v in (config_values or ()) if v is not None)
    return "\n".join(parts)


def _next_invocation_index(ledger_path):
    """同 `run_dir` 重跑的 run 命名空间序号（D6：`run_id = design-<N>-<attempt>`）。

    读既有 `events.jsonl` 的 `design-<N>[-<attempt>]` 型 `run_id`，取 `max(N)+1`；
    台账不可解析 ⇒ 不静默吞（与 kernel `Ledger.events()` 同口径抛出）。
    """
    import json
    import pathlib
    import re

    pattern = re.compile(r"^design-(\d+)(?:-\d+)?$")
    path = pathlib.Path(ledger_path)
    highest = 0
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            match = pattern.match(str(row.get("run_id", "")))
            if match:
                highest = max(highest, int(match.group(1)))
    return highest + 1


def main(argv=None):
    """CLI 产品入口：跑一次带重试的 design prompt 调用（内核 import 内联在函数内）。"""
    import argparse
    import json
    import pathlib
    import sys

    # CLI 自带内核路径（产品入口必须能直接运行，不依赖调用方设 PYTHONPATH）
    repo_root = pathlib.Path(__file__).resolve().parents[2]
    compiler_dir = str(repo_root / "compiler")
    if compiler_dir not in sys.path:
        sys.path.insert(0, compiler_dir)

    parser = argparse.ArgumentParser(description="design prompt 重试入口")
    parser.add_argument("--graph", required=True, help="design 图路径")
    parser.add_argument("--endpoint", required=True, help="llm-api endpoint")
    parser.add_argument("--role", default="specifier", help="角色名")
    parser.add_argument("--allowlist", default="", help="节点类型 allowlist（JSON 数组文件）")
    parser.add_argument("--scenario-id", default="design-specifier-draft")
    parser.add_argument("--stage", default="S1_SPEC_DRAFT")
    parser.add_argument("--max-attempts", type=int, default=DEFAULT_MAX_ATTEMPTS)
    parser.add_argument("--run-dir", default="", help="台账与 raw 快照目录（默认 <graph 目录>/runs）")
    parser.add_argument("--clock", default=None, help="规范时钟串（YYYY-MM-DDTHH:MM:SSZ）")
    args = parser.parse_args(argv)

    from kernel.prompt import PromptCall
    from kernel.runner import RunOptions, render_call, run

    graph_path = pathlib.Path(args.graph)
    # 读集**取自真源**（allowlist 文件），不硬编码：CLI 的读集不得比真源宽
    allowlist = _read_scope(args.role, args.allowlist)
    write_allowlist = _load_write_allowlist(repo_root)
    schema_enums = _collect_schema_enums(repo_root / SCHEMA_DIR_REL)
    run_dir = pathlib.Path(args.run_dir) if args.run_dir else graph_path.parent / "runs"
    run_dir.mkdir(parents=True, exist_ok=True)
    ledger_path = run_dir / "events.jsonl"
    invocation = _next_invocation_index(ledger_path)

    def run_one(attempt, k3, scope, graph):
        from prompt_projection import derive_canary_tokens

        run_id = f"design-{invocation}-{attempt}"
        # K2 字节与 K3 过滤同源（scope 来自同一次 project_role_scope；graph 同次读入）
        call = PromptCall(domain="design", scenario_id=args.scenario_id, stage=args.stage,
                          role=args.role, instance="default", variant="default",
                          attempt=attempt, version=1, k2=scope["k2"], k3=tuple(k3))
        options = RunOptions(ledger_path=ledger_path, run_id=run_id,
                             profile="standalone",
                             backend="llm-api",
                             backend_kwargs={"endpoint": args.endpoint, "provider": "cli",
                                             "model": "cli"},
                             clock=args.clock,
                             prompt=call)
        # 碰撞语料：与 `_prepare_prompt` 同函数渲染（`render_call`，不落盘）
        rendered, _prompt_source = render_call(options)
        config_values = (args.endpoint, "cli", "cli", args.scenario_id, args.stage,
                         args.role, "default", "default", args.clock or "", run_id)
        corpus = _canary_corpus(rendered.prompt, config_values)
        # 每 attempt 重算（K3 逐轮变化，不缓存首轮）
        tokens = derive_canary_tokens(args.role, graph, allowlist, write_allowlist,
                                      schema_enums=schema_enums, corpus=corpus)
        if not tokens:
            print(CANARY_EMPTY_NOTICE, file=sys.stderr)
        options.canary_tokens = tokens
        return run(options)

    attempt_fn = build_domain_attempt_fn(graph_path=str(graph_path), role=args.role,
                                         allowlist=allowlist, run_one=run_one)
    try:
        result = run_prompt_attempts(attempt_fn, max_attempts=args.max_attempts)
    except PromptRunFatal as exc:
        print(str(exc), file=sys.stderr)
        return 1
    print(json.dumps({"attempts": result["attempts"],
                      "retry_exhausted": result["retry_exhausted"],
                      "failure_count": len(result["last"].get("failure_items") or ())
                      if result.get("last") else 0},
                     ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
