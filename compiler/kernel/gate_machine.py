"""Dimension-agnostic gate state machine.

State is replayed from the append-only ledger (no secondary state file).
Semantic verdicts are supplied by the caller; this module only tracks rev,
counters, the terminal blocked state and event issuance.
"""
from __future__ import annotations

import json
import pathlib

EVENT_GATE_DECISION = "gate_decision"
EVENT_STALE_CLEARED = "stale_cleared"
EVENT_STATUS_SET = "status_set"

_BLOCKED = "blocked"


def _load_thresholds(policy=None) -> dict:
    if policy is not None:
        return dict(policy)
    root = pathlib.Path(__file__).resolve().parents[2]
    cfg = root / "compiler" / "domains" / "design" / "gate_config.json"
    try:
        data = json.loads(cfg.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return dict(data.get("thresholds") or {})


class GateMachine:
    """Event-sourced gate state machine."""

    def __init__(self, ledger, policy=None):
        self.ledger = ledger
        self.policy = _load_thresholds(policy)
        self._max_rej = int(self.policy.get("max_rejections_per_g1_cycle", 2))
        self._max_unc = int(self.policy.get("max_consecutive_unconfirmed", 2))
        self._blocked = False
        self._revs: dict = {}
        self._seen: set = set()
        self._rejections = 0
        self._unconfirmed = 0
        self._replay()

    def _replay(self) -> None:
        for row in self.ledger.events():
            body = row.get("payload") if isinstance(row.get("payload"), dict) else row
            name = body.get("event") or row.get("event")
            if name != EVENT_GATE_DECISION:
                continue
            gate = body.get("gate")
            rev = body.get("rev")
            if gate is None or rev is None:
                continue
            self._revs[gate] = max(self._revs.get(gate, 0), rev)
            self._seen.add((gate, rev))
            outcome = body.get("outcome")
            if outcome == "reject":
                self._rejections += 1
            elif outcome == "unconfirmed":
                self._unconfirmed += 1
            elif outcome == "accept":
                self._unconfirmed = 0
            if body.get("status") == _BLOCKED:
                self._blocked = True

    def counts(self) -> dict:
        return {"rejections": self._rejections, "unconfirmed": self._unconfirmed}

    def is_blocked(self) -> bool:
        return self._blocked

    def next_rev(self, gate: str) -> int:
        return self._revs.get(gate, 0) + 1

    def reset_for_g1(self) -> None:
        self._rejections = 0
        self._unconfirmed = 0

    def decide(self, gate: str, rev: int | None = None, outcome: str | None = None,
               payload: dict | None = None) -> dict:
        if self._blocked:
            raise ValueError("gate machine is blocked; further decisions are refused")
        if rev is None:
            rev = self.next_rev(gate)
        if (gate, rev) in self._seen:
            raise ValueError(f"duplicate decision for rev {rev}")
        prev = self._revs.get(gate, 0)
        if rev < prev:
            raise ValueError(f"rev {rev} is behind current rev {prev}")
        data = dict(payload or {})
        data["gate"] = gate
        data["rev"] = rev
        if outcome is not None:
            data["outcome"] = outcome
        if outcome == "reject":
            self._rejections += 1
        elif outcome == "unconfirmed":
            self._unconfirmed += 1
        elif outcome == "accept":
            self._unconfirmed = 0
        if (outcome == "all_violated"
                or self._rejections >= self._max_rej
                or self._unconfirmed >= self._max_unc):
            data["status"] = _BLOCKED
            self._blocked = True
        self._revs[gate] = rev
        self._seen.add((gate, rev))
        return self.ledger.append(EVENT_GATE_DECISION, payload=data)

    def record_stale_cleared(self, node: str) -> dict:
        return self.ledger.append(EVENT_STALE_CLEARED, payload={"node": node})

    def record_status_set(self, node: str, value: str) -> dict:
        return self.ledger.append(EVENT_STATUS_SET, payload={"node": node, "value": value})
