#!/usr/bin/env python3
"""真实 LLM 端到端示例的共享基础设施。

各示例（design-e2e / knowledge-e2e / 后续新增示例）只保留自己的领域编排；
配置加载、内核 llm-api 调用、模型 JSON 解析、哈希、prompt 制品装载与证据提升
统一放在本模块，避免在示例间复制同一段逻辑。
"""
from __future__ import annotations

import datetime
import hashlib
import itertools
import json
import os
import pathlib
import shutil
import sys
import time
import uuid

REQUIRED_ENV = (
    "E2E_LLM_ENDPOINT",
    "E2E_LLM_API_KEY",
    "E2E_LLM_PROVIDER",
    "E2E_LLM_MODEL",
)


class LiveConfigError(Exception):
    """真实 LLM 配置缺失/非法（fail，不 skip）。"""


class LiveBackendError(Exception):
    """真实后端调用失败。"""


class BudgetExceeded(Exception):
    """模型调用 session 预算耗尽。"""


class SessionBudget:
    """简单 session 预算：发起即计（调用前 consume，失败也计）。"""

    def __init__(self, max_sessions: int):
        if (not isinstance(max_sessions, int) or isinstance(max_sessions, bool)
                or max_sessions < 0):
            raise LiveConfigError("max_sessions 必须是非负整数：%r" % (max_sessions,))
        self.max_sessions = max_sessions
        self.sessions = 0

    def consume(self) -> None:
        if self.sessions >= self.max_sessions:
            raise BudgetExceeded(
                "模型调用 session 数已达上限 %d（ADR-002 §4.1：重试 = 新 session，计入）"
                % self.max_sessions)
        self.sessions += 1


def resolve_max_sessions(cli_value=None, env_value=None, default: int = 9) -> int:
    """CLI > E2E_MAX_SESSIONS > default；非法值抛 LiveConfigError。"""
    if cli_value is not None:
        value, source = cli_value, "--max-sessions"
    else:
        raw = env_value if env_value is not None else os.environ.get("E2E_MAX_SESSIONS")
        if raw is None or str(raw).strip() == "":
            value, source = default, "default"
        else:
            try:
                value = int(str(raw).strip())
            except ValueError as exc:
                raise LiveConfigError("E2E_MAX_SESSIONS 必须是非负整数：%r" % (raw,)) from exc
            source = "E2E_MAX_SESSIONS"
    if not isinstance(value, int) or isinstance(value, bool) or value < 0:
        raise LiveConfigError("%s 必须是非负整数：%r" % (source, value))
    return value


_RUN_ID_COUNTER = itertools.count()


def validate_run_id(run_id: str) -> str:
    """拒绝空串 / 绝对路径 / 路径分隔符 / .. / NUL，防止逃逸 RUNS_ROOT。"""
    if not isinstance(run_id, str) or not run_id:
        raise LiveConfigError("run_id 不能为空")
    if (run_id in (".", "..") or "/" in run_id or "\\" in run_id
            or "\x00" in run_id or pathlib.PurePath(run_id).is_absolute()):
        raise LiveConfigError("run_id 非法：%r" % (run_id,))
    return run_id


def new_run_id(case_id: str) -> str:
    """UTC 时间戳 + pid + 计数器 + 短 uuid；同进程同秒连续调用不碰撞。"""
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%S")
    return "%s-%s-%d-%d-%s" % (case_id, stamp, os.getpid(),
                               next(_RUN_ID_COUNTER), uuid.uuid4().hex[:6])


# ---------------------------------------------------------------- 配置
def load_llm_config(timeout: float | None = None) -> dict:
    """读取 E2E_LLM_* 配置；缺任一环境变量 ⇒ LiveConfigError。"""
    missing = [k for k in REQUIRED_ENV if not os.environ.get(k)]
    if missing:
        raise LiveConfigError(
            "live example requires credentials; fail (not skip). missing: "
            + ", ".join(missing))
    endpoint = os.environ["E2E_LLM_ENDPOINT"].strip()
    provider = os.environ["E2E_LLM_PROVIDER"].strip()
    model = os.environ["E2E_LLM_MODEL"].strip()
    for key, value in (("E2E_LLM_PROVIDER", provider), ("E2E_LLM_MODEL", model)):
        if not value or value.lower() in ("fake", "unknown"):
            raise LiveConfigError(f"{key} 不得为空 / fake / unknown：{value!r}")
    return {
        "endpoint": endpoint,
        "api_key": os.environ["E2E_LLM_API_KEY"],
        "provider": provider,
        "model": model,
        "timeout": float(timeout if timeout is not None
                         else os.environ.get("E2E_LLM_TIMEOUT", "120")),
    }


# ---------------------------------------------------------------- 通用工具
def sha256_bytes(data: bytes) -> str:
    return "sha256:" + hashlib.sha256(data).hexdigest()


def sha256_text(text: str) -> str:
    return sha256_bytes(text.encode("utf-8"))


def sha256_file(path: pathlib.Path) -> str:
    return sha256_bytes(pathlib.Path(path).read_bytes())


def now_utc() -> str:
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def environment_fingerprint(cfg: dict, *, clock: str) -> dict:
    """固定的 8 字段环境指纹；绝不包含 api_key。"""
    return {
        "backend": "llm-api",
        "backend_source": "explicit",
        "provider": cfg["provider"],
        "model": cfg["model"],
        "endpoint": cfg["endpoint"],
        "timeout_s": cfg["timeout"],
        "python": sys.version.split()[0],
        "clock": clock,
    }


def save_call_artifacts(raw_dir: pathlib.Path, label: str, prompt: str,
                        raw_text: str | None = None) -> dict:
    """落盘一次模型调用的 prompt（及可选 raw）并返回路径与 sha256。

    raw_text=None 时只落 prompt（后端失败路径仍需保留 prompt 证据）。
    """
    raw_dir = pathlib.Path(raw_dir)
    raw_dir.mkdir(parents=True, exist_ok=True)
    prompt_path = raw_dir / (label + ".prompt.txt")
    prompt_path.write_text(prompt, encoding="utf-8")
    result = {
        "prompt_path": prompt_path,
        "prompt_sha256": sha256_text(prompt),
    }
    if raw_text is None:
        result["raw_path"] = None
        result["raw_sha256"] = None
    else:
        raw_path = raw_dir / (label + ".txt")
        raw_path.write_text(raw_text, encoding="utf-8")
        result["raw_path"] = raw_path
        result["raw_sha256"] = sha256_text(raw_text)
    return result


def raw_manifest_entries(raw_dir: pathlib.Path) -> list:
    """raw/ 目录下所有文件的规范清单条目（按 name 排序）。"""
    raw_dir = pathlib.Path(raw_dir)
    entries = []
    if raw_dir.is_dir():
        for p in sorted(raw_dir.iterdir(), key=lambda item: item.name):
            if p.is_file():
                data = p.read_bytes()
                entries.append({"name": p.name, "sha256": sha256_bytes(data),
                                "size": len(data)})
    return entries


def extract_json_object(text: str):
    """从模型输出里取 JSON 对象（容忍代码围栏与前后说明文字）。"""
    text = (text or "").strip()
    if text.startswith("```"):
        lines = text.splitlines()
        if lines and lines[0].strip().startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        text = "\n".join(lines).strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    start, end = text.find("{"), text.rfind("}")
    if start >= 0 and end > start:
        return json.loads(text[start:end + 1])
    raise ValueError("模型输出里没有 JSON 对象")


# ---------------------------------------------------------------- 真实 LLM 调用
def call_llm_api(cfg: dict, prompt: str, *, run_id: str,
                 ledger_path: pathlib.Path) -> dict:
    """经内核 llm-api 显式后端调用模型一次（一次调用 = 一个 session）。

    返回 {"raw_text", "provider", "model", "session_id", "raw_output_hash",
    "duration_ms"}；调用失败 / 空文本 / 台账 provider/model 非法 ⇒
    LiveBackendError（异常带 duration_ms 属性，可为 None）。
    """
    from kernel.errors import KernelError
    from kernel.runner import RunOptions, run as run_kernel

    ledger_path = pathlib.Path(ledger_path)
    ledger_path.parent.mkdir(parents=True, exist_ok=True)
    started = time.monotonic()

    def _elapsed_ms() -> int:
        return int((time.monotonic() - started) * 1000)

    def _backend_error(message: str) -> LiveBackendError:
        err = LiveBackendError(message)
        err.duration_ms = _elapsed_ms()
        return err

    try:
        result = run_kernel(RunOptions(
            ledger_path=ledger_path,
            profile="standalone",
            backend="llm-api",
            backend_source="explicit",
            run_id=run_id,
            clock="1970-01-01T00:00:00Z",
            fragments=[prompt],
            backend_kwargs={
                "endpoint": cfg["endpoint"],
                "api_key": cfg["api_key"],
                "provider": cfg["provider"],
                "model": cfg["model"],
                "timeout": cfg["timeout"],
            },
        ))
    except (KernelError, ValueError, OSError) as exc:
        raise _backend_error("llm-api 调用失败：%s" % exc) from exc
    if result.get("failed"):
        raise _backend_error("llm-api run failed：%s" % result.get("reason", ""))
    raw_text = result.get("patch") or ""
    if not raw_text.strip():
        raise _backend_error("模型返回空文本")
    called = [e for e in result.get("events", [])
              if e.get("event") == "model_called" and e.get("run_id") == run_id]
    payload = called[-1]["payload"] if called else {}
    provider = str(payload.get("provider", ""))
    model = str(payload.get("model", ""))
    if not provider or provider.strip().lower() in ("fake", "unknown"):
        raise _backend_error("台账 provider 非法：%r" % provider)
    if not model or model.strip().lower() in ("fake", "unknown"):
        raise _backend_error("台账 model 非法：%r" % model)
    return {
        "raw_text": raw_text,
        "provider": provider,
        "model": model,
        "session_id": payload.get("session_id", ""),
        "raw_output_hash": payload.get("raw_output_hash"),
        "duration_ms": _elapsed_ms(),
    }


# ---------------------------------------------------------------- prompt 制品
def load_prompt_manifest(prompts_dir: pathlib.Path, *, runtime: bool = False,
                         repo_root: pathlib.Path | None = None) -> dict:
    """装载 prompt manifest；runtime=True 时走内核运行时根校验入口。"""
    from kernel.prompt.manifest import load_manifest, load_runtime_manifest
    prompts_dir = pathlib.Path(prompts_dir)
    manifest_path = prompts_dir / "manifest.json"
    if runtime:
        return load_runtime_manifest(manifest_path, repo_root=repo_root)
    return load_manifest(manifest_path)


def load_prompt_blocks(prompts_dir: pathlib.Path, entry: dict) -> dict:
    """读取某 scenario 的 role/task 模板块（去尾随换行）。"""
    from kernel.prompt.manifest import load_template_blocks
    return load_template_blocks(pathlib.Path(prompts_dir), entry)


def compose_prompt(blocks: dict, prompt: str) -> str:
    """把 role/task 制品块与 K2/K3 投影拼成完整模型输入。"""
    return "\n\n".join([blocks["role"], blocks["task"], prompt])


# ---------------------------------------------------------------- 用例 / 证据
def discover_cases(cases_root: pathlib.Path) -> list:
    return sorted(p.parent.name for p in pathlib.Path(cases_root).glob("*/case.json"))


def promote_evidence(run_dir: pathlib.Path, run_id: str,
                     evidence_root: pathlib.Path, *,
                     copy_names=(),
                     copy_artifacts: bool = True,
                     raw_manifest_name: str | None = None,
                     raw_manifest_schema: str = "raw-manifest-v1") -> pathlib.Path:
    """证据提升（显式动作）：复制产物到 evidence/<run_id>/。

    raw_manifest_name 给出时，额外记录 raw/ 文件的 sha256 与大小（raw 本体留在 run 目录）。
    """
    run_dir = pathlib.Path(run_dir)
    dest = pathlib.Path(evidence_root) / run_id
    if dest.exists():
        raise FileExistsError(f"证据目录已存在：{dest}")
    dest.mkdir(parents=True)
    for name in copy_names:
        src = run_dir / name
        if src.is_file():
            shutil.copy2(src, dest / name)
    if copy_artifacts and (run_dir / "artifacts").is_dir():
        shutil.copytree(run_dir / "artifacts", dest / "artifacts")
    if raw_manifest_name:
        raw_files = raw_manifest_entries(run_dir / "raw")
        (dest / raw_manifest_name).write_text(
            json.dumps({"schema": raw_manifest_schema, "files": raw_files},
                       ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8")
    return dest
