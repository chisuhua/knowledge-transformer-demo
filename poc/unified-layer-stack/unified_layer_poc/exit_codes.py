"""D5 退出码契约。

`verify`：0 = 全部期望匹配，1 = 有不匹配。
`run`：0 = 成功发布，3 = 按门禁合法阻断，2 = 输入/配置非法，1 = 内部异常。

**单点映射**：CLI 只经 `exit_code_for(outcome)` 取退出码，别处不得硬编码数字。
`GATE_BLOCKED`(3) 与 `INTERNAL_ERROR`(1) 必须可区分：前者是「按门禁拒绝发布」，
后者是「程序自身异常」——把崩溃当成成功拦截会让验收假绿。
"""
from __future__ import annotations

from enum import Enum


class Outcome(Enum):
    """一次 `verify` / `run` 的终态。"""

    MATCHED = "matched"
    MISMATCHED = "mismatched"
    PUBLISHED = "published"
    GATE_BLOCKED = "gate_blocked"
    BAD_INPUT = "bad_input"
    INTERNAL_ERROR = "internal_error"


_EXIT_CODES: dict[Outcome, int] = {
    Outcome.MATCHED: 0,
    Outcome.PUBLISHED: 0,
    Outcome.MISMATCHED: 1,
    Outcome.INTERNAL_ERROR: 1,
    Outcome.BAD_INPUT: 2,
    Outcome.GATE_BLOCKED: 3,
}


def exit_code_for(outcome: Outcome) -> int:
    """把终态映射为进程退出码（D5）。未知 outcome 抛错，不静默当 0。"""
    try:
        return _EXIT_CODES[outcome]
    except KeyError as exc:  # pragma: no cover - 防御分支
        raise ValueError(f"unknown outcome: {outcome!r}") from exc
