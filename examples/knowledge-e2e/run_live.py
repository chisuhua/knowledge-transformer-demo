#!/usr/bin/env python3
"""knowledge 域 E2E 示例 CLI（真实 LLM · llm-api 显式后端）。

用法（需 E2E_LLM_ENDPOINT / E2E_LLM_API_KEY / E2E_LLM_PROVIDER / E2E_LLM_MODEL）：

    python3 examples/knowledge-e2e/run_live.py --list
    python3 examples/knowledge-e2e/run_live.py --case doc-single
    python3 examples/knowledge-e2e/run_live.py --all --promote-evidence

退出码：0 = 所有选用例满足期望；1 = 有用例未满足；2 = 配置/参数错误。
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import harness  # type: ignore


def cmd_list():
    for case_id in harness.discover_cases():
        case = json.loads(harness.case_path(case_id).read_text(encoding="utf-8"))
        print(f"{case.get('case_id', case_id)}\t{case.get('title', '')}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="knowledge 域 E2E 示例（真实 LLM）")
    ap.add_argument("--list", action="store_true", help="列出用例")
    ap.add_argument("--case", action="append", default=[], help="用例 id（可重复）")
    ap.add_argument("--all", action="store_true", help="跑全部用例")
    ap.add_argument("--promote-evidence", action="store_true", help="运行后把证据复制到 examples/knowledge-e2e/evidence/<run_id>/")
    ap.add_argument("--run-id", default=None, help="自定义 run_id（多用例时自动追加 -<case>）")
    ap.add_argument("--max-attempts", type=int, default=3)
    ap.add_argument("--max-sessions", type=int, default=None,
                    help="单用例模型调用 session 上限（默认 E2E_MAX_SESSIONS 或 9）")
    ap.add_argument("--timeout", type=float, default=None,
                    help="单次模型调用超时秒数（默认 E2E_LLM_TIMEOUT 或 120）")
    args = ap.parse_args(argv)

    if args.list:
        cmd_list()
        return 0

    if args.timeout is not None and args.timeout <= 0:
        print("--timeout 必须 > 0", file=sys.stderr)
        return 2
    if args.max_sessions is not None and args.max_sessions < 0:
        print("--max-sessions 必须 >= 0", file=sys.stderr)
        return 2
    if args.run_id is not None:
        try:
            harness.validate_run_id(args.run_id)
        except harness.LiveConfigError as exc:
            print(str(exc), file=sys.stderr)
            return 2

    selected = list(args.case)
    if args.all:
        selected = harness.discover_cases()
    if not selected:
        print("请指定 --case <id> 或 --all（--list 查看用例）", file=sys.stderr)
        return 2

    try:
        for case_id in selected:
            harness.case_path(case_id)
        cfg = harness.load_llm_config(timeout=args.timeout)
        max_sessions = harness.resolve_max_sessions(args.max_sessions)
    except harness.LiveConfigError as exc:
        print(str(exc), file=sys.stderr)
        return 2

    environment = harness.environment_fingerprint(cfg, clock=harness.resolve_clock())
    multiple = len(selected) > 1
    all_ok = True
    for case_id in selected:
        if args.run_id is not None:
            run_id = f"{args.run_id}-{case_id}" if multiple else args.run_id
        else:
            run_id = harness.new_run_id(case_id)
        try:
            harness.validate_run_id(run_id)
        except harness.LiveConfigError as exc:
            print(str(exc), file=sys.stderr)
            return 2
        if (pathlib.Path(harness.RUNS_ROOT) / run_id).exists():
            print(f"run 目录已存在：{run_id}", file=sys.stderr)
            return 2
        answerer = harness.make_live_answerer(cfg, run_id_prefix=run_id)
        try:
            run = harness.run_case(harness.case_path(case_id), answerer=answerer,
                                   run_id=run_id, max_attempts=args.max_attempts,
                                   max_sessions=max_sessions,
                                   environment=environment)
        except FileExistsError as exc:
            print(f"run 目录已存在：{exc}", file=sys.stderr)
            return 2
        except Exception as exc:  # noqa: BLE001 - CLI 汇总
            print(f"[FAIL] {case_id} 运行异常：{exc}", file=sys.stderr)
            all_ok = False
            continue
        ok = run.get("classification") == "ok"
        all_ok = all_ok and ok
        print(f"[{'OK' if ok else 'FAIL'}] case={case_id} classification={run.get('classification')} "
              f"sessions={run.get('model_calls', {}).get('sessions')} run_id={run_id}")
        if args.promote_evidence:
            try:
                dest = harness.promote_evidence(pathlib.Path(harness.RUNS_ROOT) / run_id, run_id)
                print(f"     [evidence] {dest}")
            except FileExistsError as exc:
                print(f"     [evidence] {exc}", file=sys.stderr)
                all_ok = False
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
