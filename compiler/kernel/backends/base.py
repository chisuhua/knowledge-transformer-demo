"""后端适配器协议（维度无关：不得出现 design 域词汇）。

⚠️ **一次角色调用 = 一个 fresh session**（ADR-002 §4.1）：重试是新 call ⇒ 新 session。
⚠️ `call_tool` 的返回形状固定为 `{"refused": bool, "reason": str}` —— 探测要区分
「宿主按策略拒绝了这次调用」与「宿主根本没有这个能力」（后者**不得**当成拒绝，
否则探测就是自证）。
"""
from __future__ import annotations


class BackendSession:
    """一次角色调用对应的一个会话。"""

    def __init__(self, session_id: str):
        self.session_id = session_id

    def feed(self, fragments) -> None:
        """投喂上下文片段（allowlist 范围）。"""
        raise NotImplementedError

    def collect_patch(self) -> str:
        """取回本会话产出的 patch 文本。"""
        raise NotImplementedError

    def restrict_tools(self, names) -> None:
        """按会话禁用工具（事前阻断，不是事后检测）。"""
        raise NotImplementedError

    def observe_provider_model(self) -> tuple:
        """观测本会话真实使用的 provider / model。"""
        raise NotImplementedError

    def request_body(self) -> dict:
        """本会话发出的请求体（可判的隔离观察面）。"""
        raise NotImplementedError

    def tool_trace(self) -> list:
        """本会话的工具轨迹。"""
        raise NotImplementedError

    def call_tool(self, name: str) -> dict:
        """尝试调用一个工具（探测的负控用）。

        返回 `{"refused": bool, "reason": str}`：`refused=True` **只**在宿主明确
        拒绝了这次调用时成立。
        """
        raise NotImplementedError

    def context_injection(self) -> dict:
        """P-4：观测宿主对本次会话注入的全局内容（非 allowlist 来源）。

        返回 `{"sources": [...]}`；观测不到 ⇒ 抛 `NotImplementedError`（如实记
        「不可观测」，**不得**谎报「无注入」）。
        """
        raise NotImplementedError


class Backend:
    """一个执行后端。"""

    backend_id = "abstract"

    #: 是否受 `kernel/probe.py` 的 P-1…P-6 能力探测约束。**A 后端专属**（ADR-002
    #: AC-B6）：B 后端无能力探测 ⇒ 其**对偶义务** = 记录自身调用形态。
    capability_probe_applicable = True

    #: 角色调用是否**经隔离身份承载**（ADR-002 §4.4 末条「探针须经角色调用的同一
    #: spawn 路径」）。默认 **False** ⇒ P-2 判 `undecidable`（不得 `pass`）。
    role_calls_isolated = False

    def start_session(self) -> BackendSession:
        """开出一个 fresh 会话并返回它。"""
        raise NotImplementedError

    def probe_capabilities(self) -> dict:
        """宿主自报的附加能力（**不能**替代 `kernel/probe.py` 的行为化探测）。"""
        raise NotImplementedError

    def concurrency_fact(self) -> dict:
        """P-6：观测并发会话 / 限流余量事实（如 `{"active_sessions": N}`）。

        观测不到 ⇒ 抛 `NotImplementedError`（如实记「不可观测」）。
        """
        raise NotImplementedError

    def isolation_identity(self):
        """P-2（ADR-002 §4.4 / §3 ⑦）：为角色调用建立的**隔离身份**。

        返回 `{"uid": int, "gid": int, ...}`（uid ≠ 宿主 uid 且 ≠ 0）；该后端不提供
        隔离身份 ⇒ `None`（⇒ P-2 判 `undecidable`）。
        """
        return None

    def guard_roots(self) -> dict:
        """§4.5 守卫根集合 G 的**宿主相关**成员（如治理面目录）；默认空。"""
        return {}

    def spawn_isolation_probe(self, identity: dict, spec: dict) -> dict:
        """P-2：以隔离身份运行探针载荷（§4.4 三段式）。

        返回 `{"child_uid": int, "result": <探针 JSON>}`；`child_uid` 须由**本侧**
        独立取得（读 `/proc/<pid>/status`），不采信探针自报（§4.4 第 1 条）。
        ⚠️ 只有 `role_calls_isolated = True` 时 P-2 才会据此判 `pass`；
        否则（探针不在角色调用的 spawn 路径上）⇒ `undecidable`（§4.4 末条）。
        """
        raise NotImplementedError
