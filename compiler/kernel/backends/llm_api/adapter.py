"""B 后端适配器：runner 直调 LLM API。

用途（ADR-002 §2）：「无宿主 / 批量重放」路径。⚠️ B 后端**没有**能力探测的对偶
义务（P-1 / P-2 / P-4 / P-5 在 B 侧不适用）⇒ 其对偶义务是**记录自身调用参数与
结果**（AC-B3 的说明）。
"""
from __future__ import annotations

import json
import urllib.request

from kernel.backends.base import Backend, BackendSession
from kernel.errors import BackendUnavailable


class LlmApiSession(BackendSession):
    """一次 LLM API 调用对应的会话句柄。"""

    def __init__(self, session_id: str, endpoint: str = "", provider: str = "unknown",
                 model: str = "unknown", api_key: str = "", timeout: float = 60,
                 opener=urllib.request.urlopen):
        super().__init__(session_id)
        self._endpoint = endpoint
        self._provider = provider
        self._model = model
        self._api_key = api_key
        self._timeout = timeout
        self._opener = opener
        self._fragments = []
        self._trace = []

    def feed(self, fragments) -> None:
        self._fragments.extend(fragments)

    def collect_patch(self) -> str:
        """取回 patch：真实 POST 到 endpoint 并读回文本。"""
        if not self._endpoint:
            raise BackendUnavailable("llm-api 后端未配置 endpoint")
        body = {
            "model": self._model,
            "messages": [{"role": "user",
                          "content": "\n".join(str(f) for f in self._fragments)}],
        }
        headers = {"Content-Type": "application/json"}
        if self._api_key:
            headers["Authorization"] = "Bearer %s" % self._api_key
        request = urllib.request.Request(
            self._endpoint, data=json.dumps(body).encode("utf-8"),
            headers=headers, method="POST",
        )
        with self._opener(request, timeout=self._timeout) as response:
            raw = response.read().decode("utf-8")
        try:
            data = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise BackendUnavailable("llm-api 响应不是 JSON：%s" % exc) from exc
        text = None
        if isinstance(data, dict):
            choices = data.get("choices")
            if isinstance(choices, list) and choices:
                text = (choices[0].get("message") or {}).get("content")
            if text is None:
                text = data.get("text") or data.get("content")
        if not text:
            raise BackendUnavailable("llm-api 响应里没有文本内容")
        return str(text)

    def context_injection(self) -> dict:
        """B 后端不走宿主会话 ⇒ 无宿主注入的全局上下文。"""
        return {"sources": []}

    def restrict_tools(self, names) -> None:
        self._trace.append({"restricted": list(names)})

    def observe_provider_model(self) -> tuple:
        return (self._provider, self._model)

    def request_body(self) -> dict:
        return {"fragments": list(self._fragments), "endpoint": self._endpoint}

    def tool_trace(self) -> list:
        return list(self._trace)

    def granted_tools(self) -> list:
        """P-7a（ADR-013 §2）：B 侧**不向模型授予任何工具** ⇒ 授予面为空。

        ⚠ 这是**正面证据**（B 的请求体里根本没有 `tools` 面）⇒ 与 A 侧的
        「不可观测」不同：这里 `[]` 是**事实**，不是「未知」。
        """
        return []

    def call_tool(self, name: str) -> dict:
        """B 侧没有工具轨迹可断言 ⇒ 如实报不可判定。"""
        return {"refused": False, "reason": "llm-api-has-no-tool-channel"}


class LlmApiBackend(Backend):
    """B 后端：直调 LLM API。"""

    backend_id = "llm-api"
    #: B 后端无能力探测（ADR-002 AC-B6：P-1…P-6 为 A 后端专属）
    capability_probe_applicable = False

    def __init__(self, endpoint: str = "", provider: str = "unknown", model: str = "unknown",
                 api_key: str = "", timeout: float = 60):
        self._endpoint = endpoint
        self._provider = provider
        self._model = model
        self._api_key = api_key
        self._timeout = timeout

    def start_session(self) -> LlmApiSession:
        return LlmApiSession(
            session_id="api-%d" % (id(self) & 0xFFFF),
            endpoint=self._endpoint,
            provider=self._provider,
            model=self._model,
            api_key=self._api_key,
            timeout=self._timeout,
        )

    def concurrency_fact(self) -> dict:
        """B 后端无会话并发概念 ⇒ 如实抛（由探测记为「不可观测」）。"""
        raise NotImplementedError("llm-api has no session concurrency")

    def probe_capabilities(self) -> dict:
        """B 侧的能力等价物 = 记录自身调用形态。"""
        return {"call-shape": "http-post", "endpoint": self._endpoint,
                "provider": self._provider, "model": self._model}

    def describe_call(self) -> str:
        """调用形态的可读描述（台账留痕用）。"""
        return json.dumps({"endpoint": self._endpoint, "provider": self._provider,
                           "model": self._model}, ensure_ascii=False, sort_keys=True)
