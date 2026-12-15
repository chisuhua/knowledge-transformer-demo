"""结构化错误码信封。

错误码是**事实的载体**（ADR-001 的错误码目录形态）：调用方据 `code` 分流，
据 `detail` 定位。⇒ 抛错必须带 `code`，不得只抛字符串。
"""
from __future__ import annotations


class KernelError(Exception):
    """核内错误基类。"""

    code = "KERNEL_ERROR"

    def __init__(self, detail: str = "", **extra):
        super().__init__(detail or self.code)
        self.detail = detail
        self.extra = extra

    def envelope(self) -> dict:
        """结构化信封：`code` + `detail` + 附加字段。"""
        return {"code": self.code, "detail": self.detail, **self.extra}


class BackendUnavailable(KernelError):
    """宿主能力不可用（结构性）。"""

    code = "BACKEND_UNAVAILABLE"


class BackendCapabilityFailed(KernelError):
    """能力探测的致命项不满足（默认后端不得使用）。"""

    code = "BACKEND_CAPABILITY_FAILED"


class BackendMixingError(KernelError):
    """同一 run 内出现两个后端取值（run 级不可变）。"""

    code = "BACKEND_MIXED_IN_RUN"


class PatchNotAuthorized(KernelError):
    """patch 信封里的 op 不在写集内。"""

    code = "PATCH_NOT_AUTHORIZED"
