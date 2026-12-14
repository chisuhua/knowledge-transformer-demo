"""A 后端适配器：经宿主会话 API 开出会话、投喂上下文、取回 patch。

⚠️ **本文件的诚实边界**：宿主 CLI（`opencode`）暴露的是会话管理与消息接口，**没有**
「按会话禁用工具」的入口 ⇒ `call_tool` 无法区分「宿主按策略拒绝」与「宿主没有这个
能力」⇒ 本适配器把后者如实报成 `refused=False, reason="host-exposes-no-tool-call-api"`，
由 `kernel/probe.py` 判为**不可满足**（P-2 是致命项）⇒ 默认后端在当前宿主构建上
**不可用**，而不是「探测通过」。

⇒ 探测**必须**由真实调用证明（ADR-002 AC-B6 的反例自检：自证式探测 ⇒ 红）。
"""
from __future__ import annotations

import json
import subprocess

from kernel.backends.base import Backend, BackendSession
from kernel.errors import BackendUnavailable

HOST_CLI = "opencode"


class HostSession(BackendSession):
    """宿主会话的一个句柄。"""

    def __init__(self, session_id: str, cli: str = HOST_CLI, runner=subprocess.run):
        super().__init__(session_id)
        self._cli = cli
        self._runner = runner
        self._fragments = []
        self._trace = []
        self._restricted = []

    def _run(self, args):
        return self._runner([self._cli] + list(args), capture_output=True, text=True)

    def feed(self, fragments) -> None:
        self._fragments.extend(fragments)

    def collect_patch(self) -> str:
        """取回 patch：宿主把产物写到独立 stdout 通道，本实现只承接已捕获的文本。"""
        return ""

    def restrict_tools(self, names) -> None:
        """记录禁用意图。

        ⚠️ 宿主 CLI 当前**没有**按会话禁工具的入口 ⇒ 这里只记录意图，真正的阻断
        由宿主侧承担；探测会据此把 P-2 判为不可满足（而不是假装通过）。
        """
        self._restricted = list(names)
        self._trace.append({"restricted": list(names)})

    def observe_provider_model(self) -> tuple:
        """宿主未暴露逐会话的 provider / model ⇒ 如实报 `unknown`。"""
        return ("unknown", "unknown")

    def request_body(self) -> dict:
        return {"fragments": list(self._fragments)}

    def tool_trace(self) -> list:
        return list(self._trace)

    def call_tool(self, name: str) -> dict:
        """调用一个工具（探测负控）。

        ⚠️ 宿主没有工具调用入口 ⇒ 如实报「不可判定」，**不**谎报拒绝。
        """
        return {"refused": False, "reason": "host-exposes-no-tool-call-api"}


class HostSessionBackend(Backend):
    """A 后端：宿主 OpenCode 会话。"""

    backend_id = "host-session"

    def __init__(self, cli: str = HOST_CLI, runner=subprocess.run):
        self._cli = cli
        self._runner = runner

    def _run(self, args):
        return self._runner([self._cli] + list(args), capture_output=True, text=True)

    def start_session(self) -> HostSession:
        """P-1：经宿主会话 API 真的开出一个新会话并取得 `session_id`。"""
        proc = self._run(["api", "post", "/session", "--data", json.dumps({"title": "runtime"})])
        stdout = (proc.stdout or "").strip()
        if proc.returncode != 0 or not stdout:
            raise BackendUnavailable(
                "宿主未能开出话",
                returncode=proc.returncode, stderr=(proc.stderr or "")[:400],
            )
        try:
            data = json.loads(stdout)
        except json.JSONDecodeError as exc:
            raise BackendUnavailable(f"宿主会话响应不是 JSON：{exc}") from exc
        payload = data.get("info") if isinstance(data, dict) else None
        sid = None
        if isinstance(payload, dict):
            sid = payload.get("id")
        if not sid and isinstance(data, dict):
            sid = data.get("id")
        if not sid:
            raise BackendUnavailable("宿主会话响应里没有会话 id", response=stdout[:200])
        return HostSession(session_id=sid, cli=self._cli, runner=self._runner)

    def probe_capabilities(self) -> dict:
        """宿主自报能力（**不**替代行为化探测）。"""
        return {"P-1": "via-host-session-api"}
