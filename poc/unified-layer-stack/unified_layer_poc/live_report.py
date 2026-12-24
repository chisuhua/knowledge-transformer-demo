"""第二层真实无工具 LLM 对照报告（AC-15，**非阻塞**）。

缺凭据 / 未开启 / 后端不可用 ⇒ 报告标 `status="skipped"` + 原因，**不**使 rc 非 0；
默认 `verify` 矩阵**不**触网。报告字段固定：
`replay_mode` / `denominators` / `failed_samples` / `cpc` / `semantic_blind_spots` / `s7_release`。
"""
from __future__ import annotations

import json
import os
import pathlib

SEMANTIC_BLIND_SPOTS = [
    "ADR/DESIGN 自然语言是否在语义上被知识支撑",
    "模型潜在记忆是否影响基线构思",
    "未召回知识的遗漏",
    "未选方案的语义恰当性",
]

#: **已知残留**（AC-15 的诚实登记；不得静默处理）：真实 LLM 后端调用不在本 change
#: 范围内 ⇒ `RDDF_LIVE=1` 仍固定 `skipped`。该事实必须**显式出现在报告里**。
KNOWN_RESIDUALS = [
    "live_backend_not_wired_in_poc: RDDF_LIVE=1 仍固定 skipped —— "
    "真实无工具 LLM 后端调用不在本 change 范围（AC-15 为非阻塞层）",
]


def build_live_report(
    *,
    enabled: bool = False,
    reason: str | None = None,
    denominators: dict | None = None,
    failed_samples: list | None = None,
    correct_count: int = 0,
) -> dict:
    """构造 live-e2e-report.json 载荷（确定性；`cpc` 0 正确 ⇒ `"undefined"`）。"""
    denom = dict(denominators or {
        "arms": {"baseline": 0, "kb_constrained": 0, "world_assisted": 0},
        "runs": 0, "correct": correct_count, "published": 0,
    })
    cpc = "undefined" if correct_count == 0 else 0.0
    return {
        "replay_mode": "non_deterministic_model",
        "status": "skipped" if not enabled else "completed",
        "skip_reason": reason if not enabled else None,
        "denominators": denom,
        "failed_samples": list(failed_samples or []),
        "cpc": cpc,
        "semantic_blind_spots": list(SEMANTIC_BLIND_SPOTS),
        "known_residuals": list(KNOWN_RESIDUALS),
        "live_backend_wired": False,
        "s7_release": "not_evaluated",
        "not_claiming_semantic_superiority": True,
    }


def write_live_report(out_dir: str | pathlib.Path, *, enabled: bool | None = None) -> dict:
    if enabled is None:
        enabled = os.environ.get("RDDF_LIVE") == "1"
    reason = None
    if not enabled:
        reason = "missing_credentials_or_live_not_enabled"
    else:
        # PoC 不在此 change 内实现真实 LLM 后端调用（非阻塞层）；如实标 skipped
        enabled = False
        reason = "live_backend_not_wired_in_poc"
    report = build_live_report(enabled=enabled, reason=reason)
    out = pathlib.Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "live-e2e-report.json").write_text(
        json.dumps(report, ensure_ascii=False, sort_keys=True, indent=1) + "\n",
        encoding="utf-8")
    return report
