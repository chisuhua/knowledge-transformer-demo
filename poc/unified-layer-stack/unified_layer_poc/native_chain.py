"""真实原生命令链（AC-12 ③④⑤；ADR-004 §四.2、ADR-005 §一/§二.3/§三）。

本模块只**调用**未修改的 `workflow-transformer/design/` 原生命令（隔离子进程），
**不 import** 原域任何模块（AC-1 守卫 `poc_no_native_predicate_copy`），
**不复刻**原域判定式（只取其退出码与输出哈希）。

- 成功 ⇒ `staging/` 内**单次原子 rename** 为 `release/`（`gate.py::atomic_publish`）；
- 进入 staging 后失败 ⇒ `staging/` 整体移入 `quarantine/failed-staging-*/`
  （`gate.py::quarantine_staging`），同级 `QUARANTINE.json`；`release/` **从不出现**。
- `existing_domain_checks[]` 只存**结果引用**（命令、退出码、输出哈希），
  **不**在 envelope 内重写原域判定式（ADR-005 §一）。
- `s7_release=not_evaluated` 只出现在 `release-manifest.json` / envelope，
  **不污染**原生 `handoff.json`（AC-12⑤）。
"""
from __future__ import annotations

import hashlib
import json
import pathlib
from typing import Any

from unified_layer_poc.adapters.design import DesignAdapter

ROOT = pathlib.Path(__file__).resolve().parents[1]
REPO = ROOT.parents[1]

#: 原生命令链顺序（与 `examples/design-e2e` README 的四级链一致）。
NATIVE_CHAIN_COMMANDS = (
    "validate",
    "project",
    "check_artifacts",
    "ledger",
    "check_ledgers",
    "handoff",
    "check_handoff",
)

#: 已提交 example 终态（`evidence/vertical-slice-20261220/notes-offline`）。
EXAMPLE_TERMINAL_DIR = REPO / "examples" / "design-e2e" / "evidence" / "vertical-slice-20261220" / "notes-offline"
#: example 终态里由 **harness** 记账产生、非原生命令产出的文件（不参与终态集合比对）。
EXAMPLE_HARNESS_FILES = ("events.jsonl", "raw_manifest.json", "run.json", "validation.json")
#: PoC `release/` 里由 PoC 自己写入、原生 example 没有的文件。
POC_MANIFEST_FILE = "release-manifest.json"

#: 可注入单点失败的命令（AC-12④：`validate` / `check_artifacts` / `check_ledgers` /
#: `check_handoff` 各一次；`check_handoff` 一例即「staging 已生成 handoff 后检查失败」）。
INJECTABLE_FAILURES = ("validate", "check_artifacts", "check_ledgers", "check_handoff")


def collect_files(root: str | pathlib.Path) -> list[str]:
    """目录下**全部文件**的相对路径（排序，POSIX 风格）。"""
    base = pathlib.Path(root)
    if not base.is_dir():
        return []
    return sorted(p.relative_to(base).as_posix() for p in base.rglob("*") if p.is_file())


def example_native_file_set() -> list[str]:
    """已提交 example 终态里**原生命令产出**的文件名集合（去掉 harness 记账文件）。"""
    files = collect_files(EXAMPLE_TERMINAL_DIR)
    return [f for f in files if f not in EXAMPLE_HARNESS_FILES]


def _corrupt_for(command: str, workdir: pathlib.Path) -> str:
    """在指定命令**执行前**破坏其校验对象（单点失败注入）。

    破坏方式**不复制**原域判定式，只让原命令自己发现输入不合规：
    - `validate`：把一个节点的 `type` 改成未登记值 ⇒ 图 schema 校验失败；
    - `check_artifacts`：把一份 artifact 的 `created_at` 改成非规范串；
    - `check_ledgers`：改掉台账头部的 `graph_hash`；
    - `check_handoff`：把 `approved_by` 改成不在取值域内的值。
    """
    if command == "validate":
        path = workdir / "graph.json"
        graph = json.loads(path.read_text(encoding="utf-8"))
        nodes = list(graph.get("nodes", []))
        nodes[0] = dict(nodes[0], type="unregistered_node_type")
        graph["nodes"] = nodes
        path.write_text(json.dumps(graph, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        return "graph_node_type_unregistered"
    if command == "check_artifacts":
        path = workdir / "artifacts" / "design.json"
        artifact = json.loads(path.read_text(encoding="utf-8"))
        artifact["created_at"] = "not-a-canonical-clock"
        path.write_text(json.dumps(artifact, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        return "artifact_created_at_broken"
    if command == "check_ledgers":
        path = workdir / "台账-决策.md"
        text = path.read_text(encoding="utf-8")
        path.write_text(text.replace("graph_hash: sha256:", "graph_hash: sha256:0", 1),
                        encoding="utf-8")
        return "ledger_graph_hash_broken"
    if command == "check_handoff":
        path = workdir / "handoff.json"
        record = json.loads(path.read_text(encoding="utf-8"))
        record["approved_by"] = "not-a-delegate"
        path.write_text(json.dumps(record, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        return "handoff_approved_by_broken"
    raise ValueError(f"unsupported failure injection point: {command!r}")


def run_native_chain(
    *,
    graph: dict,
    workdir: str | pathlib.Path,
    inject_failure: str | None = None,
    domain_dir: str | pathlib.Path | None = None,
) -> dict:
    """在 `workdir` 内跑完整原生命令链，返回**结果引用**摘要。

    `inject_failure` ∈ `INJECTABLE_FAILURES` ⇒ 在该命令执行前破坏其校验对象
    （单点失败注入）；链在此处**停止**（后续命令不执行）。
    """
    if inject_failure is not None and inject_failure not in INJECTABLE_FAILURES:
        raise ValueError(f"unsupported failure injection point: {inject_failure!r}")
    work = pathlib.Path(workdir)
    work.mkdir(parents=True, exist_ok=True)
    graph_path = work / "graph.json"
    graph_path.write_text(json.dumps(graph, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    adapter = DesignAdapter(domain_dir)
    aliases = {str(work.resolve()): "<run_root>"}
    commands: list[dict[str, Any]] = []
    failed_command: str | None = None
    failure_reason: str | None = None
    for command in NATIVE_CHAIN_COMMANDS:
        if failed_command is not None:
            break
        corruption = None
        if inject_failure == command:
            corruption = _corrupt_for(command, work)
        summary = adapter.run(command, "graph.json", cwd=work, path_aliases=aliases)
        summary["injected_corruption"] = corruption
        commands.append(summary)
        if not summary["ok"]:
            failed_command = command
            failure_reason = corruption or summary.get("failure_code")

    handoff_path = work / "handoff.json"
    handoff_sha256 = None
    native_design_hash = None
    if handoff_path.is_file():
        handoff_sha256 = "sha256:" + _sha256_file(handoff_path)
        try:
            native_design_hash = json.loads(
                handoff_path.read_text(encoding="utf-8")).get("design_hash")
        except (ValueError, OSError):  # pragma: no cover - 损坏注入后仍可读出则解析
            native_design_hash = None
    return {
        "commands": commands,
        "ok": failed_command is None,
        "failed_command": failed_command,
        "failure_reason": failure_reason,
        "files": collect_files(work),
        "native_handoff_sha256": handoff_sha256,
        "native_design_hash": native_design_hash,
    }


def _sha256_file(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


# ---- 发布终态链（staging → release / quarantine；design.md §6、ADR-004 §四.2）----


def _file_sha256_ref(path: pathlib.Path) -> str:
    return "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest()


def validate_handoff_against_native_schema(handoff_path: pathlib.Path) -> dict:
    """用**未修改**的 `handoff.schema.json` 校验原生 `handoff.json`（AC-12⑤）。"""
    from jsonschema import Draft202012Validator

    schema_path = REPO / "workflow-transformer" / "design" / "schema" / "handoff.schema.json"
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    record = json.loads(pathlib.Path(handoff_path).read_text(encoding="utf-8"))
    errors = sorted(Draft202012Validator(schema).iter_errors(record), key=lambda e: list(e.path))
    return {
        "schema_path": schema_path.relative_to(REPO).as_posix(),
        "ok": not errors,
        "errors": ["/".join(str(p) for p in e.absolute_path) + ": " + e.message for e in errors],
    }


def execute_release_flow(
    *,
    graph: dict,
    run_root: str | pathlib.Path,
    candidate_attempt_chain_hash: str,
    bundle_hash: str,
    report_hash: str,
    envelope_hash: str | None = None,
    knowledge_blocked: bool = False,
    inject_failure: str | None = None,
    domain_dir: str | pathlib.Path | None = None,
    official_graph: dict | None = None,
    probe_graph: dict | None = None,
    draft_stop_reason: str | None = None,
    draft_gate_report_hash: str | None = None,
    post_gate_failure: str | None = None,
) -> dict:
    """跑一次**完整**发布终态链，返回可核对的证据。

    - `knowledge_blocked=True` ⇒ 预门禁已拦 ⇒ 只产 `draft/diagnostics.json`
      （**不**进 staging），另在 run **外**临时沙箱跑一次原生链以证明「候选本身全绿」。
    - 否则 ⇒ `staging/` 跑原生链：全绿 ⇒ 写 `release-manifest.json` 后**单次原子 rename**
      为 `release/`；任一步失败 ⇒ `staging/` 整体移入 `quarantine/failed-staging-*/`。
    """
    from unified_layer_poc.canonical import canonical_json, sha256_ref
    from unified_layer_poc.gate import atomic_publish, quarantine_staging

    root = pathlib.Path(run_root)
    official = root / "official"
    staging = root / "staging"
    release = root / "release"
    draft = root / "draft"
    quarantine_root = root / "quarantine"
    for path in (official, staging, draft):
        path.mkdir(parents=True, exist_ok=True)

    graph_hash = sha256_ref(canonical_json(graph))
    official_content = official_graph if isinstance(official_graph, dict) else graph
    official_hash = sha256_ref(canonical_json(official_content))
    (official / "graph.json").write_text(
        json.dumps(official_content, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    evidence: dict[str, Any] = {
        "official_candidate_graph_hash": official_hash,
        "candidate_attempt_chain_hash": candidate_attempt_chain_hash,
        "release_present": False,
        "handoff_publishable": False,
        "release_manifest_sha256": None,
        "native_handoff_sha256": None,
        "native_design_hash": None,
        "release_files": [],
        "terminal_evidence": None,
        "quarantine": None,
        "draft_diagnostics": None,
        "candidate_native_chain_green": None,
        "post_release_check_handoff": None,
        "handoff_schema_check": None,
    }

    if knowledge_blocked:
        from unified_layer_poc.recompile import STOP_REASONS

        if draft_stop_reason is not None:
            allowed_stop = set(STOP_REASONS) - {"publishable_candidate_found"}
            if draft_stop_reason not in allowed_stop:
                raise ValueError(
                    f"draft_stop_reason 非法（须 ∈ STOP_REASONS 且非 publishable_candidate_found）: "
                    f"{draft_stop_reason!r}")
        diagnostics = {
            "diagnostic": True,
            "publishable": False,
            "synthetic_selection": True,
            "selection_policy_hash": sha256_ref(canonical_json({"policy": "delegated_poc_policy"})),
            "candidate_graph_hash": graph_hash,
            "candidate_attempt_chain_hash": candidate_attempt_chain_hash,
            "projection_graph_hash": graph_hash,
            "gate_report_hash": sha256_ref(canonical_json({"gate": "blocked_by_knowledge"})),
            "native_project_status": 0,
            "loop_stop_reason": "knowledge_gate_blocked",
            "projection_snapshot": {},
        }
        if draft_stop_reason is not None:
            diagnostics["loop_stop_reason"] = draft_stop_reason
        if draft_gate_report_hash is not None:
            diagnostics["gate_report_hash"] = draft_gate_report_hash
        (draft / "diagnostics.json").write_text(
            json.dumps(diagnostics, ensure_ascii=False, sort_keys=True, indent=1) + "\n",
            encoding="utf-8")
        evidence["draft_diagnostics"] = diagnostics
        evidence["terminal_evidence"] = "draft/diagnostics.json"
        # 候选本身是否全绿：在 run **外**的临时沙箱里独立跑一次（不写回 run）。
        import tempfile
        probe_content = probe_graph if isinstance(probe_graph, dict) else graph
        with tempfile.TemporaryDirectory(prefix="ulp-draft-sandbox-") as sandbox:
            probe = run_native_chain(graph=probe_content, workdir=sandbox,
                                     inject_failure=inject_failure, domain_dir=domain_dir)
        evidence["candidate_native_chain_green"] = bool(probe["ok"])
        evidence["candidate_native_chain_commands"] = probe["commands"]
        return evidence

    if post_gate_failure is not None:
        if not isinstance(post_gate_failure, str) or not post_gate_failure:
            raise ValueError(f"post_gate_failure 必须是非空机读码: {post_gate_failure!r}")
        evidence["native_chain"] = {
            "commands": [],
            "ok": False,
            "failed_command": "post-gate",
            "failure_reason": post_gate_failure,
        }
        record = {
            "candidate_attempt_chain_hash": candidate_attempt_chain_hash,
            "loop_stop_reason": "publishable_candidate_found",
            "staging_failure_reason": post_gate_failure,
            "failed_command": "post-gate",
            "official_candidate_graph_hash": official_hash,
            "handoff_publishable": False,
        }
        target = quarantine_staging(staging, quarantine_root, record, label="post-gate")
        evidence["quarantine"] = {
            "path": target.relative_to(root).as_posix(),
            "record": record,
            "quarantine_json_sha256": _file_sha256_ref(target / "QUARANTINE.json"),
            "files": collect_files(target),
        }
        evidence["terminal_evidence"] = f"quarantine/{target.name}/QUARANTINE.json"
        return evidence

    chain = run_native_chain(graph=graph, workdir=staging,
                             inject_failure=inject_failure, domain_dir=domain_dir)
    evidence["native_chain"] = {
        "commands": chain["commands"],
        "ok": chain["ok"],
        "failed_command": chain["failed_command"],
        "failure_reason": chain["failure_reason"],
    }
    if not chain["ok"]:
        record = {
            "candidate_attempt_chain_hash": candidate_attempt_chain_hash,
            "loop_stop_reason": "publishable_candidate_found",
            "staging_failure_reason": chain["failure_reason"] or chain["failed_command"],
            "failed_command": chain["failed_command"],
            "official_candidate_graph_hash": official_hash,
            "handoff_publishable": False,
        }
        target = quarantine_staging(staging, quarantine_root, record,
                                    label=str(chain["failed_command"]))
        evidence["quarantine"] = {
            "path": target.relative_to(root).as_posix(),
            "record": record,
            "quarantine_json_sha256": _file_sha256_ref(target / "QUARANTINE.json"),
            "files": collect_files(target),
        }
        evidence["terminal_evidence"] = (
            f"quarantine/{target.name}/QUARANTINE.json")
        return evidence

    handoff_path = staging / "handoff.json"
    manifest = {
        "native_handoff_sha256": chain["native_handoff_sha256"],
        "native_design_hash": chain["native_design_hash"],
        "bundle_hash": bundle_hash,
        "report_hash": report_hash,
        "envelope_hash": envelope_hash,
        "candidate_attempt_chain_hash": candidate_attempt_chain_hash,
        "loop_stop_reason": "publishable_candidate_found",
        "publication_scope": "example_equivalent_handoff",
        "s7_release": {"status": "not_evaluated", "reason": "poc_scope"},
    }
    (staging / "release-manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, sort_keys=True, indent=1) + "\n",
        encoding="utf-8")
    atomic_publish(staging, release)
    evidence["release_present"] = True
    evidence["handoff_publishable"] = True
    evidence["release_manifest_sha256"] = _file_sha256_ref(release / "release-manifest.json")
    evidence["native_handoff_sha256"] = chain["native_handoff_sha256"]
    evidence["native_design_hash"] = chain["native_design_hash"]
    evidence["release_files"] = collect_files(release)
    evidence["release_manifest"] = manifest
    evidence["terminal_evidence"] = "release/release-manifest.json"
    # 发布后对 `release/` 再跑一次**未修改**的 check_handoff（AC-12⑤）。
    post = DesignAdapter(domain_dir).run("check_handoff", "graph.json", cwd=release,
                                        path_aliases={str(release.resolve()): "<release>"})
    evidence["post_release_check_handoff"] = {
        "command": post["command"], "returncode": post["returncode"],
        "failure_code": post["failure_code"], "ok": post["ok"],
    }
    evidence["handoff_schema_check"] = validate_handoff_against_native_schema(
        release / "handoff.json")
    return evidence

