"""design 域子进程适配器（ADR-002 §五.3；ADR-004 §五；design.md D12）。

包装原 `workflow-transformer/design/` 的 7 个原生命令；**不 import** 其任何模块
（一域一个独立子进程，子进程里跑原脚本本身）。原生命令输出为人类可读文本 ⇒
`parse_json=False`，但适配器自身对外回报**纯 JSON 可序列化摘要**（退出码 +
输出完整 SHA-256 + D12 错误码），供上层消费真实退出码（守卫 `native_adapter_really_called`）。
"""
from __future__ import annotations

import json
import pathlib
import sys
import tempfile

from unified_layer_poc.adapters import base

REPO_ROOT = pathlib.Path(__file__).resolve().parents[4]
DEFAULT_DOMAIN_DIR = REPO_ROOT / "workflow-transformer" / "design"

#: 7 个原生命令（顺序与 README 的四级链一致）。
DESIGN_COMMANDS = (
    "validate",
    "project",
    "check_artifacts",
    "ledger",
    "check_ledgers",
    "handoff",
    "check_handoff",
)

#: 投影时钟必须显式注入（ADR-design-004）；固定值保证同图重复跑字节一致。
DEFAULT_DESIGN_ENV = {"PROJECT_CLOCK": "1970-01-01T00:00:00Z"}


class DesignAdapter:
    """包装 design 域原生命令；每次调用都是独立的隔离子进程。"""

    def __init__(self, domain_dir: str | pathlib.Path | None = None) -> None:
        self.domain_dir = pathlib.Path(domain_dir) if domain_dir else DEFAULT_DOMAIN_DIR

    def script_path(self, command: str) -> pathlib.Path:
        if command not in DESIGN_COMMANDS:
            raise ValueError(f"unknown design command: {command!r}")
        return self.domain_dir / f"{command}.py"

    def command(self, command: str, *args: str) -> list[str]:
        """构造 argv（绝对 python + 原脚本 + 参数；不经 shell）。"""
        return [sys.executable, str(self.script_path(command)), *[str(a) for a in args]]

    def run(self, command: str, *args: str, timeout: float = base.DEFAULT_TIMEOUT,
            limit: int = base.DEFAULT_OUTPUT_LIMIT,
            cwd: str | pathlib.Path | None = None,
            path_aliases: dict[str, str] | None = None,
            env_extra: dict[str, str] | None = None) -> dict:
        env = dict(DEFAULT_DESIGN_ENV)
        if env_extra:
            env.update(env_extra)
        res = base.run(
            self.command(command, *args),
            timeout=timeout,
            limit=limit,
            parse_json=False,
            cwd=cwd,
            env_extra=env,
        )
        summary = {
            "command": command,
            "args": [str(a) for a in args],
            "returncode": res.returncode,
            "failure_code": res.failure_code,
            "ok": res.failure_code is None,
        }
        # 输出里出现的**绝对路径**会让哈希随 run 目录漂移 ⇒ 哈希前先按别名归一化
        # （别名只替换路径文本，不改判定语义）。
        stdout, stderr = res.stdout, res.stderr
        for src, dst in (path_aliases or {}).items():
            stdout = stdout.replace(src, dst)
            stderr = stderr.replace(src, dst)
        summary.update(base.output_hashes(stdout, stderr))
        return summary

    def validate_structure(self, graph: dict, *, timeout: float = base.DEFAULT_TIMEOUT) -> dict:
        """对图做 design 域**结构**校验（schema + 引用完整性/端点类型 + 原话保真）。

        隔离子进程内调 `validate.validate_structure`（既有 7 命令不变；不 import 域模块）；
        临时 `graph.json` 写系统临时目录并在 `finally` 删除。
        """
        code = (
            "import json, sys\n"
            "sys.path.insert(0, sys.argv[1])\n"
            "import validate\n"
            "rep = validate.validate_structure(sys.argv[2])\n"
            "fails = int(rep.count('FAIL'))\n"
            "sys.stdout.write(json.dumps({'fail': fails}, ensure_ascii=False))\n"
            "sys.exit(1 if fails else 0)\n"
        )
        tmp_ctx = tempfile.TemporaryDirectory(prefix="ulp-validate-structure-")
        try:
            path = pathlib.Path(tmp_ctx.name) / "graph.json"
            path.write_text(json.dumps(graph, ensure_ascii=False, indent=1) + "\n",
                            encoding="utf-8")
            res = base.run(
                [sys.executable, "-c", code, str(self.domain_dir), str(path)],
                timeout=timeout, parse_json=True, env_extra=dict(DEFAULT_DESIGN_ENV),
            )
        finally:
            tmp_ctx.cleanup()
        payload = res.payload if isinstance(res.payload, dict) else {}
        return {
            "command": "validate_structure",
            "returncode": res.returncode,
            "failure_code": res.failure_code,
            "ok": res.returncode == 0 and res.failure_code is None,
            "fail_count": payload.get("fail"),
        }
