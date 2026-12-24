#!/usr/bin/env python3
"""Unified Layer Stack PoC 唯一入口（D5 退出码契约）。

子命令：
  verify --matrix <NAME> --out <dir>        → 0 = 全部期望匹配，1 = 有不匹配
  run --scenario <ID> [--live] --out <dir>  → 0 = 成功发布，3 = 按门禁合法阻断，
                                              2 = 输入/配置非法，1 = 内部异常

退出码只经 `unified_layer_poc.exit_codes.exit_code_for` 取（单点映射）。
真实矩阵由 Task 11 注册；默认 registry 为空 ⇒ 未注册的 matrix/scenario 属 `BAD_INPUT`。
"""
from __future__ import annotations

import argparse
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from unified_layer_poc.exit_codes import Outcome, exit_code_for  # noqa: E402


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="run_poc.py", description="Unified Layer Stack PoC")
    sub = parser.add_subparsers(dest="command")
    verify = sub.add_parser("verify", help="跑一个验收矩阵")
    verify.add_argument("--matrix", required=True)
    verify.add_argument("--out", default=None)
    run = sub.add_parser("run", help="跑一个场景")
    run.add_argument("--scenario", required=True)
    run.add_argument("--out", default=None)
    run.add_argument("--live", action="store_true")
    return parser


def main(argv: list[str] | None = None, registry: dict | None = None) -> int:
    """跑一个子命令并返回退出码。

    `registry` 是显式依赖注入：`{matrix_name | scenario_name: handler}`，handler 返回
    `Outcome`。为空 ⇒ 任何 matrix/scenario 都未注册 ⇒ `BAD_INPUT`。
    """
    argv = list(sys.argv[1:] if argv is None else argv)
    parser = _build_parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:  # argparse 的用法错误（缺必填/未知参数/--help）
        code = exc.code
        if isinstance(code, int) and code in (0, 1, 2, 3):
            return code
        return exit_code_for(Outcome.BAD_INPUT)

    if args.command is None:
        return exit_code_for(Outcome.BAD_INPUT)
    if not getattr(args, "out", None):
        return exit_code_for(Outcome.BAD_INPUT)

    if args.command == "run" and getattr(args, "live", False):
        from unified_layer_poc.live_report import write_live_report
        write_live_report(args.out)
        return exit_code_for(Outcome.PUBLISHED)

    if registry is None:
        from unified_layer_poc.matrices import MATRIX_REGISTRY
        registry = MATRIX_REGISTRY
    key = args.matrix if args.command == "verify" else args.scenario
    handler = registry.get(key)
    if handler is None:
        return exit_code_for(Outcome.BAD_INPUT)
    try:
        outcome = handler(args)
    except Exception:  # noqa: BLE001 - 程序异常一律 INTERNAL_ERROR(rc=1)，不与 GATE_BLOCKED 混用
        return exit_code_for(Outcome.INTERNAL_ERROR)
    return exit_code_for(outcome)


if __name__ == "__main__":
    sys.exit(main())
