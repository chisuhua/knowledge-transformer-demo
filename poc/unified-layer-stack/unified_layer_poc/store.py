"""最小持久权威 Store（ADR-004 §一/§二；PoC 合同）。

**7 个目录**，不建 research 的 `edges`/`concepts`/`norms`/`inferred`/`current_view`/
`documents`/`arguments`（差异集见 ADR-004 §二）。

记录字段的唯一真源 = `poc/unified-layer-stack/schema/store.schema.json`（closed schema），
写前用 `Draft202012Validator` 校验（与 `workflow-transformer/design/validate.py`、
`check_artifacts.py`、`workflow-transformer/knowledge/validate.py` 同一做法）。

**时钟必须注入**（ADR-design-004：禁止静默默认时钟）⇒ 缺 `clock` 直接失败。
**只增不改**：`claims/` 与 `governance/` 的既有记录不可被不同内容覆盖（同内容重复写幂等）。
"""
from __future__ import annotations

import errno
import fcntl
import json
import os
import pathlib
import tempfile
from typing import Any, Callable, Iterable

from jsonschema import Draft202012Validator

from unified_layer_poc.canonical import canonical_json, sha256_hex, sha256_ref

ROOT = pathlib.Path(__file__).resolve().parents[1]
DEFAULT_SCHEMA_PATH = ROOT / "schema" / "store.schema.json"


class StoreError(Exception):
    """Store 合同违反（目录集合、schema 违规、不可变记录被改写、缺时钟等）。"""


class Store:
    """最小持久权威 Store。`store_root` 由调用方注入。"""

    DIRS = ("claims", "governance", "proposals", "sources", "turns", "world", "world_usage_log")

    def __init__(self, store_root: os.PathLike | str, clock: Callable[[], str] | None,
                 schema_path: os.PathLike | str | None = None) -> None:
        if clock is None:
            raise StoreError("clock 必须注入（ADR-design-004：禁止静默默认时钟）")
        self.root = pathlib.Path(store_root)
        self._clock = clock
        self._schema = json.loads(pathlib.Path(schema_path or DEFAULT_SCHEMA_PATH).read_text(encoding="utf-8"))
        self._validators = {
            name: Draft202012Validator(self._schema["$defs"][name]) for name in self._schema["$defs"]
        }
        self._ensure_dirs()

    # ── 目录 ────────────────────────────────────────────────────────────────
    def _ensure_dirs(self) -> None:
        self.root.mkdir(parents=True, exist_ok=True)
        for name in self.DIRS:
            (self.root / name).mkdir(exist_ok=True)

    # ── schema 校验 ─────────────────────────────────────────────────────────
    def _validate(self, kind: str, obj: dict) -> None:
        errors = sorted(self._validators[kind].iter_errors(obj), key=lambda e: list(e.path))
        if errors:
            raise StoreError(f"{kind} schema 违规：" + "; ".join(
                f"{'/'.join(str(p) for p in e.path) or '<root>'}: {e.message}" for e in errors))

    # ── 原子写 ──────────────────────────────────────────────────────────────
    def _atomic_write(self, path: pathlib.Path, data: bytes, *, immutable: bool) -> None:
        if immutable and path.exists():
            if path.read_bytes() == data:
                return                      # 同内容重复写 ⇒ 幂等
            raise StoreError(f"不可变记录被不同内容覆盖：{path.name}")
        path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix=".tmp-")
        try:
            with os.fdopen(fd, "wb") as fh:
                fh.write(data)
                fh.flush()
                os.fsync(fh.fileno())
            os.replace(tmp, path)
        except BaseException:
            if os.path.exists(tmp):
                os.unlink(tmp)
            raise

    # ── claims / governance ─────────────────────────────────────────────────
    def write_claim(self, claim: dict) -> None:
        self._validate("claim", claim)
        self._atomic_write(self.root / "claims" / f"{claim['claim_id']}.json",
                           canonical_json(claim), immutable=True)

    def append_governance_event(self, event: dict) -> None:
        self._validate("governance_event", event)
        self._atomic_write(self.root / "governance" / f"{event['event_id']}.json",
                           canonical_json(event), immutable=True)

    # ── turn / view ─────────────────────────────────────────────────────────
    def current_view(self) -> int:
        best = 0
        for path in (self.root / "turns").glob("turn-*.json"):
            best = max(best, int(json.loads(path.read_text(encoding="utf-8"))["view_version"]))
        return best

    def commit_turn(self, claims: Iterable[dict], governance: Iterable[dict],
                    source_snapshot_hash: str) -> int:
        """提交一个编译批次，返回新的 `view_version`（单调递增）。"""
        view = self.current_view() + 1
        turn_id = f"turn-{view:06d}"
        claims = list(claims)
        governance = list(governance)
        for claim in claims:
            self.write_claim(claim)
        for event in governance:
            event = dict(event)
            event.setdefault("base_view_version", view)
            event.setdefault("turn_id", turn_id)
            event.setdefault("at", self._clock())
            self.append_governance_event(event)
        claim_ids = sorted(c["claim_id"] for c in claims)
        turn = {
            "turn_id": turn_id,
            "view_version": view,
            "parent_view_version": view - 1,
            "claimset_hash": sha256_ref(canonical_json(claim_ids)),
            "source_snapshot_hash": source_snapshot_hash,
            "written_at": self._clock(),
            "claim_ids": claim_ids,
        }
        self._validate("turn", turn)
        self._atomic_write(self.root / "turns" / f"{turn_id}.json", canonical_json(turn), immutable=True)
        return view

    # ── 视图投影 ────────────────────────────────────────────────────────────
    def project_effective_status(self, view_version: int) -> dict[str, str]:
        """按 `view_version` 投影各 claim 的 `effective_status`。

        固定视图**不得**读取未来治理事件 ⇒ 只取 `base_view_version <= view_version` 的事件。
        """
        claim_ids: list[str] = []
        for path in sorted((self.root / "turns").glob("turn-*.json")):
            turn = json.loads(path.read_text(encoding="utf-8"))
            if int(turn["view_version"]) <= view_version:
                claim_ids.extend(turn["claim_ids"])
        status: dict[str, str] = {}
        for claim_id in sorted(set(claim_ids)):
            record = json.loads((self.root / "claims" / f"{claim_id}.json").read_text(encoding="utf-8"))
            status[claim_id] = record["initial_status"]
        events = []
        for path in (self.root / "governance").glob("*.json"):
            event = json.loads(path.read_text(encoding="utf-8"))
            if int(event["base_view_version"]) <= view_version:
                events.append(event)
        for event in sorted(events, key=lambda e: (int(e["base_view_version"]), e["event_id"])):
            status[event["claim_id"]] = event["type"]
        return status

    # ── world_usage_log（put_if_absent 幂等）────────────────────────────────
    def put_if_absent(self, kind: str, occurrence: str, world_ref: str, uses: Iterable[dict] = (),
                      assessment_input_hash: str = "", result_hash: str = "") -> dict:
        """追加一条使用审计记录；同 `(occurrence, world_ref)` 重复调用**不新增**。

        `usage_id` = H(occurrence, world_ref, assessment_input_hash, result_hash)（ADR-003 §五）。
        """
        if kind != "world_usage_log":
            raise StoreError(f"put_if_absent 只支持 world_usage_log，收到 {kind!r}")
        uses = list(uses)
        key = sha256_hex(canonical_json({"assessment_occurrence_id": occurrence, "world_ref": world_ref}))
        target = self.root / kind / f"{key}.json"
        lock_path = self.root / kind / f"{key}.lock"
        with open(lock_path, "a+b") as lock_fh:
            fcntl.flock(lock_fh, fcntl.LOCK_EX)
            if target.exists():
                record = json.loads(target.read_text(encoding="utf-8"))
                return {"created": False, "usage_id": record["usage_id"], "path": str(target)}
            record = {
                "usage_id": sha256_ref(canonical_json({
                    "assessment_occurrence_id": occurrence,
                    "world_ref": world_ref,
                    "assessment_input_hash": assessment_input_hash,
                    "result_hash": result_hash,
                })),
                "assessment_occurrence_id": occurrence,
                "world_ref": world_ref,
                "assessment_input_hash": assessment_input_hash,
                "result_hash": result_hash,
                "uses": uses,
                "at": self._clock(),
            }
            self._validate("usage_record", record)
            fd, tmp = tempfile.mkstemp(dir=str(target.parent), prefix=".tmp-")
            try:
                with os.fdopen(fd, "wb") as fh:
                    fh.write(canonical_json(record))
                    fh.flush()
                    os.fsync(fh.fileno())
                try:
                    os.link(tmp, target)       # 原子「不存在才建」
                except OSError as exc:
                    if exc.errno != errno.EEXIST:
                        raise
                    record = json.loads(target.read_text(encoding="utf-8"))
                    return {"created": False, "usage_id": record["usage_id"], "path": str(target)}
            finally:
                if os.path.exists(tmp):
                    os.unlink(tmp)
            return {"created": True, "usage_id": record["usage_id"], "path": str(target)}

    def usage_records(self) -> list[dict]:
        return [json.loads(p.read_text(encoding="utf-8"))
                for p in sorted((self.root / "world_usage_log").glob("*.json"))
                if not p.name.endswith(".lock")]
