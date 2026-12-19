#!/usr/bin/env python3
"""design 域 E2E 示例 CLI（真实 LLM · llm-api 显式后端）。

用法（需 E2E_LLM_ENDPOINT / E2E_LLM_API_KEY / E2E_LLM_PROVIDER / E2E_LLM_MODEL）：

    python3 examples/design-e2e/run_live.py --list
    python3 examples/design-e2e/run_live.py --case notes-offline
    python3 examples/design-e2e/run_live.py --all --promote-evidence

退出码：0 = 所有选用例满足期望；1 = 有用例未满足；2 = 配置/参数错误。
"""
from __future__ import annotations

import argparse
import os
import pathlib
import sys

import harness


def _print_case_list():
    for case_id in harness.discover_cases():
        case = harness.load_case(case_id)
        exp = case.get("expect", {})
        print("%-26s %s" % (case_id, case.get("title", "")))
        print("   requirement: %s" % case["requirement"])
        print("   expect: must_converge=%s accept_unconverged=%s"
              % (exp.get("must_converge"), exp.get("accept_unconverged")))


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="design 域 E2E 示例（真实 LLM）")
    parser.add_argument("--list", action="store_true", help="列出用例")
    parser.add_argument("--case", action="append", default=[], help="用例 id（可重复）")
    parser.add_argument("--all", action="store_true", help="跑全部用例")
    parser.add_argument("--promote-evidence", action="store_true",
                        help="运行后把可审计证据复制到 examples/design-e2e/evidence/<run_id>/")
    parser.add_argument("--run-id", default=None, help="自定义 run_id（多用例时自动追加 -<case>）")
    parser.add_argument("--backend", default="llm-api", help="仅支持 llm-api（显式声明）")
    parser.add_argument("--max-attempts", type=int, default=harness.DEFAULT_MAX_ATTEMPTS)
    parser.add_argument("--max-sessions", type=int, default=None,
                        help="单用例模型调用 session 上限（默认 E2E_MAX_SESSIONS 或 9）")
    parser.add_argument("--timeout", type=float, default=None,
                        help="单次模型调用超时秒数（默认 E2E_LLM_TIMEOUT 或 120）")
    args = parser.parse_args(argv)

    if args.list:
        _print_case_list()
        return 0

    if args.backend != "llm-api":
        print("本示例只使用显式声明的 llm-api 后端；收到 %r" % args.backend, file=sys.stderr)
        return 2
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
            harness.load_case(case_id)
    except harness.LiveConfigError as exc:
        print(str(exc), file=sys.stderr)
        return 2

    try:
        cfg = harness.load_llm_config(timeout=args.timeout)
    except harness.LiveConfigError as exc:
        print(str(exc), file=sys.stderr)
        return 2

    all_ok = True
    for case_id in selected:
        case = harness.load_case(case_id)
        run_id = args.run_id
        multiple = len(selected) > 1
        if run_id is not None and multiple:
            run_id = "%s-%s" % (run_id, case_id)
        if run_id is not None and (pathlib.Path(harness.RUNS_ROOT) / run_id).exists():
            print("run 目录已存在：%s" % run_id, file=sys.stderr)
            return 2
        try:
            summary, run_dir = harness.run_case(
                case, cfg, run_id=run_id,
                max_attempts=args.max_attempts, max_sessions=args.max_sessions)
        except FileExistsError as exc:
            print("run 目录已存在：%s" % exc, file=sys.stderr)
            return 2
        except Exception as exc:  # noqa: BLE001 - CLI 汇总
            print("[FAIL] %s 运行异常：%s" % (case_id, exc), file=sys.stderr)
            all_ok = False
            continue
        ok = harness.case_satisfied(case, summary)
        all_ok = all_ok and ok
        print("[%s] case=%s outcome=%s classification=%s sessions=%s artifacts=%s"
              % ("OK" if ok else "FAIL", case_id, summary["outcome"],
                 summary["failure_classification"], summary["model_calls"]["sessions"],
                 len(summary["artifacts"])))
        print("     run_id=%s dir=%s" % (summary["run_id"], run_dir))
        if summary.get("graph_hash"):
            print("     graph_hash=%s" % summary["graph_hash"])
        for check in summary.get("checks", []):
            if not check["passed"]:
                print("     [check FAIL] %s: %s" % (check["name"], check["detail"]))
        if summary.get("failure_items"):
            for item in summary["failure_items"][:5]:
                print("     [failure] %s %s.%s: %s"
                      % (item["code"], item["target"], item["field"], item["reason"][:160]))
        if args.promote_evidence:
            try:
                dest = harness.promote_evidence(run_dir, summary["run_id"])
                print("     [evidence] %s" % dest)
            except FileExistsError as exc:
                print("     [evidence] %s" % exc, file=sys.stderr)
                all_ok = False
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
