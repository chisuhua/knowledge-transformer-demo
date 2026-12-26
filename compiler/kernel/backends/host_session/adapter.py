"""A 后端适配器：经宿主会话 API 开出会话、投喂上下文、取回 patch。

⚠️ **本文件的诚实边界**（2026-12-15 修订）：
- 旧 P-2 载体（按会话禁工具）不可用：宿主 CLI 没有该入口 ⇒ `call_tool` 如实报
  `refused=False, reason="host-exposes-no-tool-call-api"`。
- 新 P-2 载体（ADR-002 §4.4 写不可达）：适配层提供隔离身份 / 探针 spawn
  （`isolation_identity` / `spawn_isolation_probe`），但**角色调用（`_run`）仍以
  宿主 uid spawn** ⇒ `role_calls_isolated = False` ⇒ P-2 判 **`undecidable`**（不是
  `pass`）。要判 `pass`，须先闭合 §4.4 末条「探针须经角色调用的同一 spawn 路径」
  —— 开放项（owner = architect）。

⇒ 探测**必须**由真实调用证明（ADR-002 AC-B6 的反例自检：自证式探测 ⇒ 红）。
"""
from __future__ import annotations

import json
import subprocess

from kernel.backends import isolation_probe
from kernel.backends.base import Backend, BackendSession
from kernel.errors import BackendUnavailable

HOST_CLI = "opencode"


def _json_from_proc(proc):
    """宿主 CLI 输出 ⇒ JSON（非零退出 / 非 JSON ⇒ `BackendUnavailable`）。"""
    stdout = (proc.stdout or "").strip()
    if proc.returncode != 0 or not stdout:
        raise BackendUnavailable(
            "宿主 CLI 调用失败",
            returncode=proc.returncode, stderr=(proc.stderr or "")[:400],
        )
    try:
        return json.loads(stdout)
    except json.JSONDecodeError as exc:
        raise BackendUnavailable("宿主响应不是 JSON：%s" % exc) from exc


def _check_proc(proc):
    """只判退出码（用于 204 无内容的端点）。"""
    if proc.returncode != 0:
        raise BackendUnavailable(
            "宿主 CLI 调用失败",
            returncode=proc.returncode, stderr=(proc.stderr or "")[:400],
        )
    return proc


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
        """取回 patch：经宿主会话 API 发送上下文、等待、读回 assistant 文本（独立通道）。

        ⚠️ 独立通道 = 会话最后一条 assistant 消息的 `text` 片段（**不**从共享工作区 /
        文件工具取）。空回复 ⇒ `BackendUnavailable`（不得以空串冒充成功）。
        """
        prompt = "\n".join(str(f) for f in self._fragments)
        _check_proc(self._run([
            "api", "post", "/api/session/%s/prompt" % self.session_id,
            "--data", json.dumps({"text": prompt}),
        ]))
        _check_proc(self._run([
            "api", "post", "/api/experimental/session/%s/wait" % self.session_id,
        ]))
        data = _json_from_proc(self._run([
            "api", "get", "/api/session/%s/message" % self.session_id,
            "--param", "order=desc", "--param", "limit=1",
        ]))
        for item in data.get("data") or []:
            if item.get("type") != "assistant":
                continue
            texts = [part.get("text", "") for part in item.get("content") or []
                     if part.get("type") == "text"]
            text = "\n".join(texts).strip()
            if text:
                return text
        raise BackendUnavailable("宿主会话没有可取的 assistant 文本回复")

    def context_injection(self) -> dict:
        """P-4：观测宿主注入的全局指令 / 技能条目（非 allowlist 来源）。"""
        data = _json_from_proc(self._run([
            "api", "get", "/api/experimental/session/%s/instructions/entries" % self.session_id,
        ]))
        entries = data.get("data") or []
        sources = [e.get("key", e) if isinstance(e, dict) else e for e in entries]
        return {"sources": sources}

    def restrict_tools(self, names) -> None:
        """记录禁用意图。

        ⚠️ 宿主 CLI 当前**没有**按会话禁工具的入口 ⇒ 这里只记录意图，真正的阻断
        由宿主侧承担；探测会据此把 P-2 判为不可满足（而不是假装通过）。
        """
        self._restricted = list(names)
        self._trace.append({"restricted": list(names)})

    def observe_provider_model(self) -> tuple:
        """从最后一条 assistant 消息的 `model` 字段观测真实 provider / model。

        尚无 assistant 回复 / 响应缺 model ⇒ 如实报 `unknown`（不得伪造）。
        """
        try:
            data = _json_from_proc(self._run([
                "api", "get", "/api/session/%s/message" % self.session_id,
                "--param", "order=desc", "--param", "limit=1",
            ]))
        except Exception:
            return ("unknown", "unknown")
        for item in data.get("data") or []:
            if item.get("type") != "assistant":
                continue
            model = item.get("model") or {}
            provider_id = model.get("providerID") or ""
            model_id = model.get("id") or ""
            if provider_id and model_id:
                return (provider_id, model_id)
        return ("unknown", "unknown")

    def request_body(self) -> dict:
        return {"fragments": list(self._fragments)}

    def tool_trace(self) -> list:
        return list(self._trace)

    def granted_tools(self) -> list:
        """P-7a（ADR-013 §2）：宿主会话的**能力面授予面不可观测**。

        ⚠ 宿主 CLI **没有**按会话禁工具的入口（见本文件头的诚实边界）⇒ 宿主会按其
        默认配置授予模型工具，而适配层**观测不到**具体授予了哪些 ⇒ 如实记「不可观测」
        （**不得**谎报 `[]`：那会把「未知」冒充「无工具」⇒ P-7a 退化成自证式探测）。
        """
        raise NotImplementedError("host-exposes-no-tool-grant-api")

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
        data = _json_from_proc(self._run([
            "api", "post", "/api/session", "--data", json.dumps({"title": "runtime"}),
        ]))
        payload = data.get("info") if isinstance(data, dict) else None
        sid = None
        if isinstance(payload, dict):
            sid = payload.get("id")
        if not sid and isinstance(data, dict):
            sid = data.get("id")
        if not sid and isinstance(data, dict) and isinstance(data.get("data"), dict):
            sid = data["data"].get("id")  # 实测响应形状：`{"data": {"id": ...}}`
        if not sid:
            raise BackendUnavailable("宿主会话响应里没有会话 id")
        return HostSession(session_id=sid, cli=self._cli, runner=self._runner)

    def concurrency_fact(self) -> dict:
        """P-6：观测活跃会话数（并发上限未由宿主暴露 ⇒ 只记录事实）。"""
        data = _json_from_proc(self._run(["api", "get", "/api/session/active"]))
        active = data.get("data") or {}
        return {"active_sessions": len(active)}

    def isolation_identity(self):
        """P-2（ADR-002 §4.4 / §3 ⑦）：默认隔离身份 = `nobody`。"""
        return isolation_probe.default_identity()

    def guard_roots(self) -> dict:
        """§4.5 宿主相关守卫根：治理面目录（如存在）。"""
        import pathlib
        governance = pathlib.Path.home() / ".config" / "opencode"
        return {"governance": governance} if governance.exists() else {}

    def spawn_isolation_probe(self, identity: dict, spec: dict) -> dict:
        """P-2：经隔离身份起探针（与角色调用同属本适配层的 spawn 通道）。"""
        return isolation_probe.spawn_isolation_probe(identity, spec)

    def probe_capabilities(self) -> dict:
        """宿主自报能力（**不**替代行为化探测）。"""
        return {"P-1": "via-host-session-api"}
