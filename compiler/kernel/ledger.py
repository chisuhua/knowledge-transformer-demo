"""run 台账（`events.jsonl`）与重放。

⚠️ **重放不读后端标识**：事件行把后端标识放在**行级**，可重放的内容放在
`payload` 键下 ⇒ `replay_events` 只投影 `payload` ⇒ 篡改行级的后端标识**不改变**
重放输出（ADR-002 AC-B10 的三条形态：① 篡改后重放逐字节相同；② 原地替换为非法值
仍重放成功；③ 源码级断言重放路径不读该字段）。

⚠️ run 级不可变：同一 run 内出现两个后端取值 ⇒ 抛 `BackendMixingError`
（ADR-002 §5 的「作用域 = run 级不可变」）。
"""
from __future__ import annotations

import json
import pathlib

from kernel.errors import BackendMixingError

EVENT_RUN_STARTED = "run_started"
EVENT_MODEL_CALLED = "model_called"
EVENT_MODEL_RETRY = "model_retry"
EVENT_CAPABILITY_PROBE = "capability_probe"
EVENT_ISOLATION_CANARY = "isolation_canary"
EVENT_PATCH_APPLIED = "patch_applied"
EVENT_CONTEXT_RENDERED = "context_rendered"
EVENT_GATE_DECISION = "gate_decision"
EVENT_STALE_CLEARED = "stale_cleared"
EVENT_STATUS_SET = "status_set"
EVENT_RUN_CLOCK = "run_clock"
EVENT_SNAPSHOT_REANCHORED = "snapshot_reanchored"

#: 台账允许的事件名（形状归 patch 协议 §4）
EVENT_NAMES = (
    EVENT_RUN_STARTED,
    EVENT_MODEL_CALLED,
    EVENT_MODEL_RETRY,
    EVENT_CAPABILITY_PROBE,
    EVENT_ISOLATION_CANARY,
    EVENT_PATCH_APPLIED,
    EVENT_CONTEXT_RENDERED,
    EVENT_GATE_DECISION,
    EVENT_STALE_CLEARED,
    EVENT_STATUS_SET,
    EVENT_RUN_CLOCK,
    EVENT_SNAPSHOT_REANCHORED,
)


def replay_events(events) -> list:
    """重放投影：只取 `payload`（不含行级的后端标识）。"""
    out = []
    for ev in events:
        out.append({"event": ev.get("event"), "payload": ev.get("payload", {})})
    return out


class Ledger:
    """一次 run 的事件台账（append-only 的 JSONL）。"""

    def __init__(self, path, run_id: str):
        self.path = pathlib.Path(path)
        self.run_id = run_id
        self._backend = None

    def append(self, event: str, backend: str | None = None,
               backend_source: str | None = None, payload: dict | None = None,
               profile: str | None = None,
               backend_resolution: str | None = None) -> dict:
        """追加一条事件；后端标识在 run 内只能有一个取值。

        `profile` / `backend_resolution`：ADR-002 §5 状态矩阵的行级字段（2026-12-23），
        仅 `run_started` 使用；其余事件不传。
        """
        if event not in EVENT_NAMES:
            raise ValueError(f"未知事件名 {event!r}（合法：{list(EVENT_NAMES)}）")
        if backend is not None:
            if self._backend is None:
                self._backend = backend
            elif backend != self._backend:
                raise BackendMixingError(
                    "同一 run 内出现两个后端取值",
                    run_id=self.run_id, kept=self._backend, got=backend,
                )
        row = {"run_id": self.run_id, "event": event, "payload": payload or {}}
        if backend is not None:
            row["backend"] = backend
        if backend_source is not None:
            row["backend_source"] = backend_source
        if profile is not None:
            row["profile"] = profile
        if backend_resolution is not None:
            row["backend_resolution"] = backend_resolution
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")
        return row

    def record_patch_applied(self, graph_hash_before: str, graph_hash_after: str,
                             ops: list) -> dict:
        """记一条 `patch_applied`（协议 §4：完整 `ops` + 变更前后图哈希）。"""
        return self.append(
            EVENT_PATCH_APPLIED,
            payload={
                "graph_hash_before": graph_hash_before,
                "graph_hash_after": graph_hash_after,
                "ops": list(ops),
            },
        )

    def events(self) -> list:
        """读回全部事件行。"""
        if not self.path.exists():
            return []
        rows = []
        for line in self.path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                rows.append(json.loads(line))
        return rows

    def replay(self) -> list:
        """重放投影（与 `replay_events` 同义，便于调用方少写一次读盘）。"""
        return replay_events(self.events())
