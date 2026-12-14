"""B 后端适配器：runner 直调 LLM API。

用途（ADR-002 §2）：「无宿主 / 批量重放」路径。⚠️ B 后端**没有**能力探测的对偶
义务（P-1 / P-2 / P-4 / P-5 在 B 侧不适用）⇒ 其对偶义务是**记录自身调用参数与
结果**（AC-B3 的说明）。
"""
from __future__ import annotations

import json
import urllib.request

from kernel.backends.base import Backend, BackendSession


class LlmApiSession(BackendSession):
    """一次 LLM API 调用对应的会话句柄。"""

    def __init__(self, session_id: str, endpoint: str = "", provider: str = "unknown",
                 model: str = "unknown", opener=urllib.request.urlopen):
        super().__init__(session_id)
        self._endpoint = endpoint
        self._provider = provider
        self._model = model
        self._opener = opener
        self._fragments = []
        self._trace = []

    def feed(self, fragments) -> None:
        self._fragments.extend(fragments)

    def collect_patch(self) -> str:
        return ""

    def restrict_tools(self, names) -> None:
        self._trace.append({"restricted": list(names)})

    def observe_provider_model(self) -> tuple:
        return (self._provider, self._model)

    def request_body(self) -> dict:
        return {"fragments": list(self._fragments), "endpoint": self._endpoint}

    def tool_trace(self) -> list:
        return list(self._trace)

    def call_tool(self, name: str) -> dict:
        """B 侧没有工具轨迹可断言 ⇒ 如实报不可判定。"""
        return {"refused": False, "reason": "llm-api-has-no-tool-channel"}


class LlmApiBackend(Backend):
    """B 后端：直调 LLM API。"""

    backend_id = "llm-api"

    def __init__(self, endpoint: str = "", provider: str = "unknown", model: str = "unknown"):
        self._endpoint = endpoint
        self._provider = provider
        self._model = model

    def start_session(self) -> LlmApiSession:
        return LlmApiSession(
            session_id="api-%d" % (id(self) & 0xFFFF),
            endpoint=self._endpoint,
            provider=self._provider,
            model=self._model,
        )

    def probe_capabilities(self) -> dict:
        """B 侧的能力等价物 = 记录自身调用形态。"""
        return {"call-shape": "http-post", "endpoint": self._endpoint,
                "provider": self._provider, "model": self._model}

    def describe_call(self) -> str:
        """调用形态的可读描述（台账留痕用）。"""
        return json.dumps({"endpoint": self._endpoint, "provider": self._provider,
                           "model": self._model}, ensure_ascii=False, sort_keys=True)
