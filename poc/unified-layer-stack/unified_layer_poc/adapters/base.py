"""子进程适配基类（ADR-002 §五.3；ADR-004 §五；design.md D12）。

**环境隔离**（每次调用）：`PYTHONDONTWRITEBYTECODE=1`、`PYTHONPATH=""`、隔离 `cwd`
（默认新建临时目录）、最小 `PATH`/`HOME`、UTF-8 I/O；`start_new_session=True` 以便超时
杀整个进程组（`sh -c "sleep …"` 不会拖住 `communicate`）。

**6 类错误码**（D12，闭合枚举）：`timeout` / `nonzero_exit` / `bad_json` /
`stdout_polluted` / `output_too_large` / `spawn_failed`。
`spawn_failed` 与 `nonzero_exit` **不合并**：前者是环境故障，后者是被测命令的真实失败。
`classify(result)` 返回 `None` 表示成功，否则返回上述之一。

**输出上限**：`limit` 是对 stdout 字节数的上限；超限记为 `output_too_large` 且不解析载荷。
本 PoC 在 `communicate()` 之后施加该上限（非流式早杀）——诚实记录，不冒充流式限流。
"""
from __future__ import annotations

import json
import os
import pathlib
import signal
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from typing import Any

from unified_layer_poc.canonical import sha256_hex

DEFAULT_TIMEOUT = 30.0
DEFAULT_OUTPUT_LIMIT = 4 * 1024 * 1024  # 4 MiB

FAILURE_CODES = (
    "timeout",
    "nonzero_exit",
    "bad_json",
    "stdout_polluted",
    "output_too_large",
    "spawn_failed",
)


@dataclass(frozen=True)
class AdapterResult:
    """一次子进程调用的结果；`failure_code=None` 表示成功。"""

    failure_code: str | None
    returncode: int | None
    stdout: str
    stderr: str
    payload: Any = None
    stdout_bytes: int = 0
    truncated: bool = False


def classify(result: AdapterResult) -> str | None:
    """取结果里的 D12 错误码（成功为 None）。"""
    return result.failure_code


def _isolated_env(home: str, extra: dict[str, str] | None) -> dict[str, str]:
    env = {
        "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
        "HOME": home,
        "LANG": "C",
        "LC_ALL": "C",
        "TZ": "UTC",
        "PYTHONIOENCODING": "utf-8",
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONPATH": "",
    }
    if extra:
        env.update({str(k): str(v) for k, v in extra.items()})
    return env


def _parse_stdout(text: str) -> tuple[Any, bool]:
    try:
        return json.loads(text), True
    except (ValueError, TypeError):
        return None, False


def run(
    command: list[str] | tuple[str, ...],
    *,
    timeout: float = DEFAULT_TIMEOUT,
    limit: int = DEFAULT_OUTPUT_LIMIT,
    cwd: str | pathlib.Path | None = None,
    stdin: str | bytes | None = None,
    parse_json: bool = True,
    env_extra: dict[str, str] | None = None,
) -> AdapterResult:
    """在隔离子进程中运行 `command` 并按 D12 分类结果。"""
    argv = [str(a) for a in command]
    if not argv:
        raise ValueError("empty adapter command")

    tmp_ctx = tempfile.TemporaryDirectory(prefix="ulp-adapter-cwd-") if cwd is None else None
    run_cwd = pathlib.Path(cwd) if cwd is not None else pathlib.Path(tmp_ctx.name)
    data = stdin.encode("utf-8") if isinstance(stdin, str) else stdin
    env = _isolated_env(str(run_cwd), env_extra)

    try:
        try:
            proc = subprocess.Popen(
                argv,
                stdin=subprocess.PIPE if data is not None else subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                cwd=str(run_cwd),
                env=env,
                start_new_session=True,
            )
        except (FileNotFoundError, PermissionError, OSError):
            return AdapterResult("spawn_failed", None, "", "")

        try:
            out, err = proc.communicate(input=data, timeout=timeout)
        except subprocess.TimeoutExpired:
            try:
                os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
            except (ProcessLookupError, PermissionError):
                proc.kill()
            try:
                out, err = proc.communicate(timeout=1.0)
            except subprocess.TimeoutExpired:  # pragma: no cover - 防御分支
                out, err = b"", b""
            text_out = out.decode("utf-8", errors="replace")[:limit]
            return AdapterResult("timeout", proc.returncode, text_out,
                                 err.decode("utf-8", errors="replace"),
                                 truncated=len(out) > limit)

        stdout_bytes = len(out)
        if stdout_bytes > limit:
            return AdapterResult(
                "output_too_large", proc.returncode,
                out[:limit].decode("utf-8", errors="replace"),
                err.decode("utf-8", errors="replace")[:limit],
                stdout_bytes=stdout_bytes, truncated=True,
            )

        text_out = out.decode("utf-8", errors="replace")
        text_err = err.decode("utf-8", errors="replace")
        payload = None
        if parse_json and text_err.strip() == "":
            parsed, ok = _parse_stdout(text_out)
            if ok:
                payload = parsed

        if proc.returncode != 0:
            return AdapterResult("nonzero_exit", proc.returncode, text_out, text_err,
                                 payload=payload, stdout_bytes=stdout_bytes)
        if text_err.strip() != "":
            return AdapterResult("stdout_polluted", proc.returncode, text_out, text_err,
                                 stdout_bytes=stdout_bytes)
        if parse_json and payload is None:
            return AdapterResult("bad_json", proc.returncode, text_out, text_err,
                                 stdout_bytes=stdout_bytes)
        return AdapterResult(None, proc.returncode, text_out, text_err,
                             payload=payload, stdout_bytes=stdout_bytes)
    finally:
        if tmp_ctx is not None:
            tmp_ctx.cleanup()


def output_hashes(stdout: str, stderr: str) -> dict[str, str]:
    """适配器对外回报的输出哈希（完整 SHA-256，不截断）。"""
    return {
        "stdout_sha256": "sha256:" + sha256_hex(stdout.encode("utf-8")),
        "stderr_sha256": "sha256:" + sha256_hex(stderr.encode("utf-8")),
    }


class Adapter:
    """默认适配器（无域绑定）；`run` 即模块级 `run`。"""

    def run(self, command, **kwargs) -> AdapterResult:  # noqa: D401 - 委托
        return run(command, **kwargs)


__all__ = [
    "Adapter", "AdapterResult", "DEFAULT_OUTPUT_LIMIT", "DEFAULT_TIMEOUT",
    "FAILURE_CODES", "classify", "output_hashes", "run",
]

if __name__ == "__main__":  # pragma: no cover
    sys.exit(0)
