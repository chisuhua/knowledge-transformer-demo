"""Prompt 制品层结构化错误（code 承载事实，见 ``kernel/errors.py`` 口径）。"""
from __future__ import annotations

from kernel.errors import KernelError


class PromptError(KernelError):
    """Prompt 制品层错误：``code`` 可由构造参数覆盖（逐次给出事实码）。"""

    code = "PROMPT_ERROR"

    def __init__(self, detail: str = "", *, code: str | None = None):
        super().__init__(detail)
        if code:
            self.code = code
