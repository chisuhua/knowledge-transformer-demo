"""design 域 prompt 重试编排（D5=A′：域侧编排 + 协议偏离登记）。

口径：

- attempt 连续递增（1..max_attempts；默认 **3 = 2 次重试**，对齐协议 §6 L2「最多 2 轮」）。
- 上一轮的结构化失败项经可见性过滤（层 1 `filter_visible_failures` + 层 2
  `filter_failure_items`）后作为本轮 `k3`；过滤在**本轮**按当前图重算范围。
- 无失败项 ⇒ 不重试；达上限 ⇒ `retry_exhausted=True`（交调用方按既有 patch 协议 L1/L2 升级）。
- **模块零依赖**：内核 runner 以 `run_one` 注入 ⇒ 模块级不 import kernel（门禁可 importlib 加载）。
- `main()` 是**非 tests** 的产品调用点（门禁的「真实调用点」判据依赖它）⇒ 它是
  `produce_failure_items` 的真实消费者，而不是只有测试在用。

⚠️ 边界（本 change 的显式取舍）：本模块**不做 patch 应用**（模型产出的 patch 落到图上
不在本 change 范围）⇒ 每轮校验的是**当前图状态**，`written_targets` 恒为空
（⇒ 只有可见范围参与过滤）。
"""
from __future__ import annotations

DEFAULT_MAX_ATTEMPTS = 3


def run_prompt_attempts(attempt_fn, *, max_attempts=DEFAULT_MAX_ATTEMPTS):
    """跑 attempt 1..max_attempts。

    `attempt_fn(attempt, k3)` ⇒ `{"ok": bool, "failure_items": tuple}`；
    `failure_items` 是**已过滤**的可见失败项（下一轮的 k3 输入）。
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

    - `run_one(attempt, k3)`：执行一次 prompt 调用（注入 ⇒ 本模块零 kernel 依赖）
    - `validate_graph`：默认用域校验器 `validate.validate`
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
        run_one(attempt, k3, scope)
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
    from kernel.runner import RunOptions, run

    graph_path = pathlib.Path(args.graph)
    # 读集**取自真源**（allowlist 文件），不硬编码：CLI 的读集不得比真源宽
    allowlist = _read_scope(args.role, args.allowlist)
    run_dir = pathlib.Path(args.run_dir) if args.run_dir else graph_path.parent / "runs"
    run_dir.mkdir(parents=True, exist_ok=True)
    ledger_path = run_dir / "events.jsonl"

    def run_one(attempt, k3, scope):
        # K2 字节与 K3 过滤同源（scope 来自同一次 project_role_scope）
        call = PromptCall(domain="design", scenario_id=args.scenario_id, stage=args.stage,
                           role=args.role, instance="default", variant="default",
                           attempt=attempt, version=1, k2=scope["k2"], k3=tuple(k3))
        run(RunOptions(ledger_path=ledger_path, run_id=f"design-{attempt}",
                       profile="standalone",
                       backend="llm-api",
                       backend_kwargs={"endpoint": args.endpoint, "provider": "cli",
                                       "model": "cli"},
                       clock=args.clock,
                       prompt=call))

    attempt_fn = build_domain_attempt_fn(graph_path=str(graph_path), role=args.role,
                                         allowlist=allowlist, run_one=run_one)
    result = run_prompt_attempts(attempt_fn, max_attempts=args.max_attempts)
    print(json.dumps({"attempts": result["attempts"],
                      "retry_exhausted": result["retry_exhausted"],
                      "failure_count": len(result["last"].get("failure_items") or ())
                      if result.get("last") else 0},
                     ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
