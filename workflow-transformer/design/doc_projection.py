#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""design-doc-projection：生成文档投影器 + 漂移检测。

依据：`openspec/changes/design-doc-projection/design.md`（D1–D7 的实施落点）。

不复制既有实现：哈希走 `project.h`、图校验走 `validate.validate`、
events 解析走 `snapshot.parse_events_truncated`、错误信封走 `project.ProjectionError`。

用法：
    python3 workflow-transformer/design/doc_projection.py <graph.json> \\
        [--output-root DIR] [--category design] \\
        [--events PATH | --g2-passed IDS] \\
        [--write | --check-drift]
"""
import hashlib
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

import project as project_mod
import validate as validate_mod
from project import ProjectionError

# ── D2 落点常量 ────────────────────────────────────────────────────────

#: 默认逻辑输出根（相对仓库根；ADR-design-007 §1）
DEFAULT_OUTPUT_ROOT = "docs/generated"

#: 禁写目录（仓库内；ADR-design-007 §2）—— 相对仓库根
FORBIDDEN_REPO_SUBDIRS = ("docs/adr", "docs/architecture", "workflow-transformer")

#: 保留路径段（`project_key` / `category` 不得取；ADR-design-007 §3/§4）
RESERVED_SEGMENTS = ("adr", "architecture")

#: `category` 形态：域 id `[a-z][a-z0-9_-]*`（ADR-design-007 §3）
CATEGORY_RE = re.compile(r"^[a-z][a-z0-9_-]*$")

#: 图内 `ADR.id` 形态（ADR-design-007 §5：逐字取 3 位，不重编号）
ADR_ID_RE = re.compile(r"^ADR-[0-9]{3}$")

#: `slug` 分段用的 ASCII 字母数字段（ADR-design-007 §4）
_SLUG_SPLIT_RE = re.compile(r"[^a-z0-9]+")


def resolve_repo_root(cwd=None):
    """仓库根 = `git rev-parse --show-toplevel`；失败 ⇒ `cwd`。

    与 `project.py` 同款口径（落点相对仓库根 ⇒ 相对路径解析必须锚定仓库根）。
    """
    try:
        proc = subprocess.run(
            ["git", "rev-parse", "--show-toplevel"],
            cwd=cwd or os.getcwd(), capture_output=True, text=True, timeout=10)
        if proc.returncode == 0 and proc.stdout.strip():
            return pathlib.Path(proc.stdout.strip()).resolve()
    except (OSError, subprocess.SubprocessError):
        pass
    return pathlib.Path(cwd or os.getcwd()).resolve()


def resolve_output_root(output_root=None, repo_root=None):
    """解析逻辑输出根：默认 `docs/generated/`；相对路径相对**仓库根**。"""
    repo = pathlib.Path(repo_root).resolve() if repo_root else resolve_repo_root()
    if output_root is None:
        return (repo / DEFAULT_OUTPUT_ROOT).resolve()
    path = pathlib.Path(output_root)
    if not path.is_absolute():
        path = repo / path
    return path.resolve()


def project_key(project):
    """`<project_key> = <slug>-<sha256(project)[:8]>`（ADR-design-007 §4）。

    - `slug` = `project` 小写化后按非 `[a-z0-9]` 切段、以 `-` 连接；无段 ⇒ 取原文；
    - 哈希输入 = `project` 的**原始 UTF-8 字节**，不做 Unicode 规范化；
    - 空 / 仅空白 ⇒ `MISSING_PROJECT`；含控制字符 ⇒ `INVALID_PROJECT`；
    - 回落原文时原文含路径分隔符 / `..` ⇒ `INVALID_PROJECT`（`project_key` 必须是单一路径段）。
    """
    if not isinstance(project, str) or not project.strip():
        raise ProjectionError("MISSING_PROJECT", [{"project": project}])
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in project):
        raise ProjectionError("INVALID_PROJECT", [{"project": project}])
    segments = [seg for seg in _SLUG_SPLIT_RE.split(project.lower()) if seg]
    if segments:
        slug = "-".join(segments)
    else:
        slug = project
        if "/" in slug or "\\" in slug or ".." in slug:
            raise ProjectionError("INVALID_PROJECT", [{"project": project}])
    digest = hashlib.sha256(project.encode("utf-8")).hexdigest()[:8]
    return "{0}-{1}".format(slug, digest)


def validate_category(category):
    """`category` = 域 id `[a-z][a-z0-9_-]*`，且不得取保留名（ADR-design-007 §3）。"""
    if not isinstance(category, str) or not CATEGORY_RE.match(category):
        raise ProjectionError("INVALID_CATEGORY", [{"category": category}])
    if category in RESERVED_SEGMENTS:
        raise ProjectionError("INVALID_CATEGORY", [{"category": category}])
    return category


def adr_number(adr_id):
    """`<nnn>` = 图内 `ADR.id` 的 3 位数字后缀（逐字取，不重编号）。"""
    if not isinstance(adr_id, str) or not ADR_ID_RE.match(adr_id):
        raise ProjectionError("INVALID_ADR_ID", [{"adr_id": adr_id}])
    return adr_id.split("-", 1)[1]


def assert_not_forbidden(target, repo_root, out_dir):
    """最终解析目标路径的禁写预检（ADR-design-007 §2）。

    ① 不得等于 / 位于 `docs/adr/`、`docs/architecture/`、`workflow-transformer/` 之下；
    ② 必须位于解析后的输出根之内。
    任一违反 ⇒ `OUTPUT_PATH_FORBIDDEN`（调用方负责零写出）。
    """
    target_abs = pathlib.Path(target).resolve()
    repo_abs = pathlib.Path(repo_root).resolve()
    out_abs = pathlib.Path(out_dir).resolve()
    for rel in FORBIDDEN_REPO_SUBDIRS:
        guarded = (repo_abs / rel).resolve()
        try:
            target_abs.relative_to(guarded)
        except ValueError:
            continue
        raise ProjectionError("OUTPUT_PATH_FORBIDDEN", [str(target_abs)])
    try:
        target_abs.relative_to(out_abs)
    except ValueError:
        raise ProjectionError("OUTPUT_PATH_FORBIDDEN", [str(target_abs)])


def document_dir(output_root, project, category):
    """`<output_root>/<project_key>/<category>/`。"""
    return pathlib.Path(output_root) / project_key(project) / validate_category(category)


def architecture_path(output_root, project, category):
    """`<output_root>/<project_key>/<category>/architecture.md`。"""
    return document_dir(output_root, project, category) / "architecture.md"


def adr_path(output_root, project, category, adr_id):
    """`<output_root>/<project_key>/<category>/adr/ADR-<category>-<nnn>.md`。"""
    nnn = adr_number(adr_id)
    return document_dir(output_root, project, category) / "adr" / "ADR-{0}-{1}.md".format(category, nnn)


# ── D4 投影前校验 ──────────────────────────────────────────────────────


def _graph_failures(graph):
    """图全量校验（复用 `validate.validate`，**不复制** I0–I11 判定）。

    `validate.validate` 的入参是**文件路径** ⇒ 内存图落临时文件再调用。
    """
    with tempfile.TemporaryDirectory(prefix="dp-graph-") as tmp:
        path = pathlib.Path(tmp) / "graph.json"
        path.write_text(json.dumps(graph, ensure_ascii=False), encoding="utf-8")
        report = validate_mod.validate(str(path))
    return [item for item in report.items if item[0] == "FAIL"]


def _artifact_index(artifacts_dir):
    """artifacts 目录的 `id → 对象` 索引（供 `inputs[]` 内容寻址链解析）。"""
    index = {}
    for path in sorted(artifacts_dir.glob("*.json")):
        try:
            obj = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if isinstance(obj, dict) and isinstance(obj.get("id"), str):
            index.setdefault(obj["id"], obj)
    return index


def _check_chain(artifact, index):
    """`inputs[]` 链一致性：目标 artifact 存在且哈希相等（否则陈旧）。"""
    for link in artifact.get("inputs") or []:
        artifact_id = link.get("artifact_id")
        target = index.get(artifact_id)
        if target is None:
            raise ProjectionError("ARTIFACTS_STALE", [
                {"artifact_id": artifact_id, "reason": "chain_target_missing"}])
        if link.get("hash") != project_mod.h(target):
            raise ProjectionError("ARTIFACTS_STALE", [
                {"artifact_id": artifact_id, "reason": "hash_mismatch"}])


def validate_inputs(inputs):
    """投影前校验（图 + artifacts）—— D4。

    顺序：① 图校验 → `GRAPH_INVALID`；② artifacts 目录 / 必需文件 → `ARTIFACTS_MISSING`；
    ③ artifacts 一致性（`graph_hash` + `inputs[]` 链）→ `ARTIFACTS_STALE`。
    任一失败即整体中止（调用方负责零写出）。
    """
    if not inputs:
        raise ProjectionError("GRAPH_INVALID", [{"reason": "no_inputs"}])
    for item in inputs:
        graph = item.get("graph")
        artifacts_dir = pathlib.Path(item.get("artifacts_dir"))
        failures = _graph_failures(graph)
        if failures:
            raise ProjectionError("GRAPH_INVALID", [
                {"section": f[1], "message": f[2]} for f in failures[:5]])
        if not artifacts_dir.is_dir():
            raise ProjectionError("ARTIFACTS_MISSING", [str(artifacts_dir)])
        arch_path = artifacts_dir / "arch-doc.json"
        adr_artifact_path = artifacts_dir / "adr.json"
        for required in (arch_path, adr_artifact_path):
            if not required.is_file():
                raise ProjectionError("ARTIFACTS_MISSING", [str(required)])
        arch = json.loads(arch_path.read_text(encoding="utf-8"))
        adr = json.loads(adr_artifact_path.read_text(encoding="utf-8"))
        graph_hash = (arch.get("validation") or {}).get("graph_hash")
        if graph_hash != project_mod.h(graph):
            raise ProjectionError("ARTIFACTS_STALE", [
                {"artifact": "arch-doc", "field": "validation.graph_hash"}])
        index = _artifact_index(artifacts_dir)
        _check_chain(adr, index)
        _check_chain(arch, index)
    return True


# ── D3 交付集过滤（过 G2）──────────────────────────────────────────────


def _load_events(events):
    """读台账（复用 `snapshot.parse_events_truncated`，**不复制** events 解析）。"""
    if isinstance(events, (str, os.PathLike)):
        import snapshot as snap_mod
        try:
            rows, _warnings = snap_mod.parse_events_truncated(events)
        except snap_mod.SnapshotError as exc:
            raise ProjectionError(getattr(exc, "code", "EVENTS_CORRUPT"),
                                  [{"reason": str(exc)}])
        return list(rows)
    return list(events)


def _g2_approved(rows):
    """台账里是否存在 `gate_decision(gate=G2, decision=approve)`。"""
    for row in rows:
        if not isinstance(row, dict):
            continue
        body = row.get("payload") if isinstance(row.get("payload"), dict) else row
        if (body.get("event") == "gate_decision"
                and body.get("gate") == "G2"
                and body.get("decision") == "approve"):
            return True
    return False


def resolve_g2_scope(events=None, g2_passed=None):
    """过 G2 证据 → 交付作用域（D3）。

    - `("all", None)`  = 图级过 G2（events 命中 `gate_decision(G2, approve)`）；
    - `("ids", {...})` = 仅这些 ADR id 过 G2（`--g2-passed`）；
    - `("none", None)` = 给了证据但未过 G2（交付集为空，保守不交付）。

    两者都未给 ⇒ `MISSING_G2_EVIDENCE`（不猜、不默认通过）；
    两者同给 ⇒ `USAGE_ERROR`（互斥）。
    """
    if events is not None and g2_passed is not None:
        raise ProjectionError("USAGE_ERROR",
                              [{"reason": "events_and_g2_passed_are_exclusive"}])
    if events is None and g2_passed is None:
        raise ProjectionError("MISSING_G2_EVIDENCE", [{"reason": "no_g2_evidence"}])
    if g2_passed is not None:
        ids = set()
        for raw in (g2_passed if isinstance(g2_passed, (list, tuple, set)) else [g2_passed]):
            ids.update(part.strip() for part in str(raw).split(",") if part.strip())
        return ("ids", ids)
    if _g2_approved(_load_events(events)):
        return ("all", None)
    return ("none", None)


def delivery_set(adr_artifact, scope):
    """交付集 = `status != proposed` ∩ 过 G2（按 `id` 升序，确定性）。"""
    kind, ids = scope
    selected = []
    for entry in (adr_artifact or {}).get("adrs") or []:
        if entry.get("status") == "proposed":
            continue
        if kind == "ids" and entry.get("id") not in ids:
            continue
        if kind == "none":
            continue
        selected.append(entry)
    return sorted(selected, key=lambda e: e.get("id") or "")


# ── D5 文档渲染 ────────────────────────────────────────────────────────

#: 生成物身份标记（frontmatter `source`；冲突判定据此识别「本生成器产物」）
SOURCE_MARK = "design-doc-projection"

#: 空集合 / 空值的显式标注（空集仍保留段标题）
EMPTY_MARK = "（无）"


def _yaml_str(value):
    """YAML 兼容的字符串标量（JSON 字符串是 YAML 1.2 的子集 ⇒ 可往返解析）。"""
    return json.dumps("" if value is None else str(value), ensure_ascii=False)


def _frontmatter(project, category, graph_hash, adr_id=None):
    """受限 frontmatter（固定键序；**不含**任何时钟字段）。"""
    lines = ["---",
             "source: " + _yaml_str(SOURCE_MARK),
             "project: " + _yaml_str(project),
             "category: " + _yaml_str(category),
             "graph_hash: " + _yaml_str(graph_hash)]
    if adr_id is not None:
        lines.append("adr_id: " + _yaml_str(adr_id))
    lines.append("---")
    return lines


def _bullets(items):
    items = list(items or [])
    if not items:
        return ["- " + EMPTY_MARK]
    return ["- " + str(item) for item in items]


def _joined(values):
    values = [str(v) for v in (values or [])]
    return ", ".join(values) if values else EMPTY_MARK


def _render_architecture(arch, project, category, graph_hash):
    """架构文档正文：`## 视图` / `## 元素` / `## 接口` / `## 场景`（空集保留标题）。"""
    lines = _frontmatter(project, category, graph_hash)
    lines.append("")
    lines.append("# 架构文档")
    lines.append("")
    lines.append("## 视图")
    lines.append("")
    lines.extend(_bullets(sorted(arch.get("views") or [])))
    lines.append("")
    lines.append("## 元素")
    lines.append("")
    elements = sorted(arch.get("elements") or [], key=lambda e: e.get("id") or "")
    if not elements:
        lines.append("- " + EMPTY_MARK)
    for element in elements:
        lines.append("")
        lines.append("### {0} · {1}".format(element.get("id"), element.get("name") or EMPTY_MARK))
        lines.append("")
        lines.append("- kind: " + str(element.get("kind") or EMPTY_MARK))
        lines.append("- responsibility: " + str(element.get("responsibility") or EMPTY_MARK))
        lines.append("- source_reqs: " + _joined(element.get("source_reqs")))
        lines.append("- justified_by: " + _joined(element.get("justified_by")))
    lines.append("")
    lines.append("## 接口")
    lines.append("")
    interfaces = sorted(arch.get("interfaces") or [], key=lambda e: e.get("id") or "")
    if not interfaces:
        lines.append("- " + EMPTY_MARK)
    for interface in interfaces:
        contract = interface.get("contract") or {}
        lines.append("")
        lines.append("### " + str(interface.get("id") or EMPTY_MARK))
        lines.append("")
        lines.append("- provider: " + str(interface.get("provider") or EMPTY_MARK))
        lines.append("- consumer: " + str(interface.get("consumer") or EMPTY_MARK))
        lines.append("- contract.direction: " + str(contract.get("direction") or EMPTY_MARK))
        lines.append("- contract.payload_ref: " + str(contract.get("payload_ref") or EMPTY_MARK))
        lines.append("- contract.errors: " + _joined(contract.get("errors")))
    lines.append("")
    lines.append("## 场景")
    lines.append("")
    scenarios = sorted(arch.get("scenarios") or [], key=lambda s: s.get("id") or "")
    if not scenarios:
        lines.append("- " + EMPTY_MARK)
    for scenario in scenarios:
        lines.append("")
        lines.append("### " + str(scenario.get("id") or EMPTY_MARK))
        lines.append("")
        lines.append("- trigger: " + str(scenario.get("trigger") or EMPTY_MARK))
        lines.append("- drivers_covered: " + _joined(scenario.get("drivers_covered")))
        steps = scenario.get("steps") or []
        if not steps:
            lines.append("- steps: " + EMPTY_MARK)
        else:
            lines.append("- steps:")
            for index, step in enumerate(steps, 1):
                lines.append("  {0}. {1} → {2}: {3}".format(
                    index, step.get("from") or EMPTY_MARK, step.get("to") or EMPTY_MARK,
                    step.get("action") or EMPTY_MARK))
    return "\n".join(lines) + "\n"


def _render_adr(entry, project, category, graph_hash):
    """ADR 文档正文：`## 背景` / `## 决策` / `## 后果` / `## 替代方案`。"""
    lines = _frontmatter(project, category, graph_hash, entry.get("id"))
    lines.append("")
    lines.append("# " + str(entry.get("id") or EMPTY_MARK))
    lines.append("")
    lines.append("## 背景")
    lines.append("")
    lines.append(str(entry.get("context") or EMPTY_MARK))
    lines.append("")
    lines.append("## 决策")
    lines.append("")
    lines.append(str(entry.get("decision") or EMPTY_MARK))
    lines.append("")
    lines.append("## 后果")
    lines.append("")
    consequences = entry.get("consequences") or {}
    for title, key in (("正面", "positive"), ("负面", "negative"),
                       ("已解决的张力", "tensions_resolved")):
        lines.append("### " + title)
        lines.append("")
        lines.extend(_bullets(consequences.get(key) or []))
        lines.append("")
    lines.append("## 替代方案")
    lines.append("")
    alternatives = sorted(entry.get("alternatives") or [],
                          key=lambda a: a.get("option_id") or "")
    if not alternatives:
        lines.append("- " + EMPTY_MARK)
    for alternative in alternatives:
        lines.append("")
        lines.append("### " + str(alternative.get("option_id") or "（未命名）"))
        lines.append("")
        lines.append("- 否决理由: " + str(alternative.get("rejected_reason") or EMPTY_MARK))
    lines.append("")
    return "\n".join(lines) + "\n"


def _rel_to_repo(abs_path, repo_root):
    try:
        return pathlib.Path(abs_path).resolve().relative_to(repo_root).as_posix()
    except ValueError:
        return str(abs_path)


def render_documents(inputs, *, output_root=None, category="design", g2_passed=None,
                     events=None, repo_root=None):
    """校验 + 交付集 + 渲染 ⇒ `{"documents": [...], "expected_paths": [...]}`（**不写盘**）。

    批内冲突预检：同 `project_key` 的不同原始 `project`（哈希前缀碰撞）与重复目标路径
    ⇒ `OUTPUT_CONFLICT`（整批零写出，由调用方保证）。
    """
    validate_inputs(inputs)
    scope = resolve_g2_scope(events=events, g2_passed=g2_passed)
    repo = pathlib.Path(repo_root).resolve() if repo_root else resolve_repo_root()
    out_root = resolve_output_root(output_root, repo)
    validate_category(category)
    documents = []
    seen_paths = {}
    project_keys = {}
    for item in inputs:
        graph = item.get("graph")
        artifacts_dir = pathlib.Path(item.get("artifacts_dir"))
        arch = json.loads((artifacts_dir / "arch-doc.json").read_text(encoding="utf-8"))
        adr = json.loads((artifacts_dir / "adr.json").read_text(encoding="utf-8"))
        project = graph.get("project")
        key = project_key(project)
        if key in project_keys and project_keys[key] != project:
            raise ProjectionError("OUTPUT_CONFLICT", [
                {"project_key": key, "reason": "hash_prefix_collision"}])
        project_keys[key] = project
        graph_hash = project_mod.h(graph)
        pending = [("architecture", None,
                    architecture_path(out_root, project, category),
                    _render_architecture(arch, project, category, graph_hash))]
        for entry in delivery_set(adr, scope):
            adr_id = entry.get("id")
            pending.append(("adr", adr_id,
                            adr_path(out_root, project, category, adr_id),
                            _render_adr(entry, project, category, graph_hash)))
        for kind, adr_id, target, content in pending:
            assert_not_forbidden(target, repo, out_root)
            abs_path = str(pathlib.Path(target).resolve())
            if abs_path in seen_paths:
                raise ProjectionError("OUTPUT_CONFLICT", [
                    {"path": abs_path, "reason": "duplicate_target"}])
            identity = {"project": project, "category": category, "adr_id": adr_id}
            seen_paths[abs_path] = identity
            documents.append({
                "path": _rel_to_repo(abs_path, repo),
                "abs_path": abs_path,
                "kind": kind,
                "adr_id": adr_id,
                "content": content,
                "identity": identity,
            })
    return {"documents": documents, "expected_paths": [d["path"] for d in documents]}


# ── D6 漂移检测与写模式 ───────────────────────────────────────────────


def _read_identity(path):
    """读既有生成物的 frontmatter ⇒ 身份元数据；**无 `source` 标记** ⇒ `None`。"""
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError, IsADirectoryError):
        return None
    lines = text.split("\n")
    if not lines or lines[0].strip() != "---":
        return None
    meta = {}
    for line in lines[1:]:
        if line.strip() == "---":
            break
        if not line.strip():
            continue
        key, _, raw = line.partition(":")
        try:
            meta[key.strip()] = json.loads(raw.strip())
        except ValueError:
            return None
    if meta.get("source") != SOURCE_MARK:
        return None
    return meta


def assert_no_conflict(documents):
    """目标已存在时的身份预检（`OUTPUT_CONFLICT`）。

    身份 = `(project, category)`（ADR 文档另加 `adr_id`）—— **不含 `graph_hash`**
    （源图变化后 graph_hash 随之变化，但身份不变 ⇒ 允许重投影替换）。
    """
    for doc in documents:
        path = pathlib.Path(doc["abs_path"])
        if not path.exists():
            continue
        meta = _read_identity(path)
        if meta is None:
            raise ProjectionError("OUTPUT_CONFLICT", [
                {"path": doc["abs_path"], "reason": "missing_source_mark"}])
        identity = doc["identity"]
        mismatch = (meta.get("project") != identity["project"]
                    or meta.get("category") != identity["category"]
                    or (identity["adr_id"] is not None
                        and meta.get("adr_id") != identity["adr_id"]))
        if mismatch:
            raise ProjectionError("OUTPUT_CONFLICT", [
                {"path": doc["abs_path"], "reason": "identity_mismatch"}])


def _scan_dirs(documents):
    """漂移扫描范围 = `<output_root>/<project_key>/<category>/`（每个 project/category 一个）。"""
    dirs = set()
    for doc in documents:
        parent = pathlib.Path(doc["abs_path"]).parent
        dirs.add(parent if doc["kind"] == "architecture" else parent.parent)
    return dirs


def check_drift(inputs, *, output_root=None, category="design", g2_passed=None,
                events=None, repo_root=None):
    """只读漂移检测 ⇒ `{"drift", "missing", "extra", "modified"}`（**不写盘**）。"""
    result = render_documents(inputs, output_root=output_root, category=category,
                              g2_passed=g2_passed, events=events, repo_root=repo_root)
    documents = result["documents"]
    assert_no_conflict(documents)
    expected = {doc["abs_path"]: doc for doc in documents}
    missing = []
    modified = []
    for abs_path, doc in expected.items():
        path = pathlib.Path(abs_path)
        if not path.is_file():
            missing.append(abs_path)
            continue
        if path.read_text(encoding="utf-8") != doc["content"]:
            modified.append(abs_path)
    extra = []
    for scan_dir in sorted(_scan_dirs(documents)):
        if not scan_dir.is_dir():
            continue
        for path in sorted(scan_dir.rglob("*")):
            if not path.is_file():
                continue
            abs_path = str(path.resolve())
            if abs_path not in expected:
                extra.append(abs_path)
    return {"drift": bool(missing or extra or modified),
            "missing": sorted(missing), "extra": sorted(extra), "modified": sorted(modified)}


def project_documents(inputs, *, output_root=None, category="design", g2_passed=None,
                      events=None, repo_root=None):
    """写模式：全量预检 → staging 写全 → `os.replace` 原子移入。

    预检失败（校验 / 交付集 / 批内碰撞 / 盘上身份冲突）⇒ **一个文件都不写**；
    staging 写全前失败 ⇒ 删 staging，盘上零半截文件。
    返回写入的绝对路径列表。
    """
    result = render_documents(inputs, output_root=output_root, category=category,
                              g2_passed=g2_passed, events=events, repo_root=repo_root)
    documents = result["documents"]
    assert_no_conflict(documents)
    repo = pathlib.Path(repo_root).resolve() if repo_root else resolve_repo_root()
    out_root = resolve_output_root(output_root, repo)
    out_root.mkdir(parents=True, exist_ok=True)
    staging = pathlib.Path(tempfile.mkdtemp(prefix=".dp-staging-", dir=str(out_root)))
    try:
        for doc in documents:
            target = pathlib.Path(doc["abs_path"])
            staged = staging / target.relative_to(out_root)
            staged.parent.mkdir(parents=True, exist_ok=True)
            staged.write_text(doc["content"], encoding="utf-8")
        for doc in documents:
            target = pathlib.Path(doc["abs_path"])
            staged = staging / target.relative_to(out_root)
            target.parent.mkdir(parents=True, exist_ok=True)
            os.replace(str(staged), str(target))
    finally:
        shutil.rmtree(staging, ignore_errors=True)
    return [doc["abs_path"] for doc in documents]


# ── D7 CLI 与错误契约 ──────────────────────────────────────────────────


def _parse_args(argv):
    """手写参数解析（**不用 argparse** ⇒ stderr 恒为错误信封，不混入 usage 文本）。"""
    options = {"graph": None, "output_root": None, "category": "design",
               "events": None, "g2_passed": None, "write": False, "check_drift": False}
    index = 0
    while index < len(argv):
        arg = argv[index]
        if arg == "--write":
            options["write"] = True
        elif arg == "--check-drift":
            options["check_drift"] = True
        elif arg in ("--output-root", "--category", "--events", "--g2-passed"):
            index += 1
            if index >= len(argv):
                raise ProjectionError("USAGE_ERROR",
                                      [{"reason": "missing_value", "option": arg}])
            options[arg[2:].replace("-", "_")] = argv[index]
        elif arg.startswith("-"):
            raise ProjectionError("USAGE_ERROR",
                                  [{"reason": "unknown_option", "option": arg}])
        else:
            if options["graph"] is not None:
                raise ProjectionError("USAGE_ERROR", [{"reason": "too_many_positionals"}])
            options["graph"] = arg
        index += 1
    if options["graph"] is None:
        raise ProjectionError("USAGE_ERROR", [{"reason": "missing_graph_argument"}])
    if options["write"] and options["check_drift"]:
        raise ProjectionError("USAGE_ERROR",
                              [{"reason": "write_and_check_drift_are_exclusive"}])
    if options["events"] is not None and options["g2_passed"] is not None:
        raise ProjectionError("USAGE_ERROR",
                              [{"reason": "events_and_g2_passed_are_exclusive"}])
    return options


def _emit_error(exc):
    """错误信封：单行 JSON `{"code": ..., "affected": [...]}`（复用 `ProjectionError`）。"""
    sys.stderr.write(json.dumps(exc.to_dict(), ensure_ascii=False, sort_keys=True) + "\n")


def main(argv=None):
    """CLI 入口。退出码：0 成功 / 1 漂移 / 2 输入·校验·冲突·禁用路径错误。"""
    try:
        options = _parse_args(list(sys.argv[1:] if argv is None else argv))
    except ProjectionError as exc:
        _emit_error(exc)
        return 2
    try:
        graph_path = pathlib.Path(options["graph"])
        if not graph_path.is_file():
            raise ProjectionError("GRAPH_INVALID",
                                  [{"path": str(graph_path), "reason": "not_found"}])
        graph = json.loads(graph_path.read_text(encoding="utf-8"))
        artifacts_dir = graph_path.resolve().parent / "artifacts"
        inputs = [{"graph": graph, "artifacts_dir": artifacts_dir}]
        common = {"output_root": options["output_root"], "category": options["category"],
                  "g2_passed": options["g2_passed"], "events": options["events"]}
        if options["write"]:
            written = project_documents(inputs, **common)
            print("=== doc_projection · write ===")
            for path in written:
                print("  [WRITE] " + path)
            print("结果: 已写入 {0} 份".format(len(written)))
            return 0
        drift = check_drift(inputs, **common)
        print("=== doc_projection · check-drift ===")
        for label in ("missing", "extra", "modified"):
            for path in drift[label]:
                print("  [{0}] {1}".format(label.upper(), path))
        if drift["drift"]:
            print("结果: 存在漂移")
            return 1
        print("结果: 零漂移")
        return 0
    except ProjectionError as exc:
        _emit_error(exc)
        return 2
    except (OSError, ValueError) as exc:
        _emit_error(ProjectionError("INPUT_ERROR", [{"reason": str(exc)}]))
        return 2


if __name__ == "__main__":
    sys.exit(main())
