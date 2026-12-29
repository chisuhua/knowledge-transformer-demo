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
    run.add_argument("--run-id", default=None, dest="run_id")
    run.add_argument("--case", default=None, dest="case")
    return parser


REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
OFFLINE_ARMS_DEFAULT_OUT = REPO_ROOT / "compiler" / "runs" / "unified-layer-poc"


def _run_offline_arms(args) -> "Outcome":
    """`offline-arms` 场景 handler（§7）：patch 文本强制过唯一接纳器；确定性可复算。"""
    from unified_layer_poc import driver, offline_scenarios
    from unified_layer_poc.assess import StructuredInputError

    case_id = args.case or "positive"
    if case_id not in offline_scenarios.SCENARIOS:
        return Outcome.BAD_INPUT
    out_root = pathlib.Path(args.out)
    seed_input, view = offline_scenarios.build_seed_input(
        store_root=str(out_root / "_probe_" / "store"), case_id=case_id)
    run_id = args.run_id or driver.derive_run_id(seed_input)
    if (not run_id or run_id in (".", "..") or "/" in run_id or "\\" in run_id
            or ".." in run_id):
        return Outcome.BAD_INPUT
    work_dir = out_root / run_id
    if work_dir.exists():
        return Outcome.BAD_INPUT
    work_dir.mkdir(parents=True, exist_ok=True)
    seed_input, view = offline_scenarios.build_seed_input(
        store_root=str(work_dir / "store"), case_id=case_id)
    port = offline_scenarios.make_scenario_port(case_id=case_id, work_dir=work_dir)
    try:
        result = driver.run_one_arm(
            seed_input=seed_input, bundle_view=view, model_port=port, work_dir=work_dir)
    except StructuredInputError:
        return Outcome.BAD_INPUT
    return (Outcome.PUBLISHED if result["release_result"]["release_present"]
            else Outcome.GATE_BLOCKED)


SCENARIO_REGISTRY = {
    "offline-arms": _run_offline_arms,
}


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

    if args.command == "run" and args.scenario == "offline-arms":
        if getattr(args, "live", False):
            return exit_code_for(Outcome.BAD_INPUT)
        if not getattr(args, "out", None):
            args.out = str(OFFLINE_ARMS_DEFAULT_OUT)
    if not getattr(args, "out", None):
        return exit_code_for(Outcome.BAD_INPUT)

    if args.command == "run" and getattr(args, "live", False):
        from unified_layer_poc.live_report import write_live_report
        write_live_report(args.out)
        return exit_code_for(Outcome.PUBLISHED)

    if registry is None:
        from unified_layer_poc.matrices import MATRIX_REGISTRY
        if args.command == "run":
            registry = dict(MATRIX_REGISTRY, **SCENARIO_REGISTRY)
        else:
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
